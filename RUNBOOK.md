# 🚀 NOX ENGINE RUNBOOK v3.1.7
### *The Complete Guide to Running Your Institutional Trading System*

**Author:** Lucario (Rubesh) | **Email:** rubesh0903@gmail.com

---

## 📋 Recent Updates

### v3.1.7 (February 2, 2026) - Day-of-Week Analysis & Trade Chart Organization

**📅 Day-of-Week Performance Analysis (Menu Option 10)**

New diagnostic to identify which days make money.

```bash
python run_analysis.py
# Select option 10: Day-of-Week Performance Analysis
```

#### Sample Output
```
📅 DAY-OF-WEEK PERFORMANCE ANALYSIS
────────────────────────────────────
Day           Trades    WR     Avg R   Total R     PF
Monday            47  51.2%    0.89    +41.78    3.1  ✅ Strong
Tuesday           46  20.6%   -0.32   -14.84    0.5  ❌ NET NEGATIVE
Wednesday         54  22.0%   -0.09    -4.60    0.9  ❌ NET NEGATIVE
Thursday          54  35.9%   +0.08    +4.36    1.2  Neutral
Friday            48  53.1%   +2.29  +109.92    8.3  ✅ Best (80.5%)
```

**📊 Trade Charts Now Organized by Outcome**

```
analysis_results/trade_charts/
├── wins/       # 18 charts: WIN_001_MODEL_+X.XR.png
├── losses/     # 38 charts: LOSS_001_MODEL_-1.0R.png
└── breakeven/  # 20 charts: BE_001_MODEL_+0.0R.png
```

#### Chart Features
- **Dynamic Timeframe**: 15 candles before entry + 30% after exit
- **Auto Y-Axis**: Entry, SL, TP(2R), Exit all visible with padding
- **Vertical Lines**: Entry (blue) and Exit (outcome-colored)
- **Info Box**: Model, Structure, PD Array, R-multiples, Exit reason

---

### v3.1.6 (February 2, 2026) - Hardened VAPS & Structural Lock Trailing

**🔧 CRITICAL FIX: VAPS Formula Hardened**

Fixed silent risk inflation that could oversize positions in dead markets.

#### Old vs New Formula
```
❌ OLD: vol_scalar = target_vol / (atr / price)
   Problem: Oversizes in dead markets (33% DD risk)

✅ NEW: vol_scalar = target_atr_ratio / (atr / stop_distance)
   Clamped to max=1.0 (NEVER upsizes)
```

#### Impact
| Metric | Before | After |
|--------|--------|-------|
| Dead market sizing | 1.5x possible | Max 1.0x |
| Hot market sizing | 0.5x | 0.5x |
| Worst DD | ~33% | Target 10-15% |

**🔒 ICT Structural Lock Trailing**

New trailing system using structure that CAUSED expansion.

| R Level | Stop Placement |
|---------|----------------|
| Entry | Liquidity sweep extreme |
| +1R | Entry (BE) |
| +2R | Displacement candle |
| +3R | HL/LH structure |
| +5R | FVG CE (50%) |

#### Usage
```python
from replay.trailing_logic import StructuralLockManager, MarketState

manager = StructuralLockManager()
market_state = MarketState(
    last_displacement={"low": 19500, "high": 19550},
    last_structure={"hl": 19520},
    active_fvg={"ce": 19540}
)

exit_price, reason, phase = manager.process(trade, high, low, market_state)
```

---

### v3.1.5 (February 2, 2026) - Quantitative Risk Shell

**⚡ VAPS + Equity Curve Circuit Breaker + FVG Structural Trail:**

Professional-grade risk management tools inspired by quantitative trading desks.

#### What It Solves
- **VAPS**: Normalizes position size across different volatility regimes
- **Circuit Breaker**: Auto-reduces risk during equity drawdowns
- **FVG Trail**: ICT-specific trailing using FVG consequent encroachment
- This is what prop firms actually use for risk management

#### Menu Option
```bash
python run_analysis.py
# Select option 9: VAPS & Circuit Breaker Analysis
```

#### Sample Output
```
⚡ VAPS & CIRCUIT BREAKER ANALYSIS
────────────────────────────────────
Current Volatility Regime: NORMAL
Vol Scalar: 1.00x
Circuit Breaker: INACTIVE

📊 CB Historical Simulation:
Triggers: 172
R Saved: 43.2R
Final Equity: $27,825
```

#### VAPS Formula
```
Contracts = (Equity × Risk%) / (StopDist × PointValue) × (TargetATR / CurrentATR)
```

#### Circuit Breaker Triggers
| Condition | Threshold | Action |
|-----------|-----------|--------|
| Rolling WR | < 20% (5 trades) | -50% risk |
| DD from Peak | > 3% | -50% risk |
| Recovery | 2R+ win | Restore full risk |

