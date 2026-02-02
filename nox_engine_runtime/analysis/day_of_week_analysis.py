"""
Day-of-Week Performance Analysis
NOX Engine v3.1.6

Diagnostic tool to answer: Which days actually make money?

This helps identify:
- Structural market behavior (not curve fitting)
- Loss clustering (e.g., Mondays chop, Fridays fake breakouts)
- Days to potentially de-emphasize (future decision)

⚠️ DIAGNOSTIC ONLY - No auto-blocking (safe under strategy lock)

Interpretation Rules:
- High WR + Low Avg R → Scalpy / noisy day
- Low WR + High Avg R → Asymmetric day (often best)
- High BE % → Range / indecision day
- High DD spikes → Risk compression issue

Common ICT system patterns:
- Monday → High BE %, lower Avg R (accumulation)
- Tuesday → Strong displacement → best fat tails
- Wednesday → Trend continuation day
- Thursday → Mixed (news sensitivity)
- Friday → High variance (runners or stop-hunts)

But let the data speak — never assume.
"""

from typing import Dict, List, Any, Optional
from collections import defaultdict
from dataclasses import dataclass


DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


@dataclass
class DayStats:
    """Statistics for a single day of the week"""
    trades: int
    wins: int
    losses: int
    breakevens: int
    win_rate: float
    avg_r: float
    total_r: float
    profit_factor: float
    breakeven_pct: float
    fat_tail_pct: float  # 3R+ wins as % of all wins
    max_win: float
    max_loss: float
    interpretation: str


def analyze_day_of_week(trades: List[Any]) -> Dict[str, DayStats]:
    """
    Analyze performance by day of the week.
    
    Args:
        trades: List of trade objects with entry_time and r_multiple attributes
        
    Returns:
        Dict mapping day name to DayStats
    """
    day_trades = defaultdict(list)
    
    for t in trades:
        # Handle both attribute access and dict access
        entry_time = getattr(t, 'entry_time', None) or t.get('entry_time') if isinstance(t, dict) else getattr(t, 'entry_time', None)
        
        if not entry_time:
            continue
        
        # Handle string timestamps
        if isinstance(entry_time, str):
            try:
                from datetime import datetime
                entry_time = datetime.fromisoformat(entry_time.replace('Z', '+00:00'))
            except:
                continue
        
        day = entry_time.strftime("%A")
        if day not in DAYS:
            continue
        
        day_trades[day].append(t)
    
    report = {}
    
    for day in DAYS:
        trades_for_day = day_trades.get(day, [])
        
        if not trades_for_day:
            report[day] = DayStats(
                trades=0, wins=0, losses=0, breakevens=0,
                win_rate=0, avg_r=0, total_r=0, profit_factor=0,
                breakeven_pct=0, fat_tail_pct=0, max_win=0, max_loss=0,
                interpretation="No trades"
            )
            continue
        
        # Get R-multiples
        r_multiples = []
        for t in trades_for_day:
            r = getattr(t, 'r_multiple', None) or t.get('r_multiple') if isinstance(t, dict) else getattr(t, 'r_multiple', None)
            if r is not None:
                r_multiples.append(r)
        
        if not r_multiples:
            report[day] = DayStats(
                trades=len(trades_for_day), wins=0, losses=0, breakevens=0,
                win_rate=0, avg_r=0, total_r=0, profit_factor=0,
                breakeven_pct=0, fat_tail_pct=0, max_win=0, max_loss=0,
                interpretation="No R data"
            )
            continue
        
        wins = [r for r in r_multiples if r > 0]
        losses = [r for r in r_multiples if r < 0]
        bes = [r for r in r_multiples if r == 0]
        
        total_r = sum(r_multiples)
        avg_r = total_r / len(r_multiples)
        
        gross_win = sum(wins) if wins else 0
        gross_loss = abs(sum(losses)) if losses else 0
        profit_factor = gross_win / gross_loss if gross_loss > 0 else float("inf")
        
        # Fat tail = 3R+ wins as percentage of all wins
        fat_tail_wins = len([r for r in wins if r >= 3])
        fat_tail_pct = fat_tail_wins / len(wins) if wins else 0
        
        # Win rate excluding breakevens
        win_rate = len(wins) / (len(wins) + len(losses)) if (wins or losses) else 0
        
        # Breakeven percentage of all trades
        be_pct = len(bes) / len(r_multiples)
        
        # Max win/loss
        max_win = max(wins) if wins else 0
        max_loss = min(losses) if losses else 0
        
        # Generate interpretation
        interpretation = _interpret_day(win_rate, avg_r, be_pct, fat_tail_pct, profit_factor)
        
        report[day] = DayStats(
            trades=len(r_multiples),
            wins=len(wins),
            losses=len(losses),
            breakevens=len(bes),
            win_rate=win_rate,
            avg_r=round(avg_r, 2),
            total_r=round(total_r, 2),
            profit_factor=round(profit_factor, 2) if profit_factor != float("inf") else 999.99,
            breakeven_pct=round(be_pct, 2),
            fat_tail_pct=round(fat_tail_pct, 2),
            max_win=round(max_win, 2),
            max_loss=round(max_loss, 2),
            interpretation=interpretation
        )
    
    return report


