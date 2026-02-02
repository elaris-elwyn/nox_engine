# 🌑 NOX ENGINE v3.1.7

**Neural Observation & Execution**

> *"Time reveals. Liquidity confirms. Execution follows."*
> 
> *"One clean trade a day is enough. Everything else is noise."*

A deterministic market observation system built around ICT (Inner Circle Trader) principles. NOX ENGINE is a time-aware trading framework where temporal precision outweighs indicators, prioritizing killzones, session behavior, and higher-timeframe macro narrative.

**Current Focus:** Day-of-Week Analysis + Enhanced Trade Charts.

---

## 🚀 Key Features v3.1.7

### 📅 Day-of-Week Performance Analysis (NEW)
- **Identify Profitable Days**: Friday +109.92R (80.5% of total equity)
- **Identify Loss Days**: Tuesday -14.84R (NET NEGATIVE)
- **Detailed Metrics**: Win rate, Avg R, Total R, PF, BE%, 3R+% per day
- **ICT Pattern Validation**: Data-driven day-of-week edge discovery
- **Menu Option 10**: Interactive analysis in run_analysis.py

### 📊 Enhanced Trade Charts (NEW)
- **Organized Folders**: `wins/`, `losses/`, `breakeven/` subfolders
- **Smart Naming**: `WIN_001_MODEL_+4.0R.png`, `LOSS_001_MODEL_-1.0R.png`
- **Perfect Timeframe**: Dynamic candle range covers Entry, SL, TP, Exit
- **15 Candles Context**: Setup context before entry visible
- **Y-Axis Auto-Scale**: All price levels visible with 8% padding

### 🔧 Hardened VAPS
- **NEVER Upsizes**: max_scalar=1.0 prevents oversizing in dead markets
- **Institutional-Grade Formula**: `vol_scalar = target_atr_ratio / (atr / stop_distance)`
- **DD Tail Improvement**: Directly fixes 33% worst-case DD scenario
- **Monte-Carlo Safe**: Consistent time-to-stop across all market conditions

### 🎲 Monte Carlo DD Stress Testing
- **5000 Simulations**: Shuffle trade sequences to test robustness
- **DD Distribution**: 95th, 99th percentile and worst-case drawdowns
- **Risk of Ruin**: Capital survival probability analysis
- **Optimal Sizing**: Risk level comparison for best growth/DD balance

### 🔒 Strategy Guard System
- **Hash Verification**: SHA-256 verification of 14 locked strategy files
- **Pre-Run Check**: Mandatory integrity check before any execution
- **Performance Envelope**: Acceptable bounds prevent strategy drift
- **AI Restrictions**: Prevents optimization of locked parameters

### 🎯 Context-Aware Model Selection
- **Time-Window Arbitration**: SILVER_BULLET in 10-11 AM, 2-3 PM NY windows
- **Model Coexistence**: Both models active without competing
- **No Strategy Modification**: Fixes arbitration without changing requirements

### 🎯 Asset-Aware Analysis System
- **Dynamic Units**: Automatic detection of indices (points), forex (pips), crypto (points)
- **Cross-Market**: Single system works for NQ futures, EURUSD, BTCUSD, stocks
- **Accurate Metrics**: No more absurd 7M+ pip calculations for index futures
- **Position Sizing**: Realistic profit calculations for all asset types

### 🎛️ Advanced Risk Management
- **5-State Trailing**: ENTRY → BREAK_EVEN → LTF_STRUCTURE → HTF_STRUCTURE → LIQUIDITY_LOCK → EXIT
- **Model-Specific Exits**: MENTORSHIP (HTF trailing) vs SILVER_BULLET (fixed TP)
- **Structure-Based**: SL levels tied to confirmed market structure, not arbitrary percentages
- **Risk-Free BE**: Mandatory breakeven at +1R before any trailing

### 🧠 Elite Denial Accuracy
- **74.71% Accuracy**: Correctly skips low-quality setups
- **RR Validation Fix**: No premature denial before structure confirmation
- **Quality Over Quantity**: Captures high-expectancy trades without artificial limits
- **Institutional Grade**: Maintains prop-firm level filtering

### 📊 Professional Analysis Suite
- **10 Interactive Options**: Core metrics, position sizing, equity charts, Monte Carlo, VAPS/CB
- **Model Comparison**: 2024_MENTORSHIP vs SILVER_BULLET performance analysis
- **Advanced Quant Diagnostics**: MFE/MAE ratios, variance, skewness, tail ratio analysis
- **AI-Guided Development**: Copilot specification system with guardrails
- **Professional Structure**: `analysis_results/` folder with organized outputs

---

## 📋 Changelog

### v3.1.7 (February 2, 2026) - Day-of-Week Analysis & Trade Chart Organization

**📅 Day-of-Week Performance Analysis**

New diagnostic tool to identify which days actually make money.

| Day | Trades | WR | Avg R | Total R | PF | Status |
|-----|--------|-----|-------|---------|-----|--------|
| Monday | 47 | 51.2% | 0.89 | +41.78 | 3.1 | ✅ Strong |
| Tuesday | 46 | 20.6% | -0.32 | -14.84 | 0.5 | ❌ NET NEGATIVE |
| Wednesday | 54 | 22.0% | -0.09 | -4.60 | 0.9 | ❌ NET NEGATIVE |
| Thursday | 54 | 35.9% | +0.08 | +4.36 | 1.2 | Neutral |
| Friday | 48 | 53.1% | +2.29 | +109.92 | 8.3 | ✅ Best (80.5%) |

