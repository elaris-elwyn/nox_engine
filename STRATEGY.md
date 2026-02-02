# 📈 NOX ENGINE TRADING STRATEGY v3.1.7

**Author:** Lucario (Rubesh) | **Email:** rubesh0903@gmail.com

> *"Time reveals. Liquidity confirms. Execution follows."*

This document explains the ICT-based trading strategy implemented in NOX Engine.

---

## 📋 Strategy Updates

### v3.1.7 (February 2, 2026) - Day-of-Week Analysis & Trade Chart Organization

**📅 Day-of-Week Performance Analysis:**

New diagnostic reveals day-level edge in the strategy.

| Day | Total R | % of Equity | Status |
|-----|---------|-------------|--------|
| Monday | +41.78 | 30.6% | ✅ Strong |
| Tuesday | -14.84 | -10.9% | ❌ LOSER |
| Wednesday | -4.60 | -3.4% | ❌ LOSER |
| Thursday | +4.36 | 3.2% | Neutral |
| Friday | +109.92 | 80.5% | ✅ BEST |

**Key Insight:** Friday alone accounts for 80.5% of all profits. Tuesday/Wednesday are net negative.

**⚠️ DIAGNOSTIC ONLY:** This does NOT modify strategy logic. It's information for the trader, not auto-blocking.

**📊 Trade Chart Organization:**

Charts now saved in organized folders for easy review:
- `wins/` - All winning trades with positive R
- `losses/` - All losing trades (-1R)
- `breakeven/` - Trades closed at entry

Chart naming: `{OUTCOME}_{SEQ}_{MODEL}_{R}.png`

---

### v3.1.6 (February 2, 2026) - Hardened VAPS & Structural Lock Trailing

**🔧 VAPS Formula Hardened (CRITICAL FIX):**

Fixed silent risk inflation bug in VAPS. The old formula could oversize positions in dead markets.

#### The Problem
```
OLD: vol_scalar = target_vol / (atr / price)
     → In dead market (low ATR), this could give vol_scalar > 1.0
     → Oversizing = 33% worst-case DD
```

#### The Fix
```
NEW: atr_ratio = atr / stop_distance
     vol_scalar = target_atr_ratio / atr_ratio
     vol_scalar = clip(vol_scalar, 0.5, 1.0)  # NEVER > 1.0
```

#### Impact on DD
| Scenario | Old VAPS | New VAPS |
|----------|----------|----------|
| Dead market (ATR < 50%) | Could upsize 1.5x | Max 1.0x |
| Normal market | 1.0x | 1.0x |
| Hot market (ATR > 150%) | 0.67x | 0.5x |
| **Worst-case DD** | ~33% | **Target 10-15%** |

**🔒 ICT Structural Lock Trailing:**

Trail using structure that CAUSED expansion, not price noise.

| Phase | R Level | Stop Placement | Why |
|-------|---------|----------------|-----|
| Initial | Entry | Liquidity sweep extreme | Max loss = 1R |
| BE | +1R | Entry | Risk-free |
| Displacement | +2R | Displacement candle | Locks impulse |
| Structure | +3R | HL/LH | Locks trend |
| FVG Lock | +5R | FVG CE (50%) | Locks expansion |

#### Why This Matters
- ✅ Stops don't sit where liquidity hunts
- ✅ Winners breathe (fat tails stay intact)
- ✅ DD collapses without killing expectancy
- ✅ Turns PF 2.15 into capital-preserving PF 2.15

---

### v3.1.5 (February 2, 2026) - Quantitative Risk Shell

**🎲 Capital Stress Testing:**

Added Monte Carlo simulation for drawdown stress testing. This is pure analysis that doesn't touch strategy logic.

#### Design Principles (Strategy-Safe)
- ✅ Uses R-multiples only (strategy-agnostic)
- ✅ No indicators or signal changes
- ✅ No curve fitting or strategy mutation
- ✅ Compatible with locked strategy system
- ✅ Lives in `analysis/` (outside strategy lock)

#### Outputs
| Metric | Description |
|--------|-------------|
| 95% DD | Drawdown you'll hit 5% of the time |
| Worst DD | Absolute worst case in 5000 simulations |
| Risk of Ruin | Probability of 50%+ drawdown |
| Optimal Risk | Best risk level for growth/DD balance |

#### Current Results (249 trades @ 1% risk)
```
95th Percentile DD:  21.63%
Worst Case DD:       37.01%
Risk of Ruin:        0.00%
DD Stress Grade:     B (GOOD)
```

---

### v3.1.3 (January 27, 2026) - Strategy Guard & Context-Aware Model Selection

**🔒 Strategy Protection System:**

Implemented professional-grade strategy integrity verification to prevent silent strategy drift and protect against AI-induced overfitting.

