"""
NOX ENGINE - Main Entry Point

A deterministic market observer that thinks like ICT but behaves like software.

This is exactly how:
- Prop firms validate traders
- Quants validate hypotheses
- Discretionary traders remove emotion
"""

from core.time_engine import TimeEngine
from core.liquidity_engine import LiquidityEngine
from core.structure_engine import StructureEngine
from core.pd_array_engine import PDArrayEngine
from core.model_enforcer import ModelEnforcer
from core.confidence_engine import ConfidenceEngine
from core.nox_engine import NOXEngine
from core.logger import DecisionLogger
from core.candle_processor import CandleProcessor
from data_feed.fetch_historical import fetch_historical_data
from data_feed.replay_engine import ReplayEngine
from visualize_replay import print_decision_summary


def main():
    # ============== CONFIGURATION ==============
    # FSM Mode: "strict" | "combined" | "legacy"
    # - strict: Full FSM sequence required
    # - combined: FSM + base confidence
    # - legacy: Simple confidence only (recommended for now)
    FSM_MODE = "legacy"
    
    # Data Configuration
    SYMBOL = "^NDX"        # Symbol to fetch (^NDX = Nasdaq, ^GSPC = S&P500)
    INTERVAL = "15m"       # Candle interval: 1m, 5m, 15m, 30m, 1h, 1d
    
    # Date Range (use EITHER date range OR lookback_days)
    START_DATE = "2025-12-10"   # Format: "YYYY-MM-DD"
    END_DATE = "2026-01-10"     # Format: "YYYY-MM-DD"
    # LOOKBACK_DAYS = 5         # Uncomment to use days instead of date range
    
    REPLAY_SPEED = 0.02    # Seconds between candles (0 = instant)
    # ============================================
    
    print("\n" + "=" * 70)
    print("  NOX ENGINE - Time-Based Trading Automation System")
    print("  'Observe patiently, execute only when all conditions align'")
    print("-" * 70)
    print(f"  Mode: {FSM_MODE.upper()} | Symbol: {SYMBOL} | Interval: {INTERVAL}")
    print(f"  Date Range: {START_DATE} to {END_DATE}")
    print("=" * 70 + "\n")
    
    # Initialize all engines
    time_engine = TimeEngine()
    liquidity_engine = LiquidityEngine()
    structure_engine = StructureEngine()
    pd_array_engine = PDArrayEngine()
    model_enforcer = ModelEnforcer()
    confidence_engine = ConfidenceEngine()
    logger = DecisionLogger()

    # Create NOX Engine with all components
    engine = NOXEngine(
        time_engine=time_engine,
        liquidity_engine=liquidity_engine,
        structure_engine=structure_engine,
        pd_array_engine=pd_array_engine,
        model_enforcer=model_enforcer,
        confidence_engine=confidence_engine,
        logger=logger,
        fsm_mode=FSM_MODE
    )

    # Create processor
    processor = CandleProcessor(engine)

    # Fetch historical data
    print("Fetching historical data...")
    df = fetch_historical_data(SYMBOL, INTERVAL, start_date=START_DATE, end_date=END_DATE)
    print(f"Loaded {len(df)} candles\n")
    
    # Run replay
    print("Starting replay...")
    print("-" * 60)
    ReplayEngine(df, processor).run(speed=REPLAY_SPEED)
    
    # Save log
    logger.save()
    
    # Print summary
    print_decision_summary(logger.logs)
    
    print("\n✅ Replay complete. Check nox_log.json for full audit trail.")


if __name__ == "__main__":
    main()

