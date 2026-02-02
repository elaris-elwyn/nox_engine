# pyright: reportMissingImports=false, reportGeneralTypeIssues=false, reportOptionalMemberAccess=false, reportOptionalCall=false, reportAttributeAccessIssue=false
# type: ignore
"""
TradingView-Style Replay Chart Visualization

Creates candlestick charts with:
    - Entry marker
    - Stop Loss line (red)
    - Take Profit line (green)
    - Trailing SL movement
    - Outcome color-coding (WIN=green, LOSS=red, BE=yellow)
    
Usage:
    from visuals.replay_chart import plot_trade_replay
    plot_trade_replay(candles_df, trade_result, save_path="trade_001.png")
"""

import pandas as pd  # type: ignore
import numpy as np  # type: ignore
from typing import Dict, List, Optional, Any
from datetime import datetime
import warnings
from matplotlib.lines import Line2D  # type: ignore

# Try to import visualization libraries
try:
    import mplfinance as mpf  # type: ignore
    MPF_AVAILABLE = True
except ImportError:
    mpf = None  # type: ignore
    MPF_AVAILABLE = False

try:
    import matplotlib.pyplot as plt  # type: ignore
    import matplotlib.patches as mpatches  # type: ignore
    from matplotlib.lines import Line2D  # type: ignore
    PLT_AVAILABLE = True
except ImportError:
    plt = None  # type: ignore
    mpatches = None  # type: ignore
    Line2D = None  # type: ignore
    PLT_AVAILABLE = False


def _check_dependencies():
    """Check if required visualization libraries are available"""
    if not MPF_AVAILABLE:
        print("⚠️  mplfinance not installed. Run: pip install mplfinance")
        return False
    if not PLT_AVAILABLE:
        print("⚠️  matplotlib not installed. Run: pip install matplotlib")
        return False
    return True


def _prepare_dataframe(candles: List[Dict], start_idx: int, num_candles: int = 50) -> pd.DataFrame:
    """
    Prepare DataFrame for mplfinance plotting.
    
    Args:
        candles: List of candle dictionaries
        start_idx: Index to start from
        num_candles: Number of candles to include
    
    Returns:
        DataFrame ready for mplfinance
    """
    end_idx = min(start_idx + num_candles, len(candles))
    slice_candles = candles[max(0, start_idx - 5):end_idx]  # Include 5 before entry
    
    df = pd.DataFrame(slice_candles)
    
    # Handle timestamp
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp")
    
    # Rename for mplfinance
    df = df.rename(columns={
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close",
        "volume": "Volume"
    })
    
    # Ensure required columns exist
    for col in ["Open", "High", "Low", "Close"]:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")
    
    return df