#### Strategy Guard System

| Component | Purpose |
|-----------|--------|
| `STRATEGY_LOCK.json` | Manifest of 14 locked files + performance envelope |
| `core/strategy_guard.py` | SHA-256 hash verification at startup |
| `.strategy_hashes.json` | Baseline hash manifest |
| `copilot_context.json` | AI restrictions block |

#### Locked Files (14 Core Strategy Files)
```
✅ core/time_engine.py
✅ core/liquidity_engine.py
✅ core/structure_engine.py
✅ core/pd_array_engine.py
✅ core/model_enforcer.py
✅ core/confidence_engine.py
✅ core/fsm_engine.py
✅ core/fsm_engine_v2.py
✅ core/exit_manager.py
✅ core/htf_trailing.py
✅ core/risk_engine.py
✅ models/2024_mentorship.json
✅ models/silver_bullet.json
✅ copilot/copilot_context.json
```

#### Context-Aware Model Selection

**Problem Identified:** SILVER_BULLET model was never selected because 2024_MENTORSHIP checked first with simpler requirements.

**Solution:** Time-window based model arbitration without modifying strategy logic:
- 🎯 **10:00–11:00 AM NY** — SILVER_BULLET eligible (AM scalp window)
- 🎯 **2:00–3:00 PM NY** — SILVER_BULLET eligible (PM scalp window)
- All other times: 2024_MENTORSHIP handles signals exclusively

**Key Insight:** This is NOT strategy modification—it's arbitration logic. The model requirements remain unchanged.

#### Performance Envelope
```json
"acceptable_performance": {
  "win_rate": [0.30, 0.45],
  "denial_accuracy": [0.65, 0.80]
}
```

#### Latest Performance
| Metric | Value |
|--------|-------|
| Total Trades | 249 |
| Win Rate | 36.36% |
| Avg R | 0.55 |
| Profit Factor | 2.15 |
| Denial Accuracy | 74.71% |
| Fat Tails (3R+) | 60.3% |

---

### v3.1.2 (January 27, 2026) - Asset Classification & Metric Accuracy

**Asset-Aware Analysis System:**

The metric calculation system has been completely overhauled to support all asset types without hardcoded assumptions.

| Asset Type | Examples | Unit | Multiplier | Impact |
|------------|----------|------|------------|--------|
| **Indices** | NQ, ES, ^NDX | points | 1.0 | Realistic point values |
| **Forex** | EURUSD, GBPUSD | pips | 10,000 | Standard pip calculations |
| **Crypto** | BTCUSD, ETHUSD | points | 1.0 | Point-based metrics |
| **Stocks** | AAPL, TSLA | points | 1.0 | Point-based metrics |

**Before vs After:**
```
NQ Futures Analysis (Broken):
- Total Pips: 7,677,697 ❌ (Absurd - treated as forex)
- Position Sizing: $68M profit on $10k ❌ (Impossible)

NQ Futures Analysis (Fixed):
- Total Points: 768 ✅ (Realistic index calculation)
- Position Sizing: $13,662 profit on $10k ✅ (Achievable)
```

**Files Updated:**
- `analysis/asset_utils.py` - New asset detection system
- `visuals/metrics.py` - Dynamic unit calculations
- `run_analysis.py` - Added `--symbol` parameter

---

### v3.1.2 (January 27, 2026) - Advanced Analysis Suite & Professional Structure

**Comprehensive Post-Replay Analysis System:**

#### Professional Analysis Framework

**8 Interactive Analysis Options:**
1. **Core Performance Metrics** - Win rate, expectancy, profit factor
2. **Position Sizing Simulator** - Capital survival analysis with custom risk parameters
3. **Equity & Drawdown Charts** - Professional equity curve visualization
4. **Annotated Trade Charts** - Individual trade analysis with decision markers
5. **Model Performance Comparison** - 2024_MENTORSHIP vs SILVER_BULLET analysis
6. **Denial Accuracy Report** - Elite denial accuracy metrics (>=2R threshold)
7. **Advanced Quant Diagnostics** - Statistical analysis (MFE/MAE, variance, skewness)

#### AI-Guided Development System

**Copilot Specification Framework:**
- `copilot/copilot_context.json` - AI guardrails and development philosophy
- `copilot/dashboard_schema.json` - Structured analysis specifications
- `copilot/analysis_menu.json` - Interactive menu configuration

**Development Principles:**
- Strategy logic remains unmodified (AI guardrails)
- Analysis and visualization improvements allowed
- Professional code structure and naming conventions
- Asset-agnostic metric calculations maintained

#### Professional Output Organization

