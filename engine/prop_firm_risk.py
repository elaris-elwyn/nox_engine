"""
Prop-Firm Risk Manager (Evaluation / Funded Mode)

Handles risk limits depending on prop-firm phase:
    - EVALUATION: Strict survival mode (pass the challenge)
    - FUNDED: Professional growth mode (balanced)

Constraints enforced:
    - Daily drawdown limit
    - Total drawdown limit
    - Max trades per day
    - Per-trade risk cap

Usage:
    risk_mgr = PropFirmRiskManager(mode="evaluation")
    
    if risk_mgr.can_take_trade(model_weight):
        risk_mgr.register_trade(risk_used)
        # ... execute trade ...
        if is_loss:
            risk_mgr.register_loss(loss_amount)
    
    # At day end
    risk_mgr.reset_day()
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum


class PropFirmMode(Enum):
    EVALUATION = "evaluation"
    FUNDED = "funded"


@dataclass
class RiskLimits:
    """Risk limits for a prop-firm mode"""
    daily_dd: float       # Max daily drawdown
    total_dd: float       # Max total drawdown
    base_risk: float      # Base risk per trade
    max_trades_per_day: int


class PropFirmRiskManager:
    """
    Handles risk limits depending on prop-firm mode.
    
    EVALUATION MODE (Pass the challenge):
        - 2.5% daily DD limit
        - 8% total DD limit
        - 0.5% base risk per trade
        - 4 trades max per day
    
    FUNDED MODE (Professional growth):
        - 4% daily DD limit
        - 10% total DD limit
        - 1% base risk per trade
        - 6 trades max per day
    """

    MODES: Dict[str, RiskLimits] = {
        "evaluation": RiskLimits(
            daily_dd=0.025,        # 2.5%
            total_dd=0.08,         # 8%
            base_risk=0.005,       # 0.5%
            max_trades_per_day=4
        ),
        "funded": RiskLimits(
            daily_dd=0.04,         # 4%
            total_dd=0.10,         # 10%
            base_risk=0.01,        # 1%
            max_trades_per_day=6
        )
    }

    def __init__(self, mode: str = "evaluation"):
        """
        Initialize risk manager.
        
        Args:
            mode: "evaluation" or "funded"
        """
        if mode not in self.MODES:
            raise ValueError(f"Invalid prop firm mode: {mode}. Use 'evaluation' or 'funded'")
        
        self.mode = mode
        self.limits = self.MODES[mode]

        # Daily tracking
        self.daily_risk_used: float = 0.0
        self.daily_pnl: float = 0.0
        self.trades_today: int = 0
        self.wins_today: int = 0
        self.losses_today: int = 0
        self.consecutive_losses: int = 0

        # Total tracking
        self.total_dd_used: float = 0.0
        self.total_pnl: float = 0.0
        self.total_trades: int = 0

        # Status
        self.is_halted: bool = False
        self.halt_reason: str = ""

    def can_take_trade(self, model_weight: float = 1.0) -> tuple:
        """
        Check if a trade can be taken under risk constraints.
        
        Args:
            model_weight: Weight of the model (0.0 to 1.0)
        
        Returns:
            (allowed: bool, reason: str)
        """
        if self.is_halted:
            return False, f"Trading halted: {self.halt_reason}"

        projected_risk = self.limits.base_risk * model_weight

        # Check trade count
        if self.trades_today >= self.limits.max_trades_per_day:
            return False, f"Max trades reached ({self.limits.max_trades_per_day}/day)"

        # Check daily DD
        if self.daily_risk_used + projected_risk > self.limits.daily_dd:
            return False, f"Would exceed daily DD ({self.limits.daily_dd*100:.1f}%)"

        # Check total DD
        if self.total_dd_used >= self.limits.total_dd:
            self._halt(f"Total DD limit reached ({self.limits.total_dd*100:.0f}%)")
            return False, self.halt_reason

        # Check consecutive losses (safety brake)
        if self.consecutive_losses >= 3:
            return False, "3 consecutive losses - cooling off"

        return True, "Trade allowed"

    def register_trade(self, risk: float):
        """
        Register that a trade was taken.
        
        Args:
            risk: Risk used for this trade (as decimal)
        """
        self.daily_risk_used += risk
        self.trades_today += 1
        self.total_trades += 1

    def register_result(self, pnl: float, is_win: bool):
        """
        Register trade result.
        
        Args:
            pnl: P&L from the trade (positive = profit, negative = loss)
            is_win: Whether the trade was a win
        """
        self.daily_pnl += pnl
        self.total_pnl += pnl

        if is_win:
            self.wins_today += 1
            self.consecutive_losses = 0
        else:
            self.losses_today += 1
            self.consecutive_losses += 1
            self.total_dd_used += abs(pnl)

            # Check for DD breach
            if self.total_dd_used >= self.limits.total_dd:
                self._halt(f"Total DD limit breached ({self.total_dd_used*100:.2f}%)")

    def register_loss(self, loss: float):
        """Legacy method - registers a loss."""
        self.register_result(-abs(loss), is_win=False)

    def get_risk_for_trade(self, model_weight: float = 1.0) -> float:
        """
        Get risk amount for a trade.
        
        Args:
            model_weight: Weight of the model (0.0 to 1.0)
        
        Returns:
            Risk per trade (as decimal)
        """
        return self.limits.base_risk * model_weight

    def reset_day(self):
        """Reset daily counters (call at start of new trading day)."""
        self.daily_risk_used = 0.0
        self.daily_pnl = 0.0
        self.trades_today = 0
        self.wins_today = 0
        self.losses_today = 0
        self.consecutive_losses = 0

    def _halt(self, reason: str):
        """Halt trading."""
        self.is_halted = True
        self.halt_reason = reason

    def resume(self):
        """Resume trading (manual override)."""
        self.is_halted = False
        self.halt_reason = ""

    def get_status(self) -> Dict[str, Any]:
        """Get current risk status."""
        return {
            "mode": self.mode,
            "is_halted": self.is_halted,
            "halt_reason": self.halt_reason,
            "daily": {
                "risk_used": self.daily_risk_used,
                "risk_remaining": self.limits.daily_dd - self.daily_risk_used,
                "pnl": self.daily_pnl,
                "trades": self.trades_today,
                "wins": self.wins_today,
                "losses": self.losses_today,
                "consecutive_losses": self.consecutive_losses,
            },
            "total": {
                "dd_used": self.total_dd_used,
                "dd_remaining": self.limits.total_dd - self.total_dd_used,
                "pnl": self.total_pnl,
                "trades": self.total_trades,
            },
            "limits": {
                "daily_dd": self.limits.daily_dd,
                "total_dd": self.limits.total_dd,
                "base_risk": self.limits.base_risk,
                "max_trades": self.limits.max_trades_per_day,
            }
        }

    def print_status(self):
        """Print formatted risk status."""
        status = self.get_status()
        
        print("\n" + "=" * 55)
        print(f"  🏦 PROP-FIRM RISK STATUS ({self.mode.upper()})")
        print("=" * 55)
        
        # Status
        if self.is_halted:
            print(f"\n  ⛔ HALTED: {self.halt_reason}")
        else:
            print(f"\n  🟢 ACTIVE")
        
        # Daily
        d = status["daily"]
        print(f"\n  📅 TODAY:")
        print(f"     Risk Used:   {d['risk_used']*100:.2f}% / {self.limits.daily_dd*100:.1f}%")
        print(f"     P&L:         {d['pnl']*100:+.2f}%")
        print(f"     Trades:      {d['trades']} / {self.limits.max_trades_per_day}")
        print(f"     W/L:         {d['wins']}W / {d['losses']}L")
        
        # Total
        t = status["total"]
        print(f"\n  📊 TOTAL:")
        print(f"     DD Used:     {t['dd_used']*100:.2f}% / {self.limits.total_dd*100:.0f}%")
        print(f"     P&L:         {t['pnl']*100:+.2f}%")
        print(f"     Trades:      {t['trades']}")
        
        print("\n" + "=" * 55)


# Convenience functions
def create_risk_manager(mode: str = "evaluation") -> PropFirmRiskManager:
    """Create a prop-firm risk manager."""
    return PropFirmRiskManager(mode=mode)


def check_trade_allowed(
    risk_mgr: PropFirmRiskManager,
    model_weight: float = 1.0,
) -> bool:
    """Quick check if trade is allowed."""
    allowed, _ = risk_mgr.can_take_trade(model_weight)
    return allowed