def plot_trade_replay(
    candles: List[Dict],
    trade: Dict[str, Any],
    candles_after: int = 40,
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (14, 8)
) -> Optional[str]:
    """
    Plot a single trade with TradingView-style visualization.
    
    Args:
        candles: List of OHLC candle dictionaries
        trade: Trade result dictionary with entry, SL, TP, outcome
        candles_after: Number of candles to show after entry
        save_path: Path to save image (None = don't save)
        show: Whether to display the plot
        figsize: Figure size tuple
    
    Returns:
        Save path if saved, None otherwise
    """
    if not _check_dependencies():
        return None
    
    # Extract trade info
    entry_idx = trade.get("candle_index", trade.get("entry_idx", 0))
    entry_price = trade.get("entry_price", 0)
    sl_price = trade.get("stop_loss", trade.get("sl", 0))
    direction = trade.get("direction", "bullish")
    outcome = trade.get("outcome", "UNKNOWN")
    model = trade.get("model", "Unknown")
    max_r = trade.get("max_r", 0)
    actual_r = trade.get("actual_r", 0)
    exit_price = trade.get("exit_price", entry_price)
    
    # Calculate TP based on minimum 2R
    risk = abs(entry_price - sl_price)
    if direction == "bullish":
        tp_price = entry_price + (2 * risk)
    else:
        tp_price = entry_price - (2 * risk)
    
    # Prepare dataframe
    df = _prepare_dataframe(candles, entry_idx, candles_after + 10)
    
    if df.empty:
        print("⚠️  No data to plot")
        return None
    
    # Create horizontal lines for entry, SL, TP
    entry_line = [entry_price] * len(df)
    sl_line = [sl_price] * len(df)
    tp_line = [tp_price] * len(df)
    
    # Color based on outcome
    outcome_colors = {
        "WIN": "#00C853",      # Green
        "LOSS": "#FF1744",     # Red
        "INVALID": "#FFC107",  # Yellow
        "BE": "#2196F3"        # Blue (breakeven)
    }
    outcome_color = outcome_colors.get(outcome, "#9E9E9E")
    
    # Create addplots
    addplots = [
        mpf.make_addplot(entry_line, color='#2196F3', linestyle='--', width=1.5, label='Entry'),
        mpf.make_addplot(sl_line, color='#FF1744', linestyle='-', width=2, label='Stop Loss'),
        mpf.make_addplot(tp_line, color='#00C853', linestyle='-', width=2, label='Take Profit'),
    ]
    
    # Create marker at entry candle (approximately 5 candles in)
    entry_markers = [np.nan] * len(df)
    if len(entry_markers) > 5:
        marker_price = df.iloc[5]["Low"] * 0.998 if direction == "bullish" else df.iloc[5]["High"] * 1.002
        entry_markers[5] = marker_price
    
    addplots.append(
        mpf.make_addplot(entry_markers, type='scatter', markersize=200, 
                        marker='^' if direction == "bullish" else 'v',
                        color=outcome_color)
    )
    
    # Title with trade info
    title = (
        f"{model} | {direction.upper()} | {outcome}\n"
        f"Entry: {entry_price:.2f} | SL: {sl_price:.2f} | Risk: {risk:.2f} pts\n"
        f"Max R: {max_r:.2f} | Actual R: {actual_r:.2f}"
    )
    
    # Custom style
    mc = mpf.make_marketcolors(
        up='#00C853', down='#FF1744',
        edge='inherit',
        wick={'up': '#00C853', 'down': '#FF1744'},
        volume='in'
    )
    style = mpf.make_mpf_style(
        marketcolors=mc,
        gridstyle='-',
        gridcolor='#E0E0E0',
        figcolor='white',
        facecolor='white'
    )
    
    # Plot
    fig, axes = mpf.plot(
        df,
        type='candle',
        style=style,
        addplot=addplots,
        title=title,
        ylabel='',
        figsize=figsize,
        returnfig=True,
        tight_layout=True
    )
    
    # Move price axis to right side
    axes[0].yaxis.set_label_position('right')
    axes[0].yaxis.tick_right()
    axes[0].set_ylabel('Price', fontsize=10)
    
    # Add legend manually
    legend_elements = [
        Line2D([0], [0], color='#2196F3', linestyle='--', label=f'Entry: {entry_price:.2f}'),
        Line2D([0], [0], color='#FF1744', linestyle='-', linewidth=2, label=f'Stop Loss: {sl_price:.2f}'),
        Line2D([0], [0], color='#00C853', linestyle='-', linewidth=2, label=f'TP (2R): {tp_price:.2f}'),
        mpatches.Patch(color=outcome_color, label=f'Outcome: {outcome}')
    ]
    axes[0].legend(handles=legend_elements, loc='upper left', fontsize=9)
    
    # Save if path provided
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📸 Chart saved: {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path


def plot_multiple_trades(
    candles: List[Dict],
    trades: List[Dict],
    max_trades: int = 10,
    save_dir: Optional[str] = None,
    show: bool = False
) -> List[str]:
    """
    Plot multiple trades and save to files.
    
    Args:
        candles: List of OHLC candle dictionaries
        trades: List of trade result dictionaries
        max_trades: Maximum number of trades to plot
        save_dir: Directory to save images
        show: Whether to display plots
    
    Returns:
        List of saved file paths
    """
    if not _check_dependencies():
        return []
    
    import os
    
    saved_paths = []
    
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
    
    for i, trade in enumerate(trades[:max_trades]):
        outcome = trade.get("outcome", "UNKNOWN")
        model = trade.get("model", "unknown").replace(" ", "_")
        timestamp = trade.get("entry_timestamp", f"trade_{i}")
        
        if save_dir:
            filename = f"{i+1:03d}_{model}_{outcome}.png"
            save_path = os.path.join(save_dir, filename)
        else:
            save_path = None
        
        path = plot_trade_replay(
            candles, trade,
            save_path=save_path,
            show=show,
            figsize=(12, 6)
        )
        
        if path:
            saved_paths.append(path)
    
    if saved_paths:
        print(f"\n📊 Saved {len(saved_paths)} trade charts to {save_dir}")
    
    return saved_paths


def plot_session_overview(
    candles: List[Dict],
    trades: List[Dict],
    title: str = "Session Overview",
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (16, 10)
) -> Optional[str]:
    """
    Plot full session with all trade markers.
    
    Args:
        candles: List of OHLC candle dictionaries
        trades: List of trade results
        title: Chart title
        save_path: Path to save image
        show: Whether to display
        figsize: Figure size
    
    Returns:
        Save path if saved
    """
    if not _check_dependencies():
        return None
    
    # Prepare full dataframe
    df = pd.DataFrame(candles)
    
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp")
    
    df = df.rename(columns={
        "open": "Open", "high": "High", 
        "low": "Low", "close": "Close"
    })
    
    # Create markers for all trades
    win_markers = [np.nan] * len(df)
    loss_markers = [np.nan] * len(df)
    invalid_markers = [np.nan] * len(df)
    
    for trade in trades:
        idx = trade.get("candle_index", 0)
        if idx < len(df):
            direction = trade.get("direction", "bullish")
            outcome = trade.get("outcome", "UNKNOWN")
            
            price = df.iloc[idx]["Low"] * 0.998 if direction == "bullish" else df.iloc[idx]["High"] * 1.002
            
            if outcome == "WIN":
                win_markers[idx] = price
            elif outcome == "LOSS":
                loss_markers[idx] = price
            else:
                invalid_markers[idx] = price
    
    addplots = []
    
    if any(not np.isnan(x) for x in win_markers):
        addplots.append(mpf.make_addplot(win_markers, type='scatter', 
                                         markersize=150, marker='^', color='#00C853'))
    if any(not np.isnan(x) for x in loss_markers):
        addplots.append(mpf.make_addplot(loss_markers, type='scatter', 
                                         markersize=150, marker='v', color='#FF1744'))
    if any(not np.isnan(x) for x in invalid_markers):
        addplots.append(mpf.make_addplot(invalid_markers, type='scatter', 
                                         markersize=100, marker='o', color='#FFC107'))
    
    # Count outcomes
    wins = sum(1 for t in trades if t.get("outcome") == "WIN")
    losses = sum(1 for t in trades if t.get("outcome") == "LOSS")
    invalid = sum(1 for t in trades if t.get("outcome") == "INVALID")
    
    full_title = f"{title}\nWins: {wins} | Losses: {losses} | Invalid: {invalid}"
    
    # Style
    mc = mpf.make_marketcolors(up='#00C853', down='#FF1744', edge='inherit')
    style = mpf.make_mpf_style(marketcolors=mc, gridstyle='-', gridcolor='#E0E0E0')
    
    # Plot
    fig, axes = mpf.plot(
        df,
        type='candle',
        style=style,
        addplot=addplots if addplots else None,
        title=full_title,
        ylabel='Price',
        figsize=figsize,
        returnfig=True
    )
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"📸 Session overview saved: {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path


def plot_trade_with_trailing(
    candles: List[Dict],
    trade: Dict[str, Any],
    trailing_sl_history: List[float],
    save_path: Optional[str] = None,
    show: bool = True
) -> Optional[str]:
    """
    Plot trade with trailing stop loss progression.
    
    Args:
        candles: Candle data
        trade: Trade result
        trailing_sl_history: List of SL prices at each candle
        save_path: Save path
        show: Display flag
    
    Returns:
        Save path if saved
    """
    if not _check_dependencies():
        return None
    
    entry_idx = trade.get("candle_index", 0)
    df = _prepare_dataframe(candles, entry_idx, len(trailing_sl_history) + 5)
    
    # Pad trailing SL to match df length
    trail_padded = [np.nan] * 5 + trailing_sl_history
    if len(trail_padded) < len(df):
        trail_padded.extend([trail_padded[-1]] * (len(df) - len(trail_padded)))
    trail_padded = trail_padded[:len(df)]
    
    entry_price = trade.get("entry_price", 0)
    entry_line = [entry_price] * len(df)
    
    addplots = [
        mpf.make_addplot(entry_line, color='#2196F3', linestyle='--', width=1),
        mpf.make_addplot(trail_padded, color='#FF5722', linestyle='-', width=2, label='Trailing SL'),
    ]
    
    mc = mpf.make_marketcolors(up='#00C853', down='#FF1744', edge='inherit')
    style = mpf.make_mpf_style(marketcolors=mc)
    
    fig, axes = mpf.plot(
        df,
        type='candle',
        style=style,
        addplot=addplots,
        title=f"Trailing SL Evolution | {trade.get('model', 'Unknown')}",
        figsize=(14, 8),
        returnfig=True
    )
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path


def generate_trade_chart(
    candles: List[Dict],
    trade_result: Any,
    decision_snapshot: Dict[str, Any],
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (16, 10)
) -> Optional[str]:
    """
    Generate TradingView-style chart for a single trade with full annotations.
    
    Includes:
    - Candlesticks
    - Entry/Exit/SL/TP markers
    - PD Array zone (rectangle)
    - Market structure event annotation
    - Reason text (top left)
    
    Args:
        candles: List of OHLC candle dictionaries
        trade_result: TradeResult object with trade details
        decision_snapshot: Original decision snapshot with PD array/structure info
        save_path: Path to save image
        show: Whether to display the plot
        figsize: Figure size tuple
    
    Returns:
        Save path if saved, None otherwise
    """
    # Redirect to v2 for backward compatibility
    return generate_trade_chart_v2(candles, trade_result, decision_snapshot, save_path, show, figsize)


def generate_trade_chart_v2(
    candles: List[Dict],
    trade_result: Any,
    decision_snapshot: Dict[str, Any],
    save_path: Optional[str] = None,
    show: bool = True,
    figsize: tuple = (18, 10)
) -> Optional[str]:
    """
    Generate TradingView-style chart for a single trade with PERFECT timeframe coverage.
    
    IMPROVED v2:
    - Dynamically calculates timeframe to show Entry, SL, TP, and Exit
    - Adds padding for visual clarity
    - Shows context before entry and after exit
    - Y-axis covers all price levels with proper margins
    
    Args:
        candles: List of OHLC candle dictionaries
        trade_result: TradeResult object with trade details
        decision_snapshot: Original decision snapshot with PD array/structure info
        save_path: Path to save image
        show: Whether to display the plot
        figsize: Figure size tuple
    
    Returns:
        Save path if saved, None otherwise
    """
    if not _check_dependencies():
        return None
    
    # Extract trade info
    entry_idx = trade_result.candle_index
    entry_price = trade_result.entry_price
    exit_price = trade_result.exit_price
    sl_price = trade_result.stop_loss
    direction = trade_result.direction
    outcome = trade_result.outcome
    model = trade_result.model
    actual_r = trade_result.actual_r
    max_r = getattr(trade_result, 'max_r', actual_r)
    exit_reason = trade_result.exit_reason
    candles_held = trade_result.candles_held
    
    # Extract PD array info from decision snapshot
    pd_array_info = decision_snapshot.get("pd_array", {})
    pd_array_active = pd_array_info.get("in_pd_array", False)
    pd_array_type = pd_array_info.get("type", "unknown")
    
    # Extract structure info
    structure_info = decision_snapshot.get("structure", {})
    structure_event = structure_info.get("event", "unknown")
    
    # Calculate TP based on 2R minimum
    risk = abs(entry_price - sl_price)
    if direction == "bullish":
        tp_price = entry_price + (2 * risk)
    else:
        tp_price = entry_price - (2 * risk)
    
    # =========================================================================
    # DYNAMIC TIMEFRAME CALCULATION
    # Goal: Show Entry, SL, TP, Exit with proper context
    # =========================================================================
    
    # Context before entry (10-20 candles to see setup)
    context_before = 15
    
    # Context after exit (show what happened after)
    context_after = max(10, int(candles_held * 0.3))
    
    # Calculate start and end indices
    start_idx = max(0, entry_idx - context_before)
    exit_idx = entry_idx + candles_held
    end_idx = min(len(candles), exit_idx + context_after)
    
    # Ensure we have at least 30 candles for readability
    min_candles = 30
    if (end_idx - start_idx) < min_candles:
        # Extend end if possible
        end_idx = min(len(candles), start_idx + min_candles)
        # If still not enough, extend start
        if (end_idx - start_idx) < min_candles:
            start_idx = max(0, end_idx - min_candles)
    
    # Slice candles
    slice_candles = candles[start_idx:end_idx]
    
    if len(slice_candles) < 5:
        print("⚠️  Not enough candles to plot")
        return None
    
    # Prepare DataFrame
    df = pd.DataFrame(slice_candles)
    
    # Handle timestamp
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.set_index("timestamp")
    
    # Rename for mplfinance
    df = df.rename(columns={
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close",
        "volume": "Volume"
    })
    
    # =========================================================================
    # CALCULATE Y-AXIS RANGE TO COVER SL, ENTRY, TP, EXIT
    # =========================================================================
    
    # Find all price levels that must be visible
    price_levels = [entry_price, sl_price, tp_price, exit_price]
    
    # Also consider the actual price range in our candle slice
    candle_high = df["High"].max()
    candle_low = df["Low"].min()
    
    # Y-axis must cover: SL, Entry, TP, Exit, and actual price range
    y_min = min(min(price_levels), candle_low)
    y_max = max(max(price_levels), candle_high)
    
    # Add 5% padding for visual clarity
    y_range = y_max - y_min
    y_padding = y_range * 0.08
    y_min -= y_padding
    y_max += y_padding
    
    # =========================================================================
    # CREATE ADDPLOTS
    # =========================================================================
    
    addplots = []
    
    # Calculate relative indices
    entry_rel_idx = entry_idx - start_idx
    exit_rel_idx = exit_idx - start_idx
    
    # 1. Entry marker
    entry_markers = [np.nan] * len(df)
    if 0 <= entry_rel_idx < len(entry_markers):
        entry_markers[entry_rel_idx] = entry_price
    addplots.append(
        mpf.make_addplot(entry_markers, type='scatter', markersize=250, 
                        marker='^' if direction == "bullish" else 'v',
                        color='#2196F3', label='Entry')
    )
    
    # 2. Exit marker
    exit_markers = [np.nan] * len(df)
    if 0 <= exit_rel_idx < len(exit_markers):
        exit_markers[exit_rel_idx] = exit_price
    
    exit_color = '#00C853' if actual_r > 0 else ('#FF1744' if actual_r < 0 else '#FFC107')
    addplots.append(
        mpf.make_addplot(exit_markers, type='scatter', markersize=250,
                        marker='x',
                        color=exit_color, label='Exit')
    )
    
    # 3. SL line (red dashed)
    sl_line = [sl_price] * len(df)
    addplots.append(
        mpf.make_addplot(sl_line, color='#FF1744', linestyle='--', width=2, label='Stop Loss')
    )
    
    # 4. TP line (green dashed) 
    tp_line = [tp_price] * len(df)
    addplots.append(
        mpf.make_addplot(tp_line, color='#00C853', linestyle='--', width=2, label='TP (2R)')
    )
    
    # 5. Entry price line (blue dotted)
    entry_line = [entry_price] * len(df)
    addplots.append(
        mpf.make_addplot(entry_line, color='#2196F3', linestyle=':', width=1, label='Entry Level')
    )
    
    # =========================================================================
    # CUSTOM STYLE
    # =========================================================================
    
    mc = mpf.make_marketcolors(
        up='#00C853', down='#FF1744',
        edge='inherit',
        wick={'up': '#00C853', 'down': '#FF1744'},
        volume='in'
    )
    style = mpf.make_mpf_style(
        marketcolors=mc,
        gridstyle='-',
        gridcolor='#E8E8E8',
        figcolor='white',
        facecolor='white',
        y_on_right=True
    )
    
    # =========================================================================
    # CREATE TITLE
    # =========================================================================
    
    # Outcome badge (using ASCII to avoid font issues)
    outcome_badge = {
        "WIN": "[WIN]",
        "LOSS": "[LOSS]", 
        "BE": "[BE]",
        "INVALID": "[INVALID]"
    }.get(outcome, outcome)
    
    # Color-coded outcome for visual clarity
    outcome_color = {
        "WIN": "#00C853",  # Green
        "LOSS": "#FF1744",  # Red
        "BE": "#FFC107",  # Yellow
        "INVALID": "#9E9E9E"  # Grey
    }.get(outcome, "black")
    
    title = (
        f"{model} | {direction.upper()} | {outcome_badge} | {actual_r:+.2f}R\n"
        f"Entry: {entry_price:.2f} | SL: {sl_price:.2f} | TP(2R): {tp_price:.2f} | Exit: {exit_price:.2f}"
    )
    
    # =========================================================================
    # PLOT
    # =========================================================================
    
    fig, axes = mpf.plot(
        df,
        type='candle',
        style=style,
        addplot=addplots,
        title=title,
        ylabel='Price',
        figsize=figsize,
        returnfig=True,
        tight_layout=True,
        ylim=(y_min, y_max),  # Force Y-axis to cover all levels
        warn_too_much_data=2000
    )
    
    ax = axes[0]
    
    # =========================================================================
    # ADD ANNOTATIONS
    # =========================================================================
    
    # Reason text box (top left)
    reason_text = (
        f"Model: {model}\n"
        f"Bias: {direction}\n"
        f"Structure: {structure_event}\n"
        f"PD Array: {pd_array_type}\n"
        f"───────────\n"
        f"Entry: {entry_price:.2f}\n"
        f"SL: {sl_price:.2f}\n"
        f"TP(2R): {tp_price:.2f}\n"
        f"Exit: {exit_price:.2f}\n"
        f"───────────\n"
        f"Max R: {max_r:.2f}\n"
        f"Actual R: {actual_r:+.2f}\n"
        f"Candles: {candles_held}\n"
        f"Exit: {exit_reason}"
    )
    
    ax.text(0.01, 0.98, reason_text,
            transform=ax.transAxes,
            verticalalignment='top',
            fontsize=9, fontfamily='monospace',
            bbox=dict(boxstyle="round,pad=0.5", facecolor='white', 
                     edgecolor='gray', alpha=0.95))
    
    # Add vertical line at entry
    if 0 <= entry_rel_idx < len(df):
        ax.axvline(x=entry_rel_idx, color='#2196F3', linestyle=':', alpha=0.5, linewidth=1)
    
    # Add vertical line at exit
    if 0 <= exit_rel_idx < len(df):
        ax.axvline(x=exit_rel_idx, color=exit_color, linestyle=':', alpha=0.5, linewidth=1)
    
    # PD Array zone (shaded rectangle) - if active
    if pd_array_active and pd_array_type != "unknown":
        # Approximate PD array zone around entry
        pd_range = risk * 0.5
        pd_low = entry_price - pd_range
        pd_high = entry_price + pd_range
        ax.axhspan(pd_low, pd_high, color="orange", alpha=0.15, label="PD Array Zone")
    
    # Legend (bottom right)
    legend_elements = [
        Line2D([0], [0], marker='^' if direction == "bullish" else 'v', color='w',
               markerfacecolor='#2196F3', markersize=12, label=f'Entry: {entry_price:.2f}'),
        Line2D([0], [0], marker='x', color='w',
               markerfacecolor=exit_color, markeredgecolor=exit_color, markersize=12, 
               label=f'Exit: {exit_price:.2f}'),
        Line2D([0], [0], color='#FF1744', linestyle='--', linewidth=2, label=f'SL: {sl_price:.2f}'),
        Line2D([0], [0], color='#00C853', linestyle='--', linewidth=2, label=f'TP(2R): {tp_price:.2f}'),
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=9, 
             framealpha=0.95, fancybox=True)
    
    # =========================================================================
    # SAVE
    # =========================================================================
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight',
                    facecolor='white', edgecolor='none')
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path
