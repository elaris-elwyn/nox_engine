"""
Asset Classification Utility

Provides automatic asset-type detection for proper metric formatting.
Prevents FX assumptions from corrupting index/crypto analysis.
"""

import json
from pathlib import Path
from typing import Dict, Any


# ═══════════════════════════════════════════════════════════════════════════════
# ASSET REGISTRY (Single Source of Truth)
# ═══════════════════════════════════════════════════════════════════════════════

def load_asset_registry() -> Dict[str, Dict[str, Any]]:
    """
    Load asset registry from config file.
    
    Returns:
        Dict mapping symbol to asset specifications
    """
    config_path = Path(__file__).parent.parent / "config" / "asset_registry.json"
    
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        # Fallback defaults
        return {
            "EURUSD": {"class": "FX", "unit": "pips", "pip_size": 0.0001},
            "GBPUSD": {"class": "FX", "unit": "pips", "pip_size": 0.0001},
            "NQ": {"class": "INDEX", "unit": "points", "multiplier": 1.0},
            "ES": {"class": "INDEX", "unit": "points", "multiplier": 1.0}
        }


ASSET_REGISTRY = load_asset_registry()


def detect_asset_type(symbol: str) -> Dict[str, Any]:
    """
    Detect asset type from symbol string.

    Args:
        symbol: Trading symbol (e.g., "I:NDX", "NQ", "EURUSD")

    Returns:
        Dict with asset_type, unit, multiplier, description
    """
    symbol = symbol.upper()
    
    # Check direct symbol match
    if symbol in ASSET_REGISTRY:
        spec = ASSET_REGISTRY[symbol]
        return {
            "asset_type": spec["class"].lower(),
            "unit": spec["unit"],
            "multiplier": spec.get("multiplier", 1.0) if spec["class"] != "FX" else (1.0 / spec.get("pip_size", 0.0001)),
            "description": f"{spec['class']} asset"
        }
    
    # Check partial matches for variations
    for reg_symbol, spec in ASSET_REGISTRY.items():
        if reg_symbol.upper() in symbol:
            return {
                "asset_type": spec["class"].lower(),
                "unit": spec["unit"],
                "multiplier": spec.get("multiplier", 1.0) if spec["class"] != "FX" else (1.0 / spec.get("pip_size", 0.0001)),
                "description": f"{spec['class']} asset"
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
    for symbol, spec in ASSET_REGISTRY.items():
        required_keys = ["class", "unit"]
        for key in required_keys:
            if key not in spec:
                raise ValueError(f"Symbol '{symbol}' missing required key '{key}'")

        if spec["class"] not in ["FX", "INDEX", "COMMODITY", "CRYPTO", "STOCK"]:
            raise ValueError(f"Symbol '{symbol}' has invalid class '{spec['class']}'")

        if spec["class"] == "FX" and "pip_size" not in spec:
            raise ValueError(f"FX symbol '{symbol}' missing pip_size")

    print("✅ Asset registry validated successfully")


if __name__ == "__main__":
    # Quick validation
    validate_asset_definitions()

    # Test examples
    test_symbols = ["NQ", "ES", "EURUSD", "GBPUSD", "UNKNOWN"]
    for symbol in test_symbols:
        print(get_asset_summary(symbol))