def _interpret_day(win_rate: float, avg_r: float, be_pct: float, fat_tail_pct: float, pf: float) -> str:
    """
    Generate human-readable interpretation of day performance.
    
    Interpretation Rules:
    - High WR + Low Avg R → Scalpy / noisy day
    - Low WR + High Avg R → Asymmetric day (often best)
    - High BE % → Range / indecision day
    - High fat tail % → Runner day
    """
    notes = []
    
    # Win rate analysis
    if win_rate >= 0.50:
        if avg_r < 0.5:
            notes.append("Scalpy (high WR, low R)")
        else:
            notes.append("Strong day ✅")
    elif win_rate >= 0.35:
        if avg_r >= 1.0:
            notes.append("Asymmetric edge (low WR, high R) 🎯")
        else:
            notes.append("Standard performance")
    else:
        if avg_r >= 1.5:
            notes.append("Fat-tail hunter (very low WR, big R)")
        else:
            notes.append("Weak day ⚠️")
    
    # Breakeven analysis
    if be_pct >= 0.30:
        notes.append("High chop (30%+ BE)")
    elif be_pct >= 0.20:
        notes.append("Moderate indecision")
    
    # Fat tail analysis
    if fat_tail_pct >= 0.50:
        notes.append("Runner day 🚀")
    elif fat_tail_pct >= 0.30:
        notes.append("Good expansion")
    
    # Profit factor
    if pf < 1.0:
        notes.append("NET NEGATIVE ❌")
    elif pf >= 3.0:
        notes.append("Excellent risk efficiency")
    
    return " | ".join(notes) if notes else "Neutral"


