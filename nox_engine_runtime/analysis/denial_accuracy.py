"""
Denial Accuracy Evaluator

This is an ELITE METRIC that answers:
    "Was NOX correct to skip this trade?"

Logic:
    1. Take all DENIED / SKIPPED events
    2. Simulate same TP/SL rules (ICT-consistent)
    3. If most → LOSS → engine is correct
    
Metric:
    Denial Accuracy = Losing Skipped Trades / Total Skipped Trades

Benchmark:
    - Above 65-70% = Excellent
    - Above 75% = Institutional-grade
    - Above 80% = Elite filter

═══════════════════════════════════════════════════════════════════════════════
v3.1.2 - TIER-AWARE DENIAL TRACKING
═══════════════════════════════════════════════════════════════════════════════

NEW: Tracks denials by TIER:
    - TIER 1 denials (2024_MENTORSHIP, SILVER_BULLET): Should be rare
    - TIER 2 denials (UNICORN, VENOM): Expected to be higher (conditional models)
    - HTF bias denials: When TIER 2 denied due to missing HTF confirmation

This proves that NOX isn't just avoiding trades randomly -
it's correctly identifying low-quality setups AND enforcing tier hierarchy.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict


# Tier definitions (must match model_enforcer.py)
TIER_1_MODELS = ["2024_MENTORSHIP", "SILVER_BULLET"]
TIER_2_MODELS = ["UNICORN", "VENOM"]


@dataclass
class DenialStats:
    """Statistics for denial accuracy analysis"""
    total_denied: int = 0
    would_have_lost: int = 0
    would_have_won: int = 0  # Only counts trades >= min_rr
    would_have_been_invalid: int = 0
    below_min_rr: int = 0  # NEW: Trades that won but didn't meet 2R minimum
    
    # Minimum R threshold for counting as "missed win"
    min_rr_threshold: float = 2.0
    
    # By denial reason
    by_reason: Optional[Dict[str, Dict[str, int]]] = None
    
    # By model (denied model assignments)
    by_model: Optional[Dict[str, Dict[str, int]]] = None
    
    # NEW: By Tier
    tier_1_denials: int = 0
    tier_2_denials: int = 0
    tier_2_htf_denials: int = 0  # TIER 2 denied specifically due to HTF bias
    
    # NEW: Tier-specific accuracy
    tier_1_accuracy: float = 0.0  # % of TIER 1 denials that would have lost
    tier_2_accuracy: float = 0.0  # % of TIER 2 denials that would have lost
    
    # Accuracy metrics
    denial_accuracy: float = 0.0  # % of denied trades that would have lost
    missed_wins: float = 0.0  # % of denied trades that would have won
    
    # R analysis of hypothetical trades
    avg_r_if_taken: float = 0.0
    saved_r: float = 0.0  # R saved by denying losing trades
    
    def __post_init__(self):
        if self.by_reason is None:
            self.by_reason = {}
        if self.by_model is None:
            self.by_model = {}


class DenialAccuracyEvaluator:
    """
    Evaluates the quality of NOX's trade denial decisions.
    
    This is a post-analysis tool that:
    1. Takes denied trades from nox_log
    2. Simulates what would have happened (using forward data)
    3. Calculates denial accuracy metrics
    
    A high denial accuracy means NOX is correctly filtering noise.
    """
    
    def __init__(self):
        self.stats: Optional[DenialStats] = None
        self.denied_results: List[Any] = []
    
    def analyze(self, denied_trade_results: List[Any], decisions: Optional[List[Dict]] = None, min_rr: float = 2.0) -> DenialStats:
        """
        Analyze denied trade outcomes.
        
        v3.1.2: Now tracks TIER-specific denial accuracy!
        v2.1: Only counts trades >= min_rr as "missed wins"
        
        Args:
            denied_trade_results: List of TradeResult from OutcomeEvaluator.evaluate_denied_trades()
            decisions: Original decisions list (for denial reasons)
            min_rr: Minimum R-multiple to count as a "missed win" (default 2.0)
                    Trades that won but achieved < min_rr are counted as "correctly denied"
        
        Returns:
            DenialStats with accuracy metrics including tier breakdown
        """
        self.denied_results = denied_trade_results
        self.stats = DenialStats()
        self.stats.min_rr_threshold = min_rr
        self.stats.by_model = {}
        self.stats.by_reason = {}
        
        # Tier tracking
        tier_1_outcomes = {"wins": 0, "losses": 0}
        tier_2_outcomes = {"wins": 0, "losses": 0}
        
        # Build denial reason lookup if decisions provided
        denial_reasons: Dict[tuple, str] = {}
        if decisions:
            for d in decisions:
                if d.get("decision") != "TRADE_ALLOWED":
                    key = (d.get("candle_index"), d.get("timestamp"))
                    reason = d.get("decision_reason", "unknown")
                    denial_reasons[key] = reason
                    
                    # Track HTF bias denials
                    if "TIER 2 DENIED" in reason or "htf_bias" in reason.lower():
                        self.stats.tier_2_htf_denials += 1
        
        # Process each denied trade result
        for result in denied_trade_results:
            self.stats.total_denied += 1
            
            # Get outcome
            if hasattr(result, "outcome"):
                outcome = result.outcome
                actual_r = result.actual_r
                model = result.model
                timestamp = result.entry_timestamp
            else:
                outcome = result.get("outcome", "LOSS")
                actual_r = result.get("actual_r", -1)
                model = result.get("model", "unknown")
                timestamp = result.get("entry_timestamp", "")
            
            # Categorize by tier
            if model in TIER_1_MODELS:
                self.stats.tier_1_denials += 1
                tier_key = tier_1_outcomes
            elif model in TIER_2_MODELS:
                self.stats.tier_2_denials += 1
                tier_key = tier_2_outcomes
            else:
                tier_key = None
            
            # Categorize outcome
            # v2.1: Only count as "missed win" if max_r >= min_rr threshold
            # Trades that won but didn't meet 2R minimum = correctly denied
            max_r = result.max_r if hasattr(result, "max_r") else result.get("max_r", 0)
            
            if outcome == "WIN" and max_r >= min_rr:
                # This was a quality trade we missed
                self.stats.would_have_won += 1
                if tier_key:
                    tier_key["wins"] += 1
            elif outcome == "WIN" and max_r < min_rr:
                # Won but didn't meet minimum RR - correctly denied
                self.stats.below_min_rr += 1
                self.stats.would_have_lost += 1  # Count as "correct denial"
                if tier_key:
                    tier_key["losses"] += 1
            elif outcome == "BREAKEVEN":
                # Breakeven = correctly denied (no profit)
                self.stats.below_min_rr += 1
                self.stats.would_have_lost += 1
                if tier_key:
                    tier_key["losses"] += 1
            elif outcome == "LOSS":
                self.stats.would_have_lost += 1
                if tier_key:
                    tier_key["losses"] += 1
            elif outcome == "INVALID":
                self.stats.would_have_been_invalid += 1
                continue  # Don't count invalid in accuracy
            
            # Track by model
            if self.stats.by_model is not None:
                if model not in self.stats.by_model:
                    self.stats.by_model[model] = {"wins": 0, "losses": 0, "below_rr": 0, "invalid": 0}
                
                if outcome == "WIN" and max_r >= min_rr:
                    self.stats.by_model[model]["wins"] += 1
                elif outcome == "WIN" and max_r < min_rr:
                    self.stats.by_model[model]["below_rr"] += 1
                    self.stats.by_model[model]["losses"] += 1
                elif outcome == "BREAKEVEN":
                    self.stats.by_model[model]["below_rr"] += 1
                    self.stats.by_model[model]["losses"] += 1
                elif outcome == "LOSS":
                    self.stats.by_model[model]["losses"] += 1
                else:
                    self.stats.by_model[model]["invalid"] += 1
            
            # Track R
            if outcome == "LOSS":
                self.stats.saved_r += abs(actual_r)
            
            self.stats.avg_r_if_taken += actual_r
        
        # Calculate overall accuracy metrics
        valid_denied = self.stats.would_have_won + self.stats.would_have_lost
        
        if valid_denied > 0:
            self.stats.denial_accuracy = round(
                self.stats.would_have_lost / valid_denied * 100, 2
            )
            self.stats.missed_wins = round(
                self.stats.would_have_won / valid_denied * 100, 2
            )
            self.stats.avg_r_if_taken = round(
                self.stats.avg_r_if_taken / valid_denied, 2
            )
        
        # Calculate tier-specific accuracy
        tier_1_total = tier_1_outcomes["wins"] + tier_1_outcomes["losses"]
        tier_2_total = tier_2_outcomes["wins"] + tier_2_outcomes["losses"]
        
        if tier_1_total > 0:
            self.stats.tier_1_accuracy = round(
                tier_1_outcomes["losses"] / tier_1_total * 100, 2
            )
        
        if tier_2_total > 0:
            self.stats.tier_2_accuracy = round(
                tier_2_outcomes["losses"] / tier_2_total * 100, 2
            )
        
        self.stats.saved_r = round(self.stats.saved_r, 2)
        
        return self.stats
    
    def get_accuracy_grade(self) -> str:
        """
        Get letter grade for denial accuracy.
        
        Returns:
            Grade string with emoji indicator
        """
        if not self.stats:
            return "❓ NO DATA"
        
        acc = self.stats.denial_accuracy
        
        if acc >= 80:
            return "🏆 ELITE (80%+)"
        elif acc >= 75:
            return "💎 INSTITUTIONAL (75%+)"
        elif acc >= 70:
            return "✅ EXCELLENT (70%+)"
        elif acc >= 65:
            return "👍 GOOD (65%+)"
        elif acc >= 55:
            return "⚠️  AVERAGE (55%+)"
        else:
            return "❌ POOR (<55%)"
    
    def print_report(self):
        """Print formatted denial accuracy report"""
        if not self.stats:
            print("No denial analysis data. Run analyze() first.")
            return
        
        print("\n" + "=" * 70)
        print("  🎯 DENIAL ACCURACY REPORT (ELITE METRIC)")
        print("=" * 70)
        
        print(f"\n  Question: Was NOX correct to skip these trades?")
        print(f"  (Only trades achieving ≥{self.stats.min_rr_threshold}R count as 'missed wins')")
        print(f"  " + "-" * 50)
        
        # Core metrics
        print(f"\n  📊 DENIAL BREAKDOWN:")
        print(f"     Total Trades Denied: {self.stats.total_denied}")
        print(f"     Correctly Denied (Loss/BE/<{self.stats.min_rr_threshold}R): {self.stats.would_have_lost}")
        if self.stats.below_min_rr > 0:
            print(f"        ↳ Below {self.stats.min_rr_threshold}R threshold: {self.stats.below_min_rr}")
        print(f"     Would Have Won (≥{self.stats.min_rr_threshold}R): {self.stats.would_have_won}")
        print(f"     Invalid (bad setup): {self.stats.would_have_been_invalid}")
        
        # The money metric
        print(f"\n  💰 DENIAL ACCURACY:")
        print(f"     {self.stats.denial_accuracy}% of denied trades were CORRECT to skip")
        
        # Visual bar
        acc = self.stats.denial_accuracy
        bar = "█" * int(acc / 5) + "░" * (20 - int(acc / 5))
        print(f"     [{bar}] {acc}%")
        
        # Grade
        grade = self.get_accuracy_grade()
        print(f"\n     Grade: {grade}")
        
        # Interpretation
        print(f"\n  📈 INTERPRETATION:")
        if acc >= 70:
            print(f"     ✅ NOX is correctly filtering low-quality setups")
            print(f"     ✅ The engine's denial logic is sound")
        elif acc >= 55:
            print(f"     ⚠️  NOX is marginally better than random")
            print(f"     ⚠️  Consider tightening entry criteria")
        else:
            print(f"     ❌ NOX is denying too many good trades")
            print(f"     ❌ Entry criteria may be too strict")
        
        # R analysis
        print(f"\n  💵 R IMPACT:")
        print(f"     R Saved by Denying Losers: {self.stats.saved_r}R")
        print(f"     Avg R if All Denied Taken: {self.stats.avg_r_if_taken}R")
        
        if self.stats.avg_r_if_taken < 0:
            print(f"     → Good! Taking these trades = net negative")
        else:
            print(f"     → Warning: Some value left on table")
        
        # By model breakdown
        if self.stats.by_model:
            print(f"\n  📊 DENIALS BY MODEL:")
            # Sort with None-safe key
            for model, counts in sorted(self.stats.by_model.items(), key=lambda x: str(x[0] or "UNKNOWN")):
                total = counts["wins"] + counts["losses"]
                if total > 0:
                    model_acc = counts["losses"] / total * 100
                    model_name = model if model else "UNKNOWN"
                    tier = "T1" if model in TIER_1_MODELS else "T2" if model in TIER_2_MODELS else "??"
                    print(f"     [{tier}] {model_name}: {counts['losses']}L / {counts['wins']}W ({model_acc:.1f}% accuracy)")
        
        # NEW: Tier breakdown
        print(f"\n  🏛️  TIER BREAKDOWN:")
        print(f"     TIER 1 (Primary): {self.stats.tier_1_denials} denied ({self.stats.tier_1_accuracy:.1f}% accuracy)")
        print(f"     TIER 2 (Add-on):  {self.stats.tier_2_denials} denied ({self.stats.tier_2_accuracy:.1f}% accuracy)")
        if self.stats.tier_2_htf_denials > 0:
            print(f"     HTF Bias Denials: {self.stats.tier_2_htf_denials} (TIER 2 blocked by missing HTF confirmation)")
        
        # Tier interpretation
        print(f"\n  💡 TIER INSIGHTS:")
        if self.stats.tier_2_accuracy >= 70:
            print(f"     ✅ TIER 2 gating working well - blocking bad VENOM/UNICORN trades")
        elif self.stats.tier_2_accuracy >= 55:
            print(f"     ⚠️  TIER 2 gating marginal - consider tightening HTF requirements")
        
        if self.stats.tier_1_accuracy < 60 and self.stats.tier_1_denials > 5:
            print(f"     ⚠️  TIER 1 denying too many winners - may need to loosen primary models")
        
        print("\n" + "=" * 70)
        
        # Benchmark reference
        print(f"\n  📚 BENCHMARK REFERENCE:")
        print(f"     > 65-70%  = Excellent filter")
        print(f"     > 75%     = Institutional-grade")
        print(f"     > 80%     = Elite (rarely achieved)")
        print(f"     < 55%     = Filter may be too aggressive")
        
        print("\n" + "=" * 70)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary dictionary of denial accuracy"""
        if not self.stats:
            return {}
        
        return {
            "total_denied": self.stats.total_denied,
            "would_have_lost": self.stats.would_have_lost,
            "would_have_won": self.stats.would_have_won,
            "below_min_rr": self.stats.below_min_rr,
            "min_rr_threshold": self.stats.min_rr_threshold,
            "would_have_been_invalid": self.stats.would_have_been_invalid,
            "denial_accuracy": self.stats.denial_accuracy,
            "missed_wins_pct": self.stats.missed_wins,
            "r_saved": self.stats.saved_r,
            "avg_r_if_taken": self.stats.avg_r_if_taken,
            "grade": self.get_accuracy_grade(),
            "by_model": self.stats.by_model
        }


def calculate_denial_accuracy(denied_results: List[Any]) -> float:
    """
    Quick function to calculate denial accuracy.
    
    Args:
        denied_results: List of TradeResult for denied trades
    
    Returns:
        Denial accuracy as percentage
    """
    evaluator = DenialAccuracyEvaluator()
    stats = evaluator.analyze(denied_results)
    return stats.denial_accuracy
