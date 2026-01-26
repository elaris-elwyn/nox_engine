"""
NOX ENGINE v3.1 - Main Entry Point

A deterministic market observer that thinks like ICT but behaves like software.

Features:
- Account Profile System (FUNDED vs PERSONAL)
- Locked model set (2024_MENTORSHIP, SILVER_BULLET)
- Hard trade limits (1 per session, 2 per day)
- Profile-aware risk management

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

# Account Profile System (now in core/)
from core.account_profile import (
    AccountProfile,
    select_account_profile,
    build_funded_profile,
    build_personal_profile,
)
from core.risk_engine import RiskEngine


def main():
    # ============== ACCOUNT PROFILE SELECTION ==============
    print("\n" + "=" * 70)
    print("  NOX ENGINE v3.1 - Account Profile System")
    print("=" * 70)
    
    # Simple selection: FUNDED or PERSONAL + params
    profile = select_account_profile()
    risk_engine = RiskEngine(profile)
    
    print(f"\n✅ Profile Loaded: {profile.profile_type.value}")
    print(f"   Account Size: ${profile.account_size:,.0f}")
    print(f"   Risk Per Trade: {profile.risk_per_trade_pct}%")
    print(f"   Max Trades/Day: {profile.max_trades_per_day}")
    print(f"   Daily DD Limit: {profile.daily_dd_pct}%")
    print(f"   Total DD Limit: {profile.total_dd_pct}%")
    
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
    END_DATE = "2026-01-15"     # Format: "YYYY-MM-DD"
    
    # VENOM Model: Opening Range Duration (minutes)
    RANGE_MINUTES = 90    # 90 = first 90 minutes (9:30-11:00 AM ET)
    
    REPLAY_SPEED = 0.02    # Seconds between candles (0 = instant)
    # ============================================
    
    print("\n" + "=" * 70)
    print("  NOX ENGINE - Time-Based Trading Automation System")
    print("  'Observe patiently, execute only when all conditions align'")
    print("-" * 70)
    print(f"  Profile: {profile.profile_type.value} | Mode: {FSM_MODE.upper()}")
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
        range_minutes=RANGE_MINUTES,
        account_profile=profile,      # v3.1: Pass account profile
        risk_engine=risk_engine       # v3.1: Pass risk engine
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
    
    # v3.1: Print Risk Engine Status
    print("\n" + "=" * 60)
    print("  RISK ENGINE STATUS")
    print("-" * 60)
    status = risk_engine.get_status()
    print(f"  Profile: {status['profile_type']}")
    print(f"  Daily P&L: {status['daily']['pnl_pct']:.2f}%")
    print(f"  Total P&L: {status['total']['pnl_pct']:.2f}%")
    print(f"  Trades Today: {status['daily']['trades']}/{status['daily']['max_trades']}")
    print(f"  Consecutive Losses: {status['daily']['consecutive_losses']}")
    if status['is_globally_locked']:
        print(f"  ⚠️ GLOBALLY LOCKED: {status['global_lock_reason']}")
    elif status['daily']['is_locked']:
        print(f"  ⚠️ DAILY LOCKED: {status['daily']['lock_reason']}")
    else:
        print(f"  ✅ UNLOCKED - Ready for trading")
    print("=" * 60)
    
    print("\n✅ Replay complete. Check nox_log.json for full audit trail.")


if __name__ == "__main__":
    main()

