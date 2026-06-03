"""
Live SHFE/LME ratio calculator.

The SHFE/LME ratio is a widely-tracked copper arbitrage metric.
Ratio > 8.3 historically signals import window open.
"""

import sys
from cuarb import ArbitrageCalculator

if len(sys.argv) < 3:
    print("Usage: python ratio.py <SHFE_price> <LME_price> [FX_rate]")
    print("Example: python ratio.py 72000 9000 7.25")
    sys.exit(1)

shfe = float(sys.argv[1])
lme = float(sys.argv[2])
fx = float(sys.argv[3]) if len(sys.argv) > 3 else 7.25

calc = ArbitrageCalculator(fx_rate=fx)
ratio = calc.shfe_lme_ratio(shfe, lme)
r = calc.shfe_lme_import(shfe, lme)

print(f"\n  SHFE/LME Ratio: {ratio:.4f}")
print(f"  {'Import window OPEN' if r.signal == 'BUY_IMPORT' else 'Import window CLOSED'}")
print(f"  Import Parity:   {r.import_cost_per_unit:,.0f} CNY/tonne")
print(f"  SHFE Price:      {shfe:,.0f} CNY/tonne")
print(f"  Spread:          {r.spread:+,.0f} CNY/tonne ({r.spread_pct:+.2f}%)\n")
