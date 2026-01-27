# pyright: reportMissingImports=false, reportGeneralTypeIssues=false
"""
NOX ENGINE - Post-Replay Analysis Runner

This script ties together all analysis components to evaluate
NOX Engine performance after a replay session.

Architecture:
    nox_log.json + candles.csv
              ↓
    OutcomeEvaluator (ICT SL/TP)
              ↓
    ┌─────────────┬──────────────────┐
    │             │                  │
    ModelPerf   DenialAccuracy    Session
    Analyzer     Evaluator        Report
              ↓
    Comprehensive Performance Report
              ↓
    ┌─────────────┬──────────────────┐
    │             │                  │
    Charts      Excel Export      3D Viz

Usage:
    python run_analysis.py                    # Use default files
    python run_analysis.py --log custom.json  # Custom log file
    python run_analysis.py --export           # Export to JSON
    python run_analysis.py --excel            # Export to Excel
    python run_analysis.py --charts           # Generate charts
    python run_analysis.py --3d               # Generate 3D visualization
    python run_analysis.py --all-visuals      # All visualization outputs
    
Output Metrics:
    - Per-model win rate, avg R, max R
    - Denial accuracy (elite metric)
    - Expectancy calculations
    - R distribution analysis
    - Session-level breakdown
    - Points/pips risked & captured
"""

import json
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import asdict

# Local imports
from analysis.outcome_evaluator import OutcomeEvaluator, TradeResult
from analysis.model_performance import ModelPerformanceAnalyzer, analyze_and_print
from analysis.denial_accuracy import DenialAccuracyEvaluator

# Visualization imports (optional - may not be installed)
VISUALS_AVAILABLE = False
try:
    from visuals import (  # type: ignore
        plot_trade_replay, plot_multiple_trades, plot_session_overview,
        export_trades_to_excel, export_full_analysis,
        plot_trade_3d, plot_r_progression_3d, plot_model_comparison_3d,
        calculate_points_metrics
    )
    from visuals.metrics import print_metrics_report  # type: ignore
    VISUALS_AVAILABLE = True
except ImportError:
    plot_trade_replay = None  # type: ignore
    plot_session_overview = None  # type: ignore
    export_full_analysis = None  # type: ignore
    plot_r_progression_3d = None  # type: ignore
    plot_model_comparison_3d = None  # type: ignore
    calculate_points_metrics = None  # type: ignore
    print_metrics_report = None  # type: ignore


