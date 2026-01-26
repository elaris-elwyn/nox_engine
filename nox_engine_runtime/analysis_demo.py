"""
Example: Generate sample nox_log data and run analysis

This demonstrates the full Post-Replay Outcome Evaluator workflow.
Use this to test the analysis system before running on real data.
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

# Sample candle data generator
def generate_sample_candles(n_candles=100, base_price=100.0):
    """Generate realistic-looking candle data"""
    candles = []
    price = base_price
    timestamp = datetime(2025, 1, 20, 9, 30)  # Market open
    
    for i in range(n_candles):
        # Random walk with momentum
        change = random.gauss(0, 0.5)
        price = max(50, price + change)
        
        # Create candle
        open_price = price
        high = price + abs(random.gauss(0, 0.3))
        low = price - abs(random.gauss(0, 0.3))
        close = price + random.gauss(0, 0.2)
        
        candles.append({
            "timestamp": timestamp.isoformat(),
            "open": round(open_price, 4),
            "high": round(high, 4),
            "low": round(low, 4),
            "close": round(close, 4)
        })
        
        timestamp += timedelta(minutes=5)
        price = close
    
    return candles


def generate_sample_decisions(candles):
    """Generate sample NOX decision snapshots"""
    decisions = []
    
    models = ["MMXM", "2024_mentorship", "silver_bullet", "unicorn", "venom"]
    
    for i, candle in enumerate(candles):
        # Determine if this candle gets a trade allowed
        # Roughly 15-20% get trades, rest are denied
        is_trade = random.random() < 0.15
        
        # Determine bias based on price action
        if i > 5:
            recent_close = candles[i-5]["close"]
            bias = "bullish" if candle["close"] > recent_close else "bearish"
        else:
            bias = "bullish" if random.random() > 0.5 else "bearish"
        
        # Structure event (only some candles have events)
        structure_event = None
        if random.random() < 0.3:
            structure_event = "BOS_UP" if bias == "bullish" else "BOS_DOWN"
        
        # Build decision snapshot
        decision = {
            "timestamp": candle["timestamp"],
            "candle_index": i,
            "price": {
                "open": candle["open"],
                "high": candle["high"],
                "low": candle["low"],
                "close": candle["close"]
            },
            "time": {
                "session": random.choice(["ASIA", "LONDON", "NY"]),
                "killzone": random.choice([None, "LONDON_OPEN", "NY_AM", "NY_PM"]),
                "permission": random.random() > 0.3
            },
            "liquidity": {
                "EQH": candle["high"] if random.random() > 0.7 else None,
                "EQL": candle["low"] if random.random() > 0.7 else None
            },
            "structure": {
                "event": structure_event,
                "bias": bias
            },
            "pd_array": {
                "fvg_count": random.randint(0, 3),
                "ob_count": random.randint(0, 2),
                "price_in_pd_array": random.random() > 0.5,
                "pd_array_type": random.choice(["FVG", "OB", None]),
                "pd_array_direction": bias
            },
            "fsm": {
                "state": random.choice(["IDLE", "TIME_ACTIVE", "STRUCTURE_SHIFT", "EXECUTION_ALLOWED"]),
                "progress": random.randint(0, 100),
                "candles_in_state": random.randint(1, 10)
            },
            "model": {
                "model_selected": random.choice(models) if is_trade else "NONE",
                "models_matched": random.randint(0, 3)
            },
            "confidence": {
                "base_score": random.randint(40, 100),
                "base_grade": random.choice(["A+", "A", "B", "C"]),
                "decay_score": random.randint(60, 100),
                "decay_grade": random.choice(["A+", "A", "B"]),
                "combined_actionable": is_trade
            },
            "decay": {
                "score": random.randint(60, 100),
                "grade": random.choice(["A+", "A", "B"]),
                "delay": random.randint(0, 5),
                "reason": "OK" if is_trade else "waiting"
            },
            "decision": "TRADE_ALLOWED" if is_trade else "NO_TRADE",
            "decision_reason": "Full FSM + confidence" if is_trade else random.choice([
                "Waiting for killzone",
                "FSM state: IDLE",
                "Confidence too low",
                "No structure shift"
            ])
        }
        
        decisions.append(decision)
    
    return decisions


def main():
    print("=" * 60)
    print("  NOX ENGINE - Sample Analysis Demo")
    print("=" * 60)
    
    # Generate sample data
    print("\n📊 Generating sample candle data...")
    candles = generate_sample_candles(n_candles=200, base_price=100.0)
    print(f"   Generated {len(candles)} candles")
    
    print("\n📊 Generating sample decisions...")
    decisions = generate_sample_decisions(candles)
    allowed = sum(1 for d in decisions if d["decision"] == "TRADE_ALLOWED")
    denied = len(decisions) - allowed
    print(f"   Generated {len(decisions)} decisions ({allowed} allowed, {denied} denied)")
    
    # Save to nox_log.json
    log_file = "nox_log_sample.json"
    with open(log_file, "w") as f:
        json.dump(decisions, f, indent=2)
    print(f"\n✅ Saved sample log to {log_file}")
    
    # Run analysis
    print("\n" + "=" * 60)
    print("  Running Post-Replay Analysis...")
    print("=" * 60)
    
    from analysis.outcome_evaluator import OutcomeEvaluator
    from analysis.model_performance import ModelPerformanceAnalyzer
    from analysis.denial_accuracy import DenialAccuracyEvaluator
    
    # Create evaluator
    evaluator = OutcomeEvaluator(candles, min_rr=2.0)
    
    # Evaluate allowed trades
    print("\n📈 Evaluating allowed trades...")
    allowed_results = evaluator.evaluate_all_trades(decisions)
    print(f"   Evaluated {len(allowed_results)} trades")
    
    # Evaluate denied trades
    print("\n🚫 Simulating denied trades...")
    denied_results = evaluator.evaluate_denied_trades(decisions)
    print(f"   Simulated {len(denied_results)} denied trades")
    
    # Model performance
    print("\n📊 Analyzing model performance...")
    model_analyzer = ModelPerformanceAnalyzer()
    model_analyzer.analyze(allowed_results)
    model_analyzer.print_report()
    
    # Denial accuracy
    print("\n🎯 Calculating denial accuracy...")
    denial_analyzer = DenialAccuracyEvaluator()
    denial_analyzer.analyze(denied_results, decisions)
    denial_analyzer.print_report()
    
    # Cleanup
    Path(log_file).unlink(missing_ok=True)
    print(f"\n✅ Cleaned up sample file")
    
    print("\n" + "=" * 60)
    print("  Demo Complete! Run with real data using:")
    print("  python run_analysis.py --log nox_log.json")
    print("=" * 60)


if __name__ == "__main__":
    main()
