"""
Visual Replay - TradingView-style verification
This is for YOU, not the engine.

Lets you visually confirm:
- Did NOX wait?
- Did it ignore noise?
- Did it act only at clean delivery moments?
"""

import pandas as pd
import numpy as np

# Try to import mplfinance
mpf = None
try:
    import mplfinance as mpf
    MPL_AVAILABLE = True
except ImportError:
    MPL_AVAILABLE = False
    print("Warning: mplfinance not installed. Run: pip install mplfinance")


def plot_replay(df, decisions, title="NOX ENGINE Replay"):
    """
    Plot candlestick chart with decision markers
    
    Args:
        df: DataFrame with OHLC data
        decisions: List of decision snapshots from logger
        title: Chart title
    """
    if not MPL_AVAILABLE or mpf is None:
        print("mplfinance not available. Install with: pip install mplfinance")
        return
    
    # Prepare dataframe
    plot_df = df.copy()
    plot_df = plot_df.set_index("timestamp")
    plot_df.index = pd.to_datetime(plot_df.index)
    
    # Rename columns for mplfinance
    plot_df = plot_df.rename(columns={
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close",
        "volume": "Volume"
    })
    
    # Collect markers for trades
    buy_signals = []
    sell_signals = []
    
    for d in decisions:
        if d.get("decision") == "TRADE_ALLOWED":
            ts = pd.to_datetime(d["timestamp"])
            if ts in plot_df.index:
                if d.get("structure", {}).get("bias") == "bullish":
                    buy_signals.append(ts)
                else:
                    sell_signals.append(ts)
    
    # Create marker arrays
    buy_markers = [plot_df.loc[ts, "Low"] * 0.999 if ts in buy_signals else np.nan for ts in plot_df.index]
    sell_markers = [plot_df.loc[ts, "High"] * 1.001 if ts in sell_signals else np.nan for ts in plot_df.index]
    
    # Add plots
    add_plots = []
    
    if any(not pd.isna(x) for x in buy_markers):
        add_plots.append(mpf.make_addplot(buy_markers, type="scatter", markersize=100, marker="^", color="green"))
    
    if any(not pd.isna(x) for x in sell_markers):
        add_plots.append(mpf.make_addplot(sell_markers, type="scatter", markersize=100, marker="v", color="red"))
    
    # Plot
    mpf.plot(
        plot_df,
        type="candle",
        style="charles",
        title=title,
        ylabel="Price",
        volume=True if "Volume" in plot_df.columns else False,
        addplot=add_plots if add_plots else None,
        figsize=(14, 8)
    )


