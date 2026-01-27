# pyright: reportMissingImports=false, reportGeneralTypeIssues=false
"""
Points/Pips Metrics Calculator

Provides exact measurements for:
    - Points risked vs captured
    - Pip calculations (forex)
    - Index point calculations
    - Per-trade and aggregate statistics
    - MFE/MAE analysis
    
Usage:
    from visuals.metrics import calculate_points_metrics, TradeMetrics
    metrics = calculate_points_metrics(trade_results, symbol="EURUSD")
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

# Import asset detection
from analysis.asset_utils import detect_asset_type, format_metric_value


@dataclass
class TradeMetrics:
    """Complete metrics for a single trade"""
    # Identification
    timestamp: str
    model: str
    direction: str
    outcome: str
    
    # Price levels
    entry_price: float
    stop_loss: float
    exit_price: float
    tp_2r: float  # 2R target
    
    # Points/Pips
    points_risked: float
    points_captured: float
    points_potential: float  # To 2R target
    
    # R-multiples
    actual_r: float
    max_r: float  # MFE in R
    
    # Efficiency
    capture_efficiency: float  # % of max R captured
    risk_efficiency: float  # Actual R vs Risk
    
    # Time
    candles_held: int
    r_per_candle: float  # Speed of R accumulation


@dataclass
class AggregateMetrics:
    """Aggregate metrics across all trades"""
    # Counts
    total_trades: int = 0
    valid_trades: int = 0
    wins: int = 0
    losses: int = 0
    breakevens: int = 0  # NEW: Track breakeven trades separately
    invalid: int = 0
    
    # Points
    total_points_risked: float = 0.0
    total_points_captured: float = 0.0
    avg_points_risked: float = 0.0
    avg_points_captured: float = 0.0
    max_points_captured: float = 0.0
    
    # Pips (for forex - points * 10000)
    total_pips_captured: float = 0.0
    avg_pips_captured: float = 0.0
    
    # R-multiples
    total_r: float = 0.0
    avg_r: float = 0.0
    max_r: float = 0.0
    win_rate: float = 0.0
    expectancy: float = 0.0
    profit_factor: float = 0.0
    
    # Excursions
    avg_mfe: float = 0.0  # Average max favorable excursion
    avg_mae: float = 0.0  # Average max adverse excursion
    mfe_mae_ratio: float = 0.0  # Quality indicator
    
    # Efficiency
    avg_capture_efficiency: float = 0.0
    avg_r_per_candle: float = 0.0
    avg_candles_held: float = 0.0
    
    # By model breakdown
    by_model: Dict[str, Dict] = field(default_factory=dict)


def calculate_trade_metrics(trade: Any) -> TradeMetrics:
    """
    Calculate complete metrics for a single trade.
    
    Args:
        trade: TradeResult object or dictionary
    
    Returns:
        TradeMetrics with all calculations
    """
    # Extract values (handle both object and dict)
    if hasattr(trade, "entry_price"):
        timestamp = trade.entry_timestamp
        model = trade.model
        direction = trade.direction
        outcome = trade.outcome
        entry_price = trade.entry_price
        stop_loss = trade.stop_loss
        exit_price = trade.exit_price
        actual_r = trade.actual_r
        max_r = trade.max_r
        mfe = trade.mfe
        mae = trade.mae
        candles_held = trade.candles_held
        risk = trade.risk
    else:
        timestamp = trade.get("entry_timestamp", trade.get("timestamp", ""))
        model = trade.get("model", "Unknown")
        direction = trade.get("direction", "bullish")
        outcome = trade.get("outcome", "UNKNOWN")
        entry_price = trade.get("entry_price", 0)
        stop_loss = trade.get("stop_loss", trade.get("sl", 0))
        exit_price = trade.get("exit_price", entry_price)
        actual_r = trade.get("actual_r", 0)
        max_r = trade.get("max_r", 0)
        mfe = trade.get("mfe", 0)
        mae = trade.get("mae", 0)
        candles_held = trade.get("candles_held", 0)
        risk = trade.get("risk", abs(entry_price - stop_loss))
    
    # Calculate points
    points_risked = abs(entry_price - stop_loss)
    
    if direction == "bullish":
        points_captured = exit_price - entry_price
        tp_2r = entry_price + (2 * points_risked)
    else:
        points_captured = entry_price - exit_price
        tp_2r = entry_price - (2 * points_risked)
    
    points_potential = abs(tp_2r - entry_price)
    
    # Calculate efficiency - FIXED: only for wins, and use abs values
    # Capture efficiency = how much of MFE was captured (0-100%)
    if max_r > 0 and actual_r > 0:
        capture_efficiency = (actual_r / max_r) * 100
    elif max_r > 0 and actual_r <= 0:
        capture_efficiency = 0  # Loss = 0% efficiency
    else:
        capture_efficiency = 0
    
    risk_efficiency = actual_r if points_risked > 0 else 0
    r_per_candle = actual_r / candles_held if candles_held > 0 else 0
    
    return TradeMetrics(
        timestamp=str(timestamp),
        model=model,
        direction=direction,
        outcome=outcome,
        entry_price=entry_price,
        stop_loss=stop_loss,
        exit_price=exit_price,
        tp_2r=tp_2r,
        points_risked=round(points_risked, 4),
        points_captured=round(points_captured, 4),
        points_potential=round(points_potential, 4),
        actual_r=round(actual_r, 2),
        max_r=round(max_r, 2),
        capture_efficiency=round(capture_efficiency, 2),
        risk_efficiency=round(risk_efficiency, 2),
        candles_held=candles_held,
        r_per_candle=round(r_per_candle, 4)
    )


def calculate_points_metrics(trades: List[Any], symbol: str = "EURUSD") -> AggregateMetrics:
    """
    Calculate aggregate metrics across all trades.
    
    Args:
        trades: List of TradeResult objects or dictionaries
        symbol: Trading symbol (e.g., "EURUSD", "NQ", "BTCUSD") for proper pip/point calculations
    
    Returns:
        AggregateMetrics with complete statistics
    """
    metrics = AggregateMetrics()
    
    if not trades:
        return metrics
    
    # Detect asset type and get multiplier
    asset_info = detect_asset_type(symbol)
    pip_multiplier = asset_info["multiplier"]
    unit_name = asset_info["unit"]
    
    # Process each trade
    trade_metrics = []
    model_data: Dict[str, Dict[str, Any]] = {}
    
    def get_model_entry(model: str) -> Dict[str, Any]:
        if model not in model_data:
            model_data[model] = {
                "trades": 0, "wins": 0, "losses": 0, "breakevens": 0,
                "total_r": 0.0, "points_captured": 0.0, "pips_captured": 0.0,
                "max_r": 0.0, "mfe_sum": 0.0, "mae_sum": 0.0
            }
        return model_data[model]
    
    gross_profit = 0.0
    gross_loss = 0.0
    
    for trade in trades:
        tm = calculate_trade_metrics(trade)
        trade_metrics.append(tm)
        
        metrics.total_trades += 1
        
        if tm.outcome == "INVALID":
            metrics.invalid += 1
            continue
        
        metrics.valid_trades += 1
        metrics.total_points_risked += tm.points_risked
        metrics.total_points_captured += tm.points_captured
        metrics.total_r += tm.actual_r
        metrics.max_r = max(metrics.max_r, tm.max_r)
        metrics.max_points_captured = max(metrics.max_points_captured, tm.points_captured)
        
        # Calculate pips/points using asset-specific multiplier
        pips_captured = tm.points_captured * pip_multiplier
        metrics.total_pips_captured += pips_captured
        
        # Excursions - FIXED: use trade's actual MFE/MAE values
        if hasattr(trade, 'mfe') and hasattr(trade, 'mae'):
            mfe = trade.mfe if trade.mfe else tm.max_r
            mae = trade.mae if trade.mae else (1.0 if tm.outcome == "LOSS" else 0)
        else:
            mfe = trade.get("mfe", tm.max_r) if isinstance(trade, dict) else tm.max_r
            mae = trade.get("mae", 1.0 if tm.outcome == "LOSS" else 0) if isinstance(trade, dict) else (1.0 if tm.outcome == "LOSS" else 0)
        
        metrics.avg_mfe += mfe
        metrics.avg_mae += abs(mae)
        
        # Efficiency - only count wins for average capture efficiency
        if tm.outcome == "WIN" and tm.capture_efficiency > 0:
            metrics.avg_capture_efficiency += tm.capture_efficiency
        
        # R per candle - only positive for wins
        if tm.outcome == "WIN" and tm.r_per_candle > 0:
            metrics.avg_r_per_candle += tm.r_per_candle
        metrics.avg_candles_held += tm.candles_held
        
        # Outcome tracking - now includes BREAKEVEN
        if tm.outcome == "WIN":
            metrics.wins += 1
            gross_profit += tm.actual_r
        elif tm.outcome == "BREAKEVEN":
            metrics.breakevens += 1
            # Breakevens don't contribute to gross profit/loss
        elif tm.outcome == "LOSS":
            metrics.losses += 1
            gross_loss += abs(tm.actual_r)
        
        # Model breakdown
        entry = get_model_entry(tm.model)
        entry["trades"] += 1
        entry["total_r"] += tm.actual_r
        entry["points_captured"] += tm.points_captured
        entry["pips_captured"] += pips_captured
        entry["max_r"] = max(entry["max_r"], tm.max_r)
        entry["mfe_sum"] += mfe
        
        if tm.outcome == "WIN":
            entry["wins"] += 1
        elif tm.outcome == "BREAKEVEN":
            entry["breakevens"] += 1
        elif tm.outcome == "LOSS":
            entry["losses"] += 1
    
    # Calculate averages
    if metrics.valid_trades > 0:
        metrics.avg_points_risked = metrics.total_points_risked / metrics.valid_trades
        metrics.avg_points_captured = metrics.total_points_captured / metrics.valid_trades
        metrics.avg_r = metrics.total_r / metrics.valid_trades
        metrics.avg_mfe = metrics.avg_mfe / metrics.valid_trades
        metrics.avg_mae = metrics.avg_mae / metrics.valid_trades
        
        # Calculate avg pips
        metrics.avg_pips_captured = metrics.total_pips_captured / metrics.valid_trades
        
        # Capture efficiency averaged over wins only
        if metrics.wins > 0:
            metrics.avg_capture_efficiency = metrics.avg_capture_efficiency / metrics.wins
            metrics.avg_r_per_candle = metrics.avg_r_per_candle / metrics.wins
        else:
            metrics.avg_capture_efficiency = 0
            metrics.avg_r_per_candle = 0
        metrics.avg_candles_held = metrics.avg_candles_held / metrics.valid_trades
        
        # Win rate - only actual wins count, breakevens are separate
        # Using wins + losses as denominator (excluding breakevens from win% calc)
        decisive_trades = metrics.wins + metrics.losses
        if decisive_trades > 0:
            metrics.win_rate = (metrics.wins / decisive_trades) * 100
        else:
            metrics.win_rate = 0
        
        if metrics.wins > 0 and metrics.losses > 0:
            avg_win = gross_profit / metrics.wins
            avg_loss = gross_loss / metrics.losses
            win_pct = metrics.wins / decisive_trades
            loss_pct = metrics.losses / decisive_trades
            metrics.expectancy = (win_pct * avg_win) - (loss_pct * avg_loss)
            metrics.profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # MFE/MAE ratio
        if metrics.avg_mae > 0:
            metrics.mfe_mae_ratio = metrics.avg_mfe / metrics.avg_mae
    
    # Model breakdown
    for model, data in model_data.items():
        if data["trades"] > 0:
            decisive = data["wins"] + data["losses"]
            metrics.by_model[model] = {
                "trades": data["trades"],
                "wins": data["wins"],
                "losses": data["losses"],
                "breakevens": data["breakevens"],
                "win_rate": (data["wins"] / decisive) * 100 if decisive > 0 else 0,
                "avg_r": data["total_r"] / data["trades"],
                "max_r": data["max_r"],
                "total_points": data["points_captured"],
                "total_pips": data["pips_captured"],
                "avg_mfe": data["mfe_sum"] / data["trades"]
            }
    
    # Round values
    metrics.avg_points_risked = round(metrics.avg_points_risked, 6)
    metrics.avg_points_captured = round(metrics.avg_points_captured, 6)
    metrics.total_pips_captured = round(metrics.total_pips_captured, 2)
    metrics.avg_pips_captured = round(metrics.avg_pips_captured, 2)
    metrics.avg_r = round(metrics.avg_r, 2)
    metrics.avg_mfe = round(metrics.avg_mfe, 2)
    metrics.avg_mae = round(metrics.avg_mae, 2)
    metrics.avg_capture_efficiency = round(metrics.avg_capture_efficiency, 2)
    metrics.avg_r_per_candle = round(metrics.avg_r_per_candle, 4)
    metrics.avg_candles_held = round(metrics.avg_candles_held, 1)
    metrics.win_rate = round(metrics.win_rate, 2)
    metrics.expectancy = round(metrics.expectancy, 2)
    metrics.profit_factor = round(metrics.profit_factor, 2)
    metrics.mfe_mae_ratio = round(metrics.mfe_mae_ratio, 2)
    
    return metrics


def calculate_session_metrics(
    trades: List[Any],
    decisions: List[Dict]
) -> Dict[str, Any]:
    """
    Calculate metrics broken down by session/killzone.
    
    Args:
        trades: List of trade results
        decisions: List of decision snapshots (for session info)
    
    Returns:
        Dictionary with per-session metrics
    """
    # Build lookup for session info
    session_lookup: Dict[int, Dict[str, Any]] = {}
    for d in decisions:
        idx = d.get("candle_index")
        if idx is not None:
            session_lookup[idx] = {
                "session": d.get("time", {}).get("session"),
                "killzone": d.get("time", {}).get("killzone")
            }
    
    # Group trades by session
    session_data: Dict[str, Dict[str, Any]] = {}
    
    def get_session_entry(key: str) -> Dict[str, Any]:
        if key not in session_data:
            session_data[key] = {
                "trades": [], "wins": 0, "losses": 0, "total_r": 0.0
            }
        return session_data[key]
    
    for trade in trades:
        if hasattr(trade, "candle_index"):
            idx = trade.candle_index
        else:
            idx = trade.get("candle_index", 0)
        
        session_info = session_lookup.get(idx, {})
        session = session_info.get("session", "UNKNOWN")
        killzone = session_info.get("killzone", "UNKNOWN")
        
        key = f"{session}_{killzone}" if killzone else session
        
        outcome = trade.outcome if hasattr(trade, "outcome") else trade.get("outcome")
        actual_r = trade.actual_r if hasattr(trade, "actual_r") else trade.get("actual_r", 0)
        
        entry = get_session_entry(key)
        entry["trades"].append(trade)
        entry["total_r"] += actual_r
        
        if outcome == "WIN":
            entry["wins"] += 1
        elif outcome == "LOSS":
            entry["losses"] += 1
    
    # Calculate per-session stats
    result: Dict[str, Any] = {}
    for session, data in session_data.items():
        trades_list = data["trades"]
        total = len(trades_list)
        wins = data["wins"]
        losses = data["losses"]
        valid = wins + losses
        total_r = data["total_r"]
        
        result[session] = {
            "total_trades": total,
            "wins": wins,
            "losses": losses,
            "win_rate": (wins / valid * 100) if valid > 0 else 0,
            "total_r": round(total_r, 2),
            "avg_r": round(total_r / valid, 2) if valid > 0 else 0
        }
    
    return result


def print_metrics_report(metrics: AggregateMetrics, symbol: str = "EURUSD"):
    """Print formatted metrics report"""
    # Detect asset type for proper labeling
    asset_info = detect_asset_type(symbol)
    asset_type = asset_info["asset_type"]
    unit_name = asset_info["unit"]
    pip_multiplier = asset_info["multiplier"]
    
    print("\n" + "=" * 70)
    print(f"  📐 POINTS & {unit_name.upper()} ANALYSIS ({asset_type.upper()})")
    print("=" * 70)
    
    print(f"\n  📊 TRADE OVERVIEW:")
    print(f"     Total Trades: {metrics.total_trades}")
    print(f"     Avg {unit_name.title()} Captured: {metrics.avg_pips_captured:.2f} {unit_name}/trade")
    print(f"     Total Points Risked: {metrics.total_points_risked:.6f}")
    print(f"     Avg Points Risked: {metrics.avg_points_risked:.6f} ({format_metric_value(metrics.avg_points_risked, asset_info)})")
    print(f"     Max {unit_name.title()} Captured: {format_metric_value(metrics.max_points_captured, asset_info)}")
    
    # Calculate R-adjusted P&L (what you'd make with fixed position sizing)
    r_adjusted_units = metrics.total_r * (metrics.avg_points_risked * pip_multiplier)
    
    print(f"\n  📐 R-MULTIPLE ANALYSIS (Risk-Normalized):")
    print(f"     Total R: {metrics.total_r:.2f}")
    print(f"     Avg R: {metrics.avg_r:.2f}")
    print(f"     Max R: {metrics.max_r:.2f}")
    print(f"     Expectancy: {metrics.expectancy:.2f} R/trade")
    print(f"     Profit Factor: {metrics.profit_factor:.2f}")
    print(f"     R-Adjusted P&L: {r_adjusted_units:.2f} {unit_name} (if equal risk sizing)")
    
    # Explain pips vs R relationship
    print(f"\n  💡 {unit_name.upper()} vs R INTERPRETATION:")
    print(f"     Actual {unit_name} captured: {metrics.total_pips_captured:.2f}")
    print(f"     R-adjusted {unit_name}: {r_adjusted_units:.2f}")
    print(f"     → {unit_name.title()} depend on trade risk size (SL distance)")
    print(f"     → R-multiples normalize for consistent evaluation")
    print(f"     → Use R for system quality, {unit_name} for position sizing")
    
    print(f"\n  📈 EXCURSION ANALYSIS:")
    print(f"     Avg MFE: {metrics.avg_mfe:.2f}R")
    print(f"     Avg MAE: {metrics.avg_mae:.2f}R")
    print(f"     MFE/MAE Ratio: {metrics.mfe_mae_ratio:.2f}")
    
    print(f"\n  ⚡ EFFICIENCY:")
    print(f"     Avg Capture Efficiency: {metrics.avg_capture_efficiency:.1f}%")
    print(f"     Avg R per Candle: {metrics.avg_r_per_candle:.4f}")
    print(f"     Avg Candles Held: {metrics.avg_candles_held:.1f}")
    
    if metrics.by_model:
        print(f"\n  🎯 BY MODEL:")
        # Filter out None keys and sort by model name
        valid_models = {k: v for k, v in metrics.by_model.items() if k is not None}
        for model, data in sorted(valid_models.items()):
            be_str = f" | BE: {data.get('breakevens', 0)}" if data.get('breakevens', 0) > 0 else ""
            print(f"     {model}: {data['win_rate']:.1f}% WR | {data['avg_r']:.2f} Avg R | {data.get('total_pips', 0):.2f} {unit_name}{be_str}")
    
    # Position Sizing Calculator
    print(f"\n  💵 POSITION SIZING CALCULATOR:")
    print(f"     (Based on {metrics.total_r:.2f}R total profit)")
    print(f"     ┌────────────┬────────┬──────────┬─────────────┐")
    print(f"     │  Account   │ Risk % │  Risk $  │   Profit    │")
    print(f"     ├────────────┼────────┼──────────┼─────────────┤")
    
    scenarios = [
        (10000, 1.0),
        (25000, 1.0),
        (50000, 1.0),
        (100000, 0.5),
    ]
    
    for account, risk_pct in scenarios:
        risk_dollars = account * (risk_pct / 100)
        profit = metrics.total_r * risk_dollars
        profit_pct = (profit / account) * 100
        print(f"     │ ${account:>8,} │ {risk_pct:>5.1f}% │ ${risk_dollars:>7,.0f} │ ${profit:>+10,.0f} │")
    
    print(f"     └────────────┴────────┴──────────┴─────────────┘")
    print(f"     Formula: Profit = Total R × Risk $ per trade")

    print("\n" + "=" * 70)


def get_metrics_dict(metrics: AggregateMetrics) -> Dict[str, Any]:
    """Convert AggregateMetrics to dictionary for JSON export"""
    return {
        "total_trades": metrics.total_trades,
        "valid_trades": metrics.valid_trades,
        "wins": metrics.wins,
        "losses": metrics.losses,
        "breakevens": metrics.breakevens,
        "invalid": metrics.invalid,
        "win_rate": metrics.win_rate,
        "total_points_risked": metrics.total_points_risked,
        "total_points_captured": metrics.total_points_captured,
        "total_pips_captured": metrics.total_pips_captured,
        "avg_points_risked": metrics.avg_points_risked,
        "avg_points_captured": metrics.avg_points_captured,
        "avg_pips_captured": metrics.avg_pips_captured,
        "max_points_captured": metrics.max_points_captured,
        "total_r": metrics.total_r,
        "avg_r": metrics.avg_r,
        "max_r": metrics.max_r,
        "expectancy": metrics.expectancy,
        "profit_factor": metrics.profit_factor,
        "avg_mfe": metrics.avg_mfe,
        "avg_mae": metrics.avg_mae,
        "mfe_mae_ratio": metrics.mfe_mae_ratio,
        "avg_capture_efficiency": metrics.avg_capture_efficiency,
        "avg_r_per_candle": metrics.avg_r_per_candle,
        "avg_candles_held": metrics.avg_candles_held,
        "by_model": metrics.by_model
    }
