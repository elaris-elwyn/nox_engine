"""
Account Profile System v1.0

Two professional account modes for NOX Engine:

🔒 FUNDED ACCOUNT (Prop Firm Rules)
    - Survival > Profit
    - No revenge trading
    - No overtrading
    - Pass evaluation first

🧠 OWN ACCOUNT (Personal Trading)
    - Growth + experimentation
    - Still disciplined
    - More freedom

Usage:
    # CLI Selection
    profile = select_account_profile()
    
    # Or programmatic
    profile = build_funded_profile(account_size=100000, total_dd=10, daily_dd=5)
    profile = build_personal_profile(account_size=50000, max_dd=20)
    
    # Check profile type
    if profile.is_funded():
        # Apply strict rules
    
    # Get config values
    risk_pct = profile.get("risk_per_trade_pct")
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from enum import Enum


class ProfileType(Enum):
    FUNDED = "FUNDED"
    PERSONAL = "PERSONAL"


@dataclass
class AccountProfile:
    """
    Account profile with risk rules and behavior settings.
    
    Attributes:
        profile_type: FUNDED or PERSONAL
        config: Dict of all profile settings
    """
    profile_type: ProfileType
    config: Dict[str, Any] = field(default_factory=dict)
    
    def is_funded(self) -> bool:
        """Check if this is a funded/prop-firm account."""
        return self.profile_type == ProfileType.FUNDED
    
    def is_personal(self) -> bool:
        """Check if this is a personal account."""
        return self.profile_type == ProfileType.PERSONAL
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value."""
        return self.config.get(key, default)
    
    def __getitem__(self, key: str) -> Any:
        """Allow dict-style access: profile['risk_per_trade_pct']"""
        return self.config[key]
    
    @property
    def account_size(self) -> float:
        return self.config.get("account_size", 0)
    
    @property
    def risk_per_trade_pct(self) -> float:
        return self.config.get("risk_per_trade_pct", 0.25)
    
    @property
    def max_trades_per_day(self) -> int:
        return self.config.get("max_trades_per_day", 2)
    
    @property
    def max_trades_per_session(self) -> int:
        return self.config.get("max_trades_per_session", 1)
    
    @property
    def total_dd_pct(self) -> float:
        return self.config.get("total_dd_pct", 10.0)
    
    @property
    def daily_dd_pct(self) -> float:
        return self.config.get("daily_dd_pct", 5.0)


# ═══════════════════════════════════════════════════════════════════════════════
# FUNDED ACCOUNT PROFILE (STRICT MODE)
# ═══════════════════════════════════════════════════════════════════════════════

# Default funded profile settings
FUNDED_DEFAULTS = {
    # Risk limits
    "risk_per_trade_pct": 0.25,      # 0.25% per trade (conservative)
    "max_trades_per_day": 2,
    "max_trades_per_session": 1,
    
    # Behavior
    "allow_scaling": False,          # NO scaling in funded
    "allow_runner_only_after": 3.0,  # Only trail after 3R
    "force_be_at_r": 1.0,            # BE at 1R mandatory
    
    # Hard brakes
    "max_consecutive_losses": 2,     # Lock after 2 consecutive losses
    "lock_after_daily_dd": True,     # Stop trading after daily DD hit
    "lock_after_total_dd": True,     # Stop trading after total DD hit
    
    # Restrictions
    "allow_reentry_same_setup": False,
    "allow_revenge_trade": False,
    "allow_martingale": False,
}


def build_funded_profile(
    account_size: float,
    total_dd: float,
    daily_dd: float,
    **overrides
) -> AccountProfile:
    """
    Build a FUNDED account profile (prop firm rules).
    
    Args:
        account_size: Account size in dollars
        total_dd: Max total drawdown percentage (e.g., 10 for 10%)
        daily_dd: Max daily drawdown percentage (e.g., 5 for 5%)
        **overrides: Override any default settings
    
    Returns:
        AccountProfile configured for prop firm trading
    """
    config = FUNDED_DEFAULTS.copy()
    config.update({
        "account_size": account_size,
        "total_dd_pct": total_dd,
        "daily_dd_pct": daily_dd,
    })
    config.update(overrides)
    
    return AccountProfile(
        profile_type=ProfileType.FUNDED,
        config=config
    )


# ═══════════════════════════════════════════════════════════════════════════════
# PERSONAL ACCOUNT PROFILE (FLEX MODE)
# ═══════════════════════════════════════════════════════════════════════════════

# Default personal profile settings
PERSONAL_DEFAULTS = {
    # Risk limits (more flexible)
    "risk_per_trade_pct": 0.5,       # 0.5% per trade
    "max_trades_per_day": 3,
    "max_trades_per_session": 2,
    
    # Behavior
    "allow_scaling": True,           # Scaling allowed
    "scale_only_after_r": 1.5,       # Scale only after 1.5R profit
    "force_be_at_r": 1.0,            # BE at 1R still mandatory
    
    # Flexibility
    "allow_reentry_same_setup": True,
    "max_consecutive_losses": 3,     # More tolerance
    
    # Safety (still protected)
    "lock_after_total_dd": True,
    "lock_after_daily_dd": False,    # Can continue after daily DD
    
    # Restrictions (still enforced)
    "allow_revenge_trade": False,
    "allow_martingale": False,
}


