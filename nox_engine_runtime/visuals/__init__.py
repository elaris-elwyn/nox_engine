"""
NOX ENGINE - Visualization & Export Module

TradingView-style replay visualization and analysis export tools.

Components:
    - replay_chart.py     : 2D candlestick charts with trade markers
    - excel_exporter.py   : Excel export for manual review
    - metrics.py          : Points/pips calculation and statistics
    - drawdown_chart.py   : Equity curve and drawdown visualization
"""

from .replay_chart import (
    plot_trade_replay,
    plot_multiple_trades,
    plot_session_overview,
    generate_trade_chart
)
from .excel_exporter import (
    export_trades_to_excel,
    export_full_analysis
)
from .metrics import (
    calculate_points_metrics,
    calculate_session_metrics,
    TradeMetrics
)
from .drawdown_chart import (
    generate_drawdown_chart,
    generate_model_drawdown_chart,
    generate_clean_equity_curve
)

__all__ = [
    # Charts
    "plot_trade_replay",
    "plot_multiple_trades",
    "plot_session_overview",
    "generate_trade_chart",
    # Excel
    "export_trades_to_excel",
    "export_full_analysis",
    # Metrics
    "calculate_points_metrics",
    "calculate_session_metrics",
    "TradeMetrics",
    # Drawdown
    "generate_drawdown_chart",
    "generate_model_drawdown_chart",
    "generate_clean_equity_curve"
]
