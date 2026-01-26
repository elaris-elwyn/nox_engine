# pyright: reportMissingImports=false, reportGeneralTypeIssues=false, reportOptionalMemberAccess=false, reportOptionalCall=false, reportAttributeAccessIssue=false
# type: ignore
"""
Excel Trade Export Module

Exports trade results to Excel for manual review with:
    - Entry time & price
    - SL / TP
    - Points risked / captured
    - R multiple
    - Model used
    - Session / Killzone
    - Outcome
    - MFE / MAE
    
Usage:
    from visuals.excel_exporter import export_trades_to_excel
    export_trades_to_excel(trade_results, "nox_trade_review.xlsx")
"""

import pandas as pd  # type: ignore
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

# Try to import openpyxl for Excel formatting
try:
    from openpyxl import Workbook  # type: ignore
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side  # type: ignore
    from openpyxl.utils.dataframe import dataframe_to_rows  # type: ignore
    from openpyxl.chart import BarChart, Reference, PieChart  # type: ignore
    from openpyxl.formatting.rule import ColorScaleRule, FormulaRule  # type: ignore
    OPENPYXL_AVAILABLE = True
except ImportError:
    Workbook = None  # type: ignore
    Font = None  # type: ignore
    PatternFill = None  # type: ignore
    Alignment = None  # type: ignore
    Border = None  # type: ignore
    Side = None  # type: ignore
    OPENPYXL_AVAILABLE = False


def export_trades_to_excel(
    trades: List[Any],
    filename: str = "nox_trade_review.xlsx",
    include_summary: bool = True,
    include_charts: bool = True
) -> str:
    """
    Export trade results to formatted Excel file.
    
    Args:
        trades: List of TradeResult objects or dictionaries
        filename: Output filename
        include_summary: Include summary sheet
        include_charts: Include charts (requires openpyxl)
    
    Returns:
        Path to exported file
    """
    # Convert TradeResult objects to dicts if needed
    trade_data = []
    
    for t in trades:
        if hasattr(t, "__dict__"):
            # It's an object, convert to dict
            data = {
                "timestamp": getattr(t, "entry_timestamp", ""),
                "model": getattr(t, "model", "Unknown"),
                "direction": getattr(t, "direction", ""),
                "entry_price": getattr(t, "entry_price", 0),
                "stop_loss": getattr(t, "stop_loss", 0),
                "exit_price": getattr(t, "exit_price", 0),
                "outcome": getattr(t, "outcome", ""),
                "max_r": getattr(t, "max_r", 0),
                "actual_r": getattr(t, "actual_r", 0),
                "mfe": getattr(t, "mfe", 0),
                "mae": getattr(t, "mae", 0),
                "candles_held": getattr(t, "candles_held", 0),
                "trailing_moves": getattr(t, "trailing_moves", 0),
                "exit_reason": getattr(t, "exit_reason", ""),
                "risk": getattr(t, "risk", 0)
            }
        else:
            # It's already a dict
            data = {
                "timestamp": t.get("entry_timestamp", t.get("timestamp", "")),
                "model": t.get("model", "Unknown"),
                "direction": t.get("direction", ""),
                "entry_price": t.get("entry_price", 0),
                "stop_loss": t.get("stop_loss", t.get("sl", 0)),
                "exit_price": t.get("exit_price", 0),
                "outcome": t.get("outcome", ""),
                "max_r": t.get("max_r", 0),
                "actual_r": t.get("actual_r", 0),
                "mfe": t.get("mfe", 0),
                "mae": t.get("mae", 0),
                "candles_held": t.get("candles_held", 0),
                "trailing_moves": t.get("trailing_moves", 0),
                "exit_reason": t.get("exit_reason", ""),
                "risk": t.get("risk", 0)
            }
        
        trade_data.append(data)
    
    # Create DataFrame
    df = pd.DataFrame(trade_data)
    
    # Calculate additional columns
    if not df.empty:
        df["points_risked"] = df["risk"].abs()
        
        # Calculate points captured based on direction
        def calc_points_captured(row: pd.Series) -> float:
            if row["direction"] == "bearish":
                return row["entry_price"] - row["exit_price"]
            return row["exit_price"] - row["entry_price"]
        
        df["points_captured"] = df.apply(calc_points_captured, axis=1)
        
        df["R_multiple"] = df["actual_r"]
        
        # Calculate TP (2R projection)
        df["tp_2r"] = df.apply(
            lambda r: r["entry_price"] + (2 * r["points_risked"]) if r["direction"] == "bullish"
            else r["entry_price"] - (2 * r["points_risked"]),
            axis=1
        )
    
    # Reorder columns for readability
    column_order = [
        "timestamp", "model", "direction", "outcome",
        "entry_price", "stop_loss", "tp_2r", "exit_price",
        "points_risked", "points_captured", "R_multiple",
        "max_r", "mfe", "mae", "candles_held", "trailing_moves", "exit_reason"
    ]
    
    # Keep only columns that exist
    column_order = [c for c in column_order if c in df.columns]
    df = df[column_order]
    
    # Export based on available libraries
    if OPENPYXL_AVAILABLE and include_charts:
        _export_formatted_excel(df, filename, include_summary)
    else:
        df.to_excel(filename, index=False, sheet_name="Trades")
    
    print(f"📊 Excel exported → {filename}")
    return filename