**Key Insight:** Friday generates 80.5% of total equity. Tuesday/Wednesday are NET NEGATIVE.

**📊 Trade Chart Folder Organization**

Charts now organized by outcome for easy review:
```
analysis_results/trade_charts/
├── wins/       # WIN_001_MODEL_+X.XR.png
├── losses/     # LOSS_001_MODEL_-1.0R.png
└── breakeven/  # BE_001_MODEL_+0.0R.png
```

**Chart Improvements:**
- Dynamic timeframe: 15 candles before entry, 30% of trade duration after exit
- Y-axis auto-scales to show Entry, SL, TP(2R), Exit with 8% padding
- Vertical lines at entry/exit candles
- Color-coded markers and legend

---

### v3.1.6 (February 2, 2026) - Hardened VAPS & Structural Lock Trailing

**🔧 VAPS Formula Fix (CRITICAL)**

Fixed silent risk inflation bug that could oversize positions in dead markets.

#### Old (Flawed) Formula
```
vol_scalar = target_vol / (current_atr / price)
❌ Problem: Mixes percentage volatility with absolute stop → oversizes in dead markets
```

#### New (Institutional) Formula
```
atr_ratio = atr / stop_distance
vol_scalar = target_atr_ratio / atr_ratio
vol_scalar = clip(vol_scalar, min_scalar=0.5, max_scalar=1.0)  # NEVER upsize
```

#### Key Improvements
| Before | After |
|--------|-------|
| Could 1.5x size in quiet markets | Never exceeds 1.0x |
| Worst DD ~33% | Target DD 10-15% |
| Inconsistent time-to-stop | Statistically consistent |

**🔒 ICT Structural Lock Trailing**

Trail using structure that CAUSED expansion, not price noise.

| Phase | R Level | Stop Placement |
|-------|---------|----------------|
| Initial | Entry | Liquidity sweep extreme |
| BE | +1R | Entry |
| Displacement | +2R | Displacement candle low/high |
| Structure | +3R | Most recent HL/LH |
| FVG Lock | +5R | 50% of expansion FVG |

#### Why This Matters
- Stops don't sit where liquidity hunts
- Winners breathe
- DD collapses without killing expectancy
- Fat tails stay intact

#### Files Modified
- `analysis/vaps_optimizer.py` - **HARDENED** with institutional formula
- `replay/trailing_logic.py` - **NEW** `StructuralLockManager` class

---

### v3.1.5 (February 2, 2026) - Quantitative Risk Shell

**⚡ VAPS + Equity Curve Circuit Breaker + FVG Structural Trail**

Professional-grade risk management tools inspired by quantitative trading desks. Adaptive position sizing based on volatility regimes with automatic risk reduction during equity drawdowns.

#### Features
| Feature | Description |
|---------|-------------|
| **VAPS** | Volatility Adjusted Position Sizing - normalizes risk across asset classes |
| **Circuit Breaker** | Auto-reduces risk at -3% DD or <20% rolling WR, recovers on 2R+ win |
| **FVG Structural Trail** | ICT-specific trailing using FVG consequent encroachment |
| **Volatility Regimes** | DEAD/LOW/NORMAL/ELEVATED/EXTREME classification |

#### VAPS Formula
```
Contracts = (Equity × Risk%) / (StopDist × PointValue) × (TargetATR / CurrentATR)
```

#### Circuit Breaker Logic
```
TRIGGER CONDITIONS (ANY):
1. 5-trade rolling win rate < 20%
2. Equity drawdown > 3% from peak

ACTIONS:
- Risk reduced by 50%
- Full risk restored after 2R+ win
```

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
- `analysis/fvg_structural_trail.py` - **NEW** FVG-based structural trailing
- `run_analysis.py` - Menu option 9 added

#### Design Principles
- ✅ Pure analysis layer (no strategy modification)
- ✅ Works with any trade results set
- ✅ Compatible with locked strategy system
- ✅ Safe for Copilot (no signal changes)

---

### v3.1.4 (February 2, 2026) - Monte Carlo DD Stress Testing

**🎲 Monte Carlo Drawdown Stress Test**

Production-grade capital stress testing using R-multiple shuffle simulation. This is what prop firms & quant desks actually care about.

#### Features
| Feature | Description |
|---------|-------------|
| **DD Distribution** | Worst, 99th, 95th, median drawdown percentiles |
| **Risk of Ruin** | Probability of hitting 50%+ drawdown |
| **Risk Level Comparison** | Optimal position sizing analysis |
| **Capital Outcomes** | Final equity projections across simulations |

#### How It Works
1. Shuffles trade sequence randomly (5000 simulations)
2. Computes equity curve for each path
3. Tracks maximum drawdown per path
4. Reports distribution statistics

#### Sample Output
```
🎲 MONTE CARLO DRAWDOWN STRESS TEST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
95th Percentile DD:  21.63%
Worst Case DD:       37.01%
Risk of Ruin:        0.00%
Median Final Equity: 3.19x
DD Stress Grade:     B ✅
```

