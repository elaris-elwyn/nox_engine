# 🏦 NOX Engine - Institutional Components

Clean, production-ready implementations for professional portfolio trading.

---

## Modules

### 1. Model Weight Optimizer
**File:** `model_weight_optimizer.py`

Computes risk allocation weights per model using risk-adjusted expectancy.

```python
from engine.model_weight_optimizer import ModelWeightOptimizer

optimizer = ModelWeightOptimizer(min_trades=20)
weights = optimizer.normalize_weights({
    "2024_MENTORSHIP": {"avg_r": 1.24, "profit_factor": 3.08, "max_dd": 0.15, "trades": 84},
    "SILVER_BULLET": {"avg_r": 0.89, "profit_factor": 2.10, "max_dd": 0.12, "trades": 45},
})

# Get risk for specific model
risk = optimizer.get_risk_for_model("2024_MENTORSHIP", weights, base_risk=0.01)
```

**Formula:**
```
ModelScore = (Avg_R × Profit_Factor × log(Trades + 1)) / (1 + Max_DD)
Weight = ModelScore / ΣModelScores
```

---

### 2. Prop-Firm Risk Manager
**File:** `prop_firm_risk.py`

Handles risk limits depending on prop-firm phase.

```python
from engine.prop_firm_risk import PropFirmRiskManager

# Evaluation mode (strict - pass the challenge)
risk_mgr = PropFirmRiskManager(mode="evaluation")

# Or funded mode (balanced growth)
risk_mgr = PropFirmRiskManager(mode="funded")

# Check if trade is allowed
allowed, reason = risk_mgr.can_take_trade(model_weight=0.35)
if allowed:
    risk_mgr.register_trade(risk_used=0.005)
    # ... execute trade ...
    risk_mgr.register_result(pnl=0.015, is_win=True)

# Daily reset
risk_mgr.reset_day()
```

**Mode Comparison:**

| Mode | Daily DD | Total DD | Base Risk | Max Trades/Day |
|------|----------|----------|-----------|----------------|
| Evaluation | 2.5% | 8% | 0.5% | 4 |
| Funded | 4% | 10% | 1% | 6 |

**Safety Features:**
- Consecutive loss brake (3 losses → cooling off)
- Daily/total DD tracking
- Automatic halt on limit breach

---

### 3. HTF Trailing Manager
**File:** `htf_trailing.py`

3-stage trailing exit logic respecting higher timeframe structure.

```python
from engine.htf_trailing import HTFTrailingManager

trail_mgr = HTFTrailingManager()

# Compute trailing stop
new_sl = trail_mgr.compute_trailing_sl(
    model_name="SILVER_BULLET",
    entry_price=1.0500,
    current_price=1.0550,
    current_sl=1.0480,
    atr=0.0010,
    htf_midpoint=1.0530,  # Optional - HTF FVG/OB midpoint
    is_long=True
)

# Get stage info
info = trail_mgr.get_stage_info(
    model_name="SILVER_BULLET",
    entry_price=1.0500,
    current_price=1.0550,
    initial_sl=1.0480,
    is_long=True
)
# Returns: {"r_multiple": 2.33, "stage_name": "HTF Midpoint Trail", ...}
```

**Trailing Stages:**

| Stage | Trigger | Action |
|-------|---------|--------|
| Initial | < 1R | No trailing, keep original SL |
| Breakeven | ≥ 1R | Move SL to entry (risk-free) |
| Midpoint | ≥ 2R | Trail to HTF midpoint / FVG 50% |
| Swing | ≥ 3R | Aggressive ATR-based trail |

**Model-Specific Configs:**

| Model | Midpoint | Swing | ATR Mult | Style |
|-------|----------|-------|----------|-------|
| SILVER_BULLET | 1.5R | 2.0R | 1.5× | Scalper (tight) |
| 2024_MENTORSHIP | 2.0R | 3.0R | 2.0× | Standard |
| VENOM | 2.5R | 4.0R | 2.5× | Swing (loose) |
| UNICORN | 2.5R | 4.0R | 2.5× | Swing (loose) |

---

## Integration Example

```python
from engine.model_weight_optimizer import ModelWeightOptimizer
from engine.prop_firm_risk import PropFirmRiskManager
from engine.htf_trailing import HTFTrailingManager

# Initialize at startup
weights_optimizer = ModelWeightOptimizer()
risk_mgr = PropFirmRiskManager(mode="evaluation")
trail_mgr = HTFTrailingManager()

def on_signal(model_name: str, model_stats: dict):
    # 1. Compute weights
    weights = weights_optimizer.normalize_weights(model_stats)
    model_weight = weights.get(model_name, 0.0)
    
    # 2. Check risk budget
    allowed, reason = risk_mgr.can_take_trade(model_weight)
    if not allowed:
        print(f"Trade blocked: {reason}")
        return
    
    # 3. Get position risk
    risk_pct = risk_mgr.get_risk_for_trade(model_weight)
    
    # 4. Execute trade
    risk_mgr.register_trade(risk_pct)
    # ... execute ...

def manage_trade(trade, current_price, current_atr, htf_midpoint=None):
    new_sl = trail_mgr.compute_trailing_sl(
        model_name=trade.model,
        entry_price=trade.entry,
        current_price=current_price,
        current_sl=trade.sl,
        atr=current_atr,
        htf_midpoint=htf_midpoint,
        is_long=trade.is_long
    )
    if new_sl != trade.sl:
        trade.sl = new_sl
        print(f"SL trailed to {new_sl}")

# End of day
risk_mgr.reset_day()
```

---

## Philosophy

These modules implement the NOX Engine core philosophy:

- **Capital preservation over frequency**
- **Prop-firm survivability first**
- **Win rate is irrelevant without expectancy**
- **One good trade is enough**

See `cross_checking/copilot_context.json` for full system context.
