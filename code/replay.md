# 🌑 NOX ENGINE - Historical Replay

**Version:** 1.0  
**Mode:** Evaluation Only (No Live Execution)

---

## Overview

The NOX Replay Engine processes historical OHLC data candle-by-candle, applying the full NOX ENGINE decision hierarchy without lookahead bias.

---

## Files Structure

```
replay/
├── __init__.py          # Package exports
├── config.py            # Configuration & constants
├── data_structures.py   # Core data models
├── time_engine.py       # Session/Killzone/Macro filtering
├── liquidity_engine.py  # Liquidity detection & sweeps
├── structure_engine.py  # BOS/CHoCH/MSS detection
├── pd_array_engine.py   # FVG/OB/Breaker detection
├── model_evaluator.py   # Silver Bullet/Unicorn/Venom
├── nox_replay.py        # Main replay engine
├── example.py           # Usage examples
└── replay.md            # This file
```

---

## Processing Pipeline

```
1. load_ohlc            → Load candle data
2. apply_time_filter    → Check session/killzone/macro
3. map_liquidity        → Identify liquidity pools
4. evaluate_structure   → Detect BOS/CHoCH/MSS
5. detect_displacement  → Find impulsive moves
6. validate_pd_arrays   → Check FVG/OB/Breaker zones
7. evaluate_models      → Run Silver Bullet/Unicorn/Venom
8. decision_log         → Record decision state
```

---

## Decision States

| State | Meaning |
|-------|---------|
| `NO_PERMISSION` | Outside time window |
| `WAITING_FOR_LIQUIDITY` | No liquidity identified/swept |
| `LIQUIDITY_TAKEN` | Liquidity swept, awaiting structure |
| `STRUCTURE_SHIFT_CONFIRMED` | MSS/CHoCH detected |
| `DISPLACEMENT_CONFIRMED` | Impulsive move with imbalance |
| `EXECUTION_ZONE_VALID` | Valid PD array exists |
| `TRADE_ALLOWED` | All gates passed ✅ |
| `TRADE_DENIED` | Gate failed or limit reached ❌ |

---

## Usage

### Basic Usage

```python
from nox_replay import NOXReplayEngine

# Initialize
engine = NOXReplayEngine()

# Load data (CSV or list of dicts)
engine.load_ohlc_from_csv("data/NAS100_15m.csv")

# Run replay
result = engine.run_replay(market="NAS100")

# Print summary
print(engine.get_summary(result))

# Get trade signals
signals = engine.get_trade_signals()
for sig in signals:
    print(f"{sig.timestamp} - {sig.trade_direction} - {sig.reason}")

# Export logs
engine.export_logs("output/replay_logs.json")
```

### With Custom Config

```python
from nox_replay import NOXReplayEngine
from config import ReplayConfig

config = ReplayConfig(
    markets=["NAS100", "EURUSD"],
    use_sessions=True,
    use_killzones=True,
    use_macros=True,
    max_decisions_per_day=3
)

engine = NOXReplayEngine(config)
```

### Command Line

```bash
python nox_replay.py --data data/NAS100.csv --market NAS100 --output logs.json
```

---

## Data Format

### CSV Format

```csv
timestamp,open,high,low,close,volume
2024-01-15 10:00:00,18500.00,18525.00,18490.00,18510.00,5000
2024-01-15 10:15:00,18510.00,18530.00,18505.00,18520.00,4500
```

### Dict Format

```python
data = [
    {"timestamp": "2024-01-15 10:00:00", "open": 18500, "high": 18525, "low": 18490, "close": 18510},
    {"timestamp": "2024-01-15 10:15:00", "open": 18510, "high": 18530, "low": 18505, "close": 18520},
]
engine.load_ohlc(data)
```

---

## Time Configuration (UTC+5:30)

### Sessions
| Session | Time | Role |
|---------|------|------|
| Asia | 00:30-06:30 | Accumulation |
| London | 12:30-15:30 | Manipulation |
| New York | 18:30-23:00 | Delivery |

### Killzones
| Killzone | Time | Models |
|----------|------|--------|
| London SB | 13:30-14:30 | Silver Bullet |
| NY AM SB | 19:30-20:30 | Silver Bullet, Venom |
| NY PM SB | 22:30-23:30 | Silver Bullet |

---

## Output Example

```
╔══════════════════════════════════════════════════════════════╗
║                    NOX ENGINE REPLAY REPORT                  ║
╠══════════════════════════════════════════════════════════════╣
║  Market:          NAS100                                     ║
║  Period:          2024-01-15 to 2024-01-20                   ║
║  Total Candles:   480                                        ║
╠══════════════════════════════════════════════════════════════╣
║                       GATE STATISTICS                        ║
╠══════════════════════════════════════════════════════════════╣
║  Time Permissions:    120                                    ║
║  Liquidity Sweeps:    45                                     ║
║  Structure Shifts:    23                                     ║
║  Displacements:       18                                     ║
║  Valid PD Arrays:     15                                     ║
╠══════════════════════════════════════════════════════════════╣
║                       TRADE DECISIONS                        ║
╠══════════════════════════════════════════════════════════════╣
║  Trades Allowed:      7                                      ║
║  Trades Denied:       8                                      ║
╚══════════════════════════════════════════════════════════════╝
```

---

## Core Rules

1. **No Lookahead** - Each candle processed without future data
2. **Sequential Processing** - Candles processed in order
3. **State Persistence** - Engine state maintained across candles
4. **Gate Enforcement** - All 7 gates must pass for trade
5. **Max Decisions** - Limited to 3 per day by default

---

NOX ENGINE is watching. 🌑