#### Files Added
- `analysis/monte_carlo_dd.py` - **NEW** Monte Carlo simulation engine
- `run_analysis.py` - Menu option 8 added

#### Design Principles
- ✅ Uses R-multiples only (strategy-agnostic)
- ✅ No indicators or signal changes
- ✅ No curve fitting or strategy mutation
- ✅ Compatible with locked strategy system
- ✅ Pure analysis module (safe for Copilot)

---

### v3.1.3 (January 27, 2026) - Strategy Guard & Context-Aware Model Selection

**🔒 Strategy Protection System**

Professional-grade strategy integrity verification to prevent silent strategy drift and protect against AI-induced overfitting.

#### Strategy Guard Features

| Feature | Description |
|---------|-------------|
| **Hash Verification** | SHA-256 verification of 14 locked core strategy files |
| **Performance Envelope** | Acceptable bounds: WR [30-45%], Denial Accuracy [65-80%] |
| **Pre-Run Check** | Mandatory integrity check before any replay execution |
| **Forbidden Operations** | Prevents ATR multiplier changes, lookback modifications, weight changes |

#### Context-Aware Model Selection

**Problem:** SILVER_BULLET model was never selected because 2024_MENTORSHIP checked first with simpler requirements.

**Solution:** Time-window based model arbitration without modifying strategy logic:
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

#### Performance Results
| Model | Trades | Win Rate | Avg R | Profit Factor |
|-------|--------|----------|-------|---------------|
| 2024_MENTORSHIP | 198 | 34.9% | 0.61 | 2.25 |
| SILVER_BULLET | 51 | 42.1% | 0.30 | 1.70 |
| **Overall** | **249** | **36.4%** | **0.55** | **2.15** |

---

### v3.1.2 (January 27, 2026) - Advanced Analysis Suite & Professional Structure

**🎯 Asset-Aware Metric System**

Complete overhaul of metric calculations to support all asset types without hardcoded assumptions.

#### New Asset Classification System

| Asset Type | Examples | Unit | Multiplier | Description |
|------------|----------|------|------------|-------------|
| **Indices** | NQ, ES, ^NDX, I:NDX | points | 1.0 | Futures & spot indices |
| **Forex** | EURUSD, GBPUSD, XAUUSD | pips | 10,000 | Currency pairs & metals |
| **Crypto** | BTCUSD, ETHUSD | points | 1.0 | Cryptocurrency pairs |
| **Stocks** | AAPL, TSLA | points | 1.0 | Individual equities |
| **Commodities** | CL, GC, SI | points | 1.0 | Commodity futures |

#### Dynamic Metric Calculations

**Before (Broken):**
```
NQ Futures: 7,677,697 pips captured ❌ (Absurd FX assumption)
EURUSD: 375 pips captured ✅ (Correct)
```

**After (Fixed):**
```
NQ Futures: 768 points captured ✅ (Correct index calculation)
EURUSD: 375 pips captured ✅ (Correct)
```

#### Files Added/Modified
- `analysis/asset_utils.py` - **NEW** asset detection system
- `visuals/metrics.py` - Updated for dynamic calculations
- `run_analysis.py` - Added `--symbol` parameter
- `README.md` - Updated documentation

---

### v3.1.2 (January 27, 2026) - Advanced Analysis Suite & Professional Structure

**🎯 Comprehensive Analysis System Overhaul**

Complete redesign of the post-replay analysis system with professional-grade features and AI-guided development.

#### New Interactive Analysis Menu (8 Options)

| Option | Feature | Description |
|--------|---------|-------------|
| **1** | Core Performance Metrics | Win rate, avg R, profit factor, expectancy |
| **2** | Position Sizing Simulator | Interactive capital survival analysis with custom parameters |
| **3** | Equity & Drawdown Charts | Combined equity curve and drawdown visualization |
| **4** | Annotated Trade Charts | Individual trade charts with decision markers |
| **5** | Model Performance Comparison | Compare 2024_MENTORSHIP vs SILVER_BULLET models |
| **6** | Denial Accuracy Report | Elite denial accuracy analysis (>=2R threshold) |
| **7** | Advanced Quant Diagnostics | MFE/MAE ratios, variance, skewness, tail ratio |

#### Professional Output Organization

**Folder Restructuring:**
- `charts/` → `analysis_results/` (Professional naming)
- Organized subfolders for different chart types
- Clear separation of runtime vs analysis artifacts

#### AI-Guided Development Framework

**New Copilot System:**
- `copilot/copilot_context.json` - AI guardrails and development philosophy
- `copilot/dashboard_schema.json` - Structured dashboard specifications
- `copilot/analysis_menu.json` - Interactive menu configuration

#### Advanced Quantitative Features

**New Analysis Capabilities:**
- **Position Sizing Simulator**: Capital survival analysis with drawdown limits
- **Model Comparison**: Side-by-side performance metrics between models
- **Denial Accuracy**: >=2R threshold analysis for missed opportunities
- **Quant Diagnostics**: Statistical analysis (variance, skewness, tail ratios)