def print_day_of_week_report(report: Dict[str, DayStats]) -> None:
    """Print formatted day-of-week analysis report."""
    print("\n" + "=" * 70)
    print("📅 DAY-OF-WEEK PERFORMANCE ANALYSIS")
    print("=" * 70)
    print("Goal: Which days make money? Which quietly destroy equity?")
    print("-" * 70)
    
    # Summary table header
    print(f"\n{'Day':<12} {'Trades':>7} {'WR':>7} {'Avg R':>7} {'Total R':>8} {'PF':>6} {'BE%':>6} {'3R+%':>6}")
    print("-" * 70)
    
    total_trades = 0
    total_r = 0
    best_day = None
    worst_day = None
    best_r = float('-inf')
    worst_r = float('inf')
    
    for day in DAYS:
        stats = report.get(day)
        if not stats or stats.trades == 0:
            print(f"{day:<12} {'—':>7} {'—':>7} {'—':>7} {'—':>8} {'—':>6} {'—':>6} {'—':>6}")
            continue
        
        total_trades += stats.trades
        total_r += stats.total_r
        
        # Track best/worst
        if stats.total_r > best_r:
            best_r = stats.total_r
            best_day = day
        if stats.total_r < worst_r:
            worst_r = stats.total_r
            worst_day = day
        
        # Format profit factor
        pf_str = f"{stats.profit_factor:.1f}" if stats.profit_factor < 100 else "∞"
        
        print(f"{day:<12} {stats.trades:>7} {stats.win_rate:>6.1%} {stats.avg_r:>7.2f} "
              f"{stats.total_r:>8.2f} {pf_str:>6} {stats.breakeven_pct:>5.0%} {stats.fat_tail_pct:>5.0%}")
    
    print("-" * 70)
    print(f"{'TOTAL':<12} {total_trades:>7} {'':>7} {'':>7} {total_r:>8.2f}")
    
    # Detailed breakdown per day
    print("\n" + "=" * 70)
    print("📊 DETAILED BREAKDOWN")
    print("=" * 70)
    
    for day in DAYS:
        stats = report.get(day)
        if not stats or stats.trades == 0:
            continue
        
        # Day contribution percentage
        contrib = (stats.total_r / total_r * 100) if total_r != 0 else 0
        
        print(f"\n🔹 {day.upper()}")
        print(f"   Trades:        {stats.trades} ({stats.wins}W / {stats.losses}L / {stats.breakevens}BE)")
        print(f"   Win Rate:      {stats.win_rate:.1%} (ex-BE)")
        print(f"   Avg R:         {stats.avg_r:+.2f}")
        print(f"   Total R:       {stats.total_r:+.2f} ({contrib:+.1f}% of equity)")
        print(f"   Profit Factor: {stats.profit_factor:.2f}")
        print(f"   BE %:          {stats.breakeven_pct:.0%}")
        print(f"   3R+ Wins %:    {stats.fat_tail_pct:.0%}")
        print(f"   Max Win:       {stats.max_win:+.2f}R")
        print(f"   Max Loss:      {stats.max_loss:.2f}R")
        print(f"   → {stats.interpretation}")
    
    # Summary insights
    print("\n" + "=" * 70)
    print("🎯 KEY INSIGHTS")
    print("=" * 70)
    
    if best_day:
        print(f"   💰 Best Day:   {best_day} ({best_r:+.2f}R)")
    if worst_day:
        print(f"   📉 Worst Day:  {worst_day} ({worst_r:+.2f}R)")
    
    # Warnings
    warnings = []
    for day in DAYS:
        stats = report.get(day)
        if stats and stats.trades > 0:
            if stats.profit_factor < 1.0 and stats.trades >= 5:
                warnings.append(f"⚠️  {day}: NET NEGATIVE (PF {stats.profit_factor:.2f}) — review setups")
            if stats.breakeven_pct >= 0.30:
                warnings.append(f"⚠️  {day}: High chop ({stats.breakeven_pct:.0%} BE) — consider timing")
    
    if warnings:
        print("\n   WARNINGS:")
        for w in warnings:
            print(f"   {w}")
    else:
        print("\n   ✅ No critical warnings")
    
    print("\n" + "=" * 70)
    print("Note: This is diagnostic only — no auto-blocking (safe under strategy lock)")
    print("=" * 70)


def get_day_summary(report: Dict[str, DayStats]) -> Dict[str, Any]:
    """Get summary dict for export/API use."""
    return {
        day: {
            "trades": stats.trades,
            "win_rate": stats.win_rate,
            "avg_r": stats.avg_r,
            "total_r": stats.total_r,
            "profit_factor": stats.profit_factor,
            "breakeven_pct": stats.breakeven_pct,
            "fat_tail_pct": stats.fat_tail_pct,
            "interpretation": stats.interpretation
        }
        for day, stats in report.items()
    }