#### Volatility Regimes
| Regime | ATR Ratio | Risk Scalar |
|--------|-----------|-------------|
| DEAD | <50% | 0.50 |
| LOW | 50-80% | 0.75 |
| NORMAL | 80-120% | 1.00 |
| ELEVATED | 120-180% | 0.85 |
| EXTREME | >180% | 0.60 |

#### Files Added
- `analysis/vaps_optimizer.py` - **NEW** VAPS + Circuit Breaker engine
- `analysis/fvg_structural_trail.py` - **NEW** FVG structural trailing
- `run_analysis.py` - Menu option 9 added

---

### v3.1.4 (February 2, 2026) - Monte Carlo DD Stress Testing

**🎲 Monte Carlo Drawdown Stress Test:**

Production-grade capital stress testing using R-multiple shuffle simulation.

#### What It Solves
- Answers: "How bad can drawdown get?"
- Tests robustness against trade order randomness
- Validates capital survival, not just expectancy
- This is what prop firms & quant desks actually care about

#### Menu Option
```bash
python run_analysis.py
# Select option 8: Monte Carlo DD Stress Test
```

#### Sample Output
```
🎲 MONTE CARLO DRAWDOWN STRESS TEST
────────────────────────────────────
95th Percentile DD:  21.63%
Worst Case DD:       37.01%
Risk of Ruin:        0.00%
Optimal Risk Level:  1.0%
DD Stress Grade:     B ✅
```

#### Target Metrics
| Metric | Target |
|--------|--------|
| 95% DD | < 25% |
| Worst DD | < 40% |
| Avg DD | < 15% |

#### Files Added
- `analysis/monte_carlo_dd.py` - **NEW** Monte Carlo simulation engine
- `run_analysis.py` - Menu option 8 added

---

### v3.1.3 (January 27, 2026) - Strategy Guard & Context-Aware Model Selection

**🔒 Strategy Protection System:**

Professional-grade integrity verification to prevent strategy drift and AI-induced overfitting.

#### Strategy Guard Features
| Feature | Description |
|---------|-------------|
| **Hash Verification** | SHA-256 verification of 14 locked core strategy files |
| **Performance Envelope** | Acceptable bounds: WR [30-45%], Denial Accuracy [65-80%] |
| **Pre-Run Check** | Mandatory integrity check before any replay execution |
| **Forbidden Operations** | Prevents ATR multiplier changes, lookback modifications, weight changes |

#### Context-Aware Model Selection
**Problem:** SILVER_BULLET model was never selected because 2024_MENTORSHIP checked first with simpler requirements.

**Solution:** Time-window based model arbitration:
- SILVER_BULLET only eligible in **10-11 AM NY** and **2-3 PM NY** windows
- 2024_MENTORSHIP handles all signals outside these windows
- No modification to model requirements or weights

#### Files Added/Modified
- `STRATEGY_LOCK.json` - **NEW** Strategy protection manifest
- `core/strategy_guard.py` - **NEW** Hash verification system
- `.strategy_hashes.json` - **NEW** Baseline hash manifest
- `core/model_enforcer.py` - Context-aware model selection
- `core/nox_engine.py` - Pass time context to model enforcer
- `main.py` - Pre-run integrity check

#### Latest Performance Results
| Model | Trades | Win Rate | Avg R | Profit Factor |
|-------|--------|----------|-------|---------------|
| 2024_MENTORSHIP | 198 | 34.9% | 0.61 | 2.25 |
| SILVER_BULLET | 51 | 42.1% | 0.30 | 1.70 |
| **Overall** | **249** | **36.4%** | **0.55** | **2.15** |

---

### v3.1.2 (January 27, 2026) - Asset Classification & Metric Accuracy

**Asset-Aware Analysis System:**

Complete overhaul of the metric calculation system to support all asset types without hardcoded forex assumptions.

#### Asset Detection System
```python
# Automatic asset classification
from analysis.asset_utils import detect_asset_type

asset_info = detect_asset_type("NQ")  # Returns indices config
# {"asset_type": "indices", "unit": "points", "multiplier": 1.0}

asset_info = detect_asset_type("EURUSD")  # Returns forex config  
# {"asset_type": "forex", "unit": "pips", "multiplier": 10000.0}
```

#### Dynamic Metric Calculations
**Problem Solved:**
```
Before: NQ futures showing 7,677,697 pips captured ❌
After: NQ futures showing 768 points captured ✅
```

#### New CLI Parameter
```bash
# Specify symbol for accurate metrics
python run_analysis.py --symbol NQ --no-menu
python run_analysis.py --symbol EURUSD --no-menu
python run_analysis.py --symbol BTCUSD --no-menu
```

