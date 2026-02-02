# 📋 NOX ENGINE Changelog

**Author:** Lucario (Rubesh) | **Email:** rubesh0903@gmail.com

All notable changes to this project will be documented in this file.

---

## v3.1.7 (February 2, 2026) - Day-of-Week Analysis & Trade Chart Organization

### 📅 Day-of-Week Performance Analysis
New diagnostic tool to identify which days actually make money.

| Day | Trades | WR | Avg R | Total R | PF | Status |
|-----|--------|-----|-------|---------|-----|--------|
| Monday | 47 | 51.2% | 0.89 | +41.78 | 3.1 | ✅ Strong |
| Tuesday | 46 | 20.6% | -0.32 | -14.84 | 0.5 | ❌ NET NEGATIVE |
| Wednesday | 54 | 22.0% | -0.09 | -4.60 | 0.9 | ❌ NET NEGATIVE |
| Thursday | 54 | 35.9% | +0.08 | +4.36 | 1.2 | Neutral |
| Friday | 48 | 53.1% | +2.29 | +109.92 | 8.3 | ✅ Best (80.5%) |

**Key Insight:** Friday generates 80.5% of total equity.

### 📊 Trade Chart Folder Organization
Charts now organized by outcome:
```
analysis_results/trade_charts/
├── wins/       # WIN_001_MODEL_+X.XR.png
├── losses/     # LOSS_001_MODEL_-1.0R.png
└── breakeven/  # BE_001_MODEL_+0.0R.png
```

**Chart Improvements:**
- Dynamic timeframe: 15 candles before entry, 30% after exit
- Y-axis auto-scales to show Entry, SL, TP(2R), Exit
- Color-coded markers and legend

---

## v3.1.6 (February 2, 2026) - Hardened VAPS & Structural Lock Trailing

### 🔧 VAPS Formula Fix (CRITICAL)
Fixed silent risk inflation bug that could oversize positions in dead markets.

**Old (Flawed):**
```
vol_scalar = target_vol / (current_atr / price)
❌ Oversizes in dead markets
```

**New (Institutional):**
```
atr_ratio = atr / stop_distance
vol_scalar = target_atr_ratio / atr_ratio
vol_scalar = clip(vol_scalar, 0.5, 1.0)  # NEVER upsize
```

| Before | After |
|--------|-------|
| Could 1.5x in quiet markets | Max 1.0x |
| Worst DD ~33% | Target 10-15% |

### 🔒 ICT Structural Lock Trailing
Trail using structure that CAUSED expansion:

| R Level | Stop Placement |
|---------|----------------|
| Entry | Liquidity sweep extreme |
| +1R | Entry (BE) |
| +2R | Displacement candle |
| +3R | HL/LH structure |
| +5R | FVG CE (50%) |

---

## v3.1.5 (February 2, 2026) - Quantitative Risk Shell

### ⚡ VAPS + Circuit Breaker
- **VAPS**: Volatility Adjusted Position Sizing
- **Circuit Breaker**: Auto-reduces risk at -3% DD or <20% rolling WR

### Volatility Regimes
| Regime | ATR Ratio | Risk Scalar |
|--------|-----------|-------------|
| DEAD | <50% | 0.50 |
| LOW | 50-80% | 0.75 |
| NORMAL | 80-120% | 1.00 |
| ELEVATED | 120-180% | 0.85 |
| EXTREME | >180% | 0.60 |

---

## v3.1.4 (February 2, 2026) - Monte Carlo DD Stress Testing

### 🎲 Monte Carlo Drawdown Stress Test
5000-simulation stress testing for capital survival analysis.

```
95th Percentile DD:  21.63%
Worst Case DD:       37.01%
Risk of Ruin:        0.00%
DD Stress Grade:     B ✅
```

---

## v3.1.3 (January 27, 2026) - Strategy Guard & Model Selection

### 🔒 Strategy Protection System
- SHA-256 hash verification of 14 locked strategy files
- Performance envelope: WR [30-45%], Denial Accuracy [65-80%]
- Pre-run integrity check

### 🎯 Context-Aware Model Selection
- SILVER_BULLET: 10-11 AM & 2-3 PM NY windows
- 2024_MENTORSHIP: All other times
- Both models now producing trades

---

## v3.1.2 (January 2026) - Asset-Aware Analysis

### 🎯 Dynamic Unit Detection
- Indices: Points (NQ, ES)
- Forex: Pips (EURUSD)
- Crypto: Points (BTCUSD)
- Stocks: Dollars

---

## v3.1.0 (January 2026) - Initial Public Release

### Core Features
- 7-Gate Decision Framework
- Time-aware killzone filtering
- Liquidity narrative tracking
- Structure-based entry/exit
- PD Array integration
- Multi-model support
- Professional analysis suite
