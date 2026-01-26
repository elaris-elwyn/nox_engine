# NOX ENGINE — BEHAVIOR AUDIT LOGIC

This file defines how to judge whether the engine is working correctly.

---

## ✅ The engine is WORKING if:

- It skips most candles
- It takes 0–1 trades per session
- Missed trades look obvious in hindsight
- Taken trades align with:
  - Time permission
  - Liquidity narrative
  - Structure shift
  - PD array pullback
- Winrate is around 35–45%
- Large R winners exist
- Drawdowns are controlled

---

## ❌ The engine is BROKEN if:

- It trades outside killzones
- It trades without liquidity context
- It fires multiple trades in the same direction per session
- Winrate increases but average R collapses
- Stops are hit frequently without structure violation
- Copilot adds indicators, signals, or prediction logic

---

## 📊 Key Metrics to Watch:

| Metric | Healthy Range |
|------|---------------|
| Winrate | 35–45% |
| Avg R | ≥ 1.5 |
| Profit Factor | ≥ 2.0 |
| Trades / Day | 0–2 |
| Fat Tail Wins (3R+) | ≥ 40% of winners |
| Denial Accuracy | ≥ 60% |

---

## 🧠 Reminder:

NOX is a **decision framework**, not a strategy.
Inactivity is a feature, not a bug.
One clean trade that pays is success.

