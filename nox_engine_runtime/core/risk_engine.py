"""
Risk Engine v1.0 - Profile-Aware Risk Management

Integrates with AccountProfile to enforce:
    - Trade frequency limits
    - Drawdown limits (daily/total)
    - Consecutive loss brakes
    - Position sizing

Usage:
    from core.account_profile import select_account_profile
    from core.risk_engine import RiskEngine
    
    profile = select_account_profile()
    risk = RiskEngine(profile)
    
    # Before each trade
    if risk.can_take_trade():
        risk.register_trade(risk_pct=0.25)
        # Execute trade...
        risk.register_result(pnl=-0.25, is_loss=True)
    
    # Daily reset
    risk.reset_day()
"""

from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime

# Import profile
from core.account_profile import AccountProfile, ProfileType


@dataclass
class DailyStats:
    """Daily trading statistics."""
    date: str = ""
    trades_taken: int = 0
    wins: int = 0
    losses: int = 0
    pnl_pct: float = 0.0
    risk_used_pct: float = 0.0
    consecutive_losses: int = 0
    is_locked: bool = False
    lock_reason: str = ""


@dataclass
class SessionStats:
    """Session trading statistics."""
    session_name: str = ""
    trades_taken: int = 0
    pnl_pct: float = 0.0


class RiskEngine:
    """
    Profile-aware risk management engine.
    
    Enforces:
        - Max trades per day/session
        - Daily/total drawdown limits
        - Consecutive loss brakes
        - Risk per trade limits
    """
    
    def __init__(self, profile: AccountProfile):
        """
        Initialize risk engine with account profile.
        
        Args:
            profile: AccountProfile (FUNDED or PERSONAL)
        """
        self.profile = profile
        self.config = profile.config
        
        # State tracking
        self.daily_stats = DailyStats(date=self._today())
        self.session_stats = SessionStats()
        self.total_pnl_pct: float = 0.0
        self.total_trades: int = 0
        self.is_globally_locked: bool = False
        self.global_lock_reason: str = ""
        
        # Track last trade for revenge detection
        self._last_trade_was_loss: bool = False
        self._last_trade_time: Optional[datetime] = None
    
    def _today(self) -> str:
        """Get today's date string."""
        return datetime.now().strftime("%Y-%m-%d")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # TRADE PERMISSION CHECKS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def can_take_trade(self, session: Optional[str] = None) -> Tuple[bool, str]:
        """
        Check if a trade can be taken under current risk constraints.
        
        Args:
            session: Optional session name (e.g., "NY_AM")
        
        Returns:
            (allowed: bool, reason: str)
        """
        # Check global lock
        if self.is_globally_locked:
            return False, f"GLOBAL_LOCK: {self.global_lock_reason}"
        
        # Check daily lock
        if self.daily_stats.is_locked:
            return False, f"DAILY_LOCK: {self.daily_stats.lock_reason}"
        
        # Check consecutive losses
        max_consecutive = self.config.get("max_consecutive_losses", 2)
        if self.daily_stats.consecutive_losses >= max_consecutive:
            self._lock_daily(f"Hit {max_consecutive} consecutive losses")
            return False, f"CONSECUTIVE_LOSSES: {self.daily_stats.consecutive_losses}/{max_consecutive}"
        
        # Check daily trade limit
        max_daily = self.config.get("max_trades_per_day", 2)
        if self.daily_stats.trades_taken >= max_daily:
            return False, f"MAX_DAILY_TRADES: {self.daily_stats.trades_taken}/{max_daily}"
        
        # Check session trade limit
        if session:
            if session != self.session_stats.session_name:
                self.session_stats = SessionStats(session_name=session)
            
            max_session = self.config.get("max_trades_per_session", 1)
            if self.session_stats.trades_taken >= max_session:
                return False, f"MAX_SESSION_TRADES: {self.session_stats.trades_taken}/{max_session}"
        
        # Check daily drawdown
        daily_dd_limit = self.config.get("daily_dd_pct", 5.0)
        if self.config.get("lock_after_daily_dd") and self.daily_stats.pnl_pct <= -daily_dd_limit:
            self._lock_daily(f"Hit daily DD limit ({daily_dd_limit}%)")
            return False, f"DAILY_DD_LIMIT: {self.daily_stats.pnl_pct:.2f}% / -{daily_dd_limit}%"
        
        # Check total drawdown
        total_dd_limit = self.config.get("total_dd_pct", 10.0)
        if self.total_pnl_pct <= -total_dd_limit:
            self._lock_global(f"Hit total DD limit ({total_dd_limit}%)")
            return False, f"TOTAL_DD_LIMIT: {self.total_pnl_pct:.2f}% / -{total_dd_limit}%"
        
        # Check revenge trade (if last was loss and too quick)
        if not self.config.get("allow_revenge_trade", False):
            if self._is_revenge_trade():
                return False, "REVENGE_TRADE_BLOCKED"
        
        return True, "TRADE_ALLOWED"
    
    def _is_revenge_trade(self) -> bool:
        """Check if this would be a revenge trade."""
        if not self._last_trade_was_loss:
            return False
        
        if self._last_trade_time is None:
            return False
        
        # Consider it revenge if within 5 minutes of last loss
        elapsed = (datetime.now() - self._last_trade_time).total_seconds()
        return elapsed < 300  # 5 minutes
    
    # ═══════════════════════════════════════════════════════════════════════════
    # TRADE REGISTRATION
    # ═══════════════════════════════════════════════════════════════════════════
    
    def register_trade(self, risk_pct: Optional[float] = None):
        """
        Register that a trade was taken.
        
        Args:
            risk_pct: Risk percentage used (defaults to profile default)
        """
        risk = risk_pct or self.config.get("risk_per_trade_pct", 0.25)
        
        self.daily_stats.trades_taken += 1
        self.daily_stats.risk_used_pct += risk
        self.session_stats.trades_taken += 1
        self.total_trades += 1
        
        self._last_trade_time = datetime.now()
    
    def register_result(self, pnl_pct: float, is_loss: bool):
        """
        Register trade result.
        
        Args:
            pnl_pct: P&L as percentage (positive = profit, negative = loss)
            is_loss: Whether the trade was a loss
        """
        # Update P&L
        self.daily_stats.pnl_pct += pnl_pct
        self.total_pnl_pct += pnl_pct
        
        # Update win/loss counters
        if is_loss:
            self.daily_stats.losses += 1
            self.daily_stats.consecutive_losses += 1
            self._last_trade_was_loss = True
        else:
            self.daily_stats.wins += 1
            self.daily_stats.consecutive_losses = 0  # Reset on win
            self._last_trade_was_loss = False
        
        # Check for auto-lock after result
        self._check_auto_locks()
    
    def _check_auto_locks(self):
        """Check if any auto-lock conditions are met."""
        # Daily DD lock
        daily_dd_limit = self.config.get("daily_dd_pct", 5.0)
        if self.config.get("lock_after_daily_dd") and self.daily_stats.pnl_pct <= -daily_dd_limit:
            self._lock_daily(f"Hit daily DD limit ({daily_dd_limit}%)")
        
        # Total DD lock
        total_dd_limit = self.config.get("total_dd_pct", 10.0)
        if self.config.get("lock_after_total_dd") and self.total_pnl_pct <= -total_dd_limit:
            self._lock_global(f"Hit total DD limit ({total_dd_limit}%)")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # LOCK MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════
    
    def _lock_daily(self, reason: str):
        """Lock trading for the rest of the day."""
        self.daily_stats.is_locked = True
        self.daily_stats.lock_reason = reason
    
    def _lock_global(self, reason: str):
        """Lock trading globally (requires manual unlock)."""
        self.is_globally_locked = True
        self.global_lock_reason = reason
    
    def unlock_daily(self):
        """Manually unlock daily lock (use with caution)."""
        self.daily_stats.is_locked = False
        self.daily_stats.lock_reason = ""
    
    def unlock_global(self):
        """Manually unlock global lock (use with extreme caution)."""
        self.is_globally_locked = False
        self.global_lock_reason = ""
    
    # ═══════════════════════════════════════════════════════════════════════════
    # RESETS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def reset_day(self):
        """Reset daily stats for new trading day."""
        self.daily_stats = DailyStats(date=self._today())
        self.session_stats = SessionStats()
        self._last_trade_was_loss = False
        self._last_trade_time = None
    
    def reset_session(self, session_name: str = ""):
        """Reset session stats for new session."""
        self.session_stats = SessionStats(session_name=session_name)
    
    # ═══════════════════════════════════════════════════════════════════════════
    # RISK CALCULATIONS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_risk_per_trade(self) -> float:
        """Get risk per trade percentage based on profile."""
        return self.config.get("risk_per_trade_pct", 0.25)
    
    def get_risk_dollars(self) -> float:
        """Get risk per trade in dollars."""
        return self.profile.account_size * (self.get_risk_per_trade() / 100)
    
    def get_remaining_daily_risk(self) -> float:
        """Get remaining daily risk budget in percentage."""
        daily_dd = self.config.get("daily_dd_pct", 5.0)
        return daily_dd + self.daily_stats.pnl_pct  # pnl is negative for losses
    
    def get_remaining_total_risk(self) -> float:
        """Get remaining total risk budget in percentage."""
        total_dd = self.config.get("total_dd_pct", 10.0)
        return total_dd + self.total_pnl_pct  # pnl is negative for losses
    
    # ═══════════════════════════════════════════════════════════════════════════
    # SCALING CHECKS (PERSONAL ACCOUNT ONLY)
    # ═══════════════════════════════════════════════════════════════════════════
    
    def can_scale_position(self, current_r: float) -> Tuple[bool, str]:
        """
        Check if scaling into position is allowed.
        
        Args:
            current_r: Current R-multiple of the trade
        
        Returns:
            (allowed: bool, reason: str)
        """
        if not self.config.get("allow_scaling", False):
            return False, "SCALING_NOT_ALLOWED"
        
        min_r_for_scale = self.config.get("scale_only_after_r", 1.5)
        if current_r < min_r_for_scale:
            return False, f"NEED_{min_r_for_scale}R_TO_SCALE"
        
        return True, "SCALING_ALLOWED"
    
    # ═══════════════════════════════════════════════════════════════════════════
    # STATUS REPORTING
    # ═══════════════════════════════════════════════════════════════════════════
    
    def get_status(self) -> Dict[str, Any]:
        """Get current risk engine status."""
        return {
            "profile_type": self.profile.profile_type.value,
            "account_size": self.profile.account_size,
            "is_globally_locked": self.is_globally_locked,
            "global_lock_reason": self.global_lock_reason,
            "daily": {
                "date": self.daily_stats.date,
                "trades": self.daily_stats.trades_taken,
                "max_trades": self.config.get("max_trades_per_day", 2),
                "pnl_pct": self.daily_stats.pnl_pct,
                "daily_dd_limit": self.config.get("daily_dd_pct", 5.0),
                "consecutive_losses": self.daily_stats.consecutive_losses,
                "is_locked": self.daily_stats.is_locked,
                "lock_reason": self.daily_stats.lock_reason,
            },
            "total": {
                "pnl_pct": self.total_pnl_pct,
                "total_dd_limit": self.config.get("total_dd_pct", 10.0),
                "trades": self.total_trades,
            },
            "risk_per_trade": self.get_risk_per_trade(),
            "risk_dollars": self.get_risk_dollars(),
        }
    
    def print_status(self):
        """Print formatted risk status."""
        status = self.get_status()
        
        print("\n" + "=" * 55)
        print(f"  🎛️  RISK ENGINE STATUS ({status['profile_type']})")
        print("=" * 55)
        
        # Lock status
        if self.is_globally_locked:
            print(f"\n  ⛔ GLOBALLY LOCKED: {self.global_lock_reason}")
        elif self.daily_stats.is_locked:
            print(f"\n  🔒 DAILY LOCKED: {self.daily_stats.lock_reason}")
        else:
            print(f"\n  🟢 ACTIVE")
        
        # Daily stats
        d = status["daily"]
        print(f"\n  📅 TODAY ({d['date']}):")
        print(f"     Trades: {d['trades']}/{d['max_trades']}")
        print(f"     P&L: {d['pnl_pct']:+.2f}%")
        print(f"     Daily DD: {d['pnl_pct']:.2f}% / -{d['daily_dd_limit']}%")
        print(f"     Consecutive Losses: {d['consecutive_losses']}")
        
        # Total stats
        t = status["total"]
        print(f"\n  📊 TOTAL:")
        print(f"     P&L: {t['pnl_pct']:+.2f}%")
        print(f"     Total DD: {t['pnl_pct']:.2f}% / -{t['total_dd_limit']}%")
        print(f"     Trades: {t['trades']}")
        
        # Risk settings
        print(f"\n  💰 RISK:")
        print(f"     Per Trade: {status['risk_per_trade']}%")
        print(f"     Per Trade $: ${status['risk_dollars']:,.2f}")
        
        print("\n" + "=" * 55)


# ═══════════════════════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def create_risk_engine(profile: AccountProfile) -> RiskEngine:
    """Create a risk engine from a profile."""
    return RiskEngine(profile)


def quick_funded_risk(
    account_size: float = 100000,
    total_dd: float = 10,
    daily_dd: float = 5
) -> RiskEngine:
    """Quick create a funded account risk engine."""
    from .account_profile import build_funded_profile
    profile = build_funded_profile(account_size, total_dd, daily_dd)
    return RiskEngine(profile)


def quick_personal_risk(
    account_size: float = 50000,
    max_dd: float = 20
) -> RiskEngine:
    """Quick create a personal account risk engine."""
    from .account_profile import build_personal_profile
    profile = build_personal_profile(account_size, max_dd)
    return RiskEngine(profile)
