# type: ignore
"""
Drawdown Chart - Equity Curve & Drawdown Visualization

Plots:
    - Cumulative points/pips equity curve
    - Drawdown from peak (underwater chart)
    - Model-wise breakdown

Usage:
    from visuals.drawdown_chart import generate_drawdown_chart
    generate_drawdown_chart(trade_results, output_dir="analysis_results")
"""

from typing import List, Any, Optional, Tuple
from pathlib import Path
import os

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.ticker import MaxNLocator
    import numpy as np
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    plt = None
    mdates = None
    np = None

from datetime import datetime


def parse_timestamp(ts: str) -> datetime:
    """Parse various timestamp formats"""
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(ts[:len("2024-01-01 00:00:00")], fmt)
        except (ValueError, TypeError):
            continue
    return datetime.now()


def extract_trade_data(trade: Any) -> dict:
    """Extract relevant data from trade object or dict"""
    if hasattr(trade, "entry_price"):
        timestamp = trade.entry_timestamp
        model = trade.model
        direction = trade.direction
        outcome = trade.outcome
        entry_price = trade.entry_price
        stop_loss = trade.stop_loss
        exit_price = trade.exit_price
        actual_r = trade.actual_r
    else:
        timestamp = trade.get("entry_timestamp", trade.get("timestamp", ""))
        model = trade.get("model", "Unknown")
        direction = trade.get("direction", "bullish")
        outcome = trade.get("outcome", "UNKNOWN")
        entry_price = trade.get("entry_price", 0)
        stop_loss = trade.get("stop_loss", trade.get("sl", 0))
        exit_price = trade.get("exit_price", entry_price)
        actual_r = trade.get("actual_r", 0)
    
    # Calculate points
    points_risked = abs(entry_price - stop_loss)
    if direction == "bullish":
        points_captured = exit_price - entry_price
    else:
        points_captured = entry_price - exit_price
    
    return {
        "timestamp": timestamp,
        "model": model,
        "outcome": outcome,
        "points_risked": points_risked,
        "points_captured": points_captured,
        "actual_r": actual_r
    }


def calculate_equity_curve(trades: List[Any]) -> Tuple[List[datetime], List[float], List[float], List[float]]:
    """
    Calculate cumulative equity curve and drawdown.
    
    Returns:
        (timestamps, cumulative_points, drawdown_points, drawdown_pct)
    """
    if not trades:
        return [], [], [], []
    
    # Extract and sort by timestamp
    trade_data = []
    for t in trades:
        data = extract_trade_data(t)
        if data["outcome"] in ["WIN", "LOSS"]:  # Only valid trades
            trade_data.append(data)
    
    if not trade_data:
        return [], [], [], []
    
    # Sort by timestamp
    trade_data.sort(key=lambda x: str(x["timestamp"]))
    
    timestamps = []
    cumulative_points = []
    drawdown_points = []
    drawdown_pct = []
    
    running_total = 0.0
    peak = 0.0
    
    for td in trade_data:
        running_total += td["points_captured"]
        timestamps.append(parse_timestamp(str(td["timestamp"])))
        cumulative_points.append(running_total)
        
        # Update peak
        if running_total > peak:
            peak = running_total
        
        # Calculate drawdown
        dd_pts = running_total - peak  # Will be <= 0
        dd_pct = (dd_pts / peak * 100) if peak > 0 else 0
        
        drawdown_points.append(dd_pts)
        drawdown_pct.append(dd_pct)
    
    return timestamps, cumulative_points, drawdown_points, drawdown_pct


def calculate_r_curve(trades: List[Any]) -> Tuple[List[datetime], List[float], List[float]]:
    """
    Calculate cumulative R-multiple curve and drawdown.
    
    Returns:
        (timestamps, cumulative_r, drawdown_r)
    """
    if not trades:
        return [], [], []
    
    trade_data = []
    for t in trades:
        data = extract_trade_data(t)
        if data["outcome"] in ["WIN", "LOSS"]:
            trade_data.append(data)
    
    if not trade_data:
        return [], [], []
    
    trade_data.sort(key=lambda x: str(x["timestamp"]))
    
    timestamps = []
    cumulative_r = []
    drawdown_r = []
    
    running_r = 0.0
    peak_r = 0.0
    
    for td in trade_data:
        if td["outcome"] == "WIN":
            running_r += td["actual_r"]
        else:
            running_r -= 1.0  # Loss = -1R
        
        timestamps.append(parse_timestamp(str(td["timestamp"])))
        cumulative_r.append(running_r)
        
        if running_r > peak_r:
            peak_r = running_r
        
        drawdown_r.append(running_r - peak_r)
    
    return timestamps, cumulative_r, drawdown_r