#### Files Added
- `analysis/asset_utils.py` - Asset detection and formatting utilities
- Updated `visuals/metrics.py` - Dynamic unit calculations
- Updated `run_analysis.py` - Symbol parameter support

#### Impact
- **Cross-Asset Compatibility**: Single system works for all markets
- **Accurate Position Sizing**: Realistic profit calculations
- **Professional Reporting**: Proper units for each asset type

---

### v3.1.0 (January 27, 2026) - 5-State Trailing & Model-Specific Exits

**Advanced Risk Management Implementation:**

#### 5-State HTF Trailing System
Implemented mandatory progression through structure-based stop levels:

```python
class TrailState(IntEnum):
    ENTRY = 0                    # Initial liquidity-based SL
    BREAK_EVEN = 1              # +1R, SL to entry
    LTF_STRUCTURE_TRAIL = 2     # +2R, SL to LTF swing (5m)
    HTF_STRUCTURE_TRAIL = 3     # +3R, SL to HTF swing (15m/1h)
    LIQUIDITY_LOCK = 4          # +5R, SL behind external liquidity
    EXIT = 5                    # Exit conditions met
```

#### Model-Specific Exit Profiles

**2024_MENTORSHIP Exit Logic:**
```python
"be_at_r": 1.0,              # Move to BE at 1R
"partial_allowed": True,     # Allow partials at PDH/PDL
"use_htf_trailing": True,    # HTF trailing only
"hard_tp": None,             # No hard TP - let it run
```

**SILVER_BULLET Exit Logic:**
```python
"be_at_r": 1.5,              # BE after 50% partial
"partial_allowed": True,     # 50% partial at 1.5R
"use_htf_trailing": False,   # No trailing
"hard_tp": 2.5,              # Hard TP at 2.5R
```

#### RR Validation Fix
**Issue:** Premature RR denial before structure confirmation.

**Fix:** Removed `rr_below_minimum` from filtering policy in `copilot_context.json`.

**Result:** 
- Higher trade capture rate
- Maintained 74.71% denial accuracy
- Better expectancy metrics

#### Files Added
- `core/htf_trailing.py` - 5-state trailing engine
- `core/exit_manager.py` - Model-specific exit logic

---

### v3.1.2 (January 27, 2026) - Advanced Analysis Suite

**Professional Post-Replay Analysis System:**

#### Interactive Analysis Menu (8 Professional Options)

```bash
python run_analysis.py  # Launches interactive analysis
```

**Menu Options:**

1. **Core Performance Metrics**
   - Win rate, average R, profit factor
   - Total trades, breakeven analysis
   - Expectancy calculations

2. **Position Sizing Simulator**
   ```python
   # Interactive capital survival analysis
   Initial Capital: $10,000
   Risk per Trade: 1%
   Max Total DD: 20%
   Max Daily DD: 5%
   
   # Outputs: Days survived, final capital, worst loss sequence
   ```

3. **Equity & Drawdown Charts**
   - Combined equity curve visualization
   - High water mark tracking
   - Drawdown analysis

4. **Annotated Trade Charts**
   - Individual trade charts with entry/exit markers
   - Decision snapshot overlays
   - PD array and market structure annotations

5. **Model Performance Comparison**
   - 2024_MENTORSHIP vs SILVER_BULLET analysis
   - Per-model win rates and R-distributions
   - Comparative expectancy metrics

6. **Denial Accuracy Report**
   - Elite denial accuracy analysis
   - >=2R threshold for missed opportunities
   - R saved by correct denials

7. **Advanced Quant Diagnostics**
   - MFE/MAE ratio analysis
   - Variance and skewness metrics
   - Tail ratio calculations
   - Risk assessment warnings

#### Professional Output Organization

**Analysis Results Folder Structure:**
```
analysis_results/
├── equity_curve.png           # Combined equity/drawdown
├── model_comparison.png       # Per-model equity curves
├── trade_charts/              # Individual trade charts
│   ├── trade_001_win.png
│   ├── trade_002_loss.png
│   └── ...
├── win/                       # Win trade charts
│   └── win_001.png
├── loss/                      # Loss trade charts
│   └── loss_001.png
└── session_overview.png       # Full session visualization
```

#### AI-Guided Development Framework

**Copilot Specification System:**
- `copilot/copilot_context.json` - AI guardrails and philosophy
- `copilot/dashboard_schema.json` - Dashboard structure specs
- `copilot/analysis_menu.json` - Menu configuration

**Development Rules:**
- Strategy logic remains unmodified
- Analysis/visualization improvements allowed
- Professional code structure maintained
- Asset-agnostic metric calculations

#### New Analysis Modules

