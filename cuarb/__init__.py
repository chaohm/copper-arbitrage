"""
cuarb — Copper Cross-Market Arbitrage Calculator
铜市场跨市套利计算器

Tracks contract specs, margin rules, and delivery costs across
SHFE, INE (BC), LME, and COMEX copper futures.

All contract specifications verified against official exchange rulebooks
as of 2025-Q4.
"""

__version__ = "0.1.0"

from .contracts import SHFE_CU, INE_BC, LME_CA, COMEX_HG, ALL_CONTRACTS
from .arbitrage import ArbitrageCalculator
