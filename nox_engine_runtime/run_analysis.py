# pyright: reportMissingImports=false, reportGeneralTypeIssues=false
"""
NOX ENGINE - Post-Replay Analysis Runner

Created by: Lucario (Rubesh)
Email: rubesh0903@gmail.com
License: MIT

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
    Analysis     Excel Export      3D Viz
    Results      (JSON/Excel)      (Optional)

Usage:
    python run_analysis.py                    # Use default files
    python run_analysis.py --log custom.json  # Custom log file
    python run_analysis.py --export           # Export to JSON
    python run_analysis.py --no-menu          # Skip interactive menu
    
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
from analysis.monte_carlo_dd import MonteCarloDD, run_monte_carlo_analysis
from analysis.vaps_optimizer import VAPSOptimizer, EquityCurveCircuitBreaker, VolatilityRegime
from analysis.day_of_week_analysis import analyze_day_of_week, print_day_of_week_report
from analysis.asset_utils import detect_asset_type, format_metric_value, get_asset_summary

# Visualization imports (optional - may not be installed)
VISUALS_AVAILABLE = False
try:
    from visuals import (  # type: ignore
        plot_trade_replay, plot_multiple_trades, plot_session_overview,
        export_trades_to_excel, export_full_analysis,
        calculate_points_metrics
    )
    from visuals.metrics import print_metrics_report  # type: ignore
    VISUALS_AVAILABLE = True
except ImportError:
    plot_trade_replay = None  # type: ignore
    plot_session_overview = None  # type: ignore
    export_full_analysis = None  # type: ignore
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
        
        # Alias for backward compatibility
        self.logs = self.decisions
        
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
    
    def generate_charts(self, output_dir: str = "analysis_results"):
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
    
    def generate_drawdown_charts(self, output_dir: str = "analysis_results"):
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
    
    def generate_clean_equity_curve(self, output_dir: str = "analysis_results"):
        """Generate clean R-based equity curve with drawdown overlay"""
        if not VISUALS_AVAILABLE:
            print("❌ Visualization module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        from visuals.drawdown_chart import generate_clean_equity_curve
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        print(f"\n📈 Generating clean equity curve in {output_dir}/...")
        
        try:
            generate_clean_equity_curve(
                trades=self.allowed_results,
                output_dir=output_dir,
                show=False
            )
        except Exception as e:
            print(f"   ⚠️ Could not generate clean equity curve: {e}")
            return
        
        print(f"✅ Generated clean equity curve in {output_dir}/")
    
    def generate_trade_charts(self, output_dir: str = "analysis_results"):
        """Generate TradingView-style charts for each trade with full annotations.
        
        Organizes charts into separate folders:
        - wins/     - All winning trades
        - losses/   - All losing trades  
        - breakeven/ - All breakeven trades
        """
        if not VISUALS_AVAILABLE:
            print("❌ Visualization module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        from visuals.replay_chart import generate_trade_chart_v2
        
        base_path = Path(output_dir) / "trade_charts"
        
        # Create separate folders for wins, losses, breakeven
        wins_path = base_path / "wins"
        losses_path = base_path / "losses"
        be_path = base_path / "breakeven"
        
        wins_path.mkdir(parents=True, exist_ok=True)
        losses_path.mkdir(parents=True, exist_ok=True)
        be_path.mkdir(parents=True, exist_ok=True)
        
        print(f"\n📊 Generating annotated trade charts...")
        print(f"   📁 Wins:      {wins_path}/")
        print(f"   📁 Losses:    {losses_path}/")
        print(f"   📁 Breakeven: {be_path}/")
        
        win_count = 0
        loss_count = 0
        be_count = 0
        
        for i, trade in enumerate(self.allowed_results):
            try:
                # Find the original decision snapshot for this trade
                decision_snapshot = None
                for log in self.logs:
                    if (log.get("decision") == "TRADE_ALLOWED" and 
                        log.get("candle_index") == trade.candle_index):
                        decision_snapshot = log
                        break
                
                if decision_snapshot:
                    # Determine outcome folder
                    if trade.actual_r > 0:
                        folder = wins_path
                        win_count += 1
                        prefix = f"WIN_{win_count:03d}"
                    elif trade.actual_r < 0:
                        folder = losses_path
                        loss_count += 1
                        prefix = f"LOSS_{loss_count:03d}"
                    else:
                        folder = be_path
                        be_count += 1
                        prefix = f"BE_{be_count:03d}"
                    
                    save_file = str(folder / f"{prefix}_{trade.model}_{trade.actual_r:+.1f}R.png")
                    
                    generate_trade_chart_v2(
                        candles=self.candles,
                        trade_result=trade,
                        decision_snapshot=decision_snapshot,
                        save_path=save_file,
                        show=False
                    )
                else:
                    print(f"   ⚠️ Could not find decision snapshot for trade {i+1}")
                    
            except Exception as e:
                print(f"   ⚠️ Could not generate trade chart {i+1}: {e}")
        
        total = win_count + loss_count + be_count
        print(f"\n✅ Generated {total} annotated trade charts:")
        print(f"   🟢 Wins:      {win_count}")
        print(f"   🔴 Losses:    {loss_count}")
        print(f"   🟡 Breakeven: {be_count}")
    
    def print_points_metrics(self):
        """Print detailed points/pips metrics"""
        if not VISUALS_AVAILABLE:
            print("❌ Metrics module not available. Install dependencies:")
            print("   pip install matplotlib mplfinance openpyxl pandas")
            return
        
        metrics = calculate_points_metrics(self.allowed_results, self.symbol)  # type: ignore[misc]
        print_metrics_report(metrics, self.symbol)  # type: ignore[misc]

    def print_core_metrics(self):
        """Print core performance metrics: win_rate, avg_r, profit_factor, pips/points"""
        print("\n" + "="*60)
        print("📊 CORE PERFORMANCE METRICS")
        print("="*60)
        
        # Asset detection for proper pips/points display
        asset_info = detect_asset_type(self.symbol)
        unit = asset_info["unit"]
        asset_type = asset_info["asset_type"].upper()
        print(f"Asset: {self.symbol} ({asset_type} - {unit})")
        print("-"*60)

        total_trades = len(self.allowed_results)
        winning_trades = len([t for t in self.allowed_results if t.actual_r > 0])
        losing_trades = len([t for t in self.allowed_results if t.actual_r < 0])
        breakeven_trades = len([t for t in self.allowed_results if t.actual_r == 0])

        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        avg_r = sum(t.actual_r for t in self.allowed_results) / total_trades if total_trades > 0 else 0

        total_profit = sum(t.actual_r for t in self.allowed_results if t.actual_r > 0)
        total_loss = abs(sum(t.actual_r for t in self.allowed_results if t.actual_r < 0))
        profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')

        print(f"Total Trades:     {total_trades}")
        print(f"Winning Trades:   {winning_trades} ({win_rate:.1f}%)")
        print(f"Losing Trades:    {losing_trades}")
        print(f"Breakeven Trades: {breakeven_trades}")
        print(f"Average R:        {avg_r:.2f}")
        print(f"Profit Factor:    {profit_factor:.2f}")
        
        # Calculate pips/points metrics
        if total_trades > 0:
            print("\n" + "-"*60)
            print(f"💹 {unit.upper()} METRICS")
            print("-"*60)
            
            # Total risk (SL distance) in pips/points
            total_risk_raw = sum(t.risk for t in self.allowed_results)
            avg_risk_raw = total_risk_raw / total_trades
            
            # Total profit/loss in pips/points (risk * R-multiple)
            total_pnl_raw = sum(t.risk * t.actual_r for t in self.allowed_results)
            
            # Max Favorable Excursion (MFE) - best potential
            total_mfe_raw = sum(t.mfe for t in self.allowed_results)
            avg_mfe_raw = total_mfe_raw / total_trades
            
            # Max Adverse Excursion (MAE) - worst drawdown
            total_mae_raw = sum(t.mae for t in self.allowed_results)
            avg_mae_raw = total_mae_raw / total_trades
            
            # Format with proper units
            print(f"Avg Risk (SL):    {format_metric_value(avg_risk_raw, asset_info)}")
            print(f"Total P&L:        {format_metric_value(total_pnl_raw, asset_info)}")
            print(f"Avg MFE:          {format_metric_value(avg_mfe_raw, asset_info)}")
            print(f"Avg MAE:          {format_metric_value(avg_mae_raw, asset_info)}")
            
            # Per-trade breakdown (top 5 best and worst)
            sorted_by_pnl = sorted(self.allowed_results, key=lambda t: t.risk * t.actual_r, reverse=True)
            
            if len(sorted_by_pnl) >= 3:
                print("\n" + "-"*60)
                print(f"🏆 TOP 3 TRADES (by {unit})")
                for i, trade in enumerate(sorted_by_pnl[:3], 1):
                    pnl_raw = trade.risk * trade.actual_r
                    print(f"   {i}. {trade.model}: {format_metric_value(pnl_raw, asset_info)} ({trade.actual_r:.1f}R)")
                
                print(f"\n❌ WORST 3 TRADES (by {unit})")
                for i, trade in enumerate(sorted_by_pnl[-3:], 1):
                    pnl_raw = trade.risk * trade.actual_r
                    print(f"   {i}. {trade.model}: {format_metric_value(pnl_raw, asset_info)} ({trade.actual_r:.1f}R)")
        
        print("="*60)

    def run_position_sizing_simulator(self):
        """Interactive position sizing simulator with capital survival analysis"""
        print("\n" + "="*60)
        print("🎯 POSITION SIZING & CAPITAL SURVIVAL SIMULATOR")
        print("="*60)

        try:
            # Get user inputs
            initial_capital = float(input("Enter initial capital ($): ").strip() or "10000")
            max_total_drawdown_pct = float(input("Max total drawdown (%): ").strip() or "20")
            max_daily_drawdown_pct = float(input("Max daily drawdown (%): ").strip() or "5")
            risk_per_trade_pct = float(input("Risk per trade (%): ").strip() or "1")

            print(f"\n📊 Simulating with:")
            print(f"   Initial Capital: ${initial_capital:,.0f}")
            print(f"   Max Total DD: {max_total_drawdown_pct}%")
            print(f"   Max Daily DD: {max_daily_drawdown_pct}%")
            print(f"   Risk per Trade: {risk_per_trade_pct}%")

            # Convert to decimal
            max_total_dd = max_total_drawdown_pct / 100
            max_daily_dd = max_daily_drawdown_pct / 100
            risk_per_trade = risk_per_trade_pct / 100

            # Calculate max risk per trade
            max_risk_per_trade = initial_capital * risk_per_trade
            print(f"   Max Risk per Trade: ${max_risk_per_trade:.2f}")

            # Simulate capital survival
            current_capital = initial_capital
            peak_capital = initial_capital
            days_survived = 0
            worst_loss_sequence = 0
            consecutive_losses = 0
            daily_dd = 0
            account_blown = False

            # Sort trades by candle index to simulate chronological order
            sorted_trades = sorted(self.allowed_results, key=lambda x: x.candle_index)

            for trade in sorted_trades:
                if account_blown:
                    break

                # Calculate position size based on current capital
                position_risk = current_capital * risk_per_trade
                r_multiple = trade.actual_r

                # Calculate P&L for this trade
                pnl = position_risk * r_multiple
                current_capital += pnl

                # Track drawdown
                if current_capital > peak_capital:
                    peak_capital = current_capital
                    daily_dd = 0
                else:
                    daily_dd = (peak_capital - current_capital) / peak_capital

                # Check daily drawdown limit
                if daily_dd > max_daily_dd:
                    print(f"   💥 Daily drawdown limit hit on day {days_survived + 1}")
                    account_blown = True
                    break

                # Check total drawdown limit
                total_dd = (peak_capital - current_capital) / peak_capital
                if total_dd > max_total_dd:
                    print(f"   💥 Total drawdown limit hit on day {days_survived + 1}")
                    account_blown = True
                    break

                # Track consecutive losses
                if r_multiple < 0:
                    consecutive_losses += 1
                    worst_loss_sequence = max(worst_loss_sequence, consecutive_losses)
                else:
                    consecutive_losses = 0

                days_survived += 1

            print(f"\n🏁 SIMULATION RESULTS:")
            print(f"   Days Survived: {days_survived}")
            print(f"   Final Capital: ${current_capital:,.2f}")
            print(f"   Worst Loss Sequence: {worst_loss_sequence} trades")
            print(f"   Account Status: {'💥 BLOWN' if account_blown else '✅ SURVIVED'}")
            print(f"   Return: {((current_capital/initial_capital - 1) * 100):.1f}%")

        except ValueError as e:
            print(f"❌ Invalid input: {e}")
        except Exception as e:
            print(f"❌ Simulation error: {e}")

    def generate_equity_charts(self):
        """Generate combined equity and drawdown charts"""
        print("\n" + "="*60)
        print("📈 GENERATING EQUITY & DRAWDOWN CHARTS")
        print("="*60)

        try:
            # Use existing methods to generate both charts
            self.generate_clean_equity_curve()
            self.generate_drawdown_charts()
            print("✅ Equity and drawdown charts generated successfully!")
        except Exception as e:
            print(f"❌ Error generating charts: {e}")

    def show_model_comparison(self):
        """Compare performance between 2024_MENTORSHIP and SILVER_BULLET models"""
        print("\n" + "="*60)
        print("🔄 MODEL PERFORMANCE COMPARISON")
        print("="*60)

        # Group trades by model
        model_trades = {}
        for trade in self.allowed_results:
            model = trade.model
            if model not in model_trades:
                model_trades[model] = []
            model_trades[model].append(trade)

        if len(model_trades) < 2:
            print("❌ Need at least 2 models to compare")
            return

        print(f"📊 Comparing {len(model_trades)} models:")
        print()

        for model, trades in model_trades.items():
            total_trades = len(trades)
            winning = len([t for t in trades if t.actual_r > 0])
            win_rate = (winning / total_trades * 100) if total_trades > 0 else 0
            avg_r = sum(t.actual_r for t in trades) / total_trades if total_trades > 0 else 0

            total_profit = sum(t.actual_r for t in trades if t.actual_r > 0)
            total_loss = abs(sum(t.actual_r for t in trades if t.actual_r < 0))
            profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')

            print(f"🎯 {model}:")
            print(f"   Trades: {total_trades}")
            print(f"   Win Rate: {win_rate:.1f}%")
            print(f"   Avg R: {avg_r:.2f}")
            print(f"   Profit Factor: {profit_factor:.2f}")
            print()

    def show_denial_accuracy_report(self):
        """Show denial accuracy report with >=2R threshold analysis"""
        print("\n" + "="*60)
        print("🎯 DENIAL ACCURACY REPORT (>=2R Threshold)")
        print("="*60)

        denied_trades = [log for log in self.logs if log.get("decision") == "TRADE_DENIED"]
        allowed_trades = self.allowed_results

        # Find denied trades that would have been >=2R winners
        missed_wins = []
        correct_denials = 0

        for denied in denied_trades:
            candle_idx = denied.get("candle_index")
            # Check if there was actually a trade at this candle that was >=2R
            matching_trade = None
            for trade in allowed_trades:
                if trade.candle_index == candle_idx and trade.actual_r >= 2.0:
                    matching_trade = trade
                    break

            if matching_trade:
                missed_wins.append(matching_trade)
            else:
                correct_denials += 1

        total_denied = len(denied_trades)
        denial_accuracy = (correct_denials / total_denied * 100) if total_denied > 0 else 0

        # Calculate R saved by denials (avoided losses)
        r_saved = sum(abs(trade.actual_r) for trade in allowed_trades if trade.actual_r < 0)

        print(f"Total Denied Trades: {total_denied}")
        print(f"Correct Denials: {correct_denials}")
        print(f"Missed Wins (>=2R): {len(missed_wins)}")
        print(f"Denial Accuracy: {denial_accuracy:.1f}%")
        print(f"R Saved by Denials: {r_saved:.2f}")
        print()

        if missed_wins:
            print("🚨 Missed Opportunities (>=2R):")
            for trade in missed_wins[:5]:  # Show first 5
                print(f"   Trade at candle {trade.candle_index}: {trade.actual_r:.1f}R")
            if len(missed_wins) > 5:
                print(f"   ... and {len(missed_wins) - 5} more")

    def show_advanced_quant_diagnostics(self):
        """Show advanced quantitative diagnostics and metrics"""
        print("\n" + "="*60)
        print("🔬 ADVANCED QUANT DIAGNOSTICS")
        print("="*60)

        if not self.allowed_results:
            print("❌ No trades to analyze")
            return

        # Calculate returns
        returns = [trade.actual_r for trade in self.allowed_results]

        # MFE/MAE Ratio (Maximum Favorable Excursion / Maximum Adverse Excursion)
        winning_returns = [r for r in returns if r > 0]
        losing_returns = [r for r in returns if r < 0]

        avg_mfe = sum(winning_returns) / len(winning_returns) if winning_returns else 0
        avg_mae = abs(sum(losing_returns) / len(losing_returns)) if losing_returns else 0
        mfe_mae_ratio = avg_mfe / avg_mae if avg_mae > 0 else float('inf')

        # R per candle (assuming 1 trade per candle for simplicity)
        total_r = sum(returns)
        total_candles = len(set(trade.candle_index for trade in self.allowed_results))
        r_per_candle = total_r / total_candles if total_candles > 0 else 0

        # Variance of R
        avg_r = sum(returns) / len(returns)
        variance_r = sum((r - avg_r) ** 2 for r in returns) / len(returns)

        # Skewness (3rd moment)
        std_r = variance_r ** 0.5
        skewness = sum(((r - avg_r) / std_r) ** 3 for r in returns) / len(returns) if std_r > 0 else 0

        # Tail Ratio (95th percentile / 5th percentile)
        sorted_returns = sorted(returns)
        if len(sorted_returns) >= 20:  # Need enough data
            p95_idx = int(len(sorted_returns) * 0.95)
            p5_idx = int(len(sorted_returns) * 0.05)
            p95 = sorted_returns[p95_idx]
            p5 = sorted_returns[p5_idx]
            tail_ratio = abs(p95 / p5) if p5 != 0 else float('inf')
        else:
            tail_ratio = float('nan')

        print(f"MFE/MAE Ratio:     {mfe_mae_ratio:.2f}")
        print(f"R per Candle:      {r_per_candle:.3f}")
        print(f"Variance of R:     {variance_r:.3f}")
        print(f"Skewness:          {skewness:.3f}")
        print(f"Tail Ratio:        {tail_ratio:.2f}")
        print()

        # Risk assessment
        if variance_r > 1.0:
            print("⚠️  High variance detected - consider risk management adjustments")
        if skewness < -0.5:
            print("⚠️  Negative skew detected - system biased toward losses")
        if mfe_mae_ratio < 1.5:
            print("⚠️  Low MFE/MAE ratio - winners not sufficiently larger than losers")

    def run_monte_carlo_dd(self, risk_pct: float = 1.0, simulations: int = 5000):
        """
        Run Monte Carlo Drawdown Stress Test.
        
        This is pure analysis - does not touch strategy logic.
        Uses R-multiples only to simulate different trade orderings.
        
        Args:
            risk_pct: Risk percentage per trade (default 1%)
            simulations: Number of Monte Carlo simulations (default 5000)
        """
        if not self.allowed_results:
            print("❌ No trades to analyze for Monte Carlo simulation")
            return
        
        # Extract R-multiples from allowed trades
        r_values = [t.actual_r for t in self.allowed_results if t.actual_r is not None]
        
        if len(r_values) < 20:
            print(f"❌ Need at least 20 trades for Monte Carlo testing (have {len(r_values)})")
            return
        
        print(f"\n🎲 Running Monte Carlo simulation with {len(r_values)} trades...")
        
        try:
            mc = MonteCarloDD(
                r_multiples=r_values,
                simulations=simulations,
                risk_per_trade=risk_pct / 100
            )
            mc.print_report()
            
            # Also show risk comparison
            print("\n")
            mc.print_risk_comparison()
            
        except Exception as e:
            print(f"❌ Monte Carlo Error: {e}")

    def run_vaps_circuit_breaker_analysis(self):
        """
        Run VAPS and Equity Curve Circuit Breaker analysis.
        
        Simulates how the circuit breaker would have performed
        on your trade history.
        """
        if not self.allowed_results:
            print("❌ No trades to analyze")
            return
        
        print("\n" + "=" * 70)
        print("⚡ EQUITY CURVE CIRCUIT BREAKER SIMULATION")
        print("=" * 70)
        
        # Initialize circuit breaker
        circuit_breaker = EquityCurveCircuitBreaker(
            rolling_window=5,
            min_win_rate=0.20,
            dd_threshold=0.03,
            recovery_r_threshold=2.0,
            risk_reduction=0.50
        )
        
        # Simulate with starting equity
        starting_equity = 10000.0
        current_equity = starting_equity
        circuit_breaker.peak_equity = starting_equity
        
        triggers = 0
        reduced_risk_trades = 0
        saved_r = 0.0
        
        r_values = [t.actual_r for t in self.allowed_results if t.actual_r is not None]
        
        print(f"\n  Simulating {len(r_values)} trades with $10,000 starting equity...")
        print("-" * 70)
        
        for i, r in enumerate(r_values):
            # Check circuit breaker before trade
            status = circuit_breaker.check_pre_trade(current_equity)
            
            if status['is_triggered']:
                triggers += 1
                reduced_risk_trades += 1
                # If circuit breaker is active and trade is a loss, we saved 50%
                if r < 0:
                    saved_r += abs(r) * 0.5
            
            # Update equity (assuming 1% risk)
            risk_amount = current_equity * 0.01 * status['risk_multiplier']
            pnl = risk_amount * r
            current_equity += pnl
            
            # Update circuit breaker
            circuit_breaker.update(r, current_equity)
        
        # Final report
        print(f"\n  📊 CIRCUIT BREAKER PERFORMANCE:")
        print(f"     Times Triggered:        {triggers}")
        print(f"     Trades at Reduced Risk: {reduced_risk_trades}")
        print(f"     R Saved by Reduction:   {saved_r:.2f}R")
        print(f"     Final Equity:           ${current_equity:,.2f}")
        print(f"     Peak Equity:            ${circuit_breaker.peak_equity:,.2f}")
        print(f"     Max DD from Peak:       {((circuit_breaker.peak_equity - min(current_equity, starting_equity)) / circuit_breaker.peak_equity * 100):.2f}%")
        
        # Compare with no circuit breaker
        no_cb_equity = starting_equity
        for r in r_values:
            risk_amount = no_cb_equity * 0.01
            pnl = risk_amount * r
            no_cb_equity += pnl
        
        print(f"\n  📈 COMPARISON (vs No Circuit Breaker):")
        print(f"     With CB:    ${current_equity:,.2f}")
        print(f"     Without CB: ${no_cb_equity:,.2f}")
        
        if current_equity > no_cb_equity:
            print(f"     Benefit:    +${current_equity - no_cb_equity:,.2f} ({((current_equity/no_cb_equity)-1)*100:.1f}%)")
        else:
            print(f"     Difference: -${no_cb_equity - current_equity:,.2f} ({((current_equity/no_cb_equity)-1)*100:.1f}%)")
        
        print("\n" + "-" * 70)
        print("  💡 INTERPRETATION:")
        if triggers > len(r_values) * 0.1:
            print("     ⚠️  Circuit breaker triggered frequently (>10% of trades)")
            print("        Consider reviewing strategy consistency")
        else:
            print("     ✅ Circuit breaker triggered appropriately")
        
        if saved_r > 5:
            print(f"     ✅ Significant R saved ({saved_r:.1f}R) - CB is protecting capital")
        
        print("=" * 70)

    def show_day_of_week_analysis(self):
        """
        Day-of-Week Performance Analysis
        
        Answers: Which days make money? Which quietly destroy equity?
        
        Diagnostic only - no auto-blocking (safe under strategy lock)
        """
        if not self.allowed_results:
            print("\n❌ No trades to analyze. Run analysis first.")
            return
        
        # Build trade objects with entry_time and r_multiple
        trade_data = []
        for trade in self.allowed_results:
            # TradeResult uses entry_timestamp (string) and actual_r
            entry_time = getattr(trade, 'entry_timestamp', None)
            r_multiple = getattr(trade, 'actual_r', None)
            
            if entry_time and r_multiple is not None:
                # Parse timestamp string to datetime
                try:
                    from datetime import datetime
                    if isinstance(entry_time, str):
                        # Handle ISO format timestamps
                        entry_time = datetime.fromisoformat(entry_time.replace('Z', '+00:00'))
                except:
                    continue
                
                trade_data.append({
                    'entry_time': entry_time,
                    'r_multiple': r_multiple
                })
        
        if not trade_data:
            print("\n❌ No trades with timestamp and R data")
            return
        
        print(f"\n📊 Analyzing {len(trade_data)} trades by day of week...")
        
        # Run analysis
        report = analyze_day_of_week(trade_data)
        
        # Print formatted report
        print_day_of_week_report(report)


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
        default="I:NDX",
        help="Trading symbol for proper pip/point calculations (default: I:NDX)"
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
        print("  1. Show Core Performance Metrics")
        print("  2. Position Sizing & Capital Survival Simulator")
        print("  3. Generate Equity & Drawdown Charts")
        print("  4. Generate Annotated Trade Charts")
        print("  5. Model Performance Comparison")
        print("  6. Denial Accuracy Report")
        print("  7. Advanced Quant Diagnostics")
        print("  8. 🎲 Monte Carlo DD Stress Test")
        print("  9. ⚡ VAPS & Circuit Breaker Analysis")
        print(" 10. 📅 Day-of-Week Performance Analysis")
        print("  0. Exit")
        print("=" * 50)
        
        try:
            choice = input("\n  Enter choice [0-10]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n👋 Exiting...")
            break
        
        if choice == "0":
            print("\n👋 Exiting. NOX Engine keeps you clean | honest | scalable")
            break
        elif choice == "1":
            analyzer.print_core_metrics()
        elif choice == "2":
            analyzer.run_position_sizing_simulator()
        elif choice == "3":
            analyzer.generate_equity_charts()
        elif choice == "4":
            analyzer.generate_trade_charts()
        elif choice == "5":
            analyzer.show_model_comparison()
        elif choice == "6":
            analyzer.show_denial_accuracy_report()
        elif choice == "7":
            analyzer.show_advanced_quant_diagnostics()
        elif choice == "8":
            analyzer.run_monte_carlo_dd()
        elif choice == "9":
            analyzer.run_vaps_circuit_breaker_analysis()
        elif choice == "10":
            analyzer.show_day_of_week_analysis()
        else:
            print("  ❌ Invalid choice. Enter 0-10.")


if __name__ == "__main__":
    main()