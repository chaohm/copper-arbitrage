"""
Quick examples for cuarb.

Run:
    python examples/scan.py
    python examples/live_ratio.py
"""

from cuarb import ArbitrageCalculator

# Example: Dec 2025 copper prices (hypothetical but realistic)
SHFE = 72_000   # CNY/tonne (SHFE CU front-month)
INE  = 68_500   # CNY/tonne (INE BC front-month)
LME  = 9_050    # USD/tonne (LME Cash)
COMEX = 4.10    # USD/lb (COMEX HG front-month)
FX   = 7.25     # USDCNY

calc = ArbitrageCalculator(fx_rate=FX)
results = calc.scan_all(SHFE, INE, LME, COMEX)

print(f"Copper Arbitrage Scan @ FX={FX}\n")
for label, r in results.items():
    print(f"{label:<14} | {r.signal:<12} | Spread: {r.spread:>+8.1f} ({r.spread_pct:>+6.2f}%)")
