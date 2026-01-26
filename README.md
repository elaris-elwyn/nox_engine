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

### Step 3: Review Results

After execution completes:
- Check terminal output for decision summary
- Review `nox_log.json` for complete audit trail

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

---

## 💡 Philosophy

> **"NOX ENGINE is watching. 🌑"**

NOX ENGINE embodies the ICT principle that **time governs price**. It removes emotional decision-making by enforcing strict rules around:

1. **When** you can trade (time windows)
2. **What** must happen first (liquidity + structure)
3. **Where** entries are valid (PD arrays)
4. **Why** a setup exists (MMXM narrative)

The engine is **silent, disciplined, and time-bound**.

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