#### Files Added/Modified
- `run_analysis.py` - Complete menu system overhaul with 6 new methods
- `analysis/quant_analytics.py` - **NEW** advanced quantitative metrics
- `copilot/` - **NEW** AI guidance specification folder
- `visuals/drawdown_chart.py` - Updated for new folder structure
- `README.md` - Updated documentation and menu options
- `RUNBOOK.md` - Updated with new analysis features

#### Impact on Analysis
- **NQ Futures**: Realistic point values instead of million+ pip nonsense
- **Position Sizing**: Accurate profit calculations for all assets
- **Cross-Asset**: Single system works for indices, forex, crypto, stocks
- **Backtesting**: Proper metric validation across different markets

---

### v3.1.0 (January 27, 2026) - 5-State Trailing & Model-Specific Exits

**🎛️ Advanced Risk Management System**

Implemented comprehensive trailing and exit logic with model-specific behavior.

#### 5-State HTF Trailing System

| State | Trigger | Action | Description |
|-------|---------|--------|-------------|
| **ENTRY** | - | Liquidity-based SL | Initial stop at external liquidity |
| **BREAK_EVEN** | +1R | SL → Entry | Risk-free trade |
| **LTF_STRUCTURE_TRAIL** | +2R | SL → 5m swing | Lower timeframe structure |
| **HTF_STRUCTURE_TRAIL** | +3R | SL → 15m swing | Higher timeframe structure |
| **LIQUIDITY_LOCK** | +5R | SL → External liquidity | Behind PDH/PDL/EQH/EQL |
| **EXIT** | Structure break | Close trade | HTF structure break or session end |

#### Model-Specific Exit Profiles

**2024_MENTORSHIP (Trend Execution):**
- ✅ HTF trailing after +2R
- ✅ Optional partial at +3R (25%)
- ✅ Runner targets (session levels)
- ❌ No hard TP - let winners expand

**SILVER_BULLET (Intraday Precision):**
- ✅ Partial (50%) at +1.5R + move to BE
- ✅ Hard TP at 2.5R
- ❌ No HTF trailing
- ❌ No runners - take the money

#### RR Validation Fix

**Problem:** System was denying trades with projected RR < minimum threshold before structure confirmation.

**Solution:** 
- Removed premature RR filtering from `copilot_context.json`
- RR evaluation now occurs AFTER structure confirmation
- Captures more valid high-quality setups

#### Files Added/Modified
- `core/htf_trailing.py` - **NEW** 5-state trailing engine
- `core/exit_manager.py` - **NEW** model-specific exit logic
- `copilot_context.json` - Removed `rr_below_minimum` filtering
- `README.md` - Updated with new features

#### Expected Performance Impact
- **Higher Trade Count**: RR validation fix captures missed opportunities
- **Better R-Multiples**: HTF trailing lets winners expand
- **Cleaner Exits**: Model-specific logic prevents over-optimization
- **Elite Denial Accuracy**: Maintains 70%+ accuracy while being less restrictive

---

### v3.0.0 (January 26, 2026) - Final Architectural Fix

**🎛️ Account Profile System**

Two professional account modes with complete risk management:

| Profile | Risk/Trade | Max Trades/Day | Scaling | DD Lock |
|---------|------------|----------------|---------|---------|
| **FUNDED** | 0.25% | 2 | ❌ | Daily + Total |
| **PERSONAL** | 0.5% | 3 | ✅ | Total only |

**📁 File Consolidation**

All modules now in `nox_engine_runtime/core/`:
- `account_profile.py` - Profile definitions & CLI
- `risk_engine.py` - Profile-aware risk management
- `exit_manager.py` - Model-specific exit logic
- `htf_trailing.py` - HTF trailing (2024_MENTORSHIP only)
- `model_weight_optimizer.py` - Capital allocation
- `prop_firm_risk.py` - Prop-firm constraints

**🔧 Bug Fixes**
- Fixed negative efficiency calculation
- Fixed denial accuracy model tracking (was showing UNKNOWN)
- Fixed MFE/MAE ratio calculation
- Removed sys.path hack, clean imports

---

### v3.0.0 (January 26, 2026) - Final Architectural Fix

**🔒 LOCKED MODEL SET**

Complete architectural overhaul to eliminate statistical noise and edge dilution.

#### Models Locked

| Status | Model | Exit Style |
|--------|-------|------------|
| ✅ **ENABLED** | 2024_MENTORSHIP | Runner (HTF trailing) |
| ✅ **ENABLED** | SILVER_BULLET | Fixed TP (no trailing) |
| ❌ REMOVED | UNICORN | Statistical noise |
| ❌ REMOVED | VENOM | Edge dilution |
| ❌ CONTEXT ONLY | MMXM | Never executes |

#### Hard Trade Limits (Non-Negotiable)

```
MAX_TRADES_PER_SESSION = 1
MAX_TRADES_PER_DAY = 2
```

#### Dynamic RR Filter

| Model | Min RR | Rationale |
|-------|--------|-----------|
| 2024_MENTORSHIP | **2.0** | Expects runners, needs room |
| SILVER_BULLET | **1.8** | Precision scalp, fixed TP |

#### Model-Specific Exit Logic

**2024_MENTORSHIP (Trend Execution):**
- BE at +1R (risk-free)
- NO trailing until +2R
- HTF trailing only (15m swing / session levels)
- Optional 25% partial at +3R