def generate_clean_equity_curve(
    trades: List[Any],
    output_dir: str = "analysis_results",
    show: bool = False
) -> Optional[str]:
    """
    Generate clean R-based equity curve with drawdown overlay.
    
    Args:
        trades: List of TradeResult objects
        output_dir: Directory for output
        show: Whether to display the chart
    
    Returns:
        Path to saved chart or None
    """
    if not HAS_MATPLOTLIB:
        print("  ⚠️  matplotlib not installed. Cannot generate equity curve.")
        return None
    
    if not trades:
        print("  ⚠️  No trades to chart")
        return None
    
    # Calculate R-based equity curve
    _, cum_r, dd_r = calculate_r_curve(trades)
    
    if not cum_r:
        print("  ⚠️  No valid trades for equity curve")
        return None
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Create clean figure - ONE LINE, ONE SCALE, ONE DD OVERLAY
    fig, ax = plt.subplots(figsize=(14, 6))
    
    trade_numbers = list(range(1, len(cum_r) + 1))
    
    # Plot equity curve (R-based)
    ax.plot(trade_numbers, cum_r, label="Equity (R)", linewidth=2, color='blue')
    
    # Fill drawdown area (red, below zero line)
    ax.fill_between(trade_numbers, dd_r, 0,
                    color="red", alpha=0.25, label="Drawdown")
    
    # Zero line
    ax.axhline(0, linestyle="--", alpha=0.4, color='gray')
    
    # Labels and title
    ax.legend(loc='upper left')
    ax.set_title("NOX Engine – Equity Curve (R-Multiple)", fontweight='bold')
    ax.set_ylabel("R")
    ax.set_xlabel("Trade #")
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    
    # Add final R value annotation
    final_r = cum_r[-1]
    color = 'green' if final_r >= 0 else 'red'
    ax.annotate(f'{final_r:+.2f}R', 
                xy=(trade_numbers[-1], final_r),
                xytext=(10, 0), textcoords='offset points',
                fontsize=12, color=color, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))
    
    plt.tight_layout()
    
    # Save
    output_path = os.path.join(output_dir, "equity_curve_clean.png")
    plt.savefig(output_path, dpi=150, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    
    if show:
        plt.show()
    else:
        plt.close()
    
    print(f"  ✅ Saved clean equity curve: {output_path}")
    return output_path


def generate_drawdown_chart(
    trades: List[Any],
    output_dir: str = "analysis_results",
    show: bool = False
) -> Optional[str]:
    """
    Generate equity curve and drawdown chart.
    
    Args:
        trades: List of TradeResult objects
        output_dir: Directory for output
        show: Whether to display the chart
    
    Returns:
        Path to saved chart or None
    """
    if not HAS_MATPLOTLIB:
        print("  ⚠️  matplotlib not installed. Cannot generate drawdown chart.")
        return None
    
    if not trades:
        print("  ⚠️  No trades to chart")
        return None
    
    # Calculate curves
    timestamps, cum_points, dd_points, dd_pct = calculate_equity_curve(trades)
    _, cum_r, dd_r = calculate_r_curve(trades)
    
    if not timestamps:
        print("  ⚠️  No valid trades for drawdown chart")
        return None
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Create figure with 2x2 subplots - ALL EQUITY CURVES
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("NOX Engine - Equity Curve Analysis", fontsize=14, fontweight='bold')
    
    trade_numbers = list(range(1, len(timestamps) + 1))
    
    # Calculate win/loss colors for scatter
    win_colors = []
    for i, pt in enumerate(cum_points):
        prev = cum_points[i-1] if i > 0 else 0
        win_colors.append('green' if pt > prev else 'red')
    
    # ===== Top Left: Points Equity Curve =====
    ax1 = axes[0, 0]
    ax1.fill_between(trade_numbers, 0, cum_points, alpha=0.3, color='blue')
    ax1.plot(trade_numbers, cum_points, 'b-', linewidth=2, label='Cumulative Points')
    ax1.scatter(trade_numbers, cum_points, c=win_colors, s=30, zorder=5, edgecolors='white', linewidth=0.5)
    ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax1.set_title("Points Equity Curve")
    ax1.set_xlabel("Trade #")
    ax1.set_ylabel("Points")
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)
    ax1.xaxis.set_major_locator(MaxNLocator(integer=True))
    
    # Add final value annotation
    final_pts = cum_points[-1]
    color = 'green' if final_pts >= 0 else 'red'
    ax1.annotate(f'{final_pts:+.2f} pts', 
                 xy=(trade_numbers[-1], final_pts),
                 xytext=(10, 0), textcoords='offset points',
                 fontsize=10, color=color, fontweight='bold')
    
    # ===== Top Right: R-Multiple Equity Curve =====
    ax2 = axes[0, 1]
    
    # Calculate R win/loss colors
    r_colors = []
    for i, r in enumerate(cum_r):
        prev = cum_r[i-1] if i > 0 else 0
        r_colors.append('green' if r > prev else 'red')
    
    ax2.fill_between(trade_numbers, 0, cum_r, alpha=0.3, color='green')
    ax2.plot(trade_numbers, cum_r, 'g-', linewidth=2, label='Cumulative R')
    ax2.scatter(trade_numbers, cum_r, c=r_colors, s=30, zorder=5, edgecolors='white', linewidth=0.5)
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax2.set_title("R-Multiple Equity Curve")
    ax2.set_xlabel("Trade #")
    ax2.set_ylabel("R-Multiple")
    ax2.legend(loc='upper left')
    ax2.grid(True, alpha=0.3)
    ax2.xaxis.set_major_locator(MaxNLocator(integer=True))
    
    # Add final value annotation
    final_r = cum_r[-1]
    color = 'green' if final_r >= 0 else 'red'
    ax2.annotate(f'{final_r:+.2f}R', 
                 xy=(trade_numbers[-1], final_r),
                 xytext=(10, 0), textcoords='offset points',
                 fontsize=10, color=color, fontweight='bold')
    
    # ===== Bottom Left: Points Equity with High Water Mark =====
    ax3 = axes[1, 0]
    
    # Calculate high water mark
    hwm_points = []
    peak = 0.0
    for pt in cum_points:
        if pt > peak:
            peak = pt
        hwm_points.append(peak)
    
    ax3.fill_between(trade_numbers, 0, cum_points, alpha=0.3, color='blue')
    ax3.plot(trade_numbers, cum_points, 'b-', linewidth=2, label='Equity')
    ax3.plot(trade_numbers, hwm_points, 'b--', linewidth=1.5, alpha=0.7, label='High Water Mark')
    ax3.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax3.set_title("Points Equity with High Water Mark")
    ax3.set_xlabel("Trade #")
    ax3.set_ylabel("Points")
    ax3.legend(loc='upper left')
    ax3.grid(True, alpha=0.3)
    ax3.xaxis.set_major_locator(MaxNLocator(integer=True))
    
    # Annotate max drawdown point
    max_dd_pts = min(dd_points)
    max_dd_idx = dd_points.index(max_dd_pts)
    if max_dd_pts < 0:
        ax3.annotate(f'Max DD: {max_dd_pts:.2f} pts', 
                     xy=(trade_numbers[max_dd_idx], cum_points[max_dd_idx]),
                     xytext=(0, -25), textcoords='offset points',
                     fontsize=9, color='darkred', fontweight='bold',
                     arrowprops=dict(arrowstyle='->', color='darkred', lw=1))
    
    # ===== Bottom Right: R Equity with High Water Mark =====
    ax4 = axes[1, 1]
    
    # Calculate R high water mark
    hwm_r = []
    peak_r = 0.0
    for r in cum_r:
        if r > peak_r:
            peak_r = r
        hwm_r.append(peak_r)
    
    ax4.fill_between(trade_numbers, 0, cum_r, alpha=0.3, color='green')
    ax4.plot(trade_numbers, cum_r, 'g-', linewidth=2, label='Equity')
    ax4.plot(trade_numbers, hwm_r, 'g--', linewidth=1.5, alpha=0.7, label='High Water Mark')
    ax4.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax4.set_title("R-Multiple Equity with High Water Mark")
    ax4.set_xlabel("Trade #")
    ax4.set_ylabel("R-Multiple")
    ax4.legend(loc='upper left')
    ax4.grid(True, alpha=0.3)
    ax4.xaxis.set_major_locator(MaxNLocator(integer=True))
    
    # Annotate max drawdown point
    max_dd_r = min(dd_r)
    max_dd_r_idx = dd_r.index(max_dd_r)
    if max_dd_r < 0:
        ax4.annotate(f'Max DD: {max_dd_r:.2f}R', 
                     xy=(trade_numbers[max_dd_r_idx], cum_r[max_dd_r_idx]),
                     xytext=(0, -25), textcoords='offset points',
                     fontsize=9, color='darkgreen', fontweight='bold',
                     arrowprops=dict(arrowstyle='->', color='darkgreen', lw=1))
    
    # Add summary stats box
    stats_text = (
        f"Total Trades: {len(timestamps)}\n"
        f"Final Points: {final_pts:+.2f}\n"
        f"Final R: {final_r:+.2f}\n"
        f"Max DD (Pts): {max_dd_pts:.2f}\n"
        f"Max DD (R): {max_dd_r:.2f}"
    )
    fig.text(0.02, 0.02, stats_text, fontsize=9, 
             verticalalignment='bottom', fontfamily='monospace',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout(rect=[0, 0.08, 1, 0.96])
    
    # Save
    output_path = os.path.join(output_dir, "equity_curve.png")
    plt.savefig(output_path, dpi=150, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    
    if show:
        plt.show()
    else:
        plt.close()
    
    print(f"  ✅ Saved: {output_path}")
    return output_path


def generate_model_drawdown_chart(
    trades: List[Any],
    output_dir: str = "analysis_results",
    show: bool = False
) -> Optional[str]:
    """
    Generate per-model equity curves comparison.
    
    Args:
        trades: List of TradeResult objects
        output_dir: Directory for output
        show: Whether to display the chart
    
    Returns:
        Path to saved chart or None
    """
    if not HAS_MATPLOTLIB:
        print("  ⚠️  matplotlib not installed.")
        return None
    
    if not trades:
        return None
    
    # Group trades by model
    model_trades: dict = {}
    for t in trades:
        data = extract_trade_data(t)
        if data["outcome"] in ["WIN", "LOSS"]:
            model = data["model"]
            if model not in model_trades:
                model_trades[model] = []
            model_trades[model].append(data)
    
    if not model_trades:
        return None
    
    # Sort each model's trades by timestamp
    for model in model_trades:
        model_trades[model].sort(key=lambda x: str(x["timestamp"]))
    
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Create figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("NOX Engine - Model Comparison (Equity Curves)", fontsize=14, fontweight='bold')
    
    colors = plt.cm.tab10.colors  # type: ignore
    
    # ===== Left: Points by Model =====
    for i, (model, tds) in enumerate(model_trades.items()):
        cum_pts = []
        running = 0.0
        for td in tds:
            running += td["points_captured"]
            cum_pts.append(running)
        
        trade_nums = list(range(1, len(cum_pts) + 1))
        color = colors[i % len(colors)]
        ax1.plot(trade_nums, cum_pts, '-', linewidth=2, 
                 color=color, label=f'{model} ({cum_pts[-1]:+.1f} pts)')
    
    ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax1.set_title("Cumulative Points by Model")
    ax1.set_xlabel("Trade # (per model)")
    ax1.set_ylabel("Points")
    ax1.legend(loc='best', fontsize=8)
    ax1.grid(True, alpha=0.3)
    ax1.xaxis.set_major_locator(MaxNLocator(integer=True))
    
    # ===== Right: R-Multiple by Model =====
    for i, (model, tds) in enumerate(model_trades.items()):
        cum_r = []
        running = 0.0
        for td in tds:
            if td["outcome"] == "WIN":
                running += td["actual_r"]
            else:
                running -= 1.0
            cum_r.append(running)
        
        trade_nums = list(range(1, len(cum_r) + 1))
        color = colors[i % len(colors)]
        ax2.plot(trade_nums, cum_r, '-', linewidth=2,
                 color=color, label=f'{model} ({cum_r[-1]:+.1f}R)')
    
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax2.set_title("Cumulative R-Multiple by Model")
    ax2.set_xlabel("Trade # (per model)")
    ax2.set_ylabel("R-Multiple")
    ax2.legend(loc='best', fontsize=8)
    ax2.grid(True, alpha=0.3)
    ax2.xaxis.set_major_locator(MaxNLocator(integer=True))
    
    plt.tight_layout()
    
    # Save
    output_path = os.path.join(output_dir, "model_equity_comparison.png")
    plt.savefig(output_path, dpi=150, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    
    if show:
        plt.show()
    else:
        plt.close()
    
    print(f"  ✅ Saved: {output_path}")
    return output_path
