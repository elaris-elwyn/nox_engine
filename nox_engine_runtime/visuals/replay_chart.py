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
    exit_reason = trade_result.exit_reason
    
    # Extract PD array info from decision snapshot
    pd_array_info = decision_snapshot.get("pd_array", {})
    pd_array_active = pd_array_info.get("in_pd_array", False)
    pd_array_type = pd_array_info.get("type", "unknown")
    
    # Extract structure info
    structure_info = decision_snapshot.get("structure", {})
    structure_event = structure_info.get("event", "unknown")
    
    # Prepare dataframe (show context around trade)
    df = _prepare_dataframe(candles, entry_idx, 60)  # 60 candles context
    
    if df.empty:
        print("⚠️  No data to plot")
        return None
    
    # Create addplots list
    addplots = []
    
    # 1. Entry marker
    entry_markers = [np.nan] * len(df)
    if len(entry_markers) > 5:
        entry_markers[5] = entry_price  # Entry at candle 5 (after some context)
    addplots.append(
        mpf.make_addplot(entry_markers, type='scatter', markersize=200, 
                        marker='^' if direction == "bullish" else 'v',
                        color='green', label='Entry')
    )
    
    # 2. Exit marker
    exit_markers = [np.nan] * len(df)
    exit_candle_idx = entry_idx + trade_result.candles_held
    if exit_candle_idx < len(candles) and exit_candle_idx >= entry_idx:
        relative_exit_idx = exit_candle_idx - (entry_idx - 5)  # Adjust for context
        if 0 <= relative_exit_idx < len(exit_markers):
            exit_markers[relative_exit_idx] = exit_price
    addplots.append(
        mpf.make_addplot(exit_markers, type='scatter', markersize=200,
                        marker='v' if direction == "bullish" else '^',
                        color='red', label='Exit')
    )
    
    # 3. SL line
    sl_line = [sl_price] * len(df)
    addplots.append(
        mpf.make_addplot(sl_line, color='red', linestyle='--', width=1.5, label='Stop Loss')
    )
    
    # 4. TP line (estimated 2R target)
    risk = abs(entry_price - sl_price)
    if direction == "bullish":
        tp_price = entry_price + (2 * risk)
    else:
        tp_price = entry_price - (2 * risk)
    tp_line = [tp_price] * len(df)
    addplots.append(
        mpf.make_addplot(tp_line, color='green', linestyle='--', width=1.5, label='TP (2R)')
    )
    
    # Create figure
    fig, ax = plt.subplots(figsize=figsize)
    
    # Plot candlesticks
    mpf.plot(
        df,
        type='candle',
        style='charles',
        addplot=addplots,
        ax=ax,
        volume=False,
        warn_too_much_data=1000
    )
    
    # 5. PD Array zone (rectangle) - if active
    if pd_array_active:
        # Find PD array boundaries from decision snapshot
        # This is simplified - in reality you'd need to extract from pd_array_info
        pd_low = entry_price * 0.995  # Approximate
        pd_high = entry_price * 1.005  # Approximate
        ax.axhspan(pd_low, pd_high, color="orange", alpha=0.2, label="PD Array")
    
    # 6. Market Structure annotation
    if structure_event and structure_event != "unknown":
        # Annotate at entry
        ax.annotate(
            f"Structure: {structure_event}",
            xy=(df.index[5], entry_price),
            xytext=(10, 30), textcoords='offset points',
            fontsize=10, color='blue', fontweight='bold',
            arrowprops=dict(arrowstyle='->', color='blue', lw=1),
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8)
        )
    
    # 7. Reason text (top left)
    reason_text = f"""Model: {model}
Bias: {direction}
Structure: {structure_event}
PD: {pd_array_type}
RR: {actual_r:.2f}
Exit: {exit_reason}"""
    
    ax.text(0.01, 0.99, reason_text,
            transform=ax.transAxes,
            verticalalignment='top',
            fontsize=10, fontfamily='monospace',
            bbox=dict(boxstyle="round", facecolor='wheat', alpha=0.8))
    
    # Title
    title = f"{model} | {direction.upper()} | {outcome} | {actual_r:.2f}R"
    ax.set_title(title, fontsize=14, fontweight='bold')
    
    # Legend
    ax.legend(loc='upper right', fontsize=9)
    
    # Save
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight',
                    facecolor='white', edgecolor='none')
        print(f"📸 Trade chart saved: {save_path}")
    
    if show:
        plt.show()
    else:
        plt.close(fig)
    
    return save_path