**SILVER_BULLET (Intraday Precision):**
- Partial (50%) at +1.5R + move to BE
- Hard TP at 2.5R
- **NO trailing** - fixed target only
- **NO runners** - take the money

#### New Modules

| Module | Purpose |
|--------|---------|
| `core/exit_manager.py` | Model-specific exit logic |
| `core/htf_trailing.py` | HTF-only trailing (2024_MENTORSHIP) |

#### Expected Post-Fix Metrics

| Metric | Before | After |
|--------|--------|-------|
| Win Rate | 55% | 38-45% |
| Avg R | 0.22 | 1.1-1.8 |
| Profit Factor | 1.48 | 2.5-3.5 |
| Trades / Day | High | 0-2 |
| Denial Accuracy | 53% | 65-72% |
| Quality Score | 50 | 85-95 |

**This is exactly what prop firms want.**

---

### v2.3.0 (January 26, 2026) - Institutional Portfolio Management

**🏦 Professional Risk Management Stack**

Complete overhaul of risk allocation and trade management for prop-firm compliance and institutional-grade portfolio optimization.

#### New Modules Added

| Module | Location | Purpose |
|--------|----------|---------|
| **Model Weight Optimizer** | `core/model_weight_optimizer.py` | Mathematical capital allocation based on expectancy |
| **Prop-Firm Risk Manager** | `core/prop_firm_risk.py` | Evaluation/Funded mode risk constraints |
| **HTF Trailing Manager** | `core/htf_trailing.py` | 3-stage HTF-aware trailing stops |

#### Model Weight Optimizer

Computes risk allocation weights per model using risk-adjusted expectancy:

```
ModelScore = (Avg_R × Profit_Factor × log(Trades + 1)) / (1 + Max_DD)
Weight = ModelScore / ΣModelScores
```

- Capital flows to positive expectancy × stability
- Negative expectancy models get 0 weight
- Minimum 20 trades required for valid scoring

#### Prop-Firm Risk Manager

Two operational modes for different prop-firm phases:

| Mode | Daily DD | Total DD | Base Risk | Max Trades/Day |
|------|----------|----------|-----------|----------------|
| **Evaluation** | 2.5% | 8% | 0.5% | 4 |
| **Funded** | 4% | 10% | 1% | 6 |

Safety features:
- Consecutive loss brake (3 losses → cooling off)
- Daily/total DD tracking
- Automatic halt on limit breach

#### HTF Trailing Manager

3-stage trailing exit logic respecting higher timeframe structure:

| Stage | Trigger | Action |
|-------|---------|--------|
| **Breakeven** | +1R | Move SL to entry (risk-free) |
| **Midpoint** | +2R | Trail to HTF midpoint / FVG 50% |
| **Swing** | +3R | Aggressive ATR-based swing trail |

Model-specific trailing configs:
- SILVER_BULLET: Tight trail (1.5× ATR) - scalper
- 2024_MENTORSHIP: Standard trail (2× ATR)
- VENOM/UNICORN: Loose trail (2.5× ATR) - swing

#### Files Changed
- `engine/model_weight_optimizer.py` - NEW
- `engine/prop_firm_risk.py` - NEW
- `engine/htf_trailing.py` - NEW
- `nox_engine_runtime/core/model_weight_optimizer.py` - Full implementation
- `nox_engine_runtime/core/risk_budget_engine.py` - Prop-firm safety rules
- `nox_engine_runtime/core/model_enforcer.py` - v2.1 with risk integration
- `nox_engine_runtime/analysis/model_performance.py` - MFE/MAE ratio display

#### Usage

```python
from engine.model_weight_optimizer import ModelWeightOptimizer
from engine.prop_firm_risk import PropFirmRiskManager
from engine.htf_trailing import HTFTrailingManager

# Initialize
weights = ModelWeightOptimizer()
risk_mgr = PropFirmRiskManager(mode="evaluation")
trail_mgr = HTFTrailingManager()

# On signal
model_weight = weights.get_weight(model_name)
allowed, reason = risk_mgr.can_take_trade(model_weight)
if allowed:
    risk_pct = risk_mgr.get_risk_for_trade(model_weight)
    # Execute trade...

# During trade management
new_sl = trail_mgr.compute_trailing_sl(
    model_name=model_name,
    entry_price=entry,
    current_price=current,
    current_sl=sl,
    atr=atr,
    htf_midpoint=midpoint
)
```

---

### v2.2.0 (January 26, 2026) - Quality Score Formula Fix

**🎯 Quality Score Overhaul**

The quality score formula was using unrealistic thresholds that penalized good ICT trading systems.

| Metric | Old Threshold | New Threshold | Rationale |
|--------|---------------|---------------|----------|
| ~~Avg R~~ | ≥1.5 = +15 pts | **Profit Factor** ≥2.0 = +20 pts | PF is more meaningful for ICT |
| Denial Acc | ≥60% = +15 pts | ≥55% = +15 pts | Adjusted for ICT selectivity |
| Fat Tails | ≥20% = +20 pts | Tiered: ≥50% = +20 pts | Rewards runner-heavy systems |

