# 🌑 NOX ENGINE

**Neural Observation & Execution** — An ICT-based algorithmic trading framework.

> *"Time reveals. Liquidity confirms. Execution follows."*

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## What is NOX ENGINE?

NOX ENGINE is a **time-aware trading system** built around ICT (Inner Circle Trader) principles. It observes liquidity, structure, and narrative — executing only when all conditions converge.

**No indicators. No prediction. Pure price action.**

### Core Philosophy
- ⏰ **Time over indicators** — Killzones and macro timing drive decisions
- 💧 **Liquidity narrative** — Track where stops are building
- 📐 **Structure-based execution** — Entries/exits tied to market structure
- 🎯 **Quality over quantity** — 0-2 trades per day maximum

---

## 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/nox_engine.git
cd nox_engine

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r nox_engine_runtime/requirements.txt

# Run the engine
cd nox_engine_runtime
python main.py

# Run post-trade analysis
python run_analysis.py
```

---

## 📊 Features

| Feature | Description |
|---------|-------------|
| **7-Gate Framework** | Time → Liquidity → Structure → PD Arrays → Model → Confidence → Execution |
| **Multi-Model Support** | 2024_MENTORSHIP (trend) + SILVER_BULLET (precision scalps) |
| **Monte Carlo Testing** | 5000-simulation drawdown stress testing |
| **VAPS** | Volatility-adjusted position sizing (never upsizes) |
| **Circuit Breaker** | Auto risk reduction during drawdowns |
| **Day-of-Week Analysis** | Identify profitable vs losing days |
| **Strategy Guard** | SHA-256 hash protection for strategy files |

---

## 📈 Analysis Menu

```
📊 POST-ANALYSIS OPTIONS
━━━━━━━━━━━━━━━━━━━━━━━━
 1. Core Performance Metrics
 2. Position Sizing Simulator
 3. Equity & Drawdown Charts
 4. Annotated Trade Charts
 5. Model Performance Comparison
 6. Denial Accuracy Report
 7. Advanced Quant Diagnostics
 8. Monte Carlo DD Stress Test
 9. VAPS & Circuit Breaker Analysis
10. Day-of-Week Performance
```

---

## 📁 Project Structure

```
nox_engine/
├── nox_engine_runtime/
│   ├── main.py              # Entry point
│   ├── run_analysis.py      # Post-trade analysis
│   ├── core/                # Engine logic
│   │   ├── nox_engine.py    # Main orchestrator
│   │   ├── time_engine.py   # Killzone management
│   │   ├── liquidity_engine.py
│   │   ├── structure_engine.py
│   │   └── model_enforcer.py
│   ├── analysis/            # Analysis modules
│   │   ├── monte_carlo_dd.py
│   │   ├── vaps_optimizer.py
│   │   └── day_of_week_analysis.py
│   ├── replay/              # Trade simulation
│   └── visuals/             # Chart generation
├── models/                  # Trading model configs
├── README.md
├── CHANGELOG.md
├── RUNBOOK.md               # Detailed operations guide
└── STRATEGY.md              # Strategy documentation
```

---

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [RUNBOOK.md](RUNBOOK.md) | Complete operations guide |
| [STRATEGY.md](STRATEGY.md) | Trading strategy details |
| [CHANGELOG.md](CHANGELOG.md) | Version history |

---

## ⚠️ Disclaimer

This software is for **educational and research purposes only**. 

- Past performance does not guarantee future results
- Trading involves substantial risk of loss
- This is NOT financial advice
- Always paper trade before using real capital
- The authors are not responsible for any financial losses

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 👨‍💻 Author

**Lucario (Rubesh)**

- 📧 Email: [rubesh0903@gmail.com](mailto:rubesh0903@gmail.com)
- 🐙 GitHub: [@rubesh0903](https://github.com/rubesh0903)

---

## 🤝 Contributing

Contributions welcome! Please read the strategy documentation before submitting PRs.

1. Fork the repository
2. Create a feature branch
3. Run tests before submitting
4. Do NOT modify locked strategy files (see `STRATEGY_LOCK.json`)

---

<p align="center">
  <i>Built with discipline. Executed with precision.</i><br>
  <i>Created by Lucario (Rubesh) 🌑</i>
</p>
