# pyright: reportMissingImports=false, reportGeneralTypeIssues=false, reportOptionalMemberAccess=false, reportOptionalCall=false, reportAttributeAccessIssue=false
# type: ignore
"""
3D Trade Evolution Visualization

Creates 3D visualizations showing:
    - X-axis: Time (candles)
    - Y-axis: Price
    - Z-axis: R-multiple progression

This reveals:
    - How R builds over time
    - Where trades stall
    - Which models explode fast vs slow grind

Usage:
    from visuals.trade_3d import plot_trade_3d, plot_r_progression_3d
    plot_trade_3d(candles, trade, r_history)
"""

import numpy as np  # type: ignore
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Try to import matplotlib 3D
try:
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    import matplotlib.cm as cm
    PLT_3D_AVAILABLE = True
except ImportError:
    PLT_3D_AVAILABLE = False


def _check_3d_dependencies():
    """Check if 3D visualization is available"""
    if not PLT_3D_AVAILABLE:
        print("⚠️  matplotlib with 3D support not available. Run: pip install matplotlib")
        return False
    return True


@dataclass
class TradeEvolution:
    """Stores trade evolution data for 3D plotting"""
    time_axis: List[int]      # Candle index from entry
    price_path: List[float]   # Close price at each candle
    r_progression: List[float]  # R-multiple at each point
    entry_price: float
    stop_loss: float
    direction: str
    outcome: str
    model: str


def calculate_r_progression(
    candles: List[Dict],
    entry_idx: int,
    entry_price: float,
    stop_loss: float,
    direction: str,
    max_candles: int = 50
) -> TradeEvolution:
    """
    Calculate R-multiple progression for a trade.
    
    Args:
        candles: Full candle list
        entry_idx: Entry candle index
        entry_price: Entry price
        stop_loss: Stop loss price
        direction: "bullish" or "bearish"
        max_candles: Maximum candles to track
    
    Returns:
        TradeEvolution object with progression data
    """
    risk = abs(entry_price - stop_loss)
    
    time_axis = []
    price_path = []
    r_progression = []
    
    end_idx = min(entry_idx + max_candles, len(candles))
    
    for i, candle_idx in enumerate(range(entry_idx, end_idx)):
        candle = candles[candle_idx]
        close = candle["close"]
        high = candle["high"]
        low = candle["low"]
        
        # Calculate current R based on best price (MFE so far)
        if direction == "bullish":
            current_r = (high - entry_price) / risk if risk > 0 else 0
        else:
            current_r = (entry_price - low) / risk if risk > 0 else 0
        
        time_axis.append(i)
        price_path.append(close)
        r_progression.append(max(0, current_r))
        
        # Check if SL hit
        if direction == "bullish" and low <= stop_loss:
            break
        elif direction == "bearish" and high >= stop_loss:
            break
    
    return TradeEvolution(
        time_axis=time_axis,
        price_path=price_path,
        r_progression=r_progression,
        entry_price=entry_price,
        stop_loss=stop_loss,
        direction=direction,
        outcome="",  # Will be set by caller
        model=""     # Will be set by caller
    )