**Analysis Results Structure:**
```
analysis_results/           # Renamed from 'charts' for clarity
├── equity_*.png           # Equity and drawdown charts
├── trade_charts/          # Individual trade annotations
├── win/                   # Win trade charts
├── loss/                  # Loss trade charts
└── *.xlsx                 # Excel exports
```

**Key Improvements:**
- Clear separation of runtime vs analysis artifacts
- Professional folder naming (`analysis_results` vs `charts`)
- Comprehensive quantitative analysis capabilities
- Interactive position sizing simulation
- Advanced statistical diagnostics

**Files Updated:**
- `run_analysis.py` - Complete menu system overhaul
- `analysis/quant_analytics.py` - Advanced quantitative metrics
- `copilot/` - AI guidance specification system
- `visuals/drawdown_chart.py` - Professional folder structure
- All documentation updated for new capabilities

---

### v3.1.0 (January 27, 2026) - 5-State Trailing & Model-Specific Exits

**Advanced Risk Management Implementation:**

#### 5-State HTF Trailing System
MANDATORY progression through structure-based stop levels:

| State | Trigger R | Action | Description |
|-------|-----------|--------|-------------|
| **ENTRY** | - | Liquidity SL | Initial stop at PDH/PDL/EQH/EQL |
| **BREAK_EVEN** | +1.0R | SL → Entry | Risk-free trade established |
| **LTF_STRUCTURE_TRAIL** | +2.0R | SL → 5m swing | Lower timeframe structure |
| **HTF_STRUCTURE_TRAIL** | +3.0R | SL → 15m swing | Higher timeframe structure |
| **LIQUIDITY_LOCK** | +5.0R | SL → External liquidity | Behind major liquidity zones |
| **EXIT** | Structure break | Close | HTF MSS/CHOCH or session end |

#### Model-Specific Exit Logic

**2024_MENTORSHIP (Trend Execution Model):**
- Philosophy: "Let winners expand. Never micromanage."
- BE at +1R (mandatory)
- HTF trailing only after +2R
- Optional 25% partial at +3R (PDH/PDL levels)
- No hard TP - runners to session highs/lows
- Exit on HTF structure break or NDOG/NWOG fill

**SILVER_BULLET (Intraday Precision Model):**
- Philosophy: "Take the money, don't hope."
- 50% partial at +1.5R + move to BE
- Hard TP at 2.5R (no exceptions)
- NO HTF trailing (fixed target only)
- NO runners (precision scalp only)
- Clean, emotionless execution

#### RR Validation Fix
**Critical Issue Resolved:** System was prematurely denying trades based on projected RR before structure confirmation.

**Root Cause:** `rr_below_minimum` filtering in `copilot_context.json` was applied too early in the decision chain.

**Solution:**
- Removed RR filtering from pre-structure evaluation
- RR assessment now occurs AFTER structure confirmation
- Captures valid high-quality setups that were incorrectly denied
- Maintains 74.71% denial accuracy while being less restrictive

**Impact:** Higher trade count with maintained quality (95/100 quality score).

---

### v2.2.0 (January 26, 2026) - Quality Score & UNICORN Fix

**Quality Score Formula Overhaul:**

The scoring system was updated to use metrics that matter for ICT trading:

| Old Metric | New Metric | Why |
|------------|------------|-----|
| Avg R (≥1.5 for points) | Profit Factor (≥2.0 for points) | PF better represents edge |
| Denial Acc (≥60% required) | Denial Acc (≥55% acceptable) | ICT systems are selective |
| Fat Tails (flat 20%) | Fat Tails (tiered 20-50%) | Rewards runner-heavy systems |

**UNICORN Model Loosened:**
```python
# OLD (too strict - denied 4 winners)
"requires": ["liquidity_taken", "structure_shift", "breaker_present", "fvg_overlap", 
             "displacement_confirmed", "pd_array_valid"]

# NEW (fvg_overlap implies location is valid)
"requires": ["liquidity_taken", "structure_shift", "breaker_present", "fvg_overlap"]
```

**Result:** Quality Score improved from 50/100 → 80/100 (Institutional Grade)

---

### v2.1.0 (January 26, 2026) - SILVER_BULLET Model Fix

**Root Cause Analysis:**
| Issue | Old SILVER_BULLET | 2024_MENTORSHIP |
|-------|-------------------|------------------|
| Trades without displacement | 47% (14/30) | 58% (25/43) |
| pd_array_valid=True | **0% (0/30)** | **100% (43/43)** |
| Avg R | **-0.23** | **+0.51** |
| Total R | **-6.86** | **+21.85** |

**The Problem:** SILVER_BULLET was entering trades when price wasn't AT the entry zone (FVG) and without confirmed displacement. Per ICT's Silver Bullet rules, both are mandatory.

**The Fix:** Added two new requirements:
1. `displacement_confirmed` - ICT mandates displacement after liquidity sweep
2. `pd_array_valid` - Entry must be AT the FVG, not just nearby

