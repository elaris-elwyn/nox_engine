"""
NOX ENGINE - Post-Entry Trade Simulation (Replay Module)

This module provides trade simulation AFTER entry decisions are made.
It does NOT affect engine logic — purely post-processing.

Architecture:
    NOX ENGINE (decision)
            ↓
       nox_log.json
            ↓
    REPLAY MODULE (simulation)
            ↓
    Trade Results → Excel → Edge Discovery

Components:
    - trade_simulator.py  : ReplayTrade class, metrics tracking
    - trailing_logic.py   : ICT-style trailing, exit detection
    - replay_runner.py    : Walk-forward simulation engine
    - liquidity_helpers.py: SL placement, swing detection
"""

from .trade_simulator import ReplayTrade, TradeState, create_trade_from_decision
from .trailing_logic import (
    update_trailing_sl,
    check_exit,
    check_session_target,
    apply_breakeven_logic
)
from .replay_runner import run_trade_replay, batch_replay, replay_from_nox_log
from .liquidity_helpers import (
    nearest_liquidity,
    recent_swing,
    find_swing_lows,
    find_swing_highs,
    find_all_liquidity_pools,
    session_range
)

__all__ = [
    # Trade Simulator
    "ReplayTrade",
    "TradeState",
    "create_trade_from_decision",
    # Trailing Logic
    "update_trailing_sl",
    "check_exit",
    "check_session_target",
    "apply_breakeven_logic",
    # Replay Runner
    "run_trade_replay",
    "batch_replay",
    "replay_from_nox_log",
    # Liquidity Helpers
    "nearest_liquidity",
    "recent_swing",
    "find_swing_lows",
    "find_swing_highs",
    "find_all_liquidity_pools",
    "session_range",
]