def plot_trade_3d(
    candles: List[Dict],
    trade: Dict[str, Any],
    r_history: Optional[List[float]] = None,
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (12, 9)
) -> Optional[str]:
    """
    Plot single trade in 3D space.
    
    Args:
        candles: List of OHLC candles
        trade: Trade result dictionary
        r_history: Pre-calculated R history (optional)
        save_path: Path to save image
        show: Whether to display plot
        figsize: Figure size
    
    Returns:
        Save path if saved
    """
    if not _check_3d_dependencies():
        return None
    
    # Extract trade info
    entry_idx = trade.get("candle_index", trade.get("entry_idx", 0))
    entry_price = trade.get("entry_price", 0)
    sl_price = trade.get("stop_loss", trade.get("sl", 0))
    direction = trade.get("direction", "bullish")
    outcome = trade.get("outcome", "UNKNOWN")
    model = trade.get("model", "Unknown")
    max_r = trade.get("max_r", 0)
    
    # Calculate R progression if not provided
    if r_history is None:
        evolution = calculate_r_progression(
            candles, entry_idx, entry_price, sl_price, direction
        )
        time_axis = evolution.time_axis
        price_path = evolution.price_path
        r_progression = evolution.r_progression
    else:
        time_axis = list(range(len(r_history)))
        price_path = [candles[min(entry_idx + i, len(candles)-1)]["close"] 
                     for i in range(len(r_history))]
        r_progression = r_history
    
    # Create 3D plot
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='3d')
    
    # Color based on outcome
    if outcome == "WIN":
        color = '#00C853'
        alpha = 0.9
    elif outcome == "LOSS":
        color = '#FF1744'
        alpha = 0.9
    else:
        color = '#FFC107'
        alpha = 0.7
    
    # Plot main trade path
    ax.plot(time_axis, price_path, r_progression, 
            color=color, linewidth=3, label=f'{model} ({outcome})')
    
    # Add markers at key points
    # Entry point
    ax.scatter([0], [price_path[0]], [0], color='blue', s=100, marker='o', label='Entry')
    
    # Max R point
    if r_progression:
        max_r_idx = r_progression.index(max(r_progression))
        ax.scatter([max_r_idx], [price_path[max_r_idx]], [max(r_progression)], 
                  color='gold', s=150, marker='*', label=f'Max R: {max(r_progression):.2f}')
    
    # Exit point
    ax.scatter([time_axis[-1]], [price_path[-1]], [r_progression[-1]], 
              color=color, s=100, marker='x', label='Exit')
    
    # Add reference planes
    # Entry price plane (transparent)
    time_range = np.array(time_axis)
    r_range = np.linspace(0, max(r_progression) + 0.5, 10)
    T, R = np.meshgrid(time_range[::5], r_range)
    entry_plane = np.full_like(T, entry_price, dtype=float)
    ax.plot_surface(T, entry_plane, R, alpha=0.1, color='blue')
    
    # R=2 plane (target)
    if max(r_progression) >= 1.5:
        r2_plane = np.full_like(T, 2.0, dtype=float)
        P = np.linspace(min(price_path), max(price_path), T.shape[0])
        T2, P2 = np.meshgrid(time_range[::5], P)
        ax.plot_surface(T2, P2, r2_plane, alpha=0.1, color='green')
    
    # Labels and title
    ax.set_xlabel('Time (Candles)', fontsize=10)
    ax.set_ylabel('Price', fontsize=10)
    ax.set_zlabel('R Multiple', fontsize=10)
    
    ax.set_title(
        f'3D Trade Evolution | {model}\n'
        f'{direction.upper()} | {outcome} | Max R: {max_r:.2f}',
        fontsize=12
    )
    
    ax.legend(loc='upper left')
    
    # Improve viewing angle
    ax.view_init(elev=25, azim=45)
    
    # Save if path provided
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📸 3D chart saved: {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path


def plot_r_progression_3d(
    trades: List[Dict],
    candles: List[Dict],
    max_trades: int = 10,
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (14, 10)
) -> Optional[str]:
    """
    Plot multiple trades' R progression in 3D space.
    
    Each trade is a separate line, colored by outcome.
    Reveals patterns in how different trades evolve.
    
    Args:
        trades: List of trade results
        candles: Full candle data
        max_trades: Maximum trades to display
        save_path: Save path
        show: Display flag
        figsize: Figure size
    
    Returns:
        Save path if saved
    """
    if not _check_3d_dependencies():
        return None
    
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='3d')
    
    colors = {
        "WIN": '#00C853',
        "LOSS": '#FF1744',
        "INVALID": '#FFC107'
    }
    
    win_lines = []
    loss_lines = []
    
    for i, trade in enumerate(trades[:max_trades]):
        entry_idx = trade.get("candle_index", 0)
        entry_price = trade.get("entry_price", 0)
        sl_price = trade.get("stop_loss", 0)
        direction = trade.get("direction", "bullish")
        outcome = trade.get("outcome", "UNKNOWN")
        
        if entry_idx >= len(candles):
            continue
        
        # Calculate evolution
        evolution = calculate_r_progression(
            candles, entry_idx, entry_price, sl_price, direction, max_candles=40
        )
        
        color = colors.get(outcome, '#9E9E9E')
        alpha = 0.8 if outcome == "WIN" else 0.5
        
        line, = ax.plot(
            evolution.time_axis,
            evolution.price_path,
            evolution.r_progression,
            color=color,
            alpha=alpha,
            linewidth=2 if outcome == "WIN" else 1
        )
        
        if outcome == "WIN":
            win_lines.append(line)
        else:
            loss_lines.append(line)
    
    # Add legend
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], color='#00C853', linewidth=2, label='WIN'),
        Line2D([0], [0], color='#FF1744', linewidth=1, label='LOSS'),
        Line2D([0], [0], color='#FFC107', linewidth=1, label='INVALID')
    ]
    ax.legend(handles=legend_elements, loc='upper left')
    
    ax.set_xlabel('Time (Candles from Entry)')
    ax.set_ylabel('Price')
    ax.set_zlabel('R Multiple')
    ax.set_title(f'R Progression Comparison ({len(trades[:max_trades])} Trades)')
    
    ax.view_init(elev=20, azim=45)
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📸 R progression 3D saved: {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path


def plot_model_comparison_3d(
    trades: List[Dict],
    candles: List[Dict],
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (14, 10)
) -> Optional[str]:
    """
    Compare R evolution patterns by model in 3D.
    
    Shows average R progression trajectory per model.
    Reveals which models deliver faster R accumulation.
    
    Args:
        trades: List of trade results
        candles: Full candle data
        save_path: Save path
        show: Display flag
        figsize: Figure size
    
    Returns:
        Save path if saved
    """
    if not _check_3d_dependencies():
        return None
    
    # Group by model
    model_evolutions = {}
    
    for trade in trades:
        model = trade.get("model", "Unknown")
        if model == "Unknown" or trade.get("outcome") == "INVALID":
            continue
        
        entry_idx = trade.get("candle_index", 0)
        entry_price = trade.get("entry_price", 0)
        sl_price = trade.get("stop_loss", 0)
        direction = trade.get("direction", "bullish")
        
        if entry_idx >= len(candles):
            continue
        
        evolution = calculate_r_progression(
            candles, entry_idx, entry_price, sl_price, direction, max_candles=30
        )
        
        if model not in model_evolutions:
            model_evolutions[model] = []
        
        # Normalize price to percentage from entry
        normalized_price = [(p / entry_price - 1) * 100 for p in evolution.price_path]
        model_evolutions[model].append({
            "time": evolution.time_axis,
            "price_pct": normalized_price,
            "r": evolution.r_progression,
            "outcome": trade.get("outcome")
        })
    
    if not model_evolutions:
        print("⚠️  No valid trades to compare")
        return None
    
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='3d')
    
    # Define colors for each model
    model_colors = plt.cm.Set1(np.linspace(0, 1, len(model_evolutions)))
    
    for idx, (model, evolutions) in enumerate(model_evolutions.items()):
        color = model_colors[idx]
        
        # Calculate average trajectory
        max_len = max(len(e["time"]) for e in evolutions)
        avg_r = []
        avg_price = []
        
        for t in range(max_len):
            r_vals = [e["r"][t] for e in evolutions if t < len(e["r"])]
            p_vals = [e["price_pct"][t] for e in evolutions if t < len(e["price_pct"])]
            
            if r_vals:
                avg_r.append(np.mean(r_vals))
                avg_price.append(np.mean(p_vals))
        
        time_axis = list(range(len(avg_r)))
        
        # Plot average trajectory
        ax.plot(time_axis, avg_price, avg_r, 
               color=color, linewidth=3, label=f'{model} (n={len(evolutions)})')
        
        # Plot individual trades as thin lines
        for e in evolutions:
            alpha = 0.3 if e["outcome"] == "WIN" else 0.15
            ax.plot(e["time"], e["price_pct"], e["r"], 
                   color=color, alpha=alpha, linewidth=0.5)
    
    ax.set_xlabel('Time (Candles)')
    ax.set_ylabel('Price Change (%)')
    ax.set_zlabel('R Multiple')
    ax.set_title('Model R Evolution Comparison\n(Bold = Average, Thin = Individual)')
    
    ax.legend(loc='upper left')
    ax.view_init(elev=25, azim=135)
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📸 Model comparison 3D saved: {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path


def plot_trade_surface(
    trades: List[Dict],
    candles: List[Dict],
    metric: str = "r",  # "r" or "price"
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (14, 10)
) -> Optional[str]:
    """
    Create a surface plot showing trade performance across time.
    
    Args:
        trades: List of trade results
        candles: Candle data
        metric: "r" for R-multiple surface, "price" for price surface
        save_path: Save path
        show: Display flag
        figsize: Figure size
    
    Returns:
        Save path if saved
    """
    if not _check_3d_dependencies():
        return None
    
    # Build surface data
    max_candles = 30
    surface_data = []
    
    for i, trade in enumerate(trades[:50]):  # Limit to 50 trades
        entry_idx = trade.get("candle_index", 0)
        entry_price = trade.get("entry_price", 0)
        sl_price = trade.get("stop_loss", 0)
        direction = trade.get("direction", "bullish")
        
        if entry_idx >= len(candles) or entry_price == 0:
            continue
        
        evolution = calculate_r_progression(
            candles, entry_idx, entry_price, sl_price, direction, max_candles
        )
        
        # Pad to consistent length
        r_vals = evolution.r_progression + [evolution.r_progression[-1]] * (max_candles - len(evolution.r_progression))
        surface_data.append(r_vals[:max_candles])
    
    if len(surface_data) < 3:
        print("⚠️  Need at least 3 trades for surface plot")
        return None
    
    # Create meshgrid
    X = np.arange(max_candles)  # Time
    Y = np.arange(len(surface_data))  # Trade index
    X, Y = np.meshgrid(X, Y)
    Z = np.array(surface_data)
    
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='3d')
    
    # Create surface
    surf = ax.plot_surface(X, Y, Z, cmap='RdYlGn', 
                          linewidth=0, antialiased=True, alpha=0.8)
    
    ax.set_xlabel('Time (Candles from Entry)')
    ax.set_ylabel('Trade #')
    ax.set_zlabel('R Multiple')
    ax.set_title('Trade Performance Surface\n(Green = High R, Red = Low R)')
    
    fig.colorbar(surf, shrink=0.5, aspect=10, label='R Multiple')
    
    ax.view_init(elev=30, azim=45)
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📸 Trade surface saved: {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path
