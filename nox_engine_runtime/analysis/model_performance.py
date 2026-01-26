"""
Model-wise Performance Analyzer

Computes per-model metrics after outcome evaluation:
    - Win rate
    - Average R achieved
    - Maximum R achieved
    - Trade frequency
    - Expectancy
    - R distribution analysis

Reality Check:
    ❗ A system with:
        - 35–45% win rate
        - Avg R = 2.5–3.5
        - High denial accuracy
    
    is FAR superior to a 65% win-rate scalper.
    ICT systems live here.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
import json


@dataclass
class ModelStats:
    """Statistics for a single model"""
    model_name: str
    trades: int = 0
    wins: int = 0
    losses: int = 0
    invalid: int = 0
    
    # R-Multiple metrics
    total_r: float = 0.0
    avg_r: float = 0.0
    max_r: float = 0.0
    min_r: float = float('inf')
    
    # Excursion metrics
    avg_mfe: float = 0.0  # Average Max Favorable Excursion
    avg_mae: float = 0.0  # Average Max Adverse Excursion
    
    # Timing
    avg_candles_held: float = 0.0
    avg_trailing_moves: float = 0.0
    
    # Derived metrics
    winrate: float = 0.0
    expectancy: float = 0.0  # Expected R per trade
    profit_factor: float = 0.0  # Gross profit / Gross loss
    
    # R distribution
    r_distribution: Dict[str, int] = field(default_factory=dict)
    
    def __post_init__(self):
        self.r_distribution = {
            "0-1R": 0,
            "1-2R": 0,
            "2-3R": 0,
            "3-5R": 0,
            "5R+": 0,
            "losses": 0
        }


class ModelPerformanceAnalyzer:
    """
    Analyzes performance metrics per model.
    
    Provides meaningful ICT-style metrics:
        - Per-model win rate
        - R-multiple analysis
        - Expectancy calculation
        - Trade frequency
        - Fat tail detection (good R distribution)
    """
    
    def __init__(self):
        self.model_stats: Dict[str, ModelStats] = {}
        self.overall_stats: Optional[ModelStats] = None
    
    def analyze(self, trade_results: List[Any]) -> Dict[str, ModelStats]:
        """
        Analyze trade results and compute per-model statistics.
        
        Args:
            trade_results: List of TradeResult objects from OutcomeEvaluator
        
        Returns:
            Dictionary mapping model names to their statistics
        """
        # Reset stats
        self.model_stats = {}
        
        # Aggregate results by model
        model_data = defaultdict(list)
        
        for result in trade_results:
            model = result.model if hasattr(result, "model") else result.get("model", "unknown")
            model_data[model].append(result)
        
        # Compute stats for each model
        for model, trades in model_data.items():
            stats = self._compute_model_stats(model, trades)
            self.model_stats[model] = stats
        
        # Compute overall stats
        self.overall_stats = self._compute_model_stats("OVERALL", trade_results)
        
        return self.model_stats
    
    def _compute_model_stats(self, model_name: str, trades: List[Any]) -> ModelStats:
        """Compute statistics for a single model"""
        stats = ModelStats(model_name=model_name)
        
        if not trades:
            return stats
        
        stats.trades = len(trades)
        
        total_r = 0.0
        total_mfe = 0.0
        total_mae = 0.0
        total_candles = 0
        total_trailing = 0
        gross_profit = 0.0
        gross_loss = 0.0
        
        for trade in trades:
            # Handle both object and dict formats
            if hasattr(trade, "outcome"):
                outcome = trade.outcome
                max_r = trade.max_r
                actual_r = trade.actual_r
                mfe = trade.mfe
                mae = trade.mae
                candles_held = trade.candles_held
                trailing_moves = trade.trailing_moves
            else:
                outcome = trade.get("outcome", "LOSS")
                max_r = trade.get("max_r", 0)
                actual_r = trade.get("actual_r", -1)
                mfe = trade.get("mfe", 0)
                mae = trade.get("mae", 0)
                candles_held = trade.get("candles_held", 0)
                trailing_moves = trade.get("trailing_moves", 0)
            
            # Count outcomes
            if outcome == "WIN":
                stats.wins += 1
                gross_profit += actual_r
            elif outcome == "LOSS":
                stats.losses += 1
                gross_loss += abs(actual_r)
            elif outcome == "INVALID":
                stats.invalid += 1
                continue  # Don't include invalid trades in R calculations
            
            # Accumulate R
            total_r += actual_r
            stats.max_r = max(stats.max_r, max_r)
            if actual_r < stats.min_r and outcome != "INVALID":
                stats.min_r = actual_r
            
            # Accumulate excursions
            total_mfe += mfe
            total_mae += mae
            
            # Timing
            total_candles += candles_held
            total_trailing += trailing_moves
            
            # R distribution (for wins)
            if outcome == "WIN":
                if max_r < 1:
                    stats.r_distribution["0-1R"] += 1
                elif max_r < 2:
                    stats.r_distribution["1-2R"] += 1
                elif max_r < 3:
                    stats.r_distribution["2-3R"] += 1
                elif max_r < 5:
                    stats.r_distribution["3-5R"] += 1
                else:
                    stats.r_distribution["5R+"] += 1
            else:
                stats.r_distribution["losses"] += 1
        
        # Calculate derived metrics
        valid_trades = stats.wins + stats.losses
        
        if valid_trades > 0:
            stats.total_r = total_r
            stats.avg_r = round(total_r / valid_trades, 2)
            stats.avg_mfe = round(total_mfe / valid_trades, 2)
            stats.avg_mae = round(total_mae / valid_trades, 2)
            stats.avg_candles_held = round(total_candles / valid_trades, 1)
            stats.avg_trailing_moves = round(total_trailing / valid_trades, 2)
            stats.winrate = round(stats.wins / valid_trades * 100, 2)
            
            # Expectancy = (Win% × Avg Win) - (Loss% × Avg Loss)
            if stats.wins > 0 and stats.losses > 0:
                avg_win = gross_profit / stats.wins
                avg_loss = gross_loss / stats.losses
                win_pct = stats.wins / valid_trades
                loss_pct = stats.losses / valid_trades
                stats.expectancy = round((win_pct * avg_win) - (loss_pct * avg_loss), 2)
                
                # Profit factor
                stats.profit_factor = round(gross_profit / gross_loss, 2) if gross_loss > 0 else float('inf')
            elif stats.wins > 0:
                stats.expectancy = round(gross_profit / stats.wins, 2)
                stats.profit_factor = float('inf')
            else:
                stats.expectancy = -1.0
                stats.profit_factor = 0.0
        
        # Handle edge case for min_r
        if stats.min_r == float('inf'):
            stats.min_r = 0.0
        
        return stats
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary dictionary of all model statistics"""
        summary = {}
        
        for model, stats in self.model_stats.items():
            summary[model] = {
                "trades": stats.trades,
                "wins": stats.wins,
                "losses": stats.losses,
                "invalid": stats.invalid,
                "winrate": stats.winrate,
                "avg_R": stats.avg_r,
                "max_R": stats.max_r,
                "expectancy": stats.expectancy,
                "profit_factor": stats.profit_factor,
                "avg_candles_held": stats.avg_candles_held,
                "r_distribution": stats.r_distribution
            }
        
        if self.overall_stats:
            summary["OVERALL"] = {
                "trades": self.overall_stats.trades,
                "wins": self.overall_stats.wins,
                "losses": self.overall_stats.losses,
                "invalid": self.overall_stats.invalid,
                "winrate": self.overall_stats.winrate,
                "avg_R": self.overall_stats.avg_r,
                "max_R": self.overall_stats.max_r,
                "expectancy": self.overall_stats.expectancy,
                "profit_factor": self.overall_stats.profit_factor,
                "avg_candles_held": self.overall_stats.avg_candles_held,
                "r_distribution": self.overall_stats.r_distribution
            }
        
        return summary
    
    def print_report(self):
        """Print formatted performance report"""
        print("\n" + "=" * 80)
        print("  📊 MODEL PERFORMANCE REPORT (ICT-CONSISTENT EVALUATION)")
        print("=" * 80)
        
        # Overall stats first
        if self.overall_stats:
            self._print_model_section(self.overall_stats, is_overall=True)
        
        # Per-model stats
        for model, stats in sorted(self.model_stats.items()):
            if model != "OVERALL":
                self._print_model_section(stats)
        
        print("\n" + "=" * 80)
        self._print_reality_check()
        print("=" * 80)
    
    def _print_model_section(self, stats: ModelStats, is_overall: bool = False):
        """Print section for a single model"""
        header = "📈 OVERALL PERFORMANCE" if is_overall else f"🎯 {stats.model_name}"
        
        print(f"\n{'-' * 40}")
        print(f"  {header}")
        print(f"{'-' * 40}")
        
        # Basic metrics
        print(f"  Trades: {stats.trades} (W: {stats.wins} | L: {stats.losses} | Invalid: {stats.invalid})")
        print(f"  Win Rate: {stats.winrate}%")
        
        # R metrics
        print(f"\n  📐 R-Multiple Analysis:")
        print(f"     Avg R: {stats.avg_r}")
        print(f"     Max R: {stats.max_r}")
        print(f"     Total R: {round(stats.total_r, 2)}")
        
        # Expectancy
        print(f"\n  💰 Expectancy:")
        print(f"     Expected R/trade: {stats.expectancy}")
        print(f"     Profit Factor: {stats.profit_factor}")
        
        # R Distribution (important for ICT)
        print(f"\n  📊 R Distribution (Fat Tails = Good):")
        valid_wins = sum(v for k, v in stats.r_distribution.items() if k != "losses")
        if valid_wins > 0:
            for r_range, count in stats.r_distribution.items():
                if r_range != "losses":
                    pct = count / valid_wins * 100 if valid_wins > 0 else 0
                    bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
                    print(f"     {r_range:6} {bar} {count:3} ({pct:5.1f}%)")
        
        # Timing
        print(f"\n  ⏱️  Timing:")
        print(f"     Avg Candles Held: {stats.avg_candles_held}")
        print(f"     Avg Trail Moves: {stats.avg_trailing_moves}")
    
    def _print_reality_check(self):
        """Print ICT-style reality check"""
        print("\n  🧠 REALITY CHECK (ICT Systems)")
        print("  " + "-" * 38)
        
        if not self.overall_stats:
            print("  No data to analyze")
            return
        
        # Evaluate system quality
        wr = self.overall_stats.winrate
        avg_r = self.overall_stats.avg_r
        exp = self.overall_stats.expectancy
        
        print(f"\n  Your System:")
        print(f"     Win Rate: {wr}%")
        print(f"     Avg R: {avg_r}")
        print(f"     Expectancy: {exp}")
        
        # ICT benchmark comparison
        print(f"\n  ICT Benchmark (35-45% WR, 2.5-3.5 Avg R):")
        
        grade = "❓ NEEDS DATA"
        if self.overall_stats.trades >= 20:
            if exp >= 0.5 and avg_r >= 2.0:
                grade = "🏆 INSTITUTIONAL GRADE"
            elif exp >= 0.2 and avg_r >= 1.5:
                grade = "✅ GOOD SYSTEM"
            elif exp >= 0:
                grade = "⚠️  BREAK-EVEN (needs work)"
            else:
                grade = "❌ LOSING SYSTEM"
        
        print(f"\n  Overall Grade: {grade}")
        
        # Fat tail analysis
        if self.overall_stats.r_distribution:
            big_wins = (
                self.overall_stats.r_distribution.get("3-5R", 0) +
                self.overall_stats.r_distribution.get("5R+", 0)
            )
            total_wins = self.overall_stats.wins
            if total_wins > 0:
                fat_tail_pct = big_wins / total_wins * 100
                print(f"\n  Fat Tail (3R+ wins): {fat_tail_pct:.1f}%")
                if fat_tail_pct >= 20:
                    print("     → Excellent! Your winners are running.")
                elif fat_tail_pct >= 10:
                    print("     → Good. Some big wins.")
                else:
                    print("     → Room for improvement in letting winners run.")


def analyze_performance(trade_results: List[Any]) -> Dict[str, Dict]:
    """
    Convenience function for quick analysis.
    
    Args:
        trade_results: List of TradeResult from OutcomeEvaluator
    
    Returns:
        Dictionary of model statistics
    """
    analyzer = ModelPerformanceAnalyzer()
    analyzer.analyze(trade_results)
    return analyzer.get_summary()


def analyze_and_print(trade_results: List[Any]) -> ModelPerformanceAnalyzer:
    """
    Analyze and print formatted report.
    
    Args:
        trade_results: List of TradeResult from OutcomeEvaluator
    
    Returns:
        ModelPerformanceAnalyzer instance (for further analysis)
    """
    analyzer = ModelPerformanceAnalyzer()
    analyzer.analyze(trade_results)
    analyzer.print_report()
    return analyzer