def print_decision_summary(decisions):
    """Print summary of all decisions with FSM and Decay info"""
    total = len(decisions)
    allowed = sum(1 for d in decisions if d.get("decision") == "TRADE_ALLOWED")
    denied = total - allowed
    
    print("\n" + "=" * 70)
    print("  NOX ENGINE REPLAY SUMMARY (FSM + CONFIDENCE DECAY)")
    print("=" * 70)
    print(f"Total Candles Processed: {total}")
    print(f"Trades Allowed: {allowed}")
    print(f"Trades Denied/Skipped: {denied}")
    print(f"Selectivity Rate: {(denied/total*100):.2f}%" if total > 0 else "N/A")
    print("=" * 70)
    
    # FSM State Distribution
    fsm_states = {}
    for d in decisions:
        state = d.get("fsm", {}).get("state", "N/A")
        fsm_states[state] = fsm_states.get(state, 0) + 1
    
    print("\n📊 FSM State Distribution:")
    state_order = ["IDLE", "TIME_ACTIVE", "LIQUIDITY_TARGETED", "LIQUIDITY_TAKEN", 
                   "STRUCTURE_SHIFT", "DISPLACEMENT_CONFIRMED", "PD_ARRAY_REACHED", 
                   "EXECUTION_ALLOWED"]
    for state in state_order:
        if state in fsm_states:
            pct = fsm_states[state]/total*100
            bar = "█" * int(pct/5) + "░" * (20 - int(pct/5))
            print(f"  {state:25} {bar} {fsm_states[state]:4} ({pct:5.1f}%)")
    
    # Decay Grade Distribution
    decay_grades = {}
    for d in decisions:
        grade = d.get("decay", {}).get("grade", "N/A")
        decay_grades[grade] = decay_grades.get(grade, 0) + 1
    
    print("\n⏱️  Confidence Decay Grade Distribution:")
    for grade in ["A+", "A", "B", "C", "SKIP", "N/A"]:
        if grade in decay_grades:
            pct = decay_grades[grade]/total*100
            print(f"  {grade:5}: {decay_grades[grade]:4} ({pct:5.1f}%)")
    
    # Base Confidence Grade Distribution
    base_grades = {}
    for d in decisions:
        grade = d.get("confidence", {}).get("base_grade", d.get("confidence", {}).get("grade", "N/A"))
        base_grades[grade] = base_grades.get(grade, 0) + 1
    
    print("\n📈 Base Confidence Grade Distribution:")
    for grade in ["A+", "A", "B", "C", "SKIP", "N/A"]:
        if grade in base_grades:
            pct = base_grades[grade]/total*100
            print(f"  {grade:5}: {base_grades[grade]:4} ({pct:5.1f}%)")
    
    # Show allowed trades
    if allowed > 0:
        print("\n" + "-" * 70)
        print("✅ TRADE ALLOWED EVENTS:")
        print("-" * 70)
        for d in decisions:
            if d.get("decision") == "TRADE_ALLOWED":
                print(f"\n  🕐 [{d['timestamp']}]")
                print(f"     Session: {d.get('time', {}).get('session')} | Killzone: {d.get('time', {}).get('killzone')}")
                print(f"     Structure: {d.get('structure', {}).get('event')} | Bias: {d.get('structure', {}).get('bias')}")
                print(f"     FSM State: {d.get('fsm', {}).get('state')} (progress: {d.get('fsm', {}).get('progress')}%)")
                print(f"     Model: {d.get('model', {}).get('model_selected')}")
                
                # Confidence details
                conf = d.get("confidence", {})
                decay = d.get("decay", {})
                print(f"     Confidence: Base={conf.get('base_grade', 'N/A')}({conf.get('base_score', 0)}) | Decay={decay.get('grade', 'N/A')}({decay.get('score', 0)})")
                print(f"     Delay: {decay.get('delay', 0)} candles | {decay.get('reason', '')}")
    else:
        print("\n⚠️  No trades allowed during this replay.")
        print("   FSM never reached EXECUTION_ALLOWED state with valid confidence.")
    
    # Chasing detection
    chasing_count = sum(1 for d in decisions if d.get("decay", {}).get("is_chasing") or d.get("confidence", {}).get("is_chasing"))
    if chasing_count > 0:
        print(f"\n🚫 Chasing Attempts Blocked: {chasing_count}")
    
    print("\n" + "=" * 70)


def export_to_csv(decisions, filename="nox_decisions.csv"):
    """Export decisions to CSV for external analysis"""
    rows = []
    for d in decisions:
        rows.append({
            "timestamp": d.get("timestamp"),
            "session": d.get("time", {}).get("session"),
            "killzone": d.get("time", {}).get("killzone"),
            "permission": d.get("time", {}).get("permission"),
            "structure_event": d.get("structure", {}).get("event"),
            "bias": d.get("structure", {}).get("bias"),
            "model_selected": d.get("model", {}).get("model_selected"),
            "confidence_score": d.get("confidence", {}).get("score"),
            "confidence_grade": d.get("confidence", {}).get("grade"),
            "decision": d.get("decision")
        })
    
    df = pd.DataFrame(rows)
    df.to_csv(filename, index=False)
    print(f"Exported {len(rows)} decisions to {filename}")


if __name__ == "__main__":
    # Example usage
    import json
    
    # Load log file
    try:
        with open("nox_log.json", "r") as f:
            decisions = json.load(f)
        print_decision_summary(decisions)
    except FileNotFoundError:
        print("No nox_log.json found. Run main.py first.")
