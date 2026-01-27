"""
Price Normalizer - Asset Type Detection & Price Normalization

Provides universal price normalization for different asset classes:
- FX: pips (0.0001 for most pairs, 0.01 for JPY)
- Indices: points
- Commodities: appropriate units

Usage:
    from analysis.utils.price_normalizer import normalize_move, load_asset_registry

    registry = load_asset_registry()
    move, unit = normalize_move("EURUSD", entry_price, exit_price, registry)
"""

import json
from pathlib import Path
from typing import Dict, Tuple, Any


def load_asset_registry() -> Dict[str, Dict[str, Any]]:
    """
    Load asset registry from config file.

    Returns:
        Dict mapping symbol to asset specifications
    """
    config_path = Path(__file__).parent.parent.parent / "config" / "asset_registry.json"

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


def normalize_move(symbol: str, entry: float, exit: float, asset_map: Dict[str, Dict[str, Any]]) -> Tuple[float, str]:
    """
    Normalize price movement to appropriate units.

    Args:
        symbol: Trading symbol (e.g., "EURUSD", "NQ")
        entry: Entry price
        exit: Exit price
        asset_map: Asset registry from load_asset_registry()

    Returns:
        Tuple of (normalized_move, unit_string)
    """
    spec = asset_map.get(symbol)

    if not spec:
        # Unknown symbol - assume points
        return exit - entry, "points"

    if spec["class"] == "FX":
        pip_size = spec.get("pip_size", 0.0001)
        return (exit - entry) / pip_size, "pips"

    # For indices and commodities, use points with multiplier if specified
    multiplier = spec.get("multiplier", 1.0)
    return (exit - entry) * multiplier, "points"


def get_asset_class(symbol: str, asset_map: Dict[str, Dict[str, Any]]) -> str:
    """
    Get asset class for a symbol.

    Args:
        symbol: Trading symbol
        asset_map: Asset registry

    Returns:
        Asset class string ("FX", "INDEX", "COMMODITY", etc.)
    """
    spec = asset_map.get(symbol)
    return spec.get("class", "UNKNOWN") if spec else "UNKNOWN"


def format_price_move(symbol: str, move: float, asset_map: Dict[str, Dict[str, Any]]) -> str:
    """
    Format a price move with appropriate units and precision.

    Args:
        symbol: Trading symbol
        move: Raw price movement
        asset_map: Asset registry

    Returns:
        Formatted string like "12.5 pips" or "45.2 points"
    """
    normalized, unit = normalize_move(symbol, 0, move, asset_map)

    if unit == "pips":
        return f"{normalized:.1f} {unit}"
    else:
        return f"{normalized:.2f} {unit}"