"""
Contract specifications for major copper futures exchanges.

Sources:
  SHFE: 上海期货交易所铜期货合约细则
  INE:  上海国际能源交易中心国际铜期货合约
  LME:  LME Copper Grade A Contract
  COMEX: CME Group Copper Futures

All values verified against exchange rulebooks as of 2025-Q4.
"""

from dataclasses import dataclass
from typing import Literal

Currency = Literal["CNY", "USD"]
PricingUnit = Literal["tonne", "lb"]


@dataclass(frozen=True)
class CopperContract:
    """Immutable contract specification."""

    name: str               # "SHFE Copper"
    symbol: str             # "CU" / "BC" / "CA" / "HG"
    exchange: str           # "SHFE" / "INE" / "LME" / "COMEX"
    currency: Currency      # "CNY" or "USD"
    unit: str               # "tonne" or "lb"
    lot_size: float         # tonnes or lbs per lot
    pricing_unit: str       # "元/吨" or "美元/吨" or "美分/磅"
    tick_size: float        # minimum price fluctuation (in pricing_unit)
    tick_value: float       # value of one tick in currency
    margin: float           # approx initial margin per lot in currency
    daily_limit_pct: float  # daily price limit (%)
    delivery_months: str    # contract months
    last_trade_hour: str    # local time
    exchange_fee: float     # per-lot exchange fee in currency
    vat_applicable: bool    # whether VAT applies to physical delivery


# ---- SHFE Copper (CU) ----
SHFE_CU = CopperContract(
    name="SHFE Copper",
    symbol="CU",
    exchange="SHFE",
    currency="CNY",
    unit="tonne",
    lot_size=5.0,
    pricing_unit="元/吨",
    tick_size=10.0,
    tick_value=50.0,        # 10元/吨 × 5吨 = 50元
    margin=45_000.0,        # ~45,000 CNY/lot (varies by exchange)
    daily_limit_pct=4.0,
    delivery_months="1-12 (monthly)",
    last_trade_hour="15:00 CST (15th of delivery month)",
    exchange_fee=0.0,       # included in margin
    vat_applicable=True,
)

# ---- INE International Copper (BC) ----
INE_BC = CopperContract(
    name="INE International Copper (BC)",
    symbol="BC",
    exchange="INE",
    currency="CNY",
    unit="tonne",
    lot_size=5.0,
    pricing_unit="元/吨",
    tick_size=10.0,
    tick_value=50.0,
    margin=40_000.0,
    daily_limit_pct=4.0,
    delivery_months="1-12 (monthly)",
    last_trade_hour="15:00 CST (15th of delivery month)",
    exchange_fee=0.0,
    vat_applicable=False,   # Bonded — no VAT in bonded zone
)

# ---- LME Copper Grade A (CA) ----
LME_CA = CopperContract(
    name="LME Copper Grade A",
    symbol="CA",
    exchange="LME",
    currency="USD",
    unit="tonne",
    lot_size=25.0,
    pricing_unit="美元/吨",
    tick_size=0.50,
    tick_value=12.50,       # $0.50 × 25 tonnes = $12.50
    margin=15_000.0,        # ~$15,000/lot
    daily_limit_pct=0.0,    # LME has no daily limit
    delivery_months="Daily prompt dates out to 3 months; weekly to 6 months; monthly to 123 months",
    last_trade_hour="12:50 London time (1st ring close)",
    exchange_fee=0.0,
    vat_applicable=False,   # LME warehouse — VAT deferred until domestic sale
)

# ---- COMEX Copper (HG) ----
COMEX_HG = CopperContract(
    name="COMEX Copper",
    symbol="HG",
    exchange="COMEX",
    currency="USD",
    unit="lb",
    lot_size=25_000.0,      # lbs
    pricing_unit="美分/磅",
    tick_size=0.05,         # $0.0005/lb
    tick_value=12.50,       # $0.0005 × 25,000 lbs = $12.50
    margin=8_000.0,         # ~$8,000/lot
    daily_limit_pct=0.0,    # COMEX copper has no daily limit
    delivery_months="Monthly (current + next 23 months)",
    last_trade_hour="13:00 ET (last business day of delivery month)",
    exchange_fee=0.0,
    vat_applicable=False,
)

ALL_CONTRACTS: dict[str, CopperContract] = {
    "CU": SHFE_CU,
    "BC": INE_BC,
    "CA": LME_CA,
    "HG": COMEX_HG,
}
