"""
NOX ENGINE - Visualization & Export Module

TradingView-style replay visualization and analysis export tools.

Components:
    - replay_chart.py     : 2D candlestick charts with trade markers
    - excel_exporter.py   : Excel export for manual review
    - trade_3d.py         : 3D trade evolution visualization
    - metrics.py          : Points/pips calculation and statistics
"""

from .replay_chart import (
    plot_trade_replay,
    plot_multiple_trades,
    plot_session_overview
)
from .excel_exporter import (
    export_trades_to_excel,
    export_full_analysis
)
from .trade_3d import (
    plot_trade_3d,
    plot_r_progression_3d,
    plot_model_comparison_3d
)
from .metrics import (
    calculate_points_metrics,
    calculate_session_metrics,
    TradeMetrics
)
from .drawdown_chart import (
    generate_drawdown_chart,
    generate_model_drawdown_chart
)

__all__ = [
    # Charts
    "plot_trade_replay",
    "plot_multiple_trades",
    "plot_session_overview",
    # Excel
    "export_trades_to_excel",
    "export_full_analysis",
    # 3D
    "plot_trade_3d",
    "plot_r_progression_3d",
    "plot_model_comparison_3d",
    # Metrics
    "calculate_points_metrics",
    "calculate_session_metrics",
    "TradeMetrics",
    # Drawdown
    "generate_drawdown_chart",
    "generate_model_drawdown_chart"
]