class NOXAnalyzer:
    """
    Main analyzer that coordinates all analysis components.
    
    This is the entry point for post-replay evaluation.
    """
    
    def __init__(
        self,
        log_file: str = "nox_log.json",
        candles_file: Optional[str] = None,
        min_rr: float = 2.0,
        symbol: str = "EURUSD"
    ):
        """
        Args:
            log_file: Path to nox_log.json
            candles_file: Path to candles CSV (optional, extracts from log if not provided)
            min_rr: Minimum Risk:Reward for valid trades
            symbol: Trading symbol for proper pip/point calculations
        """
        self.log_file = log_file
        self.candles_file = candles_file
        self.min_rr = min_rr
        self.symbol = symbol
        
        self.decisions: List[Dict] = []
        self.candles: List[Dict] = []
        
        # Analysis components
        self.outcome_evaluator: Optional[OutcomeEvaluator] = None
        self.model_analyzer: Optional[ModelPerformanceAnalyzer] = None
        self.denial_analyzer: Optional[DenialAccuracyEvaluator] = None
        
        # Results
        self.allowed_results: List[TradeResult] = []
        self.denied_results: List[TradeResult] = []
    
    def load_data(self):
        """Load decision log and candle data"""
        # Load decisions
        try:
            with open(self.log_file, "r") as f:
                self.decisions = json.load(f)
            print(f"✅ Loaded {len(self.decisions)} decision snapshots from {self.log_file}")
        except FileNotFoundError:
            raise FileNotFoundError(f"Log file not found: {self.log_file}")
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON in log file: {self.log_file}")
        
        if not self.decisions:
            raise ValueError("Log file is empty. Run a replay first.")
        
        # Extract candles from decisions
        self.candles = []
        for d in self.decisions:
            price = d.get("price", {})
            candle = {
                "timestamp": d.get("timestamp"),
                "open": price.get("open", 0),
                "high": price.get("high", 0),
                "low": price.get("low", 0),
                "close": price.get("close", 0)
            }
            self.candles.append(candle)
        
        print(f"✅ Extracted {len(self.candles)} candles from decision log")
        
        # Optionally load separate candles file
        if self.candles_file:
            try:
                import pandas as pd  # type: ignore[import-not-found]
                df = pd.read_csv(self.candles_file)
                self.candles = df.to_dict("records")
                print(f"✅ Loaded {len(self.candles)} candles from {self.candles_file}")
            except Exception as e:
                print(f"⚠️  Could not load candles file: {e}")
                print("   Using candles extracted from log instead.")
    
    def run_analysis(self) -> Dict[str, Any]:
        """
        Run complete post-replay analysis.
        
        Returns:
            Dictionary with all analysis results
        """
        print("\n" + "=" * 70)
        print("  🔬 NOX ENGINE POST-REPLAY ANALYSIS")
        print("=" * 70)
        
        # Load data
        self.load_data()
        
        # Initialize evaluator
        self.outcome_evaluator = OutcomeEvaluator(
            candles=self.candles,
            min_rr=self.min_rr
        )
        
        # STEP 1: Evaluate allowed trades
        print(f"\n📊 Evaluating allowed trades...")
        self.allowed_results = self.outcome_evaluator.evaluate_all_trades(self.decisions)
        print(f"   Evaluated {len(self.allowed_results)} allowed trades")
        
        # STEP 2: Evaluate denied trades (for denial accuracy)
        print(f"\n📊 Simulating denied trades...")
        self.denied_results = self.outcome_evaluator.evaluate_denied_trades(self.decisions)
        print(f"   Simulated {len(self.denied_results)} denied trades")
        
        # STEP 3: Model performance analysis
        print(f"\n📊 Analyzing model performance...")
        self.model_analyzer = ModelPerformanceAnalyzer()
        self.model_analyzer.analyze(self.allowed_results)
        
        # STEP 4: Denial accuracy analysis
        print(f"\n📊 Calculating denial accuracy...")
        self.denial_analyzer = DenialAccuracyEvaluator()
        self.denial_analyzer.analyze(self.denied_results, self.decisions)
        
        # Compile results
        results = {
            "timestamp": datetime.now().isoformat(),
            "log_file": self.log_file,
            "total_candles": len(self.candles),
            "total_decisions": len(self.decisions),
            "allowed_trades": len(self.allowed_results),
            "denied_trades": len(self.denied_results),
            "model_performance": self.model_analyzer.get_summary(),
            "denial_accuracy": self.denial_analyzer.get_summary()
        }
        
        return results
    
    def print_full_report(self):
        """Print comprehensive analysis report"""
        if not self.model_analyzer or not self.denial_analyzer:
            print("Run analysis first with run_analysis()")
            return
        
        # Model performance report
        self.model_analyzer.print_report()
        
        # Denial accuracy report
        self.denial_analyzer.print_report()
        
        # Summary
        self._print_final_summary()
    
    def _print_final_summary(self):
        """Print final summary with key takeaways"""
        print("\n" + "=" * 70)
        print("  🏁 FINAL SUMMARY")
        print("=" * 70)
        
        # Key metrics
        overall = self.model_analyzer.overall_stats if self.model_analyzer else None
        denial = self.denial_analyzer.stats if self.denial_analyzer else None
        
        if overall and denial:
            print(f"\n  📈 ALLOWED TRADES:")
            print(f"     Count: {overall.trades}")
            print(f"     Win Rate: {overall.winrate}%")
            print(f"     Avg R: {overall.avg_r}")
            print(f"     Expectancy: {overall.expectancy} R/trade")
            
            print(f"\n  🚫 DENIED TRADES:")
            print(f"     Count: {denial.total_denied}")
            print(f"     Denial Accuracy: {denial.denial_accuracy}%")
            print(f"     R Saved: {denial.saved_r}R")
            
            # Overall assessment
            print(f"\n  🎯 ENGINE QUALITY ASSESSMENT:")
            
            # Calculate combined score
            # ADJUSTED for realistic ICT trading (v2.1)
            # ICT systems: 40-55% WR, 1.5-3R avg, runners matter more than avg R
            quality_score = 0
            reasons = []
            
            # Expectancy scoring (most important for profitability)
            if overall.expectancy > 0.5:
                quality_score += 30
                reasons.append("✅ Positive expectancy (>0.5R)")
            elif overall.expectancy > 0.3:
                quality_score += 20
                reasons.append("⚠️ Good expectancy (>0.3R)")
            elif overall.expectancy > 0:
                quality_score += 10
                reasons.append("⚠️ Marginal expectancy")
            else:
                reasons.append("❌ Negative expectancy")
            
            # Profit Factor scoring (better metric than raw avg R for ICT)
            # ICT traders target 2.0+ profit factor
            pf = overall.profit_factor or 0
            if pf >= 2.5:
                quality_score += 25
                reasons.append("✅ Excellent profit factor (≥2.5)")
            elif pf >= 2.0:
                quality_score += 20
                reasons.append("✅ Good profit factor (≥2.0)")
            elif pf >= 1.5:
                quality_score += 15
                reasons.append("⚠️ Acceptable profit factor (≥1.5)")
            elif pf >= 1.2:
                quality_score += 10
                reasons.append("⚠️ Marginal profit factor")
            else:
                reasons.append("❌ Poor profit factor")
            
            # Denial accuracy scoring (adjusted thresholds)
            if denial.denial_accuracy >= 65:
                quality_score += 25
                reasons.append("✅ Excellent denial accuracy (≥65%)")
            elif denial.denial_accuracy >= 55:
                quality_score += 15
                reasons.append("⚠️ Good denial accuracy (≥55%)")
            elif denial.denial_accuracy >= 50:
                quality_score += 10
                reasons.append("⚠️ Acceptable denial accuracy")
            else:
                reasons.append("❌ Poor denial accuracy (<50%)")
            
            # Fat tails bonus (big wins are the key to ICT profitability)
            if overall.r_distribution:
                big_wins = (
                    overall.r_distribution.get("3-5R", 0) +
                    overall.r_distribution.get("5R+", 0)
                )
                if overall.wins > 0:
                    fat_tail_pct = big_wins / overall.wins
                    if fat_tail_pct >= 0.5:
                        quality_score += 20
                        reasons.append("✅ Excellent fat tails (≥50% big wins)")
                    elif fat_tail_pct >= 0.3:
                        quality_score += 15
                        reasons.append("✅ Good fat tails (≥30% big wins)")
                    elif fat_tail_pct >= 0.2:
                        quality_score += 10
                        reasons.append("⚠️ Acceptable fat tails (≥20% big wins)")
            
            # Print assessment
            for reason in reasons:
                print(f"     {reason}")
            
            # Final grade
            print(f"\n  📊 QUALITY SCORE: {quality_score}/100")
            
            if quality_score >= 80:
                print("     🏆 INSTITUTIONAL GRADE")
            elif quality_score >= 60:
                print("     ✅ GOOD SYSTEM")
            elif quality_score >= 40:
                print("     ⚠️ NEEDS REFINEMENT")
            else:
                print("     ❌ MAJOR ISSUES")
        
        print("\n" + "=" * 70)
        print("  NOX Engine keeps you: clean | honest | scalable")
        print("=" * 70)
    
    def export_results(self, output_file: str = "analysis_results.json"):
        """Export analysis results to JSON"""
        results = {
            "timestamp": datetime.now().isoformat(),
            "model_performance": self.model_analyzer.get_summary() if self.model_analyzer else {},
            "denial_accuracy": self.denial_analyzer.get_summary() if self.denial_analyzer else {},
            "allowed_trades": [
                {
                    "entry_timestamp": r.entry_timestamp,
                    "direction": r.direction,
                    "model": r.model,
                    "entry_price": r.entry_price,
                    "stop_loss": r.stop_loss,
                    "risk": r.risk,
                    "outcome": r.outcome,
                    "max_r": r.max_r,
                    "actual_r": r.actual_r,
                    "exit_reason": r.exit_reason
                }
                for r in self.allowed_results
            ],
            "denied_trades": [
                {
                    "entry_timestamp": r.entry_timestamp,
                    "direction": r.direction,
                    "model": r.model,
                    "outcome": r.outcome,
                    "max_r": r.max_r
                }
                for r in self.denied_results
            ]
        }
        
        with open(output_file, "w") as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✅ Exported results to {output_file}")
    
    def export_excel(self, output_file: str = "nox_analysis.xlsx"):
        """Export complete analysis to Excel with formatting"""
        if not VISUALS_AVAILABLE:
            print("❌ Visualization module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        model_summary = self.model_analyzer.get_summary() if self.model_analyzer else {}
        denial_summary = self.denial_analyzer.get_summary() if self.denial_analyzer else {}
        
        export_full_analysis(  # type: ignore[misc]
            allowed_trades=self.allowed_results,
            denied_trades=self.denied_results,
            model_stats=model_summary,
            denial_stats=denial_summary,
            filename=output_file
        )
        print(f"\n✅ Exported Excel analysis to {output_file}")
    
    def generate_charts(self, output_dir: str = "charts"):
        """Generate TradingView-style charts for trades"""
        if not VISUALS_AVAILABLE:
            print("❌ Visualization module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # Create win/loss subfolders
        win_path = output_path / "win"
        loss_path = output_path / "loss"
        win_path.mkdir(exist_ok=True)
        loss_path.mkdir(exist_ok=True)
        
        print(f"\n📊 Generating charts in {output_dir}/...")
        
        # Convert allowed_results to dicts for plotting
        trade_dicts = []
        for r in self.allowed_results:
            trade_dicts.append({
                "candle_index": r.candle_index,
                "entry_price": r.entry_price,
                "stop_loss": r.stop_loss,
                "exit_price": r.exit_price,
                "direction": r.direction,
                "outcome": r.outcome,
                "actual_r": r.actual_r,
                "max_r": r.max_r,
                "model": r.model
            })
        
        # Separate WIN and LOSS trades
        win_trades = [t for t in trade_dicts if t["outcome"] == "WIN"]
        loss_trades = [t for t in trade_dicts if t["outcome"] == "LOSS"]
        
        print(f"   Generating {len(win_trades)} WIN charts...")
        for i, trade in enumerate(win_trades):
            try:
                save_file = str(win_path / f"win_{i+1:03d}_{trade['model']}_{trade['actual_r']:.1f}R.png")
                plot_trade_replay(  # type: ignore[misc]
                    candles=self.candles,
                    trade=trade,
                    candles_after=50,
                    save_path=save_file,
                    show=False
                )
            except Exception as e:
                print(f"   ⚠️ Could not generate WIN chart {i+1}: {e}")
        
        print(f"   Generating {len(loss_trades)} LOSS charts...")
        for i, trade in enumerate(loss_trades):
            try:
                save_file = str(loss_path / f"loss_{i+1:03d}_{trade['model']}_{trade['actual_r']:.1f}R.png")
                plot_trade_replay(  # type: ignore[misc]
                    candles=self.candles,
                    trade=trade,
                    candles_after=50,
                    save_path=save_file,
                    show=False
                )
            except Exception as e:
                print(f"   ⚠️ Could not generate LOSS chart {i+1}: {e}")
        
        # Generate session overview
        try:
            save_file = str(output_path / "session_overview.png")
            plot_session_overview(  # type: ignore[misc]
                candles=self.candles,
                trades=trade_dicts,
                save_path=save_file,
                show=False
            )
        except Exception as e:
            print(f"   ⚠️ Could not generate session overview: {e}")
        
        print(f"✅ Generated charts: {len(win_trades)} wins in {output_dir}/win/, {len(loss_trades)} losses in {output_dir}/loss/")
    
    def generate_3d_viz(self, output_dir: str = "charts"):
        """Generate 3D trade evolution visualizations"""
        if not VISUALS_AVAILABLE:
            print("❌ Visualization module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        print(f"\n🎨 Generating 3D visualizations in {output_dir}/...")
        
        # Convert allowed_results to dicts for plotting
        trade_dicts = []
        for r in self.allowed_results:
            trade_dicts.append({
                "candle_index": r.candle_index,
                "entry_price": r.entry_price,
                "stop_loss": r.stop_loss,
                "exit_price": r.exit_price,
                "direction": r.direction,
                "outcome": r.outcome,
                "actual_r": r.actual_r,
                "max_r": r.max_r,
                "model": r.model
            })
        
        # R progression across all trades
        try:
            save_file = str(output_path / "3d_r_progression.png")
            plot_r_progression_3d(  # type: ignore[misc]
                trades=trade_dicts,
                candles=self.candles,
                save_path=save_file,
                show=False
            )
        except Exception as e:
            print(f"   ⚠️ Could not generate R progression: {e}")
        
        # Model comparison 3D
        try:
            save_file = str(output_path / "3d_model_comparison.png")
            plot_model_comparison_3d(  # type: ignore[misc]
                trades=trade_dicts,
                candles=self.candles,
                save_path=save_file,
                show=False
            )
        except Exception as e:
            print(f"   ⚠️ Could not generate model comparison: {e}")
        
        print(f"✅ Generated 3D visualizations in {output_dir}/")
    
    def generate_drawdown_charts(self, output_dir: str = "charts"):
        """Generate equity curve and drawdown charts"""
        if not VISUALS_AVAILABLE:
            print("❌ Visualization module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        from visuals.drawdown_chart import generate_drawdown_chart, generate_model_drawdown_chart
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        print(f"\n� Generating equity curves in {output_dir}/...")
        
        # Main drawdown chart
        try:
            generate_drawdown_chart(
                trades=self.allowed_results,
                output_dir=output_dir,
                show=False
            )
        except Exception as e:
            print(f"   ⚠️ Could not generate drawdown chart: {e}")
        
        # Model comparison equity curves
        try:
            generate_model_drawdown_chart(
                trades=self.allowed_results,
                output_dir=output_dir,
                show=False
            )
        except Exception as e:
            print(f"   ⚠️ Could not generate model comparison: {e}")
        
        print(f"✅ Generated equity curves in {output_dir}/")
    
    def print_points_metrics(self):
        """Print detailed points/pips metrics"""
        if not VISUALS_AVAILABLE:
            print("❌ Metrics module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        metrics = calculate_points_metrics(self.allowed_results, self.symbol)  # type: ignore[misc]
        print_metrics_report(metrics, self.symbol)  # type: ignore[misc]


def main():
    """Main entry point for command-line usage"""
    parser = argparse.ArgumentParser(
        description="NOX Engine Post-Replay Analysis"
    )
    parser.add_argument(
        "--log", "-l",
        default="nox_log.json",
        help="Path to nox_log.json (default: nox_log.json)"
    )
    parser.add_argument(
        "--candles", "-c",
        default=None,
        help="Path to candles CSV (optional)"
    )
    parser.add_argument(
        "--min-rr",
        type=float,
        default=2.0,
        help="Minimum Risk:Reward ratio (default: 2.0)"
    )
    parser.add_argument(
        "--export", "-e",
        action="store_true",
        help="Export results to JSON (non-interactive)"
    )
    parser.add_argument(
        "--output", "-o",
        default="analysis_results.json",
        help="Output file for export (default: analysis_results.json)"
    )
    parser.add_argument(
        "--symbol", "-s",
        default="EURUSD",
        help="Trading symbol for proper pip/point calculations (default: EURUSD)"
    )
    parser.add_argument(
        "--no-menu",
        action="store_true",
        help="Skip interactive menu (just show report)"
    )
    
    args = parser.parse_args()
    
    # Run analysis
    analyzer = NOXAnalyzer(
        log_file=args.log,
        candles_file=args.candles,
        min_rr=args.min_rr,
        symbol=args.symbol
    )
    
    try:
        analyzer.run_analysis()
        analyzer.print_full_report()
        
        # JSON export if requested via CLI
        if args.export:
            analyzer.export_results(args.output)
        
        # Interactive menu (unless --no-menu)
        if not args.no_menu:
            run_interactive_menu(analyzer)
    
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("   Make sure to run a replay first (python main.py)")
    except ValueError as e:
        print(f"\n❌ Error: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        raise


def run_interactive_menu(analyzer: NOXAnalyzer):
    """Interactive menu for post-analysis options"""
    
    while True:
        print("\n" + "=" * 50)
        print("  📊 POST-ANALYSIS OPTIONS")
        print("=" * 50)
        print("  1. Show Points/Pips Metrics")
        print("  2. Export to Excel")
        print("  3. Generate Charts (TradingView-style)")
        print("  4. Generate 3D Visualizations")
        print("  5. Generate Equity Curves")
        print("  6. Export to JSON")
        print("  7. Run All Exports & Visuals")
        print("  8. Re-show Analysis Report")
        print("  0. Exit")
        print("=" * 50)
        
        try:
            choice = input("\n  Enter choice [0-8]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n👋 Exiting...")
            break
        
        if choice == "0":
            print("\n👋 Exiting. NOX Engine keeps you clean | honest | scalable")
            break
        elif choice == "1":
            analyzer.print_points_metrics()
        elif choice == "2":
            analyzer.export_excel()
        elif choice == "3":
            analyzer.generate_charts()
        elif choice == "4":
            analyzer.generate_3d_viz()
        elif choice == "5":
            analyzer.generate_drawdown_charts()
        elif choice == "6":
            filename = input("  Output filename [analysis_results.json]: ").strip()
            if not filename:
                filename = "analysis_results.json"
            analyzer.export_results(filename)
        elif choice == "7":
            print("\n🚀 Running all exports and visualizations...")
            analyzer.print_points_metrics()
            analyzer.export_excel()
            analyzer.generate_charts()
            analyzer.generate_3d_viz()
            analyzer.generate_drawdown_charts()
            analyzer.export_results()
            print("\n✅ All exports complete!")
        elif choice == "8":
            analyzer.print_full_report()
        else:
            print("  ❌ Invalid choice. Enter 0-8.")


if __name__ == "__main__":
    main()
