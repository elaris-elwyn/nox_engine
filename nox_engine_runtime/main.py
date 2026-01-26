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
    
    # Timezone Mode: "UTC" | "ET" | "IST"
    # - UTC: For Yahoo/most data providers (timestamps in UTC)
    # - ET: For direct US Eastern Time reference
    # - IST: For Indian traders (legacy)
    TIMEZONE_MODE = "UTC"
    
    # Data Provider Configuration
    # Options: "polygon", "databento", "ibkr", "csv", "yahoo"
    # Set API key via: export NOX_API_KEY=your_key
    DATA_PROVIDER = "yahoo"  # Change to "polygon" for CME futures
    
    # Symbol Configuration
    # Yahoo: ^NDX, ^GSPC, BTC-USD (indices only, no futures)
    # Polygon/Databento/IBKR: NQ, ES, CL, GC, YM (actual CME futures)
    SYMBOL = "^NDX"
    INTERVAL = "15m"       # Candle interval: 1m, 5m, 15m, 30m, 1h, 1d
    
    # Date Range
    START_DATE = "2025-12-15"   # Format: "YYYY-MM-DD"
    END_DATE = "2025-12-30"     # Format: "YYYY-MM-DD"
    
    # VENOM Model: Opening Range Duration (minutes)
    RANGE_MINUTES = 90    # 90 = first 90 minutes (9:30-11:00 AM ET)
    
    REPLAY_SPEED = 0.02    # Seconds between candles (0 = instant)
    # ============================================
    
    print("\n" + "=" * 70)
    print("  NOX ENGINE - Time-Based Trading Automation System")
    print("  'Observe patiently, execute only when all conditions align'")
    print("-" * 70)
    print(f"  Mode: {FSM_MODE.upper()} | Timezone: {TIMEZONE_MODE} | Symbol: {SYMBOL} | Interval: {INTERVAL}")
    print(f"  Date Range: {START_DATE} to {END_DATE}")
    print("=" * 70 + "\n")
    
    # Initialize all engines
    time_engine = TimeEngine(timezone_mode=TIMEZONE_MODE)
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
        fsm_mode=FSM_MODE,
        range_minutes=RANGE_MINUTES
    )

    # Create processor
    processor = CandleProcessor(engine)

    # Fetch historical data
    df = fetch_historical_data(
        SYMBOL,
        INTERVAL,
        start_date=START_DATE,
        end_date=END_DATE,
        provider=DATA_PROVIDER
    )
    print(f"")
    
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

