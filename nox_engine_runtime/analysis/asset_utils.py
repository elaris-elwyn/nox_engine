"""
Asset Classification Utility

Provides automatic asset-type detection for proper metric formatting.
Prevents FX assumptions from corrupting index/crypto analysis.
"""

from typing import Dict, Any


# ═══════════════════════════════════════════════════════════════════════════════
# ASSET REGISTRY (Single Source of Truth)
# ═══════════════════════════════════════════════════════════════════════════════

ASSET_DEFINITIONS = {
    "indices": {
        "symbols": ["^NDX", "^SPX", "^DJI", "NQ", "ES", "YM", "I:NDX", "I:SPX", "I:DJI"],
        "unit": "points",
        "multiplier": 1.0,
        "description": "Index futures and spot indices"
    },
    "forex": {
        "symbols": ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "C:EURUSD", "C:GBPUSD"],
        "unit": "pips",
        "multiplier": 10000.0,  # Standard FX pip multiplier
        "description": "Currency pairs and metals"
    },
    "crypto": {
        "symbols": ["BTCUSD", "ETHUSD", "X:BTCUSD", "X:ETHUSD"],
        "unit": "points",
        "multiplier": 1.0,
        "description": "Cryptocurrency pairs"
    },
    "stocks": {
        "symbols": ["AAPL", "TSLA", "GOOGL"],
        "unit": "points",
        "multiplier": 1.0,
        "description": "Individual stocks"
    },
    "commodities": {
        "symbols": ["CL", "GC", "SI"],
        "unit": "points",
        "multiplier": 1.0,
        "description": "Commodity futures"
    }
}


# ═══════════════════════════════════════════════════════════════════════════════
# DETECTION FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def detect_asset_type(symbol: str) -> Dict[str, Any]:
    """
    Detect asset type from symbol string.

    Args:
        symbol: Trading symbol (e.g., "I:NDX", "NQ", "EURUSD")

    Returns:
        Dict with asset_type, unit, multiplier, description
    """
    symbol = symbol.upper()

    for asset_type, config in ASSET_DEFINITIONS.items():
        for s in config["symbols"]:
            if s.upper() in symbol:
                return {
                    "asset_type": asset_type,
                    "unit": config["unit"],
                    "multiplier": config["multiplier"],
                    "description": config["description"]
                }

    # Default fallback for unknown symbols
    return {
        "asset_type": "unknown",
        "unit": "points",
        "multiplier": 1.0,
        "description": "Unknown asset type - using points"
    }


def format_metric_value(raw_value: float, asset_info: Dict[str, Any], precision: int = 2) -> str:
    """
    Format a raw metric value using appropriate asset units.

    Args:
        raw_value: Raw numerical value
        asset_info: Asset info from detect_asset_type()
        precision: Decimal places to show

    Returns:
        Formatted string with proper units
    """
    multiplier = asset_info["multiplier"]
    unit = asset_info["unit"]

    adjusted_value = raw_value * multiplier

    return f"{adjusted_value:.{precision}f} {unit}"


def get_asset_summary(symbol: str) -> str:
    """
    Get a human-readable summary of asset classification.

    Args:
        symbol: Trading symbol

    Returns:
        Summary string
    """
    info = detect_asset_type(symbol)
    return f"{symbol} → {info['asset_type'].upper()} ({info['unit']})"


# ═══════════════════════════════════════════════════════════════════════════════
# VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════

def validate_asset_definitions():
    """Validate that asset definitions are properly structured."""
    required_keys = ["symbols", "unit", "multiplier", "description"]

    for asset_type, config in ASSET_DEFINITIONS.items():
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Asset type '{asset_type}' missing required key '{key}'")

        if not isinstance(config["symbols"], list):
            raise ValueError(f"Asset type '{asset_type}': 'symbols' must be a list")

        if not isinstance(config["multiplier"], (int, float)):
            raise ValueError(f"Asset type '{asset_type}': 'multiplier' must be numeric")

    print("✅ Asset definitions validated successfully")


if __name__ == "__main__":
    # Quick validation
    validate_asset_definitions()

    # Test examples
    test_symbols = ["I:NDX", "NQ", "EURUSD", "BTCUSD", "UNKNOWN"]
    for symbol in test_symbols:
        print(get_asset_summary(symbol))