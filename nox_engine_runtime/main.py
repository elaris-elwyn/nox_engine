"""
NOX ENGINE v3.1.7 - Main Entry Point

A deterministic market observer that thinks like ICT but behaves like software.

Created by: Lucario (Rubesh)
Email: rubesh0903@gmail.com
License: MIT

Features:
- Removed Account Profile System (per copilot_context)
- Locked model set (2024_MENTORSHIP, SILVER_BULLET)
- Allow multiple trades per session
- No trade limits or DD restrictions

This is exactly how:
- Prop firms validate traders
- Quants validate hypotheses
- Discretionary traders remove emotion
"""
# 🎨 NOX ENGINE Banner (must be before strategy check for visual)
from core.nox_banner import print_startup_banner
print_startup_banner()

# 🔐 STRATEGY INTEGRITY CHECK (must be first after banner)
from core.strategy_guard import verify_strategy_integrity
verify_strategy_integrity()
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

# Removed Account Profile System (per copilot_context)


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
    # Polygon/Massive: Best for futures, 15m candles, 2+ years history
    # Yahoo: Limited to recent history, indices only
    DATA_PROVIDER = "polygon"  # Using Massive SDK (formerly Polygon.io)
    
    # API Key (set via env or hardcode here)
    import os
    os.environ["NOX_API_KEY"] = "vqnJ0rSaeFslVScaGHw3gASaaPPXE6E4"  # Replace with your Massive API key
    
    # Symbol Configuration
    # Yahoo: ^NDX, ^GSPC, BTC-USD (indices only, no futures)
    # Polygon/Massive: NQ, ES, CL, GC, YM, BTC, ETH (futures + crypto)
    # For futures on Polygon: Use format like "NQM24" or index "I:NDX"
    #Indices: I:NDX, I:SPX, I:DJI, I:VIX
    #Crypto: X:BTCUSD, X:ETHUSD
    #Forex: C:EURUSD, C:GBPUSD
    #Stocks: AAPL, TSLA, etc.
    #Futures: O:NQM25 (options on NQ June 2025)

    SYMBOL = "I:NDX"  # Nasdaq 100 Index on Polygon
    INTERVAL = "15m"       # Candle interval: 1m, 5m, 15m, 30m, 1h, 1d
    
    # Date Range - Using Polygon for extended history
    START_DATE = "2024-01-01"   # Format: "YYYY-MM-DD"
    END_DATE = "2026-01-01"     # Format: "YYYY-MM-DD"
    
    # VENOM Model: Opening Range Duration (minutes)
    RANGE_MINUTES = 90    # 90 = first 90 minutes (9:30-11:00 AM ET)
    
    REPLAY_SPEED = 0.02    # Seconds between candles (0 = instant)
    # ============================================
    
    print("\n" + "=" * 70)
    print("  NOX ENGINE - Time-Based Trading Automation System")
    print("  'Observe patiently, execute only when all conditions align'")
    print("-" * 70)
    print(f"  Mode: {FSM_MODE.upper()}")
    print(f"  Symbol: {SYMBOL} | Interval: {INTERVAL} | TZ: {TIMEZONE_MODE}")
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

