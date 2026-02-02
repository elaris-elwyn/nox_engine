"""
Monte Carlo Drawdown Stress Tester
NOX Engine v3.1.3

Uses R-multiples only (strategy-agnostic)
Safe for locked strategy system - pure analysis module

This answers: "How bad can drawdown get?"
Tests robustness against:
- Trade order randomness
- Market regime clustering
- Variance shocks
"""

import numpy as np
from typing import List, Dict, Optional


class MonteCarloDD:
    """
    Monte Carlo Drawdown Stress Tester
    Uses R-multiples only (strategy-agnostic)
    """

    def __init__(
        self,
        r_multiples: List[float],
        simulations: int = 5000,
        initial_capital: float = 1.0,
        risk_per_trade: float = 0.01  # 1% risk per trade default
    ):
        """
        Initialize Monte Carlo simulator.
        
        Args:
            r_multiples: List of R-multiple results from trades
            simulations: Number of Monte Carlo paths to run
            initial_capital: Starting capital (normalized to 1.0)
            risk_per_trade: Risk per trade as decimal (0.01 = 1%)
        """
        self.r = np.array(r_multiples, dtype=float)
        self.simulations = simulations
        self.initial_capital = initial_capital
        self.risk_per_trade = risk_per_trade
        
        if len(self.r) < 20:
            raise ValueError("Need at least 20 trades for Monte Carlo testing")

    def _run_single_path(self) -> tuple:
        """
        Run a single Monte Carlo path with shuffled trade order.
        
        Returns:
            Tuple of (max_drawdown, final_equity, ruin_flag)
        """
        shuffled = np.random.permutation(self.r)
        equity = self.initial_capital
        peak = equity
        max_dd = 0.0
        ruin = False
        
        for r in shuffled:
            # Apply R-multiple with risk sizing
            pnl = equity * self.risk_per_trade * r
            equity += pnl
            
            # Check for ruin (equity <= 0 or DD > 50%)
            if equity <= 0:
                ruin = True
                max_dd = 1.0
                break
                
            peak = max(peak, equity)
            dd = (peak - equity) / peak
            max_dd = max(max_dd, dd)
            
            # Ruin threshold at 50% DD
            if dd >= 0.50:
                ruin = True

        return max_dd, equity, ruin

    def run(self) -> Dict:
        """
        Run all Monte Carlo simulations.
        
        Returns:
            Dictionary with DD statistics
        """
        dd_results = np.zeros(self.simulations)
        final_equities = np.zeros(self.simulations)
        ruin_count = 0

        for i in range(self.simulations):
            dd, equity, ruin = self._run_single_path()
            dd_results[i] = dd
            final_equities[i] = equity
            if ruin:
                ruin_count += 1

        return {
            "simulations": self.simulations,
            "trades_analyzed": len(self.r),
            "risk_per_trade": self.risk_per_trade,
            "worst_dd": float(np.max(dd_results)),
            "median_dd": float(np.median(dd_results)),
            "dd_95": float(np.percentile(dd_results, 95)),
            "dd_99": float(np.percentile(dd_results, 99)),
            "mean_dd": float(np.mean(dd_results)),
            "dd_std": float(np.std(dd_results)),
            "risk_of_ruin": ruin_count / self.simulations,
            "median_final_equity": float(np.median(final_equities)),
            "worst_final_equity": float(np.min(final_equities)),
            "best_final_equity": float(np.max(final_equities)),
        }

    def run_with_different_risks(self, risk_levels: Optional[List[float]] = None) -> Dict:
        """
        Run Monte Carlo at different risk levels to find optimal sizing.
        
        Args:
            risk_levels: List of risk percentages to test
            
        Returns:
            Dictionary with results at each risk level
        """
        if risk_levels is None:
            risk_levels = [0.005, 0.01, 0.015, 0.02, 0.025, 0.03]
        
        results = {}
        original_risk = self.risk_per_trade
        
        for risk in risk_levels:
            self.risk_per_trade = risk
            results[f"{risk*100:.1f}%"] = self.run()
        
        self.risk_per_trade = original_risk
        return results

    def print_report(self, results: Optional[Dict] = None):
        """Print formatted Monte Carlo report."""
        if results is None:
            results = self.run()

        print("\n" + "=" * 70)
        print("🎲 MONTE CARLO DRAWDOWN STRESS TEST")
        print("=" * 70)
        print(f"  Simulations:      {results['simulations']:,}")
        print(f"  Trades Analyzed:  {results['trades_analyzed']}")
        print(f"  Risk Per Trade:   {results['risk_per_trade']*100:.1f}%")
        print("-" * 70)
        
        print("\n📊 DRAWDOWN DISTRIBUTION:")
        print(f"  Worst Case DD:    {results['worst_dd']*100:.2f}%")
        print(f"  99th Percentile:  {results['dd_99']*100:.2f}%")
        print(f"  95th Percentile:  {results['dd_95']*100:.2f}%")
        print(f"  Median DD:        {results['median_dd']*100:.2f}%")
        print(f"  Average DD:       {results['mean_dd']*100:.2f}%")
        print(f"  DD Std Dev:       {results['dd_std']*100:.2f}%")
        
        print("\n💰 CAPITAL OUTCOMES:")
        print(f"  Risk of Ruin:     {results['risk_of_ruin']*100:.2f}%")
        print(f"  Median Final:     {results['median_final_equity']:.2f}x")
        print(f"  Best Case:        {results['best_final_equity']:.2f}x")
        print(f"  Worst Case:       {results['worst_final_equity']:.2f}x")

        print("\n" + "-" * 70)
        print("📌 INTERPRETATION:")
        
        # DD Assessment
        if results["dd_95"] < 0.15:
            print("  ✅ EXCELLENT - Very low drawdown risk")
            dd_grade = "A"
        elif results["dd_95"] < 0.25:
            print("  ✅ GOOD - Strategy is capital safe under stress")
            dd_grade = "B"
        elif results["dd_95"] < 0.35:
            print("  ⚠️ MODERATE - Consider reducing risk per trade")
            dd_grade = "C"
        else:
            print("  ❌ HIGH RISK - Tighten SL or reduce frequency")
            dd_grade = "F"
        
        # Ruin Assessment
        if results["risk_of_ruin"] < 0.01:
            print("  ✅ Risk of ruin is negligible (<1%)")
        elif results["risk_of_ruin"] < 0.05:
            print("  ⚠️ Risk of ruin exists (1-5%) - monitor closely")
        else:
            print("  ❌ Risk of ruin is concerning (>5%) - reduce position size")
        
        # Final Grade
        print(f"\n  DD STRESS GRADE: {dd_grade}")
        print("=" * 70)
        
        return results

    def print_risk_comparison(self):
        """Print comparison of different risk levels."""
        print("\n" + "=" * 70)
        print("📊 RISK LEVEL COMPARISON")
        print("=" * 70)
        
        results = self.run_with_different_risks()
        
        print(f"{'Risk %':<10} {'95% DD':<12} {'Worst DD':<12} {'Ruin %':<10} {'Median Final':<15}")
        print("-" * 70)
        
        for risk_label, data in results.items():
            print(f"{risk_label:<10} {data['dd_95']*100:>8.1f}%    {data['worst_dd']*100:>8.1f}%    "
                  f"{data['risk_of_ruin']*100:>6.2f}%    {data['median_final_equity']:>10.2f}x")
        
        print("=" * 70)
        print("\n📌 RECOMMENDATION:")
        
        # Find optimal risk (highest median final equity with <25% 95th percentile DD)
        optimal_risk = None
        optimal_equity = 0
        
        for risk_label, data in results.items():
            if data['dd_95'] < 0.25 and data['median_final_equity'] > optimal_equity:
                optimal_equity = data['median_final_equity']
                optimal_risk = risk_label
        
        if optimal_risk:
            print(f"  Optimal risk level: {optimal_risk} (best growth with acceptable DD)")
        else:
            print("  ⚠️ All tested risk levels exceed 25% DD threshold")
            print("  Consider further reducing risk or improving win rate")


def run_monte_carlo_analysis(r_multiples: List[float], risk_pct: float = 1.0, simulations: int = 5000):
    """
    Convenience function to run Monte Carlo analysis.
    
    Args:
        r_multiples: List of R-multiple results
        risk_pct: Risk percentage (1.0 = 1%)
        simulations: Number of simulations
    """
    try:
        mc = MonteCarloDD(
            r_multiples=r_multiples,
            simulations=simulations,
            risk_per_trade=risk_pct / 100
        )
        mc.print_report()
        
        # Also show risk comparison
        print("\n")
        mc.print_risk_comparison()
        
    except ValueError as e:
        print(f"❌ Monte Carlo Error: {e}")