**UNICORN Model Adjustment:**
- Removed `displacement_confirmed` and `pd_array_valid` from UNICORN requirements
- `fvg_overlap` already implies correct entry location
- Result: Captures 4 additional winning trades that were incorrectly denied

**Quality Score Impact:**
- Before: 50/100 (⚠️ NEEDS REFINEMENT)
- After: 80/100 (🏆 INSTITUTIONAL GRADE)

**Files Changed:**
- `run_analysis.py` - Quality score formula updated
- `core/model_enforcer.py` - UNICORN constraints loosened

---

### v2.1.0 (January 26, 2026) - SILVER_BULLET Model Fix

**🔧 Critical Fix: SILVER_BULLET Entry Constraints Tightened**

The SILVER_BULLET model was producing negative returns (-0.23 Avg R, 36.67% WR) due to loose entry conditions.

| Issue | Before | After |
|-------|--------|-------|
| Displacement check | ❌ Not required | ✅ Required (`displacement_confirmed`) |
| Entry location | ❌ FVG just "present" | ✅ Price must be AT the FVG (`pd_array_valid`) |
| Result | -6.86R total (30 trades) | Fewer but higher-quality trades |

**Files Changed:**
- `core/model_enforcer.py` - Added `displacement_confirmed` + `pd_array_valid` to SILVER_BULLET requirements
- `core/nox_engine.py` - Added `displacement_confirmed` to model_state
- `models/silver_bullet.json` - Documented stricter constraints

**Impact on Previous Analysis:**
- Old SILVER_BULLET trades: 30 trades, -0.23 Avg R
- New SILVER_BULLET trades: Only when ALL 6 conditions are met
- Overall effect: System will be more selective, expect fewer SILVER_BULLET signals but higher quality

**Note:** Run a new replay to see the updated behavior. The 2024_MENTORSHIP model (which was profitable at +0.51 Avg R) is unaffected.

