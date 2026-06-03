
<h1 align="center">🔶 Copper Arbitrage</h1>

<p align="center">
  <strong>铜市场跨市套利计算器</strong><br>
  Cross-market copper arbitrage calculator for SHFE · INE · LME · COMEX
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-blue" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
</p>

---

## What is this?

Copper trades on four major exchanges worldwide — but they all quote differently:

| Exchange | Symbol | Unit | Currency |
|----------|--------|------|----------|
| SHFE (Shanghai) | CU | tonne | CNY |
| INE (Shanghai Bonded) | BC | tonne | CNY |
| LME (London) | CA | tonne | USD |
| COMEX (New York) | HG | lb | USD |

When prices diverge across markets, there's money to be made — but calculating the true arbitrage requires factoring in exchange rates, contract sizes, freight, insurance, duties, and VAT.

**cuarb** handles all of this in one command:

```bash
cuarb scan 72000 68500 9050 4.10 --fx 7.25
```

## Quick Start

```bash
pip install copper-arbitrage

# Full cross-market scan
cuarb scan 72000 68500 9050 4.10

# Single pair: SHFE ↔ LME
cuarb shfe-lme 72000 9000 --fx 7.25

# INE bonded copper ↔ LME (no VAT!)
cuarb ine-lme 68500 9000

# View contract specs
cuarb specs
```

Or from Python:

```python
from cuarb import ArbitrageCalculator

calc = ArbitrageCalculator(fx_rate=7.25)
r = calc.shfe_lme_import(shfe_price=72000, lme_price=9000)

print(r.signal)   # "BUY_IMPORT" / "NO_ARB" / "BUY_EXPORT"
print(r.spread)   # arbitrage spread in CNY/tonne
```

## Arbitrage Pairs

| Pair | What it calculates |
|------|--------------------|
| **SHFE ↔ LME** | Import parity: LME $/t × FX × (1+VAT) + freight → landed CNY/t vs SHFE |
| **INE ↔ LME** | Bonded copper: no VAT/duty — the cleanest cross-market pair |
| **SHFE ↔ COMEX** | New York to Shanghai: COMEX ¢/lb → $/t → landed CNY/t |
| **INE ↔ SHFE** | Bonded-domestic spread: VAT gap + handling costs |
| **COMEX ↔ LME** | Both USD: pure location spread (US vs. Europe/Asia) |

## Cost Model

All trade cost parameters are configurable. Defaults (2025 benchmarks):

| Parameter | Default | Description |
|-----------|---------|-------------|
| `freight_usd_per_tonne` | $40 | Ocean + inland freight |
| `insurance_pct` | 0.15% | Cargo insurance |
| `vat_pct` | 13% | Chinese VAT (domestic sales) |
| `duty_pct` | 0% | Copper import tariff (zero for most origins in 2025) |
| `brand_premium_usd` | $10/t | SHFE Grade A vs LME Grade A |
| `handling_cny_per_tonne` | ¥100 | Port handling + customs clearance |
| `bonded_premium_usd` | $60 | Yangshan copper premium (保税升贴水) |

Override any parameter:

```python
calc = ArbitrageCalculator(fx_rate=7.25, costs={
    "freight_usd_per_tonne": 60.0,
    "vat_pct": 0.13,
})
```

## Signal Classification

| Signal | Meaning | Condition |
|--------|---------|-----------|
| `BUY_IMPORT` | Import window open | Spread > 0 and > 0.5% of foreign price |
| `BUY_EXPORT` | Export window open | Spread < 0 and < -0.5% |
| `NO_ARB` | No actionable spread | Within ±0.5% transaction cost band |
| `NEUTRAL` | Indeterminate | Outside band but direction unclear |

## Example Output

```
🔍 铜跨市套利扫描  (FX: 7.25 USD/CNY)
──────────────────────────────────────────────────────────
SHFE 72000 · INE 68500 · LME 9050 · COMEX 4.10

SHFE-LME       📈 BUY_IMPORT    Spread: +1031.5 (+1.56%)
INE-LME        ➖ NO_ARB         Spread: +252.0 (+0.38%)
SHFE-COMEX     📈 BUY_IMPORT    Spread: +1842.3 (+2.74%)
INE-SHFE       ⚖️ NEUTRAL       Spread: -1870.0 (-2.59%)
COMEX-LME      📉 BUY_EXPORT    Spread: -12.5 (-0.14%)
```

## Data Integrity

All contract specifications verified against official exchange rulebooks. Trade cost defaults are industry benchmarks from 2025 Yangshan copper market. **No financial advice — verify before trading.**

## Project Structure

```
copper-arbitrage/
├── cuarb/
│   ├── __init__.py     # Package entry
│   ├── contracts.py    # Exchange contract specifications
│   ├── arbitrage.py    # Core calculation engine
│   └── cli.py          # CLI (cuarb scan / shfe-lme / ine-lme / ...)
├── examples/
│   ├── scan.py         # Full market scan
│   └── ratio.py        # Live SHFE/LME ratio calculator
├── tests/
│   └── test_arbitrage.py
├── pyproject.toml
├── LICENSE (MIT)
└── README.md
```

## Contributing

Contributions welcome! Areas:
- Add real-time price feeds (LME/SHFE/COMEX API)
- Historical spread backtesting
- LME forward curve integration
- Chinese documentation (完整中文文档)

## License

MIT — see [LICENSE](LICENSE).

## Author

**HM Chao** — commodities analyst and cross-market specialist.

---

<p align="center">
  <sub>Built for the copper trading community. Not financial advice.</sub>
</p>