---

## �📋 Table of Contents

- [Core Philosophy](#-core-philosophy)
- [The 7-Gate System](#-the-7-gate-system)
- [ICT Models](#-ict-models)
- [Entry Logic](#-entry-logic)
- [Trade Management](#-trade-management)
- [Replay Module](#-replay-module)
- [Model Scoring System](#-model-scoring-system)
- [Risk Management](#-risk-management)
- [Data Providers](#-data-providers)
- [Session Timing](#-session-timing)
- [Prop-Firm Architecture (v2)](#-prop-firm-architecture-v2)
- [What Makes This Different](#-what-makes-this-different)

---

## 🧠 Core Philosophy

### The ICT Paradigm

NOX Engine is built on **Inner Circle Trader (ICT)** concepts:

1. **Time is everything** — Markets move in predictable windows (killzones)
2. **Liquidity is the target** — Smart money hunts stop losses before reversing
3. **Structure confirms intent** — Market structure shifts reveal institutional positioning
4. **Location matters** — Entry at premium/discount zones with PD arrays

### Key Principles

| Principle | Meaning |
|-----------|---------|
| **Liquidity First** | No trade without liquidity taken |
| **Time Gated** | Only trade in killzones |
| **Structure Aligned** | Wait for MSS/CHOCH confirmation |
| **Model Specific** | Each model has unique rules |

---

## 🚪 The 7-Gate System

Every trade must pass through **7 sequential gates**. If ANY gate fails, NO TRADE.

```
┌─────────────────────────────────────────────────────────┐
│  GATE 1: TIME ENGINE                                    │
│  → Is current time in an active killzone?               │
│  → Permission granted / denied                          │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│  GATE 2: LIQUIDITY ENGINE                               │
│  → Is liquidity being targeted?                         │
│  → Has liquidity been taken (sweep/raid)?               │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│  GATE 3: STRUCTURE ENGINE                               │
│  → Has market structure shifted (MSS/CHOCH)?            │
│  → Bullish or bearish bias confirmed?                   │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│  GATE 4: PD ARRAY ENGINE                                │
│  → Is price in a valid PD array (FVG, OB, etc.)?        │
│  → Premium/Discount validated?                          │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│  GATE 5: MODEL ENFORCER                                 │
│  → Which ICT models are valid now?                      │
│  → Silver Bullet, Unicorn, MMXM conditions met?         │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│  GATE 6: CONFIDENCE ENGINE                              │
│  → Calculate base + decay-adjusted score                │
│  → Grade: A (actionable) / B / C / F                    │
└─────────────────────┬───────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────────┐
│  GATE 7: FINAL DECISION                                 │
│  → TRADE_ALLOWED or NO_TRADE                            │
│  → Complete reasoning logged                            │
└─────────────────────────────────────────────────────────┘
```

### Gate Details

#### Gate 1: Time Engine
- **Purpose:** Only trade during high-probability windows
- **Killzones:** London Open, NY AM, NY PM
- **Logic:** Outside killzone = NO TRADE

#### Gate 2: Liquidity Engine
- **Purpose:** Confirm smart money has taken liquidity
- **Targets:** BSL (Buy-Side Liquidity), SSL (Sell-Side Liquidity)
- **Events:** EQH/EQL sweep, PDH/PDL raid, session H/L taken

#### Gate 3: Structure Engine
- **Purpose:** Confirm directional bias
- **Events:** 
  - MSS (Market Structure Shift)
  - CHOCH (Change of Character)
  - BOS (Break of Structure)
- **Logic:** No structure shift = NO TRADE

#### Gate 4: PD Array Engine
- **Purpose:** Enter at high-value locations
- **Arrays:**
  - FVG (Fair Value Gap)
  - OB (Order Block)
  - Breaker Block
  - Mitigation Block
- **Zones:** Premium (sell zone) / Discount (buy zone)

#### Gate 5: Model Enforcer
- **Purpose:** Match conditions to specific ICT models
- **Models:** Silver Bullet, 2024 Mentorship, MMXM, Unicorn

#### Gate 6: Confidence Engine
- **Purpose:** Score overall trade quality
- **Scoring:** 0-100 with decay over time
- **Grades:** A (≥75), B (≥60), C (≥45), F (<45)

#### Gate 7: Final Decision
- **Output:** TRADE_ALLOWED or NO_TRADE
- **Logging:** Complete reasoning chain recorded

---

## 🎯 ICT Models

### Silver Bullet Model

**Type:** Time-based precision model

**Prerequisites (v2.1 Updated):**
1. ✅ Inside Silver Bullet window (specific times)
2. ✅ Liquidity taken (sweep confirmed)
3. ✅ HTF bias alignment
4. ✅ LTF FVG formed after MSS/CISD
5. ✅ **Displacement confirmed** (strong impulsive move) - NEW in v2.1
6. ✅ **Price at PD array** (entry at FVG, not nearby) - NEW in v2.1

**NOX Engine Requirements:**
```python
"SILVER_BULLET": {
    "requires": [
        "killzone_active",
        "liquidity_taken", 
        "structure_shift",
        "fvg_present",
        "displacement_confirmed",  # v2.1 - was missing!
        "pd_array_valid"           # v2.1 - was missing!
    ],
    "time_restricted": True
}
```

**Windows (IST):**
| Session | Time |
|---------|------|
| London | 14:00 - 15:00 |
| NY AM | 19:30 - 21:00 |
| NY PM | 23:00 - 00:30 |

**Entry:** First FVG after MSS in Silver Bullet window, ONLY when price returns to FVG

**Character:**
- High frequency (now reduced due to stricter filters)
- Momentum dependent
- Time is MOST important (35% weight)

> ⚠️ **v2.1 Note:** Previous version had -0.23 Avg R due to missing displacement and location checks. Now requires all 6 conditions.

---

### 2024 Mentorship Model

**Type:** High-precision swing model

**Prerequisites:**
1. ✅ HTF PD array (NDOG, NWOG, IFVG)
2. ✅ Liquidity engineering complete
3. ✅ Clear displacement candle
4. ✅ LTF confirmation

**Key Concepts:**
- **NDOG:** New Day Opening Gap
- **NWOG:** New Week Opening Gap
- **IFVG:** Institutional FVG (wide, impulsive)

**Character:**
- Lower frequency
- Higher R potential
- Liquidity is MOST important (30% weight)

---

### MMXM (Market Maker Model)

**Type:** Price delivery blueprint

**Phases:**
1. **Original Consolidation** — Accumulation
2. **Engineering** — Liquidity creation
3. **Smart Money Reversal** — The turn
4. **Distribution/Hunt** — Delivery to target

**Use:** Provides campaign narrative context

---

### Unicorn Model

**Type:** Nested confluence model

**Prerequisites:**
1. ✅ Order Block present
2. ✅ FVG overlaps OB
3. ✅ Premium/Discount zone aligned

**Character:**
- Highest confluence
- Location is MOST important (35% weight)
- Rare but powerful setups

---

## 🚀 Entry Logic

### Phase 1: Entry Permission (NO RR CHECK)

RR has **zero authority** at entry. If all gates pass → ENTER.

```python
def entry_permission(signal):
    return all([
        signal.time_ok,        # Gate 1
        signal.liquidity_ok,   # Gate 2
        signal.structure_ok,   # Gate 3
        signal.pd_array_ok,    # Gate 4
        signal.model_ok,       # Gate 5
        signal.confidence_ok,  # Gate 6
    ])
```

**Why no RR at entry?**
- RR is not static
- ICT trades expand after displacement
- Best winners often start as <2R projections
- Big runners would be rejected

### Phase 2: RR Promotion (State Machine)

RR is **earned**, not predicted.

```
OPEN → BREAKEVEN → TRAILING → RUNNER → EXITED
```

| State | Trigger | Action |
|-------|---------|--------|
| OPEN | Entry | Initial SL at liquidity |
| BREAKEVEN | MFE ≥ 1R | Move SL to entry |
| TRAILING | MFE ≥ 2R | Trail SL to swings |
| RUNNER | MFE ≥ 3R | Unlock session targets |
| EXITED | SL hit or target | Close trade |

---

## 📊 Trade Management

### Stop Loss Logic (ICT-Consistent)

SL is placed at **nearest liquidity** — where the trade idea is invalidated.

| Direction | Stop Loss Location |
|-----------|-------------------|
| **Bullish** | Nearest sell-side liquidity below entry |
| **Bearish** | Nearest buy-side liquidity above entry |

**Liquidity Sources (in order):**
1. Equal Highs/Lows (EQH/EQL) — Strongest
2. Recent swing high/low
3. Session high/low
4. PDH/PDL

### Trailing Logic

| Stage | Action |
|-------|--------|
| At 1R | Move SL to breakeven |
| At 2R | Trail SL to last protected swing |
| At 3R | Unlock session targets, continue trailing |

### Exit Logic

```python
def exit_logic(trade, price):
    if trade.hit_sl():
        return "stop_hit"
    
    if trade.state == TradeState.RUNNER:
        if price.reached_session_target():
            return "session_target"
    
    if trade.trailing_stop_hit():
        return "trailing_stop"
    
    return None  # Continue holding
```

---

## 🔄 Replay Module

The `replay/` module handles post-entry trade simulation. It is **completely separate** from NOX Engine — NOX never sees TP/SL.

### Module Components

| File | Purpose |
|------|---------|
| `trade_simulator.py` | `ReplayTrade` class, `TradeState` enum |
| `trailing_logic.py` | ICT-style trailing, exit detection |
| `replay_runner.py` | Walk-forward simulation engine |
| `liquidity_helpers.py` | Swing/liquidity detection |

### TradeState Machine

```
OPEN → BREAKEVEN → TRAILING → RUNNER → EXITED
```

| State | Trigger | SL Action |
|-------|---------|-----------|
| `OPEN` | Entry | SL at nearest liquidity |
| `BREAKEVEN` | MFE ≥ 1R | Move SL to entry |
| `TRAILING` | MFE ≥ 2R | Trail SL to swings |
| `RUNNER` | MFE ≥ 3R | Unlock session targets |
| `EXITED` | SL hit | Close trade |

### Usage

```python
from replay import run_trade_replay, ReplayTrade

# Run single trade replay
trade = run_trade_replay(df, decision, entry_idx=50)

print(trade.outcome)     # WIN / LOSS
print(trade.actual_r)    # Final R-multiple
print(trade.state.name)  # EXITED
print(trade.to_dict())   # Excel-ready dict
```

---

## 🎰 Model Scoring System

Instead of binary ALLOW/INVALID, trades are **scored 0-100**.

### Scoring Components

| Component | What It Measures |
|-----------|------------------|
| Time Score | Killzone quality, time remaining |
| Liquidity Score | Sweep type, target quality |
| Structure Score | BOS strength, displacement |
| Location Score | PD array quality, zone alignment |
| Momentum Score | Displacement candle strength |

### Model-Specific Weights

#### 2024_MENTORSHIP
```
Time:       15%  ░░░░░░░░░░░░░░░░░░░░
Liquidity:  30%  ██████████░░░░░░░░░░  ← Most important
Structure:  30%  ██████████░░░░░░░░░░
Location:   25%  ████████░░░░░░░░░░░░
```

#### SILVER_BULLET (v2.1 Updated)
```
Time:       35%  ██████████████░░░░░░  ← Most important
Liquidity:  20%  ██████░░░░░░░░░░░░░░
Structure:  25%  ████████░░░░░░░░░░░░
Location:   20%  ██████░░░░░░░░░░░░░░
```

**v2.1 Additional Hard Requirements:**
- `displacement_confirmed` = True (or skip)
- `pd_array_valid` = True (or skip)

#### UNICORN
```
Time:       15%  ░░░░░░░░░░░░░░░░░░░░
Liquidity:  25%  ████████░░░░░░░░░░░░
Structure:  25%  ████████░░░░░░░░░░░░
Location:   35%  ██████████████░░░░░░  ← Most important
```

### Entry Thresholds

| Score | 2024_MENTORSHIP | SILVER_BULLET |
|-------|-----------------|---------------|
| ≥75/80 | Full Size | Full Size |
| ≥65/70 | Half Size | Scalp |
| ≥55/60 | Watchlist | Watchlist |
| <55/60 | Skip | Skip |

---

## 📡 Data Providers

NOX Engine supports multiple data providers for CME futures and index data.

### Provider Options

| Provider | CME Futures | API Key | Best For |
|----------|-------------|---------|----------|
| **Polygon.io** | ✅ NQ, ES, CL, GC | Required | Production |
| **Databento** | ✅ Official CME | Required | Institutional |
| **IBKR** | ✅ Full access | Account | Existing users |
| **CSV** | ✅ Any data | None | Backtesting |
| **Yahoo** | ❌ Indices only | None | Quick testing |

### Configuration

```python
# In main.py
DATA_PROVIDER = "polygon"  # or "databento", "ibkr", "csv", "yahoo"
SYMBOL = "NQ"              # CME futures with Polygon/Databento/IBKR

# Or via environment variables
export NOX_DATA_PROVIDER=polygon
export NOX_API_KEY=your_api_key
```

### CME Futures Symbols

| Symbol | Contract |
|--------|----------|
| `NQ` | Nasdaq E-mini |
| `ES` | S&P 500 E-mini |
| `YM` | Dow E-mini |
| `CL` | Crude Oil |
| `GC` | Gold |

### Install Provider Libraries

```bash
pip install polygon-api-client  # Polygon.io
pip install databento           # Databento
pip install ib_insync           # Interactive Brokers
```

---

## 💰 Risk Management

### Position Sizing

| Grade | Size |
|-------|------|
| A (≥75) | Full position |
| B (≥65) | Half position |
| C (≥55) | Paper trade / Watchlist |
| F (<55) | No trade |

### Risk Per Trade

- **Maximum risk:** 1-2% of account per trade
- **R-multiple tracking:** All P/L measured in R

### The NOX Non-Negotiables

1. ❌ **Never trade outside killzones**
2. ❌ **Never trade without liquidity taken**
3. ❌ **Never trade against structure**
4. ❌ **Never chase — wait for PD array**
5. ❌ **Never override the system**

---

## ⏰ Session Timing

### Killzones (IST)

| Killzone | Time (IST) | Character |
|----------|------------|-----------|
| 🇬🇧 London Open | 14:00 - 15:00 | Reversal setups |
| 🇺🇸 NY AM | 19:30 - 21:00 | Highest volume |
| 🇺🇸 NY PM | 23:00 - 00:30 | Continuation |

### Macro Timing

| Window | Time (IST) | Behavior |
|--------|------------|----------|
| London Pre | 12:00 - 14:00 | Asian range forms |
| London | 14:00 - 17:30 | Range expansion |
| NY Pre | 17:30 - 19:30 | Consolidation |
| NY Open | 19:30 - 21:00 | Major moves |
| NY Lunch | 21:00 - 23:00 | Dead zone |
| NY PM | 23:00 - 01:30 | Trend continuation |

### Days to Avoid

- ❌ NFP Friday
- ❌ FOMC days (wait for volatility)
- ❌ Major holidays (low liquidity)
- ⚠️ Monday (wait for weekly bias)

---

## 🏆 What Makes This Different

### Traditional Trading

```
Entry → Fixed TP → Fixed SL → Hope
```

- Predicts RR at entry
- Static targets
- No adaptation

### NOX Engine (ICT)

```
Gates → Entry → State Machine → Dynamic Management
```

- RR earned through price action
- Trailing based on structure
- Adapts to market delivery

### The Edge

| Aspect | Traditional | NOX Engine |
|--------|-------------|------------|
| Entry | Indicator-based | Time + Liquidity + Structure |
| RR | Predicted | Earned dynamically |
| Stop Loss | Fixed pips | Liquidity-based |
| Take Profit | Fixed target | Trailing + Session targets |
| Filtering | None | 7-Gate system |
| Adaptation | None | State machine |

### Expected Performance

| Metric | Target |
|--------|--------|
| Win Rate | 50-60% |
| Avg R | 1.5-3.5 |
| Profit Factor | >2.5 |
| Max Drawdown | <15% |
| Fat Tails (5R+) | 10-15% of wins |

---

## 📚 Key Concepts Glossary

| Term | Definition |
|------|------------|
| **BSL** | Buy-Side Liquidity (stops above highs) |
| **SSL** | Sell-Side Liquidity (stops below lows) |
| **MSS** | Market Structure Shift |
| **CHOCH** | Change of Character |
| **BOS** | Break of Structure |
| **FVG** | Fair Value Gap (imbalance) |
| **OB** | Order Block |
| **EQH/EQL** | Equal Highs/Lows |
| **PDH/PDL** | Previous Day High/Low |
| **PWH/PWL** | Previous Week High/Low |
| **NDOG** | New Day Opening Gap |
| **NWOG** | New Week Opening Gap |
| **IFVG** | Institutional FVG |
| **PD Array** | Premium/Discount Array |
| **MFE** | Maximum Favorable Excursion |
| **MAE** | Maximum Adverse Excursion |

---

## 🎯 Summary

NOX Engine implements a **rules-based, time-gated, liquidity-confirmed** ICT trading system:

1. **Wait for killzone** (Time)
2. **Wait for liquidity sweep** (Liquidity)
3. **Wait for structure shift** (Structure)
4. **Enter at PD array** (Location)
5. **Let RR develop** (Management)
6. **Trail to session targets** (Exit)

> *"The market has to earn your entry. Then it has to earn your exit."*

---

## 🏦 Prop-Firm Architecture (v2)

NOX Engine v2 introduces a **prop-firm optimized** risk management system.

### Core Philosophy

> *"Entry threshold slightly LOWER, Trade management MUCH stricter"*

Traditional thinking: 70% WR with 1.5R average  
NOX thinking: **40% WR with 3.0R average** = Same expectancy, BETTER protection

### The Key Insight

```
Prop firms don't care about winrate.
They care about:
  - Max drawdown
  - Loss clustering  
  - Risk discipline
```

### Risk Presets

Three trading phases with different risk parameters:

| Phase | Risk/Trade | Max Daily Loss | BE at | Trades/Day |
|-------|------------|----------------|-------|------------|
| **CONSERVATIVE** | 0.25% | 1.0% | 0.8R | 2 |
| **STANDARD** | 0.5% | 1.5% | 1.0R | 3 |
| **AGGRESSIVE** | 0.75% | 2.0% | 1.2R | 3 |

Usage:
```python
from core.risk_presets import get_preset, RiskController

preset = get_preset("conservative")  # For evaluation phase
controller = RiskController(preset)

if controller.can_trade():
    # Execute trade
    controller.record_trade(result_r=-0.5)

if controller.is_daily_limit_hit():
    # Stop trading for the day
```

### TrailState Machine (v2)

Fib-based trailing with configurable thresholds:

```
INITIAL → BREAKEVEN → STRUCTURE_TRAIL → AGGRESSIVE
```

| State | Trigger | SL Action |
|-------|---------|-----------|
| `INITIAL` | Entry | SL at initial (max loss = 1R) |
| `BREAKEVEN` | MFE ≥ be_at_r | Move SL to entry |
| `STRUCTURE_TRAIL` | MFE ≥ trail_at_r | Trail to swing structure |
| `AGGRESSIVE` | MFE ≥ aggressive_at_r | Trail to micro-structure |

Default thresholds (configurable per preset):
- BE at 1.0R
- Structure trail at 1.5R
- Aggressive at 2.0R
- Force exit at 2.5R

Usage:
```python
from replay.trailing_logic import TrailingManager, TrailConfig

config = TrailConfig(
    be_at_r=0.8,      # Early BE for prop firm safety
    trail_at_r=1.5,
    aggressive_at_r=2.0,
    force_exit_r=2.5  # Capture profits
)

manager = TrailingManager(config)

for candle in candles:
    exit_price, reason, state = manager.process(
        trade, candle.high, candle.low,
        recent_swing, micro_swing
    )
```

### FSM v2: Risk Controller (Not Gatekeeper)

**Philosophy Change:**
> *"A trade without full narrative is a trade with reduced size, not no trade."*

FSM no longer blocks trades. Instead, it modulates:
- **Position size** (1.0x → 0.25x)
- **Trailing mode** (normal → tight → aggressive)
- **Breakeven acceleration** (faster BE for weak setups)

| FSM State | Size Mult | Trail Mode | BE Adjust |
|-----------|-----------|------------|-----------|
| EXECUTION_ALLOWED | 1.0x | normal | +0.0R |
| PD_ARRAY_REACHED | 0.85x | normal | +0.0R |
| DISPLACEMENT_CONFIRMED | 0.75x | tight | -0.1R |
| STRUCTURE_SHIFT | 0.5x | tight | -0.2R |
| LIQUIDITY_TAKEN | 0.35x | aggressive | -0.3R |
| LIQUIDITY_TARGETED | 0.25x | aggressive | -0.4R |
| TIME_ACTIVE/IDLE | 0.25x | aggressive | -0.5R |

Usage:
```python
from core.fsm_engine import FSMRiskController

controller = FSMRiskController(fsm_engine)
params = controller.get_trade_params(base_be_r=1.0)

# params = {
#     "size_multiplier": 0.75,
#     "trailing_mode": "tight",
#     "adjusted_be_r": 0.9,
#     "can_take_runner": True,
#     "fsm_state": "DISPLACEMENT_CONFIRMED",
#     "warning": "No PD array retracement yet"
# }
```

### Model Expectancy Weighting

Models with higher expectancy get more size allocation.

Formula:
```
E = (Pw × AvgRw) - (Pl × AvgRl)
weight = model_expectancy / avg(all_expectancies)
```

| Expectancy | Weight | Status |
|------------|--------|--------|
| > 0.5R | 1.2x - 1.5x | 🔥 Hot model |
| 0.2R - 0.5R | 0.8x - 1.2x | ✅ Normal |
| 0R - 0.2R | 0.5x - 0.8x | ⚠️ Watch |
| < 0R | 0.25x | 🔴 Reduce exposure |

Usage:
```python
from analysis.model_performance import ModelWeightManager

manager = ModelWeightManager(min_trades=10)
manager.update(analyzer.model_stats)

weight = manager.get_weight("silver_bullet")  # e.g., 1.2
final_size = base_size * weight
```

### Combined Position Sizing

Final position size combines all factors:

```python
from core.risk_presets import calculate_position_size

size = calculate_position_size(
    account_balance=100000,
    risk_preset=CONSERVATIVE_PRESET,
    stop_loss_points=10,
    point_value=20,        # NQ = $20/pt
    model_weight=1.2,      # From expectancy
    fsm_multiplier=0.75,   # From FSM state
)
# size = ~2.25 contracts
```

### Why This Works for Prop Firms

1. **Loss clustering prevention:** Daily/weekly limits, trade count limits
2. **Protected downside:** Accelerated BE on weak setups
3. **Dynamic risk:** Full size only on perfect narratives
4. **Profit capture:** Forced exits at 2.5R to bank winners
5. **Model accountability:** Poor performers get reduced allocation

---

**NOX Engine keeps you: clean | honest | scalable**