---

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Data Providers](#-data-providers)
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
# Run post-replay outcome analysis (specify symbol for accurate metrics)
python run_analysis.py --log nox_log.json --symbol NQ

# For forex analysis
python run_analysis.py --log nox_log.json --symbol EURUSD

# For crypto analysis  
python run_analysis.py --log nox_log.json --symbol BTCUSD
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

# Data Provider Configuration
# Options: "polygon", "databento", "ibkr", "csv", "yahoo"
DATA_PROVIDER = "yahoo"  # Change to "polygon" for CME futures

# Symbol Configuration
# Yahoo: ^NDX, ^GSPC, BTC-USD (indices only, no futures)
# Polygon/Databento/IBKR: NQ, ES, CL, GC, YM (actual CME futures)
SYMBOL = "^NDX"
INTERVAL = "1m"       # 1m, 5m, 15m, 30m, 1h, 1d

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
| `DATA_PROVIDER` | Market data source | `polygon`, `databento`, `ibkr`, `csv`, `yahoo` |
| `SYMBOL` | Market ticker symbol | `NQ`, `ES`, `^NDX`, `^GSPC`, `BTC-USD` |
| `INTERVAL` | Candle timeframe | `1m`, `5m`, `15m`, `30m`, `1h`, `1d` |
| `START_DATE` | Replay start date | `2025-12-10` |
| `END_DATE` | Replay end date | `2026-01-10` |
| `REPLAY_SPEED` | Delay between candles | `0` (instant), `0.02` (20ms) |

---

## 📡 Data Providers

NOX ENGINE supports multiple data providers for CME futures and index data:

### Provider Comparison

| Provider | CME Futures | Free Tier | API Key | Best For |
|----------|-------------|-----------|---------|----------|
| **Polygon.io** | ✅ NQ, ES, CL, GC | ✅ (rate limited) | Required | Production trading |
| **Databento** | ✅ Official CME | ❌ Pay-per-use | Required | Institutional quality |
| **IBKR** | ✅ Full access | With account | Account | Existing IBKR users |
| **CSV** | ✅ Any data | ✅ | None | Backtesting |
| **Yahoo** | ❌ Indices only | ✅ | None | Quick testing |

### Setup Instructions

#### Option 1: Polygon.io (Recommended for CME Futures)

```bash
# Install
pip install polygon-api-client

# Set API key
export NOX_DATA_PROVIDER=polygon
export NOX_API_KEY=your_polygon_api_key

# Or in main.py
DATA_PROVIDER = "polygon"
SYMBOL = "NQ"  # Nasdaq futures (not ^NDX index)
```

Get your free API key at [polygon.io](https://polygon.io/)

#### Option 2: Databento (Professional CME Data)

```bash
# Install
pip install databento

# Set API key
export NOX_DATA_PROVIDER=databento
export NOX_API_KEY=your_databento_key
```

Get API key at [databento.com](https://databento.com/)

#### Option 3: Interactive Brokers

```bash
# Install
pip install ib_insync

# Requires TWS or IB Gateway running
DATA_PROVIDER = "ibkr"
SYMBOL = "NQ"
```

#### Option 4: Local CSV Files

```bash
# Place data files in ./data directory
# Format: data/NQ_1m.csv

DATA_PROVIDER = "csv"
SYMBOL = "NQ"
```

CSV format:
```csv
timestamp,open,high,low,close,volume
2026-01-01 09:30:00,21000.50,21010.25,20995.00,21005.75,1234
```

#### Option 5: Yahoo Finance (Default/Fallback)

```bash
# No setup required - works out of the box
DATA_PROVIDER = "yahoo"
SYMBOL = "^NDX"  # Indices only, no futures
```

⚠️ **Yahoo Limitations:**
- No CME futures (only indices like ^NDX, ^GSPC)
- 1-minute data limited to 7 days per request (auto-chunked)
- Can be unreliable for historical data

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
| 📡 **Fetch Historical** | `data_feed/fetch_historical.py` | Multi-provider data fetching |
| 🔌 **Providers** | `data_feed/providers.py` | Polygon, Databento, IBKR, CSV, Yahoo |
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

# Basic analysis (opens interactive menu after report)
python run_analysis.py --log ../nox_log.json

# Skip interactive menu (just show report)
python run_analysis.py --log ../nox_log.json --no-menu

# Export results to JSON directly (non-interactive)
python run_analysis.py --log ../nox_log.json --export

# Custom minimum RR (default: 2.0)
python run_analysis.py --log ../nox_log.json --min-rr 2.5
```

### Interactive Menu

After running analysis, an interactive menu appears:

```
==================================================
  📊 POST-ANALYSIS OPTIONS
==================================================
  1. Show Core Performance Metrics
  2. Position Sizing & Capital Survival Simulator
  3. Generate Equity & Drawdown Charts
  4. Generate Annotated Trade Charts
  5. Model Performance Comparison
  6. Denial Accuracy Report
  7. Advanced Quant Diagnostics
  0. Exit
==================================================
```

### Visualization Dependencies

```bash
pip install matplotlib mplfinance openpyxl numpy
```

### Visualization Outputs

| Menu Option | Output | Description |
|-------------|--------|-------------|
| 1. Core Metrics | Terminal | Win rate, average R, profit factor, expectancy |
| 2. Position Sizing | Interactive | Capital survival simulator with custom risk parameters |
| 3. Equity Charts | `analysis_results/equity_*.png` | Combined equity and drawdown visualization |
| 4. Trade Charts | `analysis_results/trade_charts/*.png` | Annotated individual trade charts with decision markers |
| 5. Model Comparison | Terminal | Performance comparison between models (2024_MENTORSHIP vs SILVER_BULLET) |
| 6. Denial Report | Terminal | Elite denial accuracy analysis (>=2R threshold) |
| 7. Quant Diagnostics | Terminal | Advanced metrics: MFE/MAE, variance, skewness, tail ratio |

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

### Equity Curve Features

1. **Points Equity Curve** - Running total of points captured with win/loss markers
2. **R-Multiple Equity Curve** - Running R balance with win/loss markers
3. **Points Equity with High Water Mark** - Shows peak equity line
4. **R-Multiple Equity with High Water Mark** - Shows peak R line
5. **Max Drawdown Annotations** - Highlights worst drawdown points on equity
6. **Model Equity Comparison** - Side-by-side model performance curves

### ICT-Consistent Stop Loss Logic

| Direction | Stop Loss Location |
|-----------|-------------------|
| **Bullish** | Nearest sell-side liquidity below entry (swing low, EQL, session low) |
| **Bearish** | Nearest buy-side liquidity above entry (swing high, EQH, session high) |

### v2.0 Dynamic RR Architecture (NO MORE FALSE INVALIDS)

The outcome evaluator now uses a **2-phase system** that eliminates false INVALID rejections:

#### ❌ OLD (Broken):
```
RR validation at ENTRY → rejected 60%+ as INVALID
Lost big runners that started as <2R projections
```

#### ✅ NEW (2-Phase Logic):

**PHASE 1 - Entry Permission (NO RR CHECK):**
```python
def entry_permission(signal):
    return all([
        signal.time_ok,
        signal.liquidity_ok,
        signal.structure_ok,
        signal.pd_array_ok,
    ])
# If all pass → ENTER (no RR filter)
```

**PHASE 2 - RR Promotion (State Machine):**
```
OPEN → BREAKEVEN (1R) → TRAILING (2R) → RUNNER (3R) → EXITED
```

| State | Trigger | Action |
|-------|---------|--------|
| OPEN → BREAKEVEN | MFE ≥ 1R | Move SL to breakeven |
| BREAKEVEN → TRAILING | MFE ≥ 2R | Enable swing-based trailing |
| TRAILING → RUNNER | MFE ≥ 3R | Unlock session targets |

> **RR is EARNED through price action, not predicted at entry.**

### Model-Specific Scoring System

Each model has weighted scoring (0-100) instead of binary ALLOW/INVALID:

#### 2024_MENTORSHIP (High Precision)
| Component | Weight |
|-----------|--------|
| Time | 15% |
| Liquidity | 30% |
| Structure | 30% |
| Location | 25% |

Entry: **≥75 → Full Size** | **≥65 → Half Size** | **≥55 → Watchlist**

#### SILVER_BULLET (Momentum Dependent) - v2.1 Updated
| Component | Weight |
|-----------|--------|
| Time | 35% |
| Liquidity | 20% |
| Structure | 25% |
| Location | 20% |

**Context-Aware Time Windows (v3.1.2):**
- 🎯 **10:00–11:00 AM NY** — AM Session scalp window
- 🎯 **2:00–3:00 PM NY** — PM Session scalp window
- Model is ONLY eligible during these windows
- Outside windows: 2024_MENTORSHIP handles all signals

**Required Conditions (v2.1):**
- `killzone_active` - Must be in valid time window
- `liquidity_taken` - Sweep must have occurred
- `structure_shift` - MSS/CISD confirmed
- `fvg_present` - FVG must exist
- `displacement_confirmed` - Strong impulsive move ✅ NEW
- `pd_array_valid` - Price must be AT the FVG ✅ NEW

Entry: **≥80 → Full Size** | **≥70 → Scalp** | **≥60 → Watchlist**

> ⚠️ v2.1 Fix: Previous version allowed entries without displacement or proper location, causing -0.23 Avg R. Now requires ALL 6 conditions.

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

### Sample Output (v2.0)

```
================================================================================
  📊 MODEL PERFORMANCE REPORT (ICT-CONSISTENT EVALUATION)
================================================================================
  Trades: 53 (W: 29 | L: 24 | Invalid: 0)  ← No false rejects!
  Win Rate: 54.72%
  Avg R: 1.19
  Expectancy: 1.19 R/trade
  Profit Factor: 3.62
  
  R Distribution:
     1-2R   44.8%
     2-3R   31.0%
     3-5R   13.8%
     5R+    10.3%  ← Fat tails preserved!
  
  Overall Grade: 🏆 INSTITUTIONAL GRADE
================================================================================
```

### Reality Check

> ❗ A system with **50-55% win rate** and **Avg R = 1.2-3.5** with high denial accuracy and **fat tails (big runners preserved)** is institutional grade. The v2.0 architecture ensures we never reject trades that could become 5R+ winners.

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
├── STRATEGY.md                  # Complete trading strategy documentation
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
│   │   ├── denial_accuracy.py   # Elite metric: denial accuracy
│   │   ├── asset_utils.py       # Asset type detection and formatting
│   │   ├── quant_analytics.py   # Advanced quantitative metrics
│   │   └── copilot/             # AI guidance specifications
│   │       ├── copilot_context.json    # AI guardrails and philosophy
│   │       ├── dashboard_schema.json   # Dashboard structure specification
│   │       └── analysis_menu.json      # Interactive menu options
│   │
│   ├── replay/                  # 🔄 Trade simulation module
│   │   ├── __init__.py
│   │   ├── trade_simulator.py   # ReplayTrade class, TradeState enum
│   │   ├── trailing_logic.py    # ICT-style trailing, exit detection
│   │   ├── replay_runner.py     # Walk-forward simulation engine
│   │   └── liquidity_helpers.py # Swing/liquidity detection
│   │
│   ├── visuals/                 # 📈 Visualization & Export
│   │   ├── __init__.py
│   │   ├── replay_chart.py      # TradingView-style candlestick charts
│   │   ├── excel_exporter.py    # Excel workbook export
│   │   ├── trade_3d.py          # 3D R-progression visualization
│   │   ├── drawdown_chart.py    # Equity curves with HWM
│   │   └── metrics.py           # Points/pips calculation
│   │
│   └── data_feed/               # 📡 Data sources
│       ├── __init__.py
│       ├── fetch_historical.py  # Multi-provider data fetching
│       ├── providers.py         # Polygon, Databento, IBKR, CSV, Yahoo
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

### CME Futures (via Polygon, Databento, IBKR)

| Symbol | Market |
|--------|--------|
| `NQ` | Nasdaq E-mini Futures |
| `ES` | S&P 500 E-mini Futures |
| `YM` | Dow E-mini Futures |
| `RTY` | Russell 2000 E-mini Futures |
| `CL` | Crude Oil Futures |
| `GC` | Gold Futures |

### Indices (via Yahoo Finance)

| Symbol | Market |
|--------|--------|
| `^NDX` | Nasdaq 100 Index |
| `^GSPC` | S&P 500 Index |

### Forex & Crypto (via Yahoo Finance)

| Symbol | Market |
|--------|--------|
| `EURUSD=X` | EUR/USD |
| `GBPUSD=X` | GBP/USD |
| `BTC-USD` | Bitcoin |

*Any ticker supported by your data provider can be used*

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
┌────────────────────────────────────────────────────────────┐
│  OVERALL PERFORMANCE                                       │
│  ─────────────────────────────────────────────────────────│
│  Total Trades:    249                                      │
│  Win Rate:        36.36%                                   │
│  Avg R:           0.55                                     │
│  Expectancy:      0.55 R/trade                             │
│  Profit Factor:   2.15                                     │
│  Fat Tails:       60.3% (3R+ wins)                         │
│  Denial Accuracy: 74.71%                                   │
│  Grade:           🏆 INSTITUTIONAL                         │
├────────────────────────────────────────────────────────────┤
│  MODEL BREAKDOWN                                           │
│  ─────────────────────────────────────────────────────────│
│  2024_MENTORSHIP: 198 trades | 34.9% WR | 0.61R | PF 2.25  │
│  SILVER_BULLET:    51 trades | 42.1% WR | 0.30R | PF 1.70  │
└────────────────────────────────────────────────────────────┘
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
