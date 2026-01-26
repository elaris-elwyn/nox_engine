"""
Quantitative Analytics Module - Institutional Grade

Four core components:
    1. Auto-Optimize Confidence Thresholds (EV Maximization)
    2. Monte-Carlo Stress Test (Risk of Ruin Analysis)
    3. Equity Curve + Drawdown Simulator
    4. Walk-Forward Validation (Anti-Curve-Fit)

Philosophy:
    Backtests lie. Statistics reveal truth.
    We don't optimize for winrate - we optimize for EV under risk constraints.
    
    If NOX survives walk-forward + Monte-Carlo → it's real.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple, Callable
from enum import Enum
import numpy as np
import random
from collections import defaultdict


# =============================================================================
# 1️⃣ AUTO-OPTIMIZE CONFIDENCE THRESHOLDS
# =============================================================================

@dataclass
class ThresholdResult:
    """Result of threshold evaluation."""
    threshold: float
    trades: int
    winrate: float
    avg_r: float
    ev: float
    sharpe_proxy: float = 0.0
    
    def __repr__(self):
        return f"Threshold({self.threshold}: EV={self.ev:.3f}, WR={self.winrate*100:.1f}%, n={self.trades})"


class ThresholdOptimizer:
    """
    Auto-optimize confidence thresholds via EV maximization.
    
    Core Idea:
        - We don't optimize for winrate
        - We optimize for Expected Value under risk constraints
        
    Formula:
        EV = (WinRate × AvgR) - ((1 - WinRate) × 1)
    
    Usage:
        optimizer = ThresholdOptimizer()
        results = optimizer.evaluate_all(trades)
        best = optimizer.get_optimal_threshold(results)
        
        # Or all-in-one
        optimal = optimizer.optimize(trades)
    """
    
    DEFAULT_THRESHOLDS = [45, 50, 55, 60, 65, 70, 75, 80]
    MIN_TRADES_REQUIRED = 20
    
    def __init__(
        self,
        thresholds: Optional[List[float]] = None,
        min_trades: int = 20,
        avg_loss_r: float = 1.0,
    ):
        """
        Initialize optimizer.
        
        Args:
            thresholds: List of thresholds to evaluate
            min_trades: Minimum trades required for valid evaluation
            avg_loss_r: Average R on losses (usually 1.0)
        """
        self.thresholds = thresholds or self.DEFAULT_THRESHOLDS
        self.min_trades = min_trades
        self.avg_loss_r = avg_loss_r
    
    def evaluate_threshold(
        self,
        trades: List[Dict[str, Any]],
        threshold: float,
    ) -> Optional[ThresholdResult]:
        """
        Evaluate a single threshold.
        
        Args:
            trades: List of trade dicts with "confidence_score" and "actual_r"
            threshold: Threshold to evaluate
        
        Returns:
            ThresholdResult or None if insufficient data
        """
        # Filter trades by confidence
        filtered = [
            t for t in trades 
            if t.get("confidence_score", 0) >= threshold
        ]
        
        if len(filtered) < self.min_trades:
            return None
        
        # Separate wins and losses
        wins = [t for t in filtered if t.get("actual_r", 0) > 0]
        losses = [t for t in filtered if t.get("actual_r", 0) <= 0]
        
        # Calculate metrics
        winrate = len(wins) / len(filtered)
        avg_r = np.mean([t["actual_r"] for t in wins]) if wins else 0.0
        
        # EV = (WinRate × AvgR) - ((1 - WinRate) × AvgLoss)
        ev = (winrate * avg_r) - ((1 - winrate) * self.avg_loss_r)
        
        # Sharpe proxy = EV / std(R)
        all_rs = [t["actual_r"] for t in filtered]
        std_r = np.std(all_rs) if len(all_rs) > 1 else 1.0
        sharpe_proxy = ev / std_r if std_r > 0 else 0.0
        
        return ThresholdResult(
            threshold=threshold,
            trades=len(filtered),
            winrate=winrate,
            avg_r=float(round(avg_r, 3)),
            ev=float(round(ev, 4)),
            sharpe_proxy=float(round(sharpe_proxy, 3)),
        )
    
    def evaluate_all(
        self,
        trades: List[Dict[str, Any]],
    ) -> List[ThresholdResult]:
        """
        Evaluate all thresholds.
        
        Args:
            trades: List of trade dicts
        
        Returns:
            List of ThresholdResult (only valid ones)
        """
        results = []
        
        for threshold in self.thresholds:
            result = self.evaluate_threshold(trades, threshold)
            if result:
                results.append(result)
        
        return results
    
    def get_optimal_threshold(
        self,
        results: List[ThresholdResult],
        optimize_for: str = "ev",
    ) -> Optional[ThresholdResult]:
        """
        Get optimal threshold from results.
        
        Args:
            results: List of ThresholdResult
            optimize_for: "ev", "sharpe", or "winrate"
        
        Returns:
            Best ThresholdResult or None
        """
        if not results:
            return None
        
        key_map = {
            "ev": lambda x: x.ev,
            "sharpe": lambda x: x.sharpe_proxy,
            "winrate": lambda x: x.winrate,
        }
        
        key_fn = key_map.get(optimize_for, key_map["ev"])
        return max(results, key=key_fn)
    
    def optimize(
        self,
        trades: List[Dict[str, Any]],
        optimize_for: str = "ev",
    ) -> Tuple[Optional[ThresholdResult], List[ThresholdResult]]:
        """
        All-in-one optimization.
        
        Args:
            trades: List of trade dicts
            optimize_for: Metric to optimize
        
        Returns:
            (best_result, all_results)
        """
        results = self.evaluate_all(trades)
        best = self.get_optimal_threshold(results, optimize_for)
        return best, results
    
    def print_analysis(self, results: List[ThresholdResult], best: Optional[ThresholdResult] = None):
        """Print formatted analysis."""
        print("\n" + "=" * 70)
        print("  📊 CONFIDENCE THRESHOLD OPTIMIZATION (EV-Based)")
        print("=" * 70)
        
        if not results:
            print("  ⚠️ Insufficient data for analysis")
            return
        
        print(f"\n{'Threshold':>10} {'Trades':>8} {'WinRate':>10} {'AvgR':>8} {'EV':>10} {'Sharpe':>8}")
        print("-" * 70)
        
        for r in sorted(results, key=lambda x: x.threshold):
            is_best = best and r.threshold == best.threshold
            marker = " ⭐" if is_best else ""
            print(f"{r.threshold:>10.0f} {r.trades:>8} {r.winrate*100:>9.1f}% {r.avg_r:>8.2f} {r.ev:>+10.4f} {r.sharpe_proxy:>8.3f}{marker}")
        
        if best:
            print("-" * 70)
            print(f"\n  ✅ OPTIMAL THRESHOLD: {best.threshold}")
            print(f"     EV: {best.ev:+.4f}R per trade")
            print(f"     Expected trades: {best.trades}")
            print(f"     Winrate: {best.winrate*100:.1f}%")
        
        print("\n  📌 Lower threshold → More trades, lower quality")
        print("     Higher threshold → Fewer trades, higher R")


def optimize_confidence_threshold(
    trades: List[Dict[str, Any]],
    thresholds: Optional[List[float]] = None,
    min_trades: int = 20,
) -> Tuple[Optional[float], Dict[str, Any]]:
    """
    Convenience function for threshold optimization.
    
    Args:
        trades: List of trades with confidence_score and actual_r
        thresholds: Thresholds to test
        min_trades: Minimum trades required
    
    Returns:
        (optimal_threshold, analysis_dict)
    """
    optimizer = ThresholdOptimizer(thresholds, min_trades)
    best, results = optimizer.optimize(trades)
    
    analysis = {
        "optimal_threshold": best.threshold if best else None,
        "optimal_ev": best.ev if best else None,
        "results": [
            {
                "threshold": r.threshold,
                "trades": r.trades,
                "winrate": r.winrate,
                "avg_r": r.avg_r,
                "ev": r.ev,
            }
            for r in results
        ]
    }
    
    return best.threshold if best else None, analysis


# =============================================================================
# 2️⃣ MONTE-CARLO STRESS TEST
# =============================================================================

@dataclass
class MonteCarloResult:
    """Results from Monte-Carlo simulation."""
    runs: int
    start_equity: float
    risk_pct: float
    
    # Equity stats
    median_final_equity: float
    worst_5pct_equity: float
    best_5pct_equity: float
    
    # Drawdown stats
    median_max_dd: float
    worst_5pct_dd: float
    avg_max_dd: float
    
    # Risk metrics
    prob_5pct_dd: float      # Probability of 5% drawdown
    prob_10pct_dd: float     # Probability of 10% drawdown
    prob_20pct_dd: float     # Probability of 20% drawdown
    risk_of_ruin: float      # Probability equity < ruin_threshold
    
    # Recovery
    avg_recovery_trades: float
    
    # Raw data for plotting
    equity_curves: List[List[float]] = field(default_factory=list)
    max_drawdowns: List[float] = field(default_factory=list)


class MonteCarloEngine:
    """
    Monte-Carlo Stress Test Engine.
    
    Why This Matters:
        Backtests lie. Monte-Carlo shows:
        - Risk of ruin
        - Drawdown reality
        - Psychological survivability
    
    Usage:
        engine = MonteCarloEngine()
        result = engine.simulate(trade_rs, runs=5000)
        engine.print_analysis(result)
        
        if result.worst_5pct_dd < 0.10:  # Prop firm limit
            print("Strategy is institutionally viable")
    """
    
    def __init__(
        self,
        start_equity: float = 100_000,
        risk_pct: float = 0.5,
        ruin_threshold: float = 0.5,  # 50% of starting equity
    ):
        """
        Initialize engine.
        
        Args:
            start_equity: Starting account balance
            risk_pct: Risk per trade as percentage
            ruin_threshold: Fraction of equity considered "ruin"
        """
        self.start_equity = start_equity
        self.risk_pct = risk_pct
        self.ruin_threshold = ruin_threshold
    
    def simulate(
        self,
        trade_rs: List[float],
        runs: int = 5000,
        store_curves: bool = False,
    ) -> MonteCarloResult:
        """
        Run Monte-Carlo simulation.
        
        Args:
            trade_rs: List of R-multiples from actual trades
            runs: Number of simulation runs
            store_curves: Whether to store full equity curves
        
        Returns:
            MonteCarloResult with all statistics
        """
        if not trade_rs:
            raise ValueError("No trades provided")
        
        trade_array = np.array(trade_rs)
        n_trades = len(trade_array)
        
        final_equities = []
        max_drawdowns = []
        recovery_trades_list = []
        equity_curves = []
        
        ruin_count = 0
        dd_5pct_count = 0
        dd_10pct_count = 0
        dd_20pct_count = 0
        
        ruin_level = self.start_equity * self.ruin_threshold
        
        for _ in range(runs):
            # Shuffle trades for this run
            shuffled = np.random.permutation(trade_array)
            
            equity = self.start_equity
            peak = equity
            max_dd = 0.0
            curve = [equity] if store_curves else None
            
            in_drawdown = False
            dd_start_trade = 0
            recovery_trades = []
            
            for i, r in enumerate(shuffled):
                # Calculate P/L
                risk_amount = equity * (self.risk_pct / 100)
                equity += r * risk_amount
                
                # Track peak and drawdown
                if equity > peak:
                    peak = equity
                    if in_drawdown:
                        recovery_trades.append(i - dd_start_trade)
                        in_drawdown = False
                else:
                    if not in_drawdown:
                        in_drawdown = True
                        dd_start_trade = i
                
                dd = (peak - equity) / peak if peak > 0 else 0
                max_dd = max(max_dd, dd)
                
                if store_curves and curve is not None:
                    curve.append(equity)
                
                # Check ruin
                if equity < ruin_level:
                    ruin_count += 1
                    break
            
            final_equities.append(equity)
            max_drawdowns.append(max_dd)
            
            if recovery_trades:
                recovery_trades_list.extend(recovery_trades)
            
            if store_curves:
                equity_curves.append(curve)
            
            # Count drawdown thresholds
            if max_dd >= 0.05:
                dd_5pct_count += 1
            if max_dd >= 0.10:
                dd_10pct_count += 1
            if max_dd >= 0.20:
                dd_20pct_count += 1
        
        # Calculate statistics
        final_equities = np.array(final_equities)
        max_drawdowns = np.array(max_drawdowns)
        
        return MonteCarloResult(
            runs=runs,
            start_equity=self.start_equity,
            risk_pct=self.risk_pct,
            
            median_final_equity=float(np.median(final_equities)),
            worst_5pct_equity=float(np.percentile(final_equities, 5)),
            best_5pct_equity=float(np.percentile(final_equities, 95)),
            
            median_max_dd=float(np.median(max_drawdowns)),
            worst_5pct_dd=float(np.percentile(max_drawdowns, 95)),
            avg_max_dd=float(np.mean(max_drawdowns)),
            
            prob_5pct_dd=dd_5pct_count / runs,
            prob_10pct_dd=dd_10pct_count / runs,
            prob_20pct_dd=dd_20pct_count / runs,
            risk_of_ruin=ruin_count / runs,
            
            avg_recovery_trades=float(np.mean(recovery_trades_list)) if recovery_trades_list else 0,
            
            equity_curves=equity_curves if store_curves else [],
            max_drawdowns=max_drawdowns.tolist(),
        )
    
    def print_analysis(self, result: MonteCarloResult):
        """Print formatted Monte-Carlo analysis."""
        print("\n" + "=" * 70)
        print("  🎲 MONTE-CARLO STRESS TEST RESULTS")
        print("=" * 70)
        
        print(f"\n  Configuration:")
        print(f"     Runs: {result.runs:,}")
        print(f"     Starting Equity: ${result.start_equity:,.0f}")
        print(f"     Risk per Trade: {result.risk_pct}%")
        
        print(f"\n  📈 Equity Distribution:")
        print(f"     Median Final: ${result.median_final_equity:,.0f}")
        print(f"     Best 5%: ${result.best_5pct_equity:,.0f}")
        print(f"     Worst 5%: ${result.worst_5pct_equity:,.0f}")
        
        growth = (result.median_final_equity - result.start_equity) / result.start_equity * 100
        print(f"     Median Growth: {growth:+.1f}%")
        
        print(f"\n  📉 Drawdown Analysis:")
        print(f"     Median Max DD: {result.median_max_dd*100:.1f}%")
        print(f"     Avg Max DD: {result.avg_max_dd*100:.1f}%")
        print(f"     Worst 5% DD: {result.worst_5pct_dd*100:.1f}%")
        
        print(f"\n  ⚠️ Risk Probabilities:")
        print(f"     P(DD ≥ 5%): {result.prob_5pct_dd*100:.1f}%")
        print(f"     P(DD ≥ 10%): {result.prob_10pct_dd*100:.1f}%")
        print(f"     P(DD ≥ 20%): {result.prob_20pct_dd*100:.1f}%")
        print(f"     Risk of Ruin: {result.risk_of_ruin*100:.2f}%")
        
        print(f"\n  🔄 Recovery:")
        print(f"     Avg Trades to Recover: {result.avg_recovery_trades:.1f}")
        
        # Verdict
        print("\n  " + "-" * 40)
        print("  🏛️ INSTITUTIONAL VIABILITY:")
        
        viable = True
        issues = []
        
        if result.worst_5pct_dd > 0.10:
            issues.append(f"Worst 5% DD ({result.worst_5pct_dd*100:.1f}%) exceeds 10% limit")
            viable = False
        
        if result.risk_of_ruin > 0.01:
            issues.append(f"Risk of ruin ({result.risk_of_ruin*100:.2f}%) too high")
            viable = False
        
        if result.prob_20pct_dd > 0.05:
            issues.append(f"P(20% DD) = {result.prob_20pct_dd*100:.1f}% is concerning")
            viable = False
        
        if viable:
            print("     ✅ Strategy is PROP-FIRM VIABLE")
            print("     - Worst-case DD within limits")
            print("     - Median curve rising")
            print("     - No significant ruin risk")
        else:
            print("     ⚠️ CONCERNS IDENTIFIED:")
            for issue in issues:
                print(f"        - {issue}")


def run_monte_carlo(
    trade_rs: List[float],
    runs: int = 5000,
    start_equity: float = 100_000,
    risk_pct: float = 0.5,
) -> MonteCarloResult:
    """
    Convenience function for Monte-Carlo simulation.
    
    Args:
        trade_rs: List of R-multiples
        runs: Number of simulations
        start_equity: Starting balance
        risk_pct: Risk per trade
    
    Returns:
        MonteCarloResult
    """
    engine = MonteCarloEngine(start_equity, risk_pct)
    result = engine.simulate(trade_rs, runs)
    engine.print_analysis(result)
    return result


# =============================================================================
# 3️⃣ EQUITY CURVE + DRAWDOWN SIMULATOR
# =============================================================================

@dataclass
class EquityCurveResult:
    """Results from equity curve simulation."""
    start_equity: float
    final_equity: float
    risk_pct: float
    total_trades: int
    
    # Performance
    total_return_pct: float
    cagr_proxy: float
    
    # Drawdown
    max_drawdown: float
    max_drawdown_pct: float
    avg_drawdown: float
    max_dd_duration: int  # Trades
    
    # Recovery
    total_recovery_trades: int
    avg_recovery_trades: float
    
    # Consistency
    profit_factor: float
    win_streak_max: int
    loss_streak_max: int
    
    # Raw data
    equity_curve: List[float] = field(default_factory=list)
    drawdown_curve: List[float] = field(default_factory=list)
    underwater_curve: List[int] = field(default_factory=list)


class EquityCurveSimulator:
    """
    Equity Curve + Drawdown Simulator.
    
    Visualizes:
        - Growth trajectory
        - Pain (drawdowns)
        - Recovery time
        - Risk consistency
    
    Prop-Firm Insight:
        They don't care about winrate.
        They care about:
            - Drawdown shape
            - Recovery speed
            - Consistency
    
    Usage:
        simulator = EquityCurveSimulator()
        result = simulator.simulate(trades)
        simulator.print_analysis(result)
    """
    
    def __init__(
        self,
        start_equity: float = 100_000,
        risk_pct: float = 0.5,
    ):
        self.start_equity = start_equity
        self.risk_pct = risk_pct
    
    def simulate(
        self,
        trades: List[Dict[str, Any]],
    ) -> EquityCurveResult:
        """
        Build equity curve from trades.
        
        Args:
            trades: List of trade dicts with "actual_r"
        
        Returns:
            EquityCurveResult
        """
        if not trades:
            raise ValueError("No trades provided")
        
        equity = self.start_equity
        peak = equity
        
        equity_curve = [equity]
        drawdown_curve = [0.0]
        underwater_curve = [0]
        
        # Tracking
        gross_profit = 0.0
        gross_loss = 0.0
        win_streak = 0
        loss_streak = 0
        max_win_streak = 0
        max_loss_streak = 0
        
        # Drawdown tracking
        in_dd = False
        dd_start_idx = 0
        dd_durations = []
        recovery_trades_list = []
        
        max_dd = 0.0
        max_dd_pct = 0.0
        drawdown_sum = 0.0
        
        for i, trade in enumerate(trades):
            r = trade.get("actual_r", 0)
            
            # P/L calculation
            risk_amount = equity * (self.risk_pct / 100)
            pnl = r * risk_amount
            equity += pnl
            
            # Track gross profit/loss
            if pnl > 0:
                gross_profit += pnl
                win_streak += 1
                loss_streak = 0
                max_win_streak = max(max_win_streak, win_streak)
            else:
                gross_loss += abs(pnl)
                loss_streak += 1
                win_streak = 0
                max_loss_streak = max(max_loss_streak, loss_streak)
            
            # Peak and drawdown
            if equity > peak:
                peak = equity
                if in_dd:
                    dd_durations.append(i - dd_start_idx)
                    recovery_trades_list.append(i - dd_start_idx)
                    in_dd = False
            else:
                if not in_dd:
                    in_dd = True
                    dd_start_idx = i
            
            dd_pct = (peak - equity) / peak if peak > 0 else 0
            dd_abs = peak - equity
            
            max_dd = max(max_dd, dd_abs)
            max_dd_pct = max(max_dd_pct, dd_pct)
            drawdown_sum += dd_pct
            
            equity_curve.append(equity)
            drawdown_curve.append(dd_pct)
            underwater_curve.append(i - dd_start_idx if in_dd else 0)
        
        # Final calculations
        total_return = (equity - self.start_equity) / self.start_equity * 100
        
        # CAGR proxy (assuming 250 trades/year)
        trades_per_year = 250
        years = len(trades) / trades_per_year
        if years > 0 and equity > 0:
            cagr = ((equity / self.start_equity) ** (1 / years) - 1) * 100
        else:
            cagr = 0.0
        
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        avg_dd = drawdown_sum / len(trades) if trades else 0
        
        return EquityCurveResult(
            start_equity=self.start_equity,
            final_equity=equity,
            risk_pct=self.risk_pct,
            total_trades=len(trades),
            
            total_return_pct=round(total_return, 2),
            cagr_proxy=round(cagr, 2),
            
            max_drawdown=round(max_dd, 2),
            max_drawdown_pct=round(max_dd_pct * 100, 2),
            avg_drawdown=round(avg_dd * 100, 2),
            max_dd_duration=max(dd_durations) if dd_durations else 0,
            
            total_recovery_trades=sum(recovery_trades_list),
            avg_recovery_trades=float(np.mean(recovery_trades_list)) if recovery_trades_list else 0.0,
            
            profit_factor=round(profit_factor, 2),
            win_streak_max=max_win_streak,
            loss_streak_max=max_loss_streak,
            
            equity_curve=equity_curve,
            drawdown_curve=drawdown_curve,
            underwater_curve=underwater_curve,
        )
    
    def print_analysis(self, result: EquityCurveResult):
        """Print formatted equity analysis."""
        print("\n" + "=" * 70)
        print("  📈 EQUITY CURVE & DRAWDOWN ANALYSIS")
        print("=" * 70)
        
        print(f"\n  Configuration:")
        print(f"     Starting Equity: ${result.start_equity:,.0f}")
        print(f"     Risk per Trade: {result.risk_pct}%")
        print(f"     Total Trades: {result.total_trades}")
        
        print(f"\n  💰 Performance:")
        print(f"     Final Equity: ${result.final_equity:,.0f}")
        print(f"     Total Return: {result.total_return_pct:+.2f}%")
        print(f"     CAGR Proxy: {result.cagr_proxy:.2f}%")
        print(f"     Profit Factor: {result.profit_factor:.2f}")
        
        print(f"\n  📉 Drawdown:")
        print(f"     Max Drawdown: {result.max_drawdown_pct:.2f}% (${result.max_drawdown:,.0f})")
        print(f"     Avg Drawdown: {result.avg_drawdown:.2f}%")
        print(f"     Max DD Duration: {result.max_dd_duration} trades")
        
        print(f"\n  🔄 Recovery:")
        print(f"     Avg Recovery: {result.avg_recovery_trades:.1f} trades")
        
        print(f"\n  📊 Streaks:")
        print(f"     Max Win Streak: {result.win_streak_max}")
        print(f"     Max Loss Streak: {result.loss_streak_max}")
        
        # ASCII equity curve preview
        self._print_ascii_curve(result)
    
    def _print_ascii_curve(self, result: EquityCurveResult, width: int = 50, height: int = 10):
        """Print simple ASCII representation of equity curve."""
        curve = result.equity_curve
        if len(curve) < 2:
            return
        
        print(f"\n  📈 Equity Curve Preview:")
        
        min_eq = min(curve)
        max_eq = max(curve)
        range_eq = max_eq - min_eq if max_eq > min_eq else 1
        
        # Downsample curve
        step = max(1, len(curve) // width)
        downsampled = curve[::step][:width]
        
        # Build ASCII
        for row in range(height - 1, -1, -1):
            threshold = min_eq + (row / (height - 1)) * range_eq
            line = "     "
            for eq in downsampled:
                if eq >= threshold:
                    line += "█"
                else:
                    line += " "
            if row == height - 1:
                line += f" ${max_eq:,.0f}"
            elif row == 0:
                line += f" ${min_eq:,.0f}"
            print(line)
        
        print("     " + "─" * len(downsampled))


def build_equity_curve(
    trades: List[Dict[str, Any]],
    start_equity: float = 100_000,
    risk_pct: float = 0.5,
) -> EquityCurveResult:
    """
    Convenience function for equity curve building.
    
    Args:
        trades: List of trades with actual_r
        start_equity: Starting balance
        risk_pct: Risk per trade
    
    Returns:
        EquityCurveResult
    """
    simulator = EquityCurveSimulator(start_equity, risk_pct)
    result = simulator.simulate(trades)
    simulator.print_analysis(result)
    return result


# =============================================================================
# 4️⃣ WALK-FORWARD VALIDATION
# =============================================================================

@dataclass
class WalkForwardWindow:
    """Results from a single walk-forward window."""
    window_idx: int
    train_start: int
    train_end: int
    test_start: int
    test_end: int
    
    # Threshold used
    optimal_threshold: float
    
    # Test results
    test_trades: int
    test_winrate: float
    test_avg_r: float
    test_ev: float


@dataclass
class WalkForwardResult:
    """Complete walk-forward validation results."""
    total_windows: int
    train_size: int
    test_size: int
    
    # Aggregate performance
    total_test_trades: int
    overall_winrate: float
    overall_avg_r: float
    overall_ev: float
    
    # Stability metrics
    threshold_stability: float  # Std dev of thresholds used
    ev_consistency: float       # How consistent is EV across windows
    
    # Window details
    windows: List[WalkForwardWindow] = field(default_factory=list)
    
    # Verdict
    is_robust: bool = False


class WalkForwardValidator:
    """
    Walk-Forward Validation Engine.
    
    Why:
        One backtest = overfit illusion
        Walk-forward = live-market realism
    
    Framework:
        Split data into windows
        Train → Test → Roll Forward
        
        Example:
            Jan–Mar: Train
            Apr: Test
            Feb–Apr: Train
            May: Test
            ...
    
    What You Validate:
        - Threshold stability
        - Model robustness
        - Regime adaptation
        - No "magic months"
    
    Usage:
        validator = WalkForwardValidator(train_size=100, test_size=20)
        result = validator.validate(trades)
        
        if result.is_robust:
            print("NOX survives walk-forward → it's real")
    """
    
    def __init__(
        self,
        train_size: int = 100,
        test_size: int = 20,
        step_size: Optional[int] = None,
        thresholds: Optional[List[float]] = None,
    ):
        """
        Initialize validator.
        
        Args:
            train_size: Number of trades for training
            test_size: Number of trades for testing
            step_size: How many trades to step forward (default = test_size)
            thresholds: Thresholds to optimize over
        """
        self.train_size = train_size
        self.test_size = test_size
        self.step_size = step_size or test_size
        self.thresholds = thresholds or [50, 55, 60, 65, 70, 75]
        self.optimizer = ThresholdOptimizer(thresholds=self.thresholds)
    
    def validate(
        self,
        trades: List[Dict[str, Any]],
    ) -> WalkForwardResult:
        """
        Run walk-forward validation.
        
        Args:
            trades: List of trades with confidence_score and actual_r
        
        Returns:
            WalkForwardResult
        """
        total_trades = len(trades)
        min_required = self.train_size + self.test_size
        
        if total_trades < min_required:
            raise ValueError(f"Need at least {min_required} trades, got {total_trades}")
        
        windows = []
        thresholds_used = []
        all_test_trades = []
        
        window_idx = 0
        start = 0
        
        while start + self.train_size + self.test_size <= total_trades:
            train_start = start
            train_end = start + self.train_size
            test_start = train_end
            test_end = min(test_start + self.test_size, total_trades)
            
            # Training: optimize threshold
            train_trades = trades[train_start:train_end]
            best, _ = self.optimizer.optimize(train_trades)
            
            if best is None:
                # Use default if can't optimize
                optimal_threshold = 60
            else:
                optimal_threshold = best.threshold
            
            thresholds_used.append(optimal_threshold)
            
            # Testing: apply optimized threshold
            test_trades = trades[test_start:test_end]
            filtered_test = [
                t for t in test_trades
                if t.get("confidence_score", 0) >= optimal_threshold
            ]
            
            # Calculate test metrics
            if filtered_test:
                wins = [t for t in filtered_test if t.get("actual_r", 0) > 0]
                test_winrate = len(wins) / len(filtered_test)
                test_avg_r = np.mean([t.get("actual_r", 0) for t in filtered_test])
                test_ev = (test_winrate * test_avg_r) - ((1 - test_winrate) * 1)
                all_test_trades.extend(filtered_test)
            else:
                test_winrate = 0
                test_avg_r = 0
                test_ev = 0
            
            windows.append(WalkForwardWindow(
                window_idx=window_idx,
                train_start=train_start,
                train_end=train_end,
                test_start=test_start,
                test_end=test_end,
                optimal_threshold=optimal_threshold,
                test_trades=len(filtered_test),
                test_winrate=test_winrate,
                test_avg_r=float(round(test_avg_r, 3)),
                test_ev=float(round(test_ev, 4)),
            ))
            
            window_idx += 1
            start += self.step_size
        
        # Calculate aggregate metrics
        if all_test_trades:
            wins = [t for t in all_test_trades if t.get("actual_r", 0) > 0]
            overall_winrate = len(wins) / len(all_test_trades)
            overall_avg_r = np.mean([t.get("actual_r", 0) for t in all_test_trades])
            overall_ev = (overall_winrate * overall_avg_r) - ((1 - overall_winrate) * 1)
        else:
            overall_winrate = 0
            overall_avg_r = 0
            overall_ev = 0
        
        # Stability metrics
        threshold_stability = np.std(thresholds_used) if thresholds_used else 0
        evs = [w.test_ev for w in windows if w.test_trades > 0]
        ev_consistency = 1.0 - (np.std(evs) / (np.mean(evs) + 0.001)) if evs else 0
        
        # Robustness check
        is_robust = (
            overall_ev > 0 and
            threshold_stability < 10 and  # Thresholds don't swing wildly
            ev_consistency > 0.5 and      # EV is somewhat consistent
            len([w for w in windows if w.test_ev > 0]) > len(windows) * 0.6  # >60% windows profitable
        )
        
        return WalkForwardResult(
            total_windows=len(windows),
            train_size=self.train_size,
            test_size=self.test_size,
            total_test_trades=len(all_test_trades),
            overall_winrate=round(overall_winrate, 4),
            overall_avg_r=float(round(overall_avg_r, 3)),
            overall_ev=float(round(overall_ev, 4)),
            threshold_stability=float(round(threshold_stability, 2)),
            ev_consistency=float(round(ev_consistency, 3)),
            windows=windows,
            is_robust=bool(is_robust),
        )
    
    def print_analysis(self, result: WalkForwardResult):
        """Print formatted walk-forward analysis."""
        print("\n" + "=" * 70)
        print("  🔄 WALK-FORWARD VALIDATION RESULTS")
        print("=" * 70)
        
        print(f"\n  Configuration:")
        print(f"     Train Size: {result.train_size} trades")
        print(f"     Test Size: {result.test_size} trades")
        print(f"     Windows: {result.total_windows}")
        
        print(f"\n  📊 Aggregate Performance:")
        print(f"     Total Test Trades: {result.total_test_trades}")
        print(f"     Overall Winrate: {result.overall_winrate*100:.1f}%")
        print(f"     Overall Avg R: {result.overall_avg_r:.3f}")
        print(f"     Overall EV: {result.overall_ev:+.4f}")
        
        print(f"\n  📐 Stability Metrics:")
        print(f"     Threshold Stability (σ): {result.threshold_stability:.2f}")
        print(f"     EV Consistency: {result.ev_consistency:.3f}")
        
        # Window summary
        print(f"\n  📋 Window Summary:")
        print(f"     {'Window':>8} {'Threshold':>10} {'Trades':>8} {'WR':>8} {'EV':>10}")
        print("     " + "-" * 50)
        
        profitable_windows = 0
        for w in result.windows:
            ev_marker = "✓" if w.test_ev > 0 else "✗"
            print(f"     {w.window_idx:>8} {w.optimal_threshold:>10.0f} {w.test_trades:>8} {w.test_winrate*100:>7.1f}% {w.test_ev:>+10.4f} {ev_marker}")
            if w.test_ev > 0:
                profitable_windows += 1
        
        # Verdict
        print("\n  " + "-" * 40)
        print("  🎯 VERDICT:")
        
        if result.is_robust:
            print("     ✅ STRATEGY IS ROBUST")
            print("     - Positive overall EV")
            print("     - Stable thresholds across windows")
            print("     - Consistent performance")
            print("     - NOX survives walk-forward → IT'S REAL")
        else:
            print("     ⚠️ CONCERNS IDENTIFIED:")
            
            if result.overall_ev <= 0:
                print("        - Overall EV is not positive")
            if result.threshold_stability >= 10:
                print("        - Thresholds unstable (may be overfitting)")
            if result.ev_consistency < 0.5:
                print("        - EV inconsistent across windows")
            
            pct_profitable = profitable_windows / result.total_windows if result.total_windows > 0 else 0
            if pct_profitable < 0.6:
                print(f"        - Only {pct_profitable*100:.0f}% windows profitable")


def run_walk_forward(
    trades: List[Dict[str, Any]],
    train_size: int = 100,
    test_size: int = 20,
) -> WalkForwardResult:
    """
    Convenience function for walk-forward validation.
    
    Args:
        trades: List of trades
        train_size: Training window size
        test_size: Testing window size
    
    Returns:
        WalkForwardResult
    """
    validator = WalkForwardValidator(train_size, test_size)
    result = validator.validate(trades)
    validator.print_analysis(result)
    return result


# =============================================================================
# MASTER ANALYSIS FUNCTION
# =============================================================================

def run_full_quant_analysis(
    trades: List[Dict[str, Any]],
    start_equity: float = 100_000,
    risk_pct: float = 0.5,
    monte_carlo_runs: int = 5000,
    wf_train_size: int = 100,
    wf_test_size: int = 20,
) -> Dict[str, Any]:
    """
    Run complete quantitative analysis suite.
    
    Includes:
        1. Threshold optimization
        2. Monte-Carlo stress test
        3. Equity curve analysis
        4. Walk-forward validation
    
    Args:
        trades: List of trades with confidence_score and actual_r
        start_equity: Starting account balance
        risk_pct: Risk per trade percentage
        monte_carlo_runs: Number of MC simulations
        wf_train_size: Walk-forward training window
        wf_test_size: Walk-forward testing window
    
    Returns:
        Dict with all analysis results
    """
    print("\n" + "█" * 70)
    print("  🔬 NOX ENGINE QUANTITATIVE ANALYSIS SUITE")
    print("█" * 70)
    
    results = {}
    
    # 1. Threshold Optimization
    print("\n" + "─" * 70)
    print("  [1/4] CONFIDENCE THRESHOLD OPTIMIZATION")
    print("─" * 70)
    
    optimizer = ThresholdOptimizer()
    best_threshold, all_thresholds = optimizer.optimize(trades)
    optimizer.print_analysis(all_thresholds, best_threshold)
    results["threshold_optimization"] = {
        "optimal": best_threshold.threshold if best_threshold else None,
        "optimal_ev": best_threshold.ev if best_threshold else None,
        "all_results": all_thresholds,
    }
    
    # 2. Monte-Carlo
    print("\n" + "─" * 70)
    print("  [2/4] MONTE-CARLO STRESS TEST")
    print("─" * 70)
    
    trade_rs = [t.get("actual_r", 0) for t in trades]
    mc_engine = MonteCarloEngine(start_equity, risk_pct)
    mc_result = mc_engine.simulate(trade_rs, monte_carlo_runs)
    mc_engine.print_analysis(mc_result)
    results["monte_carlo"] = mc_result
    
    # 3. Equity Curve
    print("\n" + "─" * 70)
    print("  [3/4] EQUITY CURVE ANALYSIS")
    print("─" * 70)
    
    eq_simulator = EquityCurveSimulator(start_equity, risk_pct)
    eq_result = eq_simulator.simulate(trades)
    eq_simulator.print_analysis(eq_result)
    results["equity_curve"] = eq_result
    
    # 4. Walk-Forward
    print("\n" + "─" * 70)
    print("  [4/4] WALK-FORWARD VALIDATION")
    print("─" * 70)
    
    try:
        wf_validator = WalkForwardValidator(wf_train_size, wf_test_size)
        wf_result = wf_validator.validate(trades)
        wf_validator.print_analysis(wf_result)
        results["walk_forward"] = wf_result
    except ValueError as e:
        print(f"  ⚠️ Walk-forward skipped: {e}")
        results["walk_forward"] = None
    
    # Final Summary
    print("\n" + "█" * 70)
    print("  🏁 FINAL SYSTEM STATUS")
    print("█" * 70)
    
    # Pre-compute walk-forward status for f-string
    wf_result = results.get('walk_forward')
    wf_robust = wf_result.is_robust if wf_result is not None else False
    
    print(f"""
    ┌─────────────────────────────────────────────────────────────────┐
    │  Component              │  Status                              │
    ├─────────────────────────────────────────────────────────────────┤
    │  Confidence Thresholds  │  {'✅ Adaptive' if best_threshold else '⚠️ Manual'}                          │
    │  Risk Control           │  {'✅ Quantified' if mc_result.risk_of_ruin < 0.01 else '⚠️ Review needed'}                         │
    │  Drawdown               │  {'✅ Bounded' if mc_result.worst_5pct_dd < 0.15 else '⚠️ High'}                            │
    │  Overfitting            │  {'✅ Actively Prevented' if wf_robust else '⚠️ Verify'}                  │
    │  Prop-Firm Readiness    │  {'✅ READY' if mc_result.risk_of_ruin < 0.01 and mc_result.worst_5pct_dd < 0.10 else '⚠️ Review'}                            │
    │  Automation-Safe        │  {'✅ YES' if best_threshold and mc_result.risk_of_ruin < 0.01 else '⚠️ Manual review'}                              │
    └─────────────────────────────────────────────────────────────────┘
    """)
    
    return results