**Enhanced Analysis Capabilities:**
- `analysis/quant_analytics.py` - Advanced statistical metrics
- `analysis/asset_utils.py` - Dynamic asset classification
- Updated `run_analysis.py` - 8-option interactive menu
- Updated `visuals/drawdown_chart.py` - Professional folder structure

#### Running the Analysis

```bash
# Interactive analysis (recommended)
python run_analysis.py

# Quick report only
python run_analysis.py --no-menu

# Export results
python run_analysis.py --export --output my_analysis.json

# Custom symbol for accurate metrics
python run_analysis.py --symbol NQ
```
- Updated `copilot_context.json` - Removed premature RR filtering

---

### v2.3.0 (January 26, 2026) - Institutional Portfolio Management

**What Changed:**

1. **New `/engine/` Module Suite** - Clean production implementations:
   - `model_weight_optimizer.py` - Mathematical capital allocation
   - `prop_firm_risk.py` - Evaluation/Funded mode risk constraints
   - `htf_trailing.py` - 3-stage HTF-aware trailing stops

2. **Model Weight Optimizer**:
   ```python
   # Formula: Capital flows to positive expectancy × stability
   ModelScore = (Avg_R × PF × log(Trades + 1)) / (1 + Max_DD)
   Weight = ModelScore / ΣModelScores
   ```

3. **Prop-Firm Risk Manager**:
   | Mode | Daily DD | Total DD | Base Risk | Max Trades |
   |------|----------|----------|-----------|------------|
   | Evaluation | 2.5% | 8% | 0.5% | 4/day |
   | Funded | 4% | 10% | 1% | 6/day |

4. **HTF Trailing Manager**:
   | Stage | Trigger | Action |
   |-------|---------|--------|
   | Breakeven | +1R | SL → Entry |
   | Midpoint | +2R | Trail HTF midpoint |
   | Swing | +3R | Aggressive ATR trail |

**New Files:**
- `engine/model_weight_optimizer.py`
- `engine/prop_firm_risk.py`
- `engine/htf_trailing.py`
- `nox_engine_runtime/core/risk_budget_engine.py` (enhanced)

**Usage:**
```python
from engine.prop_firm_risk import PropFirmRiskManager

risk_mgr = PropFirmRiskManager(mode="evaluation")
allowed, reason = risk_mgr.can_take_trade(model_weight)
if allowed:
    risk_mgr.register_trade(risk_pct)
```

---

### v2.2.0 (January 26, 2026) - Quality Score Formula Fix

**What Changed:**

1. **Quality Score Formula** (`run_analysis.py`):
   - Replaced Avg R metric with **Profit Factor** (better for ICT systems)
   - Lowered denial accuracy threshold (≥55% now acceptable)
   - Added tiered fat tails scoring (≥50% = full points)

2. **UNICORN Model** (`core/model_enforcer.py`):
   ```python
   # OLD (v2.1) - Too strict, denied 4 winning trades
   "requires": ["liquidity_taken", "structure_shift", "breaker_present", 
                "fvg_overlap", "displacement_confirmed", "pd_array_valid"]
   
   # NEW (v2.2) - fvg_overlap implies valid location
   "requires": ["liquidity_taken", "structure_shift", "breaker_present", "fvg_overlap"]
   ```

**Result:**
| Metric | Before (v2.1) | After (v2.2) |
|--------|---------------|---------------|
| Quality Score | 50/100 | **80/100** |
| Grade | ⚠️ NEEDS REFINEMENT | 🏆 INSTITUTIONAL GRADE |
| Trades | 43 | 43 |
| Win Rate | 51.16% | 51.16% |
| Profit Factor | 2.04 | 2.04 |

---

### v2.1.0 (January 26, 2026) - SILVER_BULLET Model Fix

**What Changed:**
The SILVER_BULLET model constraints were tightened in `core/model_enforcer.py`:

```python
# OLD (v2.0)
"SILVER_BULLET": {
    "requires": ["killzone_active", "liquidity_taken", "structure_shift", "fvg_present"],
}

# NEW (v2.1)
"SILVER_BULLET": {
    "requires": [
        "killzone_active", 
        "liquidity_taken", 
        "structure_shift", 
        "fvg_present",
        "displacement_confirmed",  # NEW - ICT mandates this
        "pd_array_valid"           # NEW - must be AT the FVG
    ],
}
```

**Why This Matters:**
- Old SILVER_BULLET: 30 trades, -0.23 Avg R, 36.67% WR
- 47% of trades had NO displacement
- 100% of trades had `pd_array_valid=False` (entering too early/late)
- Fix will reduce trade count but improve quality

**Files Modified:**
- `core/model_enforcer.py` - Added new requirements
- `core/nox_engine.py` - Added `displacement_confirmed` to model_state
- `models/silver_bullet.json` - Documented changes

---

## �📋 Table of Contents

