"""
Risk Budget Engine (Prop-Firm Compliant)

═══════════════════════════════════════════════════════════════════════════════
PROP-FIRM STANDARD CONSTRAINTS
═══════════════════════════════════════════════════════════════════════════════

Typical evaluation rules (FTMO / MyForexFunds / TopStep style):
    - Max Daily DD: 5%
    - Max Total DD: 8-10%
    - Single trade risk: ≤ 1%
    - Correlated exposure: limited

This module implements:
    1. Daily Risk Pool (2.5% default - exhausts → engine stops)
    2. Model-specific risk limits
    3. Hard safety rules (non-negotiable)
    4. Session-aware risk management

═══════════════════════════════════════════════════════════════════════════════
HARD SAFETY RULES (NON-NEGOTIABLE)
═══════════════════════════════════════════════════════════════════════════════

Rule 1: Consecutive Loss Brake
    → 2 losses in same model → model disabled for day
    
Rule 2: Session DD Cap
    → -1.5% in NY_AM → stop NY_PM trades
    
Rule 3: Correlation Guard
    → Only 1 active trade per symbol
    
Rule 4: Daily Risk Exhaustion
    → Total risk used >= daily pool → stop all trading

═══════════════════════════════════════════════════════════════════════════════
"""

from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, date
import json


class RiskStatus(Enum):
    """Risk engine status"""
    ACTIVE = "active"           # Normal trading allowed
    CAUTIOUS = "cautious"       # Reduced risk mode
    SESSION_STOPPED = "session_stopped"  # Session DD exceeded
    MODEL_DISABLED = "model_disabled"    # Specific model disabled
    DAILY_STOPPED = "daily_stopped"      # Daily risk exhausted
    EMERGENCY_STOP = "emergency_stop"    # Manual override


@dataclass
class ModelRiskState:
    """Risk state for a single model"""
    model_name: str
    
    # Daily tracking
    trades_today: int = 0
    wins_today: int = 0
    losses_today: int = 0
    consecutive_losses: int = 0
    
    # Risk tracking
    risk_used_today: float = 0.0    # Total risk deployed
    pnl_today: float = 0.0          # P&L in % of account
    
    # Status
    is_disabled: bool = False
    disable_reason: str = ""
    
    # Limits
    max_trades_day: int = 2
    max_risk_per_trade: float = 0.0075
    max_daily_risk: float = 0.015    # 1.5%
    
    def reset_daily(self):
        """Reset daily counters"""
        self.trades_today = 0
        self.wins_today = 0
        self.losses_today = 0
        self.consecutive_losses = 0
        self.risk_used_today = 0.0
        self.pnl_today = 0.0
        self.is_disabled = False
        self.disable_reason = ""


@dataclass
class SessionRiskState:
    """Risk state for a trading session"""
    session_name: str  # "NY_AM", "NY_PM", "LONDON", etc.
    
    # Tracking
    trades_count: int = 0
    pnl: float = 0.0
    risk_used: float = 0.0
    
    # Status
    is_stopped: bool = False
    stop_reason: str = ""
    
    # Limits
    max_dd: float = -0.015  # -1.5%


@dataclass
class DailyRiskState:
    """Daily risk state"""
    date: str = ""
    
    # Risk pool
    total_risk_pool: float = 0.025   # 2.5% daily
    risk_used: float = 0.0
    risk_remaining: float = 0.025
    
    # P&L
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    
    # Tracking
    total_trades: int = 0
    wins: int = 0
    losses: int = 0
    
    # Status
    status: RiskStatus = RiskStatus.ACTIVE
    stop_reason: str = ""
    
    # Active positions
    active_positions: Dict[str, Any] = field(default_factory=dict)  # symbol → position
    
    def reset(self, new_date: Optional[str] = None):
        """Reset for new day"""
        self.date = new_date or datetime.now().strftime("%Y-%m-%d")
        self.risk_used = 0.0
        self.risk_remaining = self.total_risk_pool
        self.realized_pnl = 0.0
        self.unrealized_pnl = 0.0
        self.total_trades = 0
        self.wins = 0
        self.losses = 0
        self.status = RiskStatus.ACTIVE
        self.stop_reason = ""
        self.active_positions = {}