def build_personal_profile(
    account_size: float,
    max_dd: float,
    **overrides
) -> AccountProfile:
    """
    Build a PERSONAL account profile (own account rules).
    
    Args:
        account_size: Account size in dollars
        max_dd: Max total drawdown percentage (e.g., 20 for 20%)
        **overrides: Override any default settings
    
    Returns:
        AccountProfile configured for personal trading
    """
    config = PERSONAL_DEFAULTS.copy()
    config.update({
        "account_size": account_size,
        "total_dd_pct": max_dd,
        "daily_dd_pct": max_dd * 0.6,  # Daily = 60% of total
    })
    config.update(overrides)
    
    return AccountProfile(
        profile_type=ProfileType.PERSONAL,
        config=config
    )


# ═══════════════════════════════════════════════════════════════════════════════
# CLI PROFILE SELECTOR
# ═══════════════════════════════════════════════════════════════════════════════

def select_account_profile() -> AccountProfile:
    """
    Interactive CLI to select and configure account profile.
    
    Returns:
        Configured AccountProfile
    """
    print("\n" + "=" * 50)
    print("  🎛️  ACCOUNT PROFILE SELECTION")
    print("=" * 50)
    print("\n  Select Account Type:")
    print("  1. Funded Account (Prop Firm) 🔒")
    print("  2. Own Account (Personal) 🧠")
    print()
    
    choice = input("  Enter choice [1/2]: ").strip()
    
    if choice == "1":
        return _input_funded_profile()
    elif choice == "2":
        return _input_personal_profile()
    else:
        print("  ⚠️  Invalid choice, defaulting to Funded Account")
        return _input_funded_profile()


def _input_funded_profile() -> AccountProfile:
    """Interactive input for funded profile."""
    print("\n  📋 FUNDED ACCOUNT SETUP")
    print("  " + "-" * 40)
    
    try:
        account_size = float(input("  Account Size ($): ").strip() or "100000")
        total_dd = float(input("  Max Total Drawdown (%): ").strip() or "10")
        daily_dd = float(input("  Max Daily Drawdown (%): ").strip() or "5")
    except ValueError:
        print("  ⚠️  Invalid input, using defaults")
        account_size, total_dd, daily_dd = 100000, 10, 5
    
    profile = build_funded_profile(account_size, total_dd, daily_dd)
    _print_profile_summary(profile)
    return profile


def _input_personal_profile() -> AccountProfile:
    """Interactive input for personal profile."""
    print("\n  📋 PERSONAL ACCOUNT SETUP")
    print("  " + "-" * 40)
    
    try:
        account_size = float(input("  Account Size ($): ").strip() or "50000")
        max_dd = float(input("  Max Drawdown (%): ").strip() or "20")
    except ValueError:
        print("  ⚠️  Invalid input, using defaults")
        account_size, max_dd = 50000, 20
    
    profile = build_personal_profile(account_size, max_dd)
    _print_profile_summary(profile)
    return profile


def _print_profile_summary(profile: AccountProfile):
    """Print profile configuration summary."""
    print("\n  " + "=" * 40)
    print(f"  ✅ PROFILE CONFIGURED: {profile.profile_type.value}")
    print("  " + "=" * 40)
    print(f"  Account Size:      ${profile.account_size:,.0f}")
    print(f"  Total DD Limit:    {profile.total_dd_pct}%")
    print(f"  Daily DD Limit:    {profile.daily_dd_pct}%")
    print(f"  Risk per Trade:    {profile.risk_per_trade_pct}%")
    print(f"  Max Trades/Day:    {profile.max_trades_per_day}")
    print(f"  Max Trades/Session:{profile.max_trades_per_session}")
    print(f"  Scaling Allowed:   {'Yes' if profile.get('allow_scaling') else 'No'}")
    print(f"  BE at R:           {profile.get('force_be_at_r')}R")
    print("  " + "=" * 40 + "\n")


# ═══════════════════════════════════════════════════════════════════════════════
# QUICK BUILDERS (No CLI)
# ═══════════════════════════════════════════════════════════════════════════════

def quick_funded(
    account_size: float = 100000,
    total_dd: float = 10,
    daily_dd: float = 5
) -> AccountProfile:
    """Quick builder for funded profile with defaults."""
    return build_funded_profile(account_size, total_dd, daily_dd)


def quick_personal(
    account_size: float = 50000,
    max_dd: float = 20
) -> AccountProfile:
    """Quick builder for personal profile with defaults."""
    return build_personal_profile(account_size, max_dd)


# ═══════════════════════════════════════════════════════════════════════════════
# PRESET PROFILES
# ═══════════════════════════════════════════════════════════════════════════════

# Common prop firm presets
FTMO_100K = build_funded_profile(100000, 10, 5)
FTMO_200K = build_funded_profile(200000, 10, 5)
TOPSTEP_50K = build_funded_profile(50000, 4.5, 2.0, risk_per_trade_pct=0.2)
APEX_100K = build_funded_profile(100000, 6, 3, risk_per_trade_pct=0.3)

# Personal presets
PERSONAL_SMALL = build_personal_profile(10000, 25)
PERSONAL_MEDIUM = build_personal_profile(50000, 20)
PERSONAL_LARGE = build_personal_profile(100000, 15)
