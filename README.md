# 🌑 NOX ENGINE

**Neural Observation & Execution**

> *"Time reveals. Liquidity confirms. Execution follows."*

A deterministic market observation system built around ICT (Inner Circle Trader) principles. NOX ENGINE is a time-aware trading framework where temporal precision outweighs indicators, prioritizing killzones, session behavior, and higher-timeframe macro narrative.

---

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [How It Works](#-how-it-works)
- [Core Components](#-core-components)
- [Post-Replay Analysis](#-post-replay-analysis)
- [Trading Models](#-trading-models)
- [FSM Modes](#-fsm-modes)
- [Understanding Output](#-understanding-output)
- [Project Structure](#-project-structure)
- [Non-Negotiables](#-non-negotiables)
- [Supported Markets](#-supported-markets)

---

## 🚀 Quick Start

### Step 1: Clone and Install

```bash
# Navigate to project directory
cd nox_engine/nox_engine_runtime

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Run the Engine

```bash
python main.py
```

### Step 3: Analyze Results

```bash
# Run post-replay outcome analysis
python run_analysis.py --log ../nox_log.json
```

### Step 4: Review Results

After execution completes:
- Check terminal output for decision summary
- Review `nox_log.json` for complete audit trail
- Run analysis for win rate, R-multiples, and denial accuracy

---

## 📦 Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager
- Internet connection (for fetching market data)

### Required Packages

```bash
pip install yfinance pandas pytz ccxt
```

Or install from requirements file:

```bash
cd nox_engine_runtime
pip install -r requirements.txt
```

### Optional Package (for visualization)

```bash
pip install mplfinance
```

---

## ⚙️ Configuration

Edit the configuration section in `nox_engine_runtime/main.py`:

```python
# ============== CONFIGURATION ==============

# FSM Mode: "strict" | "combined" | "legacy"
FSM_MODE = "legacy"

# Data Configuration
SYMBOL = "^NDX"        # ^NDX = Nasdaq, ^GSPC = S&P500, EURUSD=X, etc.
INTERVAL = "15m"       # 1m, 5m, 15m, 30m, 1h, 1d

# Date Range
START_DATE = "2025-12-10"   # Format: "YYYY-MM-DD"
END_DATE = "2026-01-10"     # Format: "YYYY-MM-DD"

REPLAY_SPEED = 0.02    # Seconds between candles (0 = instant)
# ============================================
```

### Configuration Options

| Parameter | Description | Example Values |
|-----------|-------------|----------------|
| `FSM_MODE` | State machine control mode | `strict`, `combined`, `legacy` |
| `SYMBOL` | Market ticker symbol | `^NDX`, `^GSPC`, `EURUSD=X`, `BTC-USD` |
| `INTERVAL` | Candle timeframe | `1m`, `5m`, `15m`, `30m`, `1h`, `1d` |
| `START_DATE` | Replay start date | `2025-12-10` |
| `END_DATE` | Replay end date | `2026-01-10` |
| `REPLAY_SPEED` | Delay between candles | `0` (instant), `0.02` (20ms) |

---

## 🧠 How It Works

NOX ENGINE processes market data through a **7-layer hierarchical gate system**:

```
┌─────────────────────────────────────────────────────┐
│                    CANDLE INPUT                     │
└─────────────────────┬───────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  GATE 1: TIME ENGINE                                │
│  → Is current time in an active killzone?           │
│  → Permission granted / denied                      │
└─────────────────────┬───────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  GATE 2: LIQUIDITY ENGINE                           │
│  → Is liquidity being targeted?                     │
│  → Has liquidity been taken (sweep/raid)?           │
└─────────────────────┬───────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  GATE 3: STRUCTURE ENGINE                           │
│  → Has market structure shifted (MSS/CHOCH)?        │
│  → Bullish or bearish bias confirmed?               │
└─────────────────────┬───────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  GATE 4: PD ARRAY ENGINE                            │
│  → Is price in a valid PD array (FVG, OB, etc.)?    │
│  → Premium/Discount validated?                      │
└─────────────────────┬───────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  GATE 5: MODEL ENFORCER                             │
│  → Which ICT models are valid now?                  │
│  → Silver Bullet, Unicorn, MMXM conditions met?     │
└─────────────────────┬───────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  GATE 6: CONFIDENCE ENGINE                          │
│  → Calculate base + decay-adjusted score            │
│  → Grade: A (actionable) / B / C / F                │
└─────────────────────┬───────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  GATE 7: FINAL DECISION                             │
│  → TRADE_ALLOWED or NO_TRADE                        │
│  → Complete reasoning logged                        │
└─────────────────────────────────────────────────────┘
```

---

## 🔧 Core Components

### Engine Modules

| Engine | File | Function |
|--------|------|----------|
| ⏱️ **Time Engine** | `core/time_engine.py` | Enforces session windows and killzones |
| 💧 **Liquidity Engine** | `core/liquidity_engine.py` | Detects BSL/SSL liquidity events |
| 📊 **Structure Engine** | `core/structure_engine.py` | Identifies MSS/CHOCH shifts |
| 📐 **PD Array Engine** | `core/pd_array_engine.py` | Validates FVGs, Order Blocks, etc. |
| 🎯 **Model Enforcer** | `core/model_enforcer.py` | Checks ICT model prerequisites |
| 📈 **Confidence Engine** | `core/confidence_engine.py` | Scores trade validity |
| 🔄 **FSM Engine** | `core/fsm_engine.py` | State machine for execution flow |
| 🌑 **NOX Engine** | `core/nox_engine.py` | Master orchestrator |

### Data Modules

| Module | File | Function |
|--------|------|----------|
| 📡 **Fetch Historical** | `data_feed/fetch_historical.py` | Downloads OHLC data via yfinance |
| ▶️ **Replay Engine** | `data_feed/replay_engine.py` | Simulates candle-by-candle replay |
| 📺 **Live Feed** | `data_feed/live_feed.py` | Real-time data connection |

### Killzones (IST Timezone)

| Killzone | Time (IST) |
|----------|------------|
| 🇬🇧 **London Open** | 14:00 - 15:00 |
| 🇺🇸 **NY AM** | 19:30 - 21:00 |
| 🇺🇸 **NY PM** | 23:00 - 00:30 |

---

## 📈 Post-Replay Analysis

NOX ENGINE includes a **Post-Replay Outcome Evaluator** for measuring performance with ICT-consistent metrics.

### Architecture

```
NOX ENGINE (decision only)
        ↓
   nox_log.json
        ↓
OUTCOME EVALUATOR (can look forward)
        ↓
Model-wise Win Rate, R-multiples, Denial Accuracy
        ↓
┌─────────────┬──────────────────┬───────────────┐
│   Charts    │   Excel Export   │   3D Viz      │
│ TradingView │   Manual Review  │   R Evolution │
└─────────────┴──────────────────┴───────────────┘
```

> ⚠️ **NOX NEVER sees TP/SL** — TP/SL exists ONLY for evaluation

### Running Analysis

```bash
cd nox_engine_runtime

# Basic analysis
python run_analysis.py --log ../nox_log.json

# Export results to JSON
python run_analysis.py --log ../nox_log.json --export

# Custom minimum RR (default: 2.0)
python run_analysis.py --log ../nox_log.json --min-rr 2.5

# Print detailed points/pips metrics
python run_analysis.py --log ../nox_log.json --metrics

# Export to Excel (multi-sheet workbook)
python run_analysis.py --log ../nox_log.json --excel

# Generate TradingView-style charts
python run_analysis.py --log ../nox_log.json --charts

# Generate 3D trade evolution visualization
python run_analysis.py --log ../nox_log.json --3d

# Generate ALL visual outputs
python run_analysis.py --log ../nox_log.json --all-visuals
```

### Visualization Dependencies

```bash
pip install matplotlib mplfinance openpyxl numpy
```

### Visualization Outputs

| Command | Output | Description |
|---------|--------|-------------|
| `--excel` | `nox_analysis.xlsx` | Multi-sheet workbook with trades, model stats, denial analysis |
| `--charts` | `charts/*.png` | TradingView-style candlestick charts with entry/SL/TP markers |
| `--3d` | `charts/3d_*.png` | 3D R-progression and model comparison visualizations |
| `--metrics` | Terminal | Detailed points risked/captured, MFE/MAE analysis |

### Excel Export Contents

- **Sheet 1:** Allowed Trades - Full trade journal with all columns
- **Sheet 2:** Denied Trades - Simulated results of skipped trades
- **Sheet 3:** Model Performance - Per-model statistics
- **Sheet 4:** Denial Accuracy - Elite metric breakdown
- **Sheet 5:** Dashboard - Summary with color-coded metrics

### 3D Visualization Features

1. **R Progression Plot** - Tracks how R builds over time for each trade
2. **Model Comparison** - Compares R accumulation speed by model
3. **Trade Surface** - Surface plot showing price vs time vs R

### ICT-Consistent Stop Loss Logic

| Direction | Stop Loss Location |
|-----------|-------------------|
| **Bullish** | Nearest sell-side liquidity below entry (swing low, EQL, session low) |
| **Bearish** | Nearest buy-side liquidity above entry (swing high, EQH, session high) |

### Trailing Take Profit Logic

| Stage | Action |
|-------|--------|
| **At 1R** | Move SL to breakeven |
| **At 2R** | Trail SL to last protected swing |
| **Continue** | Until SL hit or session ends |

❌ **If projected RR < 1:2 → trade is INVALID for evaluation**

### Output Metrics

**Per Model:**
- Win rate
- Average R achieved
- Maximum R achieved
- Trade frequency
- R distribution (fat tails = good)

**Engine Quality:**
- Allowed trade expectancy
- Denial accuracy (elite metric)
- R saved by correct denials
- Quality score (0-100)

**Points/Pips Analysis:**
- Total/Average points risked
- Total/Average points captured
- MFE/MAE excursions
- Capture efficiency (% of max R realized)
- R per candle (speed of R accumulation)

### Denial Accuracy (Elite Metric)

This answers: *"Was NOX correct to skip?"*

```
Denial Accuracy = Losing Skipped Trades / Total Skipped Trades
```

| Score | Grade |
|-------|-------|
| > 80% | 🏆 Elite |
| > 75% | 💎 Institutional |
| > 70% | ✅ Excellent |
| > 65% | 👍 Good |
| < 55% | ❌ Too aggressive |

### Sample Output

```
================================================================================
  📊 MODEL PERFORMANCE REPORT (ICT-CONSISTENT EVALUATION)
================================================================================
  Trades: 177 (W: 23 | L: 44 | Invalid: 110)
  Win Rate: 34.33%
  Avg R: 2.09
  Expectancy: 2.09 R/trade
  Profit Factor: 4.19
  Fat Tails (3R+ wins): 69.6%
  
  Overall Grade: 🏆 INSTITUTIONAL GRADE
================================================================================

======================================================================
  📐 POINTS & METRICS ANALYSIS
======================================================================
  Total Points Risked: 142.50
  Total Points Captured: 298.75
  Avg MFE: 3.45R
  Avg MAE: 0.32R
  Capture Efficiency: 76.2%
  Avg R per Candle: 0.089
======================================================================
```

### Reality Check

> ❗ A system with **35-45% win rate** and **Avg R = 2.5-3.5** with high denial accuracy is FAR superior to a 65% win-rate scalper. **ICT systems live here.**

---

## 📊 Trading Models

NOX ENGINE supports multiple ICT trading models:

### Silver Bullet
- **Type:** Time-based execution model
- **Sessions:** London Open, NY AM, NY PM
- **Prerequisites:** Liquidity taken, HTF bias alignment
- **Entry:** LTF FVG after MSS/CISD confirmation

### MMXM (Market Maker Buy/Sell Model)
- **Type:** Price delivery blueprint
- **Role:** Campaign narrative context
- **Phases:** Original Consolidation → Engineering → SMR → Hunt

### Additional Models
- **Unicorn** - Nested OB + FVG confluence
- **Venom** - Aggressive displacement model
- **2024 Mentorship** - Updated framework

Model configurations are stored in `/models/*.json`

---

## 🔀 FSM Modes

The Finite State Machine (FSM) controls how strictly the engine follows the ICT narrative sequence:

### Strict Mode (`fsm_mode="strict"`)
```
IDLE → TIME_ACTIVE → LIQUIDITY_TARGETED → LIQUIDITY_TAKEN 
     → STRUCTURE_SHIFT → DISPLACEMENT → PD_ARRAY → EXECUTION_ALLOWED
```
- **Full sequence required** - no steps can be skipped
- **Tighter timeouts** - setups must complete quickly
- **Highest precision** - fewest but cleanest signals

### Combined Mode (`fsm_mode="combined"`)
- FSM guides the flow but allows flexibility
- High base confidence can override partial FSM completion
- **Balanced approach** - more signals with structure

### Legacy Mode (`fsm_mode="legacy"`)
- Original behavior without FSM gating
- Uses base confidence scoring only
- **Recommended for initial testing**

---

## 📖 Understanding Output

### Console Output

```
======================================================================
  NOX ENGINE - Time-Based Trading Automation System
  'Observe patiently, execute only when all conditions align'
----------------------------------------------------------------------
  Mode: LEGACY | Symbol: ^NDX | Interval: 15m
  Date Range: 2025-12-10 to 2026-01-10
======================================================================

Fetching historical data...
Loaded 450 candles

Starting replay...
------------------------------------------------------------
[2025-12-10 19:45] KZ: NY_AM | Structure: MSS_BULLISH | Decision: NO_TRADE
[2025-12-10 20:00] KZ: NY_AM | FVG: bullish | Decision: TRADE_ALLOWED ✅
...
```

### Log File (`nox_log.json`)

Each decision is logged with complete context:

```json
{
  "timestamp": "2025-12-10T20:00:00+05:30",
  "decision": "TRADE_ALLOWED",
  "time": {
    "session": "NY",
    "killzone": "NY_AM",
    "permission": true
  },
  "liquidity": {
    "EQH": true,
    "EQL": false
  },
  "structure": {
    "event": "MSS",
    "bias": "bullish"
  },
  "pd_array": {
    "price_in_pd_array": true,
    "type": "FVG"
  },
  "confidence": {
    "score": 85,
    "grade": "A"
  }
}
```

### Decision Summary

After replay completes:

```
======================================================================
  NOX ENGINE REPLAY SUMMARY (FSM + CONFIDENCE DECAY)
======================================================================
Total Candles Processed: 450
Trades Allowed: 12
Trades Denied: 438
Hit Rate: 2.67%
```

---

## 📁 Project Structure

```
nox_engine/
├── README.md                    # This file
├── nox_log.json                 # Global log output
│
├── nox_engine_runtime/          # 🔥 Main executable code
│   ├── main.py                  # Entry point - RUN THIS
│   ├── run_analysis.py          # Post-replay analysis runner
│   ├── analysis_demo.py         # Demo with sample data
│   ├── requirements.txt         # Python dependencies
│   ├── visualize_replay.py      # Chart visualization
│   ├── nox_log.json             # Runtime log output
│   │
│   ├── core/                    # Engine modules
│   │   ├── nox_engine.py        # Master orchestrator
│   │   ├── time_engine.py       # Killzone/session logic
│   │   ├── liquidity_engine.py  # BSL/SSL detection
│   │   ├── structure_engine.py  # MSS/CHOCH detection
│   │   ├── pd_array_engine.py   # FVG/OB/Breaker logic
│   │   ├── model_enforcer.py    # ICT model validation
│   │   ├── confidence_engine.py # Scoring system
│   │   ├── fsm_engine.py        # State machine
│   │   ├── confidence_decay.py  # Time-decay logic
│   │   ├── candle_processor.py  # Candle handler
│   │   └── logger.py            # Decision logging
│   │
│   ├── analysis/                # 📊 Post-replay evaluation
│   │   ├── __init__.py
│   │   ├── outcome_evaluator.py # ICT-consistent TP/SL evaluation
│   │   ├── model_performance.py # Per-model win rate, R-multiples
│   │   └── denial_accuracy.py   # Elite metric: denial accuracy
│   │
│   ├── visuals/                 # 📈 Visualization & Export
│   │   ├── __init__.py
│   │   ├── replay_chart.py      # TradingView-style candlestick charts
│   │   ├── excel_exporter.py    # Excel workbook export
│   │   ├── trade_3d.py          # 3D R-progression visualization
│   │   └── metrics.py           # Points/pips calculation
│   │
│   └── data_feed/               # Data sources
│       ├── fetch_historical.py  # Yahoo Finance fetcher
│       ├── replay_engine.py     # Historical replay
│       └── live_feed.py         # Real-time feed
│
├── models/                      # ICT model definitions
│   ├── silver_bullet.json
│   ├── mmxm.json
│   ├── unicorn.json
│   ├── venom.json
│   └── 2024_mentorship.json
│
├── engine/                      # Engine configuration
│   ├── nox_core.json            # Core engine rules
│   └── model_priority.json      # Model hierarchy
│
├── resource_data/               # Reference documentation
│   ├── liquidity.json
│   ├── market_structure.json
│   ├── pd_array.json
│   └── macros_time.json
│
├── code/                        # Development notes
│   ├── code.md
│   └── replay.md
│
└── readme/                      # Additional documentation
    ├── NOX_ENGINE.md
    └── nox_name.md
```

---

## 🚫 Non-Negotiables

These rules are HARDCODED into NOX ENGINE:

| # | Rule |
|---|------|
| 1 | **No trades outside killzones** |
| 2 | **Macro bias must be defined before execution** |
| 3 | **Liquidity must be taken before entry** |
| 4 | **Execution is reactionary, never predictive** |
| 5 | **If any required layer fails, execution is denied** |

---

## 🌍 Supported Markets

| Symbol | Market |
|--------|--------|
| `^NDX` | Nasdaq 100 |
| `^GSPC` | S&P 500 |
| `EURUSD=X` | EUR/USD |
| `GBPUSD=X` | GBP/USD |
| `BTC-USD` | Bitcoin |

*Any ticker supported by Yahoo Finance can be used*

---

## 🔮 What NOX ENGINE Is NOT

- ❌ **Not a trading bot** - It does not execute trades
- ❌ **Not a signal service** - It validates YOUR thesis
- ❌ **Not indicator-based** - Time and liquidity govern all
- ❌ **Not predictive** - It reacts to confirmed conditions
- ❌ **Not obsessed with win rate** - R-multiples and expectancy matter more

---

## 💡 Philosophy

> **"NOX ENGINE is watching. 🌑"**

NOX ENGINE embodies the ICT principle that **time governs price**. It removes emotional decision-making by enforcing strict rules around:

1. **When** you can trade (time windows)
2. **What** must happen first (liquidity + structure)
3. **Where** entries are valid (PD arrays)
4. **Why** a setup exists (MMXM narrative)
5. **How** to measure success (R-multiples, not win rate)

The engine is **silent, disciplined, and time-bound**.

### Key Principles

| Principle | Implementation |
|-----------|----------------|
| **Clean** | NOX never sees TP/SL - evaluation is separate |
| **Honest** | All decisions logged with full reasoning |
| **Scalable** | Same rules work across timeframes and markets |

---

## 📊 Latest Performance (Sample)

```
┌────────────────────────────────────────┐
│  Win Rate:        34.33%               │
│  Avg R:           2.09                 │
│  Expectancy:      2.09 R/trade         │
│  Profit Factor:   4.19                 │
│  Fat Tails:       69.6% (3R+ wins)     │
│  Denial Accuracy: 61.74%               │
│  Quality Score:   90/100               │
│  Grade:           🏆 INSTITUTIONAL     │
└────────────────────────────────────────┘
```

---

## 📝 License

Private repository - Internal use only

---

## 🤝 Contributing

1. Follow the existing code structure
2. All engines must be deterministic
3. No look-ahead bias in processing
4. Document all rule changes

---

*Built with ICT methodology. Time reveals. Liquidity confirms. Execution follows.*

**NOX Engine keeps you: clean | honest | scalable**