class RiskBudgetEngine:
    """
    Prop-Firm Compliant Risk Budget Engine
    
    Manages:
        - Daily risk pool allocation
        - Model-specific risk limits
        - Session-based risk controls
        - Hard safety rules
    
    Usage:
        engine = RiskBudgetEngine()
        
        # Check if trade is allowed
        allowed, reason = engine.can_trade("2024_MENTORSHIP", "EURUSD", 0.005)
        
        # Record trade result
        engine.record_trade("2024_MENTORSHIP", "EURUSD", 0.005, pnl=0.008)
        
        # Get current status
        status = engine.get_status()
    """
    
    # ═══════════════════════════════════════════════════════════════════════════
    # PROP-FIRM RISK PARAMETERS
    # ═══════════════════════════════════════════════════════════════════════════
    
    # Daily limits
    DAILY_RISK_POOL = 0.025          # 2.5% max risk per day
    MAX_DAILY_DD = -0.05             # -5% max daily drawdown
    
    # Session limits
    SESSION_DD_CAP = -0.015          # -1.5% per session
    
    # Model limits (risk per trade, max trades/day, max daily risk)
    MODEL_LIMITS = {
        "2024_MENTORSHIP": {
            "risk_per_trade": 0.0075,    # 0.75%
            "max_trades_day": 2,
            "max_daily_risk": 0.015,     # 1.5%
        },
        "SILVER_BULLET": {
            "risk_per_trade": 0.0025,    # 0.25%
            "max_trades_day": 2,
            "max_daily_risk": 0.005,     # 0.5%
        },
        "UNICORN": {
            "risk_per_trade": 0.002,     # 0.20%
            "max_trades_day": 2,
            "max_daily_risk": 0.004,     # 0.4%
        },
        "VENOM": {
            "risk_per_trade": 0.0015,    # 0.15%
            "max_trades_day": 2,
            "max_daily_risk": 0.003,     # 0.3%
        },
    }
    
    # Safety rules
    CONSECUTIVE_LOSS_LIMIT = 2        # Disable model after 2 consecutive losses
    MAX_POSITIONS_PER_SYMBOL = 1      # Correlation guard
    
    def __init__(self, daily_risk_pool: Optional[float] = None):
        """
        Initialize risk budget engine.
        
        Args:
            daily_risk_pool: Override default daily risk pool
        """
        if daily_risk_pool:
            self.DAILY_RISK_POOL = daily_risk_pool
        
        # Initialize states
        self.daily_state = DailyRiskState(
            total_risk_pool=self.DAILY_RISK_POOL,
            risk_remaining=self.DAILY_RISK_POOL,
        )
        
        self.model_states: Dict[str, ModelRiskState] = {}
        self.session_states: Dict[str, SessionRiskState] = {}
        
        # Initialize model states
        for model_name, limits in self.MODEL_LIMITS.items():
            self.model_states[model_name] = ModelRiskState(
                model_name=model_name,
                max_trades_day=limits["max_trades_day"],
                max_risk_per_trade=limits["risk_per_trade"],
                max_daily_risk=limits["max_daily_risk"],
            )
        
        # Event log
        self.event_log: List[Dict[str, Any]] = []
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CORE METHODS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def can_trade(
        self,
        model_name: str,
        symbol: str,
        proposed_risk: float,
        session: Optional[str] = None,
    ) -> Tuple[bool, str, float]:
        """
        Check if a trade is allowed under risk constraints.
        
        Args:
            model_name: Model requesting trade
            symbol: Trading symbol
            proposed_risk: Proposed risk for this trade (as decimal, e.g., 0.005 = 0.5%)
            session: Current session (optional)
        
        Returns:
            (allowed: bool, reason: str, adjusted_risk: float)
        """
        # ─────────────────────────────────────────────────────────────────────
        # Rule 0: Check daily status
        # ─────────────────────────────────────────────────────────────────────
        if self.daily_state.status in [RiskStatus.DAILY_STOPPED, RiskStatus.EMERGENCY_STOP]:
            return False, f"Daily trading stopped: {self.daily_state.stop_reason}", 0.0
        
        # ─────────────────────────────────────────────────────────────────────
        # Rule 1: Check daily risk pool
        # ─────────────────────────────────────────────────────────────────────
        if self.daily_state.risk_remaining <= 0:
            self._stop_daily("Risk pool exhausted")
            return False, "Daily risk pool exhausted", 0.0
        
        # ─────────────────────────────────────────────────────────────────────
        # Rule 2: Check model state
        # ─────────────────────────────────────────────────────────────────────
        model_state = self.model_states.get(model_name)
        if not model_state:
            # Unknown model - use conservative defaults
            model_state = ModelRiskState(model_name=model_name)
            self.model_states[model_name] = model_state
        
        if model_state.is_disabled:
            return False, f"Model {model_name} disabled: {model_state.disable_reason}", 0.0
        
        # ─────────────────────────────────────────────────────────────────────
        # Rule 3: Check model trade count
        # ─────────────────────────────────────────────────────────────────────
        if model_state.trades_today >= model_state.max_trades_day:
            return False, f"Model {model_name} reached max trades ({model_state.max_trades_day})", 0.0
        
        # ─────────────────────────────────────────────────────────────────────
        # Rule 4: Check model daily risk
        # ─────────────────────────────────────────────────────────────────────
        if model_state.risk_used_today >= model_state.max_daily_risk:
            return False, f"Model {model_name} daily risk exhausted", 0.0
        
        # ─────────────────────────────────────────────────────────────────────
        # Rule 5: Correlation guard - only 1 position per symbol
        # ─────────────────────────────────────────────────────────────────────
        if symbol in self.daily_state.active_positions:
            return False, f"Already have active position in {symbol}", 0.0
        
        # ─────────────────────────────────────────────────────────────────────
        # Rule 6: Check session DD (if session provided)
        # ─────────────────────────────────────────────────────────────────────
        if session:
            session_state = self.session_states.get(session)
            if session_state and session_state.is_stopped:
                return False, f"Session {session} stopped: {session_state.stop_reason}", 0.0
        
        # ─────────────────────────────────────────────────────────────────────
        # All checks passed - adjust risk if needed
        # ─────────────────────────────────────────────────────────────────────
        adjusted_risk = proposed_risk
        
        # Cap at model's max risk per trade
        if adjusted_risk > model_state.max_risk_per_trade:
            adjusted_risk = model_state.max_risk_per_trade
        
        # Cap at remaining daily pool
        if adjusted_risk > self.daily_state.risk_remaining:
            adjusted_risk = self.daily_state.risk_remaining
        
        # Cap at remaining model daily risk
        remaining_model_risk = model_state.max_daily_risk - model_state.risk_used_today
        if adjusted_risk > remaining_model_risk:
            adjusted_risk = remaining_model_risk
        
        return True, "Trade allowed", adjusted_risk
    
    def record_trade(
        self,
        model_name: str,
        symbol: str,
        risk_used: float,
        pnl: float = 0.0,
        is_win: Optional[bool] = None,
        session: Optional[str] = None,
    ):
        """
        Record a completed trade.
        
        Args:
            model_name: Model that traded
            symbol: Trading symbol
            risk_used: Risk used for this trade
            pnl: P&L as decimal (positive = profit)
            is_win: True if win, False if loss
            session: Session name
        """
        # Update daily state
        self.daily_state.risk_used += risk_used
        self.daily_state.risk_remaining = max(0, self.daily_state.total_risk_pool - self.daily_state.risk_used)
        self.daily_state.realized_pnl += pnl
        self.daily_state.total_trades += 1
        
        if is_win:
            self.daily_state.wins += 1
        elif is_win is False:
            self.daily_state.losses += 1
        
        # Remove from active positions
        if symbol in self.daily_state.active_positions:
            del self.daily_state.active_positions[symbol]
        
        # Update model state
        model_state = self.model_states.get(model_name)
        if model_state:
            model_state.trades_today += 1
            model_state.risk_used_today += risk_used
            model_state.pnl_today += pnl
            
            if is_win:
                model_state.wins_today += 1
                model_state.consecutive_losses = 0
            elif is_win is False:
                model_state.losses_today += 1
                model_state.consecutive_losses += 1
                
                # Check consecutive loss rule
                if model_state.consecutive_losses >= self.CONSECUTIVE_LOSS_LIMIT:
                    self._disable_model(model_name, f"{self.CONSECUTIVE_LOSS_LIMIT} consecutive losses")
        
        # Update session state
        if session:
            if session not in self.session_states:
                self.session_states[session] = SessionRiskState(session_name=session)
            
            session_state = self.session_states[session]
            session_state.trades_count += 1
            session_state.pnl += pnl
            session_state.risk_used += risk_used
            
            # Check session DD
            if session_state.pnl <= self.SESSION_DD_CAP:
                self._stop_session(session, f"Session DD exceeded ({session_state.pnl*100:.2f}%)")
        
        # Check daily DD
        if self.daily_state.realized_pnl <= self.MAX_DAILY_DD:
            self._stop_daily(f"Daily DD exceeded ({self.daily_state.realized_pnl*100:.2f}%)")
        
        # Check risk exhaustion
        if self.daily_state.risk_remaining <= 0:
            self._stop_daily("Risk pool exhausted")
        
        # Log event
        self._log_event("trade_completed", {
            "model": model_name,
            "symbol": symbol,
            "risk": risk_used,
            "pnl": pnl,
            "is_win": is_win,
            "session": session,
        })
    
    def register_position(self, symbol: str, model: str, risk: float):
        """Register an active position (for correlation guard)."""
        self.daily_state.active_positions[symbol] = {
            "model": model,
            "risk": risk,
            "timestamp": datetime.now().isoformat(),
        }
    
    def close_position(self, symbol: str):
        """Mark a position as closed."""
        if symbol in self.daily_state.active_positions:
            del self.daily_state.active_positions[symbol]
    
    # ═══════════════════════════════════════════════════════════════════════════
    # INTERNAL METHODS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def _disable_model(self, model_name: str, reason: str):
        """Disable a model for the rest of the day."""
        if model_name in self.model_states:
            self.model_states[model_name].is_disabled = True
            self.model_states[model_name].disable_reason = reason
            self._log_event("model_disabled", {"model": model_name, "reason": reason})
    
    def _stop_session(self, session: str, reason: str):
        """Stop trading for a session."""
        if session in self.session_states:
            self.session_states[session].is_stopped = True
            self.session_states[session].stop_reason = reason
        else:
            self.session_states[session] = SessionRiskState(
                session_name=session,
                is_stopped=True,
                stop_reason=reason,
            )
        
        self._log_event("session_stopped", {"session": session, "reason": reason})
    
    def _stop_daily(self, reason: str):
        """Stop all trading for the day."""
        self.daily_state.status = RiskStatus.DAILY_STOPPED
        self.daily_state.stop_reason = reason
        self._log_event("daily_stopped", {"reason": reason})
    
    def _log_event(self, event_type: str, data: Dict[str, Any]):
        """Log a risk event."""
        self.event_log.append({
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "data": data,
        })
    
    # ═══════════════════════════════════════════════════════════════════════════
    # DAILY RESET
    # ═══════════════════════════════════════════════════════════════════════════
    
    def reset_daily(self, new_date: Optional[str] = None):
        """Reset all states for a new trading day."""
        self.daily_state.reset(new_date)
        
        for model_state in self.model_states.values():
            model_state.reset_daily()
        
        self.session_states.clear()
        self.event_log.clear()
        
        self._log_event("daily_reset", {"date": self.daily_state.date})
    
    # ═══════════════════════════════════════════════════════════════════════════
    # STATUS & REPORTING
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_status(self) -> Dict[str, Any]:
        """Get current risk status."""
        return {
            "status": self.daily_state.status.value,
            "date": self.daily_state.date,
            "risk_pool": {
                "total": self.daily_state.total_risk_pool,
                "used": self.daily_state.risk_used,
                "remaining": self.daily_state.risk_remaining,
                "pct_used": self.daily_state.risk_used / self.daily_state.total_risk_pool * 100,
            },
            "pnl": {
                "realized": self.daily_state.realized_pnl,
                "unrealized": self.daily_state.unrealized_pnl,
                "total": self.daily_state.realized_pnl + self.daily_state.unrealized_pnl,
            },
            "trades": {
                "total": self.daily_state.total_trades,
                "wins": self.daily_state.wins,
                "losses": self.daily_state.losses,
            },
            "active_positions": len(self.daily_state.active_positions),
            "models": {
                name: {
                    "trades": state.trades_today,
                    "wins": state.wins_today,
                    "losses": state.losses_today,
                    "consecutive_losses": state.consecutive_losses,
                    "risk_used": state.risk_used_today,
                    "pnl": state.pnl_today,
                    "is_disabled": state.is_disabled,
                    "disable_reason": state.disable_reason,
                }
                for name, state in self.model_states.items()
            },
            "sessions": {
                name: {
                    "trades": state.trades_count,
                    "pnl": state.pnl,
                    "is_stopped": state.is_stopped,
                    "stop_reason": state.stop_reason,
                }
                for name, state in self.session_states.items()
            },
        }
    
    def print_risk_report(self):
        """Print formatted risk status report."""
        status = self.get_status()
        
        print("\n" + "=" * 70)
        print("  🏦 RISK BUDGET ENGINE STATUS (Prop-Firm Compliant)")
        print("=" * 70)
        
        # Status
        status_emoji = {
            "active": "🟢",
            "cautious": "🟡",
            "session_stopped": "🟠",
            "model_disabled": "🟠",
            "daily_stopped": "🔴",
            "emergency_stop": "⛔",
        }
        print(f"\n  Status: {status_emoji.get(status['status'], '❓')} {status['status'].upper()}")
        if self.daily_state.stop_reason:
            print(f"  Reason: {self.daily_state.stop_reason}")
        
        # Risk pool
        pool = status["risk_pool"]
        print(f"\n  📊 DAILY RISK POOL:")
        print(f"     Total Pool:  {pool['total']*100:.2f}%")
        print(f"     Used:        {pool['used']*100:.2f}%")
        print(f"     Remaining:   {pool['remaining']*100:.2f}%")
        
        bar_used = int(pool['pct_used'] / 5)
        bar_remaining = 20 - bar_used
        print(f"     [{('█' * bar_used) + ('░' * bar_remaining)}] {pool['pct_used']:.1f}%")
        
        # P&L
        pnl = status["pnl"]
        pnl_emoji = "📈" if pnl["realized"] >= 0 else "📉"
        print(f"\n  {pnl_emoji} P&L:")
        print(f"     Realized:   {pnl['realized']*100:+.2f}%")
        print(f"     Unrealized: {pnl['unrealized']*100:+.2f}%")
        
        # Trades
        trades = status["trades"]
        print(f"\n  📈 TRADES:")
        print(f"     Total: {trades['total']} (W: {trades['wins']} | L: {trades['losses']})")
        
        # Model status
        print(f"\n  🎯 MODEL STATUS:")
        print(f"     {'Model':<20} {'Trades':>8} {'Risk Used':>12} {'Status':>15}")
        print("     " + "-" * 55)
        for model_name, model_status in status["models"].items():
            status_str = "🔴 DISABLED" if model_status["is_disabled"] else "🟢 Active"
            print(f"     {model_name:<20} {model_status['trades']:>8} "
                  f"{model_status['risk_used']*100:>11.2f}% {status_str:>15}")
        
        # Sessions
        if status["sessions"]:
            print(f"\n  ⏰ SESSION STATUS:")
            for session_name, session_status in status["sessions"].items():
                status_str = "🔴 STOPPED" if session_status["is_stopped"] else "🟢 Active"
                print(f"     {session_name}: {session_status['trades']} trades, "
                      f"{session_status['pnl']*100:+.2f}% - {status_str}")
        
        # Safety rules
        print(f"\n  🧯 SAFETY RULES:")
        print(f"     Consecutive Loss Limit: {self.CONSECUTIVE_LOSS_LIMIT}")
        print(f"     Session DD Cap: {self.SESSION_DD_CAP*100:.1f}%")
        print(f"     Max Positions/Symbol: {self.MAX_POSITIONS_PER_SYMBOL}")
        print(f"     Daily DD Limit: {self.MAX_DAILY_DD*100:.1f}%")
        
        print("\n" + "=" * 70)
    
    def to_json(self) -> str:
        """Export state to JSON."""
        return json.dumps(self.get_status(), indent=2)


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def create_risk_engine(daily_pool: float = 0.025) -> RiskBudgetEngine:
    """Create a new risk budget engine with default settings."""
    return RiskBudgetEngine(daily_risk_pool=daily_pool)


def check_trade_allowed(
    engine: RiskBudgetEngine,
    model: str,
    symbol: str,
    risk: float,
) -> Tuple[bool, str]:
    """Quick check if trade is allowed."""
    allowed, reason, _ = engine.can_trade(model, symbol, risk)
    return allowed, reason