def _export_formatted_excel(df: pd.DataFrame, filename: str, include_summary: bool):
    """Export with full Excel formatting using openpyxl"""
    
    wb = Workbook()
    ws_trades = wb.active
    ws_trades.title = "Trades"
    
    # Style definitions
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    win_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    loss_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    invalid_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Write headers
    for col, header in enumerate(df.columns, 1):
        cell = ws_trades.cell(row=1, column=col, value=header.replace("_", " ").title())
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = thin_border
    
    # Write data
    for row_idx, row in enumerate(df.itertuples(index=False), 2):
        for col_idx, value in enumerate(row, 1):
            cell = ws_trades.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center")
            
            # Format numbers
            if isinstance(value, float):
                cell.number_format = '0.00'
        
        # Color code by outcome
        outcome_col = df.columns.get_loc("outcome") + 1 if "outcome" in df.columns else None
        if outcome_col:
            outcome = ws_trades.cell(row=row_idx, column=outcome_col).value
            fill = None
            if outcome == "WIN":
                fill = win_fill
            elif outcome == "LOSS":
                fill = loss_fill
            elif outcome == "INVALID":
                fill = invalid_fill
            
            if fill:
                for col in range(1, len(df.columns) + 1):
                    ws_trades.cell(row=row_idx, column=col).fill = fill
    
    # Auto-adjust column widths
    for col in ws_trades.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 30)
        ws_trades.column_dimensions[column].width = adjusted_width
    
    # Freeze header row
    ws_trades.freeze_panes = "A2"
    
    # Add Summary sheet
    if include_summary and not df.empty:
        ws_summary = wb.create_sheet("Summary")
        
        # Calculate summary stats
        valid_trades = df[df["outcome"] != "INVALID"]
        wins = len(df[df["outcome"] == "WIN"])
        losses = len(df[df["outcome"] == "LOSS"])
        invalid = len(df[df["outcome"] == "INVALID"])
        
        total_r = valid_trades["actual_r"].sum() if not valid_trades.empty else 0
        avg_r = valid_trades["actual_r"].mean() if not valid_trades.empty else 0
        max_r = valid_trades["max_r"].max() if not valid_trades.empty else 0
        winrate = wins / (wins + losses) * 100 if (wins + losses) > 0 else 0
        
        total_points = valid_trades["points_captured"].sum() if not valid_trades.empty else 0
        avg_points = valid_trades["points_captured"].mean() if not valid_trades.empty else 0
        
        avg_mfe = valid_trades["mfe"].mean() if "mfe" in valid_trades.columns else 0
        avg_mae = valid_trades["mae"].mean() if "mae" in valid_trades.columns else 0
        
        # Write summary
        summary_data = [
            ("📊 NOX ENGINE TRADE SUMMARY", ""),
            ("", ""),
            ("Total Trades", len(df)),
            ("Valid Trades", len(valid_trades)),
            ("Wins", wins),
            ("Losses", losses),
            ("Invalid", invalid),
            ("", ""),
            ("Win Rate", f"{winrate:.2f}%"),
            ("", ""),
            ("📐 R-MULTIPLE ANALYSIS", ""),
            ("Total R", f"{total_r:.2f}"),
            ("Average R", f"{avg_r:.2f}"),
            ("Max R", f"{max_r:.2f}"),
            ("", ""),
            ("📍 POINTS ANALYSIS", ""),
            ("Total Points Captured", f"{total_points:.2f}"),
            ("Avg Points/Trade", f"{avg_points:.2f}"),
            ("", ""),
            ("📈 EXCURSION ANALYSIS", ""),
            ("Avg MFE", f"{avg_mfe:.2f}R"),
            ("Avg MAE", f"{avg_mae:.2f}R"),
            ("", ""),
            ("🎯 BY MODEL", ""),
        ]
        
        for row_idx, (label, value) in enumerate(summary_data, 1):
            ws_summary.cell(row=row_idx, column=1, value=label).font = Font(bold=True)
            ws_summary.cell(row=row_idx, column=2, value=value)
        
        # Model breakdown
        model_row = len(summary_data) + 1
        for model in df["model"].unique():
            model_df = df[df["model"] == model]
            model_valid = model_df[model_df["outcome"] != "INVALID"]
            model_wins = len(model_df[model_df["outcome"] == "WIN"])
            model_total = len(model_df[model_df["outcome"] != "INVALID"])
            model_wr = model_wins / model_total * 100 if model_total > 0 else 0
            model_avg_r = model_valid["actual_r"].mean() if not model_valid.empty else 0
            
            ws_summary.cell(row=model_row, column=1, value=model)
            ws_summary.cell(row=model_row, column=2, value=f"{model_wr:.1f}% WR | {model_avg_r:.2f} Avg R")
            model_row += 1
        
        # Format summary sheet
        ws_summary.column_dimensions['A'].width = 25
        ws_summary.column_dimensions['B'].width = 20
    
    # Save
    wb.save(filename)