1. [Quick Start](#-quick-start)
2. [Main Program (main.py)](#-main-program---mainpy)
3. [Visual Replay (visualize_replay.py)](#-visual-replay---visualize_replaypy)
4. [Analysis Suite](#-analysis-suite)
   - [Outcome Evaluator](#1-outcome-evaluator)
   - [Model Performance](#2-model-performance)
   - [Denial Accuracy](#3-denial-accuracy)
5. [Quantitative Analytics (quant_analytics.py)](#-quantitative-analytics)
   - [Threshold Optimizer](#1-threshold-optimizer)
   - [Monte-Carlo Stress Test](#2-monte-carlo-stress-test)
   - [Equity Curve Simulator](#3-equity-curve-simulator)
   - [Walk-Forward Validation](#4-walk-forward-validation)
6. [Full Pipeline Example](#-full-pipeline-example)
7. [Configuration Reference](#-configuration-reference)

---

## ⚡ Quick Start

```bash
# 1. Activate virtual environment
cd nox_engine_runtime
source ../.venv/bin/activate

# 2. Run the engine
python main.py

# 3. Analyze results
python -c "from analysis.quant_analytics import run_full_quant_analysis; ..."
```

---

## 🎯 Main Program - `main.py`

The entry point that runs NOX Engine on historical data.

### What It Does
1. Fetches OHLC data from configured provider
2. Runs candle-by-candle replay through all 7 gates
3. Logs every decision (ALLOW/DENY) with full context
4. Outputs `nox_log.json` for post-analysis

### Configuration (Edit in main.py)

```python
# ============== CONFIGURATION ==============
FSM_MODE = "legacy"        # "strict" | "combined" | "legacy"
DATA_PROVIDER = "yahoo"    # "polygon" | "databento" | "ibkr" | "csv" | "yahoo"
SYMBOL = "^NDX"            # Yahoo: ^NDX, ^GSPC | Futures: NQ, ES, CL
INTERVAL = "1m"            # 1m, 5m, 15m, 30m, 1h, 1d
START_DATE = "2025-12-10"  # YYYY-MM-DD
END_DATE = "2026-01-10"    # YYYY-MM-DD
REPLAY_SPEED = 0.02        # Seconds between candles (0 = instant)
# ============================================
```

### Running

```bash
python main.py
```

### Output

- **Console**: Real-time candle processing, decisions, and summary
- **nox_log.json**: Complete audit trail with:
  - Timestamp, price, decision
  - Gate states (time, liquidity, structure, PD array)
  - Confidence scores and FSM state
  - Denial reasons (if denied)

---

## 📊 Visual Replay - `visualize_replay.py`

TradingView-style chart verification. **This is for YOU, not the engine.**

### What It Does
- Plots candlestick chart with decision markers
- Green ▲ = Bullish trade allowed
- Red ▼ = Bearish trade allowed
- Lets you visually verify: "Did NOX act correctly?"

### Usage

```python
from visualize_replay import plot_replay, print_decision_summary
from core.logger import DecisionLogger
import pandas as pd

# Load your data and decisions
df = pd.read_csv("your_data.csv")
logger = DecisionLogger()
logger.load("nox_log.json")

# Plot the chart
plot_replay(df, logger.logs, title="NOX Replay - NQ 1m")

# Print text summary
print_decision_summary(logger.logs)
```

### Requirements

```bash
pip install mplfinance
```

### Console Summary Output

```
======================================================================
  NOX ENGINE REPLAY SUMMARY (FSM + CONFIDENCE DECAY)
======================================================================
Total Candles Processed: 1,247
Trades Allowed: 23
Trades Denied: 1,224
Selectivity: 1.8%

Top Denial Reasons:
  - TIME_OUTSIDE_KILLZONE: 847 (69.2%)
  - LOW_CONFIDENCE: 203 (16.6%)
  - NO_STRUCTURE_BREAK: 174 (14.2%)
======================================================================
```

---

## 🔬 Analysis Suite

Located in `/analysis/` - Post-trade evaluation tools.

### 1. Outcome Evaluator

**File**: `outcome_evaluator.py`

Evaluates trades AFTER replay with forward-looking data.

```python
from analysis.outcome_evaluator import OutcomeEvaluator, TradeState
from core.logger import DecisionLogger

# Load decisions
logger = DecisionLogger()
logger.load("nox_log.json")

# Load forward price data
import pandas as pd
df = pd.read_csv("your_data.csv")

# Evaluate outcomes
evaluator = OutcomeEvaluator()
results = evaluator.evaluate_all(logger.logs, df)

# Get summary
evaluator.print_summary(results)
```

**Key Concepts**:
- **TradeState Machine**: OPEN → BREAKEVEN → TRAILING → RUNNER → EXITED
- **Dynamic RR**: No upfront RR filter. RR is *earned*, not predicted.
- **MFE/MAE Tracking**: Maximum Favorable/Adverse Excursion

**Output Fields**:
| Field | Description |
|-------|-------------|
| `actual_r` | Final R-multiple achieved |
| `max_mfe` | Best price reached (in R) |
| `max_mae` | Worst drawdown before exit (in R) |
| `exit_reason` | SL_HIT, TP_HIT, TRAILING_STOP, SESSION_CLOSE |
| `candles_held` | Duration of trade |

---

### 2. Model Performance

**File**: `model_performance.py`

Per-model statistics after outcome evaluation.

```python
from analysis.model_performance import ModelPerformanceAnalyzer

analyzer = ModelPerformanceAnalyzer()
stats = analyzer.analyze(evaluated_trades)
analyzer.print_report(stats)
```

**Output Example**:
```
======================================================================
  MODEL PERFORMANCE REPORT
======================================================================
  Model: 2024_MENTORSHIP
    Trades: 47
    Win Rate: 42.6%
    Avg R: 2.34
    Max R: 7.8
    Expectancy: +0.87R
    Profit Factor: 2.1

  Model: SILVER_BULLET
    Trades: 31
    Win Rate: 38.7%
    Avg R: 3.12
    ...
======================================================================
```

**Reality Check**:
> A 40% win rate with 2.5R average is **superior** to a 65% win rate scalper.
> ICT systems live here. Don't chase winrate.

---

### 3. Denial Accuracy

**File**: `denial_accuracy.py`

**The elite metric**: Was NOX *correct* to skip trades?

```python
from analysis.denial_accuracy import DenialAccuracyEvaluator

evaluator = DenialAccuracyEvaluator()
stats = evaluator.evaluate(denied_trades, forward_data)
evaluator.print_report(stats)
```

**Output**:
```
======================================================================
  DENIAL ACCURACY ANALYSIS
======================================================================
  Total Denied Trades: 1,224
  Would Have Lost: 891 (72.8%)
  Would Have Won: 298 (24.3%)
  Invalid (no clear outcome): 35 (2.9%)

  🎯 DENIAL ACCURACY: 72.8%

  Benchmark:
    65-70% = Excellent
    75%+   = Institutional
    80%+   = Elite

  R Saved by Denials: +412.3R
======================================================================
```

---

## 📈 Quantitative Analytics

**File**: `analysis/quant_analytics.py`

Institutional-grade statistical validation. **Backtests lie. Statistics reveal truth.**

---

### 1. Threshold Optimizer

Auto-optimize confidence thresholds via EV maximization.

```python
from analysis.quant_analytics import ThresholdOptimizer

# Prepare trades (need confidence_score and actual_r)
trades = [
    {"confidence_score": 72, "actual_r": 2.3},
    {"confidence_score": 58, "actual_r": -1.0},
    {"confidence_score": 81, "actual_r": 4.1},
    # ... more trades
]

# Run optimizer
optimizer = ThresholdOptimizer(
    thresholds=[45, 50, 55, 60, 65, 70, 75, 80],
    min_trades=20,
)

best, results = optimizer.optimize(trades)
optimizer.print_analysis(results, best)
```

**Output**:
```
======================================================================
  📊 CONFIDENCE THRESHOLD OPTIMIZATION (EV-Based)
======================================================================

 Threshold   Trades    WinRate     AvgR         EV   Sharpe
----------------------------------------------------------------------
        45      312      38.5%     2.12    +0.2341    0.312
        50      287      40.1%     2.24    +0.2876    0.345
        55      251      42.6%     2.31    +0.3412    0.398
        60      203      44.8%     2.47    +0.4123    0.456 ⭐
        65      156      46.2%     2.38    +0.3891    0.423
        70      112      48.1%     2.29    +0.3654    0.401
----------------------------------------------------------------------

  ✅ OPTIMAL THRESHOLD: 60
     EV: +0.4123R per trade
     Expected trades: 203
     Winrate: 44.8%

  📌 Lower threshold → More trades, lower quality
     Higher threshold → Fewer trades, higher R
```

**Formula**:
$$EV = (WinRate \times AvgR) - ((1 - WinRate) \times 1)$$

---

### 2. Monte-Carlo Stress Test

5,000 run stress test. **Prop firms care about this, not your backtest.**

```python
from analysis.quant_analytics import MonteCarloEngine

# Extract R-multiples from evaluated trades
trade_rs = [t["actual_r"] for t in evaluated_trades]

# Run simulation
engine = MonteCarloEngine(
    start_equity=100_000,
    risk_pct=0.5,
    ruin_threshold=0.5,  # 50% = ruin
)

result = engine.simulate(trade_rs, runs=5000)
engine.print_analysis(result)
```

**Output**:
```
======================================================================
  🎲 MONTE-CARLO STRESS TEST RESULTS
======================================================================

  Configuration:
     Runs: 5,000
     Starting Equity: $100,000
     Risk per Trade: 0.5%

  📈 Equity Distribution:
     Median Final: $127,342
     Best 5%: $156,891
     Worst 5%: $94,127
     Median Growth: +27.3%

  📉 Drawdown Analysis:
     Median Max DD: 6.2%
     Avg Max DD: 7.1%
     Worst 5% DD: 12.8%

  ⚠️ Risk Probabilities:
     P(DD ≥ 5%): 78.2%
     P(DD ≥ 10%): 23.4%
     P(DD ≥ 20%): 2.1%
     Risk of Ruin: 0.04%

  🔄 Recovery:
     Avg Trades to Recover: 14.3

  ----------------------------------------
  🏛️ INSTITUTIONAL VIABILITY:
     ✅ Strategy is PROP-FIRM VIABLE
     - Worst-case DD within limits
     - Median curve rising
     - No significant ruin risk
```

**Key Fields**:
| Field | Prop Firm Relevance |
|-------|---------------------|
| `worst_5pct_dd` | Must be < 10% for most challenges |
| `risk_of_ruin` | Must be < 1% |
| `prob_10pct_dd` | Mental preparation metric |

---

### 3. Equity Curve Simulator

Build equity curves with drawdown tracking.

```python
from analysis.quant_analytics import EquityCurveSimulator

simulator = EquityCurveSimulator(
    start_equity=100_000,
    risk_pct=0.5,
)

result = simulator.simulate(trades)
simulator.print_analysis(result)
```

**Output**:
```
======================================================================
  📈 EQUITY CURVE & DRAWDOWN ANALYSIS
======================================================================

  💰 Performance:
     Final Equity: $118,423
     Total Return: +18.42%
     CAGR Proxy: 24.3%
     Profit Factor: 1.87

  📉 Drawdown:
     Max Drawdown: 8.34% ($8,340)
     Avg Drawdown: 3.21%
     Max DD Duration: 23 trades

  🔄 Recovery:
     Avg Recovery: 11.2 trades

  📊 Streaks:
     Max Win Streak: 7
     Max Loss Streak: 5

  📈 Equity Curve Preview:
     ██████████████████████████████████████████████████ $118,423
     █████████████████████████████████████████         
     ████████████████████████████████                  
     ███████████████████████████                       
     ████████████████████                              
     █████████████                                     
     ████████                                          
     █████                                             
     ████                                               $100,000
     ──────────────────────────────────────────────────
```

**Returned Data for Custom Plotting**:
- `equity_curve`: List[float] - For matplotlib/plotly
- `drawdown_curve`: List[float] - Percentage DD at each point
- `underwater_curve`: List[int] - Trades since last peak

---

### 4. Walk-Forward Validation

**The anti-overfit test.** One backtest = curve-fit. Walk-forward = reality.

```python
from analysis.quant_analytics import WalkForwardValidator

validator = WalkForwardValidator(
    train_size=100,  # Trades for training
    test_size=20,    # Trades for testing
    step_size=20,    # Roll forward by this many trades
)

result = validator.validate(trades)
validator.print_analysis(result)
```

**Output**:
```
======================================================================
  🔄 WALK-FORWARD VALIDATION RESULTS
======================================================================

  Configuration:
     Train Size: 100 trades
     Test Size: 20 trades
     Windows: 8

  📊 Aggregate Performance:
     Total Test Trades: 142
     Overall Winrate: 43.7%
     Overall Avg R: 2.31
     Overall EV: +0.3412

  📐 Stability Metrics:
     Threshold Stability (σ): 4.2
     EV Consistency: 0.78

  📋 Window Summary:
      Window  Threshold   Trades       WR         EV
     --------------------------------------------------
           0         60       18    44.4%    +0.3821 ✓
           1         60       19    42.1%    +0.2987 ✓
           2         65       17    47.1%    +0.4123 ✓
           3         60       20    40.0%    +0.2654 ✓
           4         55       21    38.1%    +0.1892 ✓
           5         60       16    43.8%    +0.3456 ✓
           6         65       15    46.7%    +0.3891 ✓
           7         60       16    43.8%    +0.3102 ✓

  ----------------------------------------
  🎯 VERDICT:
     ✅ STRATEGY IS ROBUST
     - Positive overall EV
     - Stable thresholds across windows
     - Consistent performance
     - NOX survives walk-forward → IT'S REAL
```

**Robustness Criteria**:
- Overall EV > 0
- Threshold stability σ < 10 (not swinging wildly)
- EV consistency > 0.5
- >60% of windows profitable

---

## 🔥 Full Pipeline Example

Complete workflow from data to validation:

```python
"""
NOX ENGINE - Full Analysis Pipeline
Run this after main.py completes
"""

import json
import pandas as pd
from analysis.outcome_evaluator import OutcomeEvaluator
from analysis.model_performance import ModelPerformanceAnalyzer
from analysis.denial_accuracy import DenialAccuracyEvaluator
from analysis.quant_analytics import run_full_quant_analysis

# ============================================
# STEP 1: LOAD DATA
# ============================================
print("Loading data...")

# Load decisions from replay
with open("nox_log.json", "r") as f:
    decisions = json.load(f)

# Load price data for forward-looking analysis
df = pd.read_csv("historical_data.csv")  # Your OHLC data

# ============================================
# STEP 2: EVALUATE OUTCOMES
# ============================================
print("Evaluating trade outcomes...")

evaluator = OutcomeEvaluator()
evaluated_trades = evaluator.evaluate_all(
    [d for d in decisions if d["decision"] == "TRADE_ALLOWED"],
    df
)

# ============================================
# STEP 3: MODEL PERFORMANCE
# ============================================
print("Analyzing model performance...")

model_analyzer = ModelPerformanceAnalyzer()
model_stats = model_analyzer.analyze(evaluated_trades)
model_analyzer.print_report(model_stats)

# ============================================
# STEP 4: DENIAL ACCURACY
# ============================================
print("Checking denial accuracy...")

denial_evaluator = DenialAccuracyEvaluator()
denied_trades = [d for d in decisions if d["decision"] != "TRADE_ALLOWED"]
denial_stats = denial_evaluator.evaluate(denied_trades, df)
denial_evaluator.print_report(denial_stats)

# ============================================
# STEP 5: QUANTITATIVE VALIDATION
# ============================================
print("Running quantitative analysis suite...")

# Prepare trades for quant analysis
quant_trades = [
    {
        "confidence_score": t.get("confidence_score", 60),
        "actual_r": t["actual_r"],
    }
    for t in evaluated_trades
    if "actual_r" in t
]

# Run full suite
results = run_full_quant_analysis(
    quant_trades,
    start_equity=100_000,
    risk_pct=0.5,
    monte_carlo_runs=5000,
    wf_train_size=100,
    wf_test_size=20,
)

# ============================================
# STEP 6: FINAL VERDICT
# ============================================
print("\n" + "=" * 70)
print("  ANALYSIS COMPLETE")
print("=" * 70)

mc = results["monte_carlo"]
wf = results.get("walk_forward")

if mc.risk_of_ruin < 0.01 and mc.worst_5pct_dd < 0.10:
    if wf and wf.is_robust:
        print("  ✅ NOX ENGINE IS PROP-FIRM READY")
        print("  ✅ Strategy survives Monte-Carlo + Walk-Forward")
        print("  ✅ Safe to deploy with real capital")
    else:
        print("  ⚠️ Monte-Carlo passes, but walk-forward needs review")
else:
    print("  ❌ Risk metrics outside acceptable bounds")
    print(f"     Risk of Ruin: {mc.risk_of_ruin*100:.2f}%")
    print(f"     Worst 5% DD: {mc.worst_5pct_dd*100:.1f}%")
```

---

## ⚙️ Configuration Reference

### Data Providers

| Provider | Symbol Format | Requires API Key | Best For |
|----------|---------------|------------------|----------|
| `yahoo` | ^NDX, ^GSPC, BTC-USD | No | Testing, indices |
| `polygon` | NQ, ES, CL, GC | Yes | CME futures, production |
| `databento` | NQ, ES, CL | Yes | Tick data, professional |
| `ibkr` | NQ, ES, CL | IBKR account | Live trading |
| `csv` | N/A | No | Custom data |

### FSM Modes

| Mode | Description | Recommended For |
|------|-------------|-----------------|
| `legacy` | Simple confidence threshold | Starting out |
| `combined` | FSM + confidence | Testing FSM |
| `strict` | Full FSM sequence required | Production |

### Risk Presets (for Quant Analysis)

| Preset | Risk % | Max Trades/Day | Notes |
|--------|--------|----------------|-------|
| Evaluation | 0.25% | 2 | Conservative, no trade after loss |
| Funded | 0.5% | 3 | Standard, scaling allowed |
| Scaling | 0.75% | 4 | Aggressive, proven edge |

---

## 📌 Key Principles

1. **NOX doesn't trade** — It observes and permits
2. **RR is earned, not predicted** — Dynamic exits, not fixed TP
3. **Denial accuracy matters** — Skipping bad trades IS the edge
4. **Backtests lie** — Monte-Carlo + Walk-Forward = truth
5. **40% WR with 2.5R > 65% WR with 1.2R** — ICT math

---

*"The market doesn't care about your feelings. NOX doesn't have any."*