def export_full_analysis(
    allowed_trades: List[Any],
    denied_trades: List[Any],
    model_stats: Dict[str, Any],
    denial_stats: Dict[str, Any],
    filename: str = "nox_full_analysis.xlsx"
) -> str:
    """
    Export complete analysis with multiple sheets.
    
    Args:
        allowed_trades: List of allowed trade results
        denied_trades: List of denied trade results
        model_stats: Model performance statistics
        denial_stats: Denial accuracy statistics
        filename: Output filename
    
    Returns:
        Path to exported file
    """
    if not OPENPYXL_AVAILABLE:
        print("⚠️  openpyxl required for full analysis export. Installing basic version...")
        return export_trades_to_excel(allowed_trades, filename, include_charts=False)
    
    wb = Workbook()
    
    # Sheet 1: Allowed Trades
    ws_allowed = wb.active
    ws_allowed.title = "Allowed Trades"
    _write_trades_sheet(ws_allowed, allowed_trades, "Allowed Trades Analysis")
    
    # Sheet 2: Denied Trades (simulated)
    ws_denied = wb.create_sheet("Denied Trades")
    _write_trades_sheet(ws_denied, denied_trades, "Denied Trades Analysis (Simulated)")
    
    # Sheet 3: Model Performance
    ws_models = wb.create_sheet("Model Performance")
    _write_model_stats_sheet(ws_models, model_stats)
    
    # Sheet 4: Denial Accuracy
    ws_denial = wb.create_sheet("Denial Accuracy")
    _write_denial_stats_sheet(ws_denial, denial_stats)
    
    # Sheet 5: Summary Dashboard
    ws_summary = wb.create_sheet("Dashboard")
    _write_dashboard_sheet(ws_summary, model_stats, denial_stats, len(allowed_trades), len(denied_trades))
    
    wb.save(filename)
    print(f"📊 Full analysis exported → {filename}")
    return filename


def _write_trades_sheet(ws, trades: List[Any], title: str):
    """Write trades to a worksheet"""
    # Convert to dataframe format
    trade_data = []
    for t in trades:
        if hasattr(t, "__dict__"):
            data = vars(t) if hasattr(t, "__dict__") else t
        else:
            data = t
        
        if hasattr(t, "entry_timestamp"):
            trade_data.append({
                "Timestamp": t.entry_timestamp,
                "Model": t.model,
                "Direction": t.direction,
                "Outcome": t.outcome,
                "Entry": t.entry_price,
                "SL": t.stop_loss,
                "Exit": t.exit_price,
                "Risk (pts)": t.risk,
                "Max R": t.max_r,
                "Actual R": t.actual_r,
                "MFE": t.mfe,
                "MAE": t.mae,
                "Candles": t.candles_held,
                "Exit Reason": t.exit_reason
            })
        else:
            trade_data.append(data)
    
    if not trade_data:
        ws.cell(row=1, column=1, value="No trades to display")
        return
    
    df = pd.DataFrame(trade_data)
    
    # Write headers
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for col, header in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
    
    # Write data
    for row_idx, row in enumerate(df.itertuples(index=False), 2):
        for col_idx, value in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            if isinstance(value, float):
                cell.number_format = '0.00'


def _write_model_stats_sheet(ws, model_stats: Dict):
    """Write model statistics to worksheet"""
    ws.cell(row=1, column=1, value="Model Performance Summary").font = Font(bold=True, size=14)
    
    headers = ["Model", "Trades", "Wins", "Losses", "Win Rate", "Avg R", "Max R", "Expectancy", "Profit Factor"]
    for col, h in enumerate(headers, 1):
        ws.cell(row=3, column=col, value=h).font = Font(bold=True)
    
    row = 4
    for model, stats in model_stats.items():
        ws.cell(row=row, column=1, value=model)
        ws.cell(row=row, column=2, value=stats.get("trades", 0))
        ws.cell(row=row, column=3, value=stats.get("wins", 0))
        ws.cell(row=row, column=4, value=stats.get("losses", 0))
        ws.cell(row=row, column=5, value=f"{stats.get('winrate', 0):.1f}%")
        ws.cell(row=row, column=6, value=stats.get("avg_R", 0))
        ws.cell(row=row, column=7, value=stats.get("max_R", 0))
        ws.cell(row=row, column=8, value=stats.get("expectancy", 0))
        ws.cell(row=row, column=9, value=stats.get("profit_factor", 0))
        row += 1


def _write_denial_stats_sheet(ws, denial_stats: Dict):
    """Write denial accuracy stats to worksheet"""
    ws.cell(row=1, column=1, value="Denial Accuracy Analysis").font = Font(bold=True, size=14)
    
    stats = [
        ("Total Denied", denial_stats.get("total_denied", 0)),
        ("Would Have Lost", denial_stats.get("would_have_lost", 0)),
        ("Would Have Won", denial_stats.get("would_have_won", 0)),
        ("Invalid (Bad RR)", denial_stats.get("would_have_been_invalid", 0)),
        ("", ""),
        ("Denial Accuracy", f"{denial_stats.get('denial_accuracy', 0):.2f}%"),
        ("Grade", denial_stats.get("grade", "N/A")),
        ("R Saved", f"{denial_stats.get('r_saved', 0):.2f}"),
    ]
    
    for row, (label, value) in enumerate(stats, 3):
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws.cell(row=row, column=2, value=value)


def _write_dashboard_sheet(ws, model_stats: Dict, denial_stats: Dict, allowed_count: int, denied_count: int):
    """Write summary dashboard"""
    ws.cell(row=1, column=1, value="🌑 NOX ENGINE ANALYSIS DASHBOARD").font = Font(bold=True, size=16)
    
    overall = model_stats.get("OVERALL", {})
    
    dashboard = [
        ("", ""),
        ("📊 TRADE OVERVIEW", ""),
        ("Allowed Trades", allowed_count),
        ("Denied Trades", denied_count),
        ("Selectivity", f"{denied_count / (allowed_count + denied_count) * 100:.1f}%" if (allowed_count + denied_count) > 0 else "N/A"),
        ("", ""),
        ("📈 PERFORMANCE", ""),
        ("Win Rate", f"{overall.get('winrate', 0):.1f}%"),
        ("Average R", f"{overall.get('avg_R', 0):.2f}"),
        ("Max R", f"{overall.get('max_R', 0):.2f}"),
        ("Expectancy", f"{overall.get('expectancy', 0):.2f} R/trade"),
        ("Profit Factor", f"{overall.get('profit_factor', 0):.2f}"),
        ("", ""),
        ("🎯 DENIAL ACCURACY", ""),
        ("Accuracy", f"{denial_stats.get('denial_accuracy', 0):.2f}%"),
        ("Grade", denial_stats.get("grade", "N/A")),
        ("R Saved", f"{denial_stats.get('r_saved', 0):.2f}"),
    ]
    
    for row, (label, value) in enumerate(dashboard, 3):
        cell_label = ws.cell(row=row, column=1, value=label)
        cell_value = ws.cell(row=row, column=2, value=value)
        
        if label.startswith("📊") or label.startswith("📈") or label.startswith("🎯"):
            cell_label.font = Font(bold=True, size=12)
        elif label:
            cell_label.font = Font(bold=True)
    
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 20
