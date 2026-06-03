"""
Cross-market arbitrage calculation engine.

Supports:
  - SHFE–LME  (Shanghai ↔ London)
  - INE–LME    (INE bonded copper ↔ London)
  - SHFE–COMEX (Shanghai ↔ New York)
  - INE–SHFE   (bonded ↔ domestic spread)
  - COMEX–LME  (New York ↔ London)

All calculations factor in:
  - Exchange rate (USD/CNY)
  - Contract size differences (tonne vs lb → auto-converted)
  - Import costs: freight, insurance, duty, VAT
  - Brand premiums (SHFE registered brand vs. generic LME Grade A)
"""

from dataclasses import dataclass, field
from .contracts import ALL_CONTRACTS, CopperContract, SHFE_CU, LME_CA, INE_BC, COMEX_HG

# ---- Physical copper trade cost assumptions (2025 benchmarks) ----
# These are typical ranges; users can override.

DEFAULT_COSTS = {
    "freight_usd_per_tonne": 40.0,      # 海运+内陆运费 (上海↔LME亚洲仓库)
    "insurance_pct": 0.0015,             # 0.15% of cargo value
    "duty_pct": 0.0,                     # 精炼铜进口关税 (2025: 0% for most origins)
    "vat_pct": 0.13,                     # 增值税 13% (CNY-denominated domestic sales)
    "brand_premium_usd_per_tonne": 10.0, # SHFE品牌溢价 (A级铜 vs LME Grade A)
    "handling_cny_per_tonne": 100.0,     # 港口操作费 + 清关
    "financing_pct": 0.03,               # 资金成本 (年化3%, 按持仓周期折算)
    "bonded_premium_usd": 60.0,          # 保税区现货升贴水 (洋山铜溢价基准)
}

# Unit conversion: 1 tonne = 2204.62 lbs (COMEX uses lbs)
TONNE_TO_LBS = 2204.62
COMEX_LOT_TONNES = 25_000 / TONNE_TO_LBS  # ≈ 11.34 tonnes per COMEX lot


@dataclass
class ArbitrageResult:
    """Result of a single cross-market arbitrage calculation."""

    home_contract: str          # "SHFE CU"
    foreign_contract: str       # "LME CA"
    home_price: float           # home market price in home currency/unit
    foreign_price: float        # foreign market price in foreign currency/unit
    fx_rate: float              # USD/CNY exchange rate

    # Import parity
    import_cost_per_unit: float # landed cost per unit in home currency
    import_parity: float        # = home_price - import_cost_per_unit

    # Export parity
    export_parity: float        # = foreign_price - implied export cost

    # Arbitrage signal (positive = import profitable, negative = export)
    spread: float               # = home_price - import_cost_per_unit
    spread_pct: float           # spread as % of foreign price

    # Metadata
    costs_used: dict = field(default_factory=dict)
    signal: str = ""            # "BUY_IMPORT" / "BUY_EXPORT" / "NO_ARB" / "NEUTRAL"

    def __post_init__(self):
        """Classify the arbitrage signal."""
        if self.spread > 0 and self.spread_pct > 0.5:
            self.signal = "BUY_IMPORT"    # buy overseas, sell domestic
        elif self.spread < 0 and abs(self.spread_pct) > 0.5:
            self.signal = "BUY_EXPORT"    # buy domestic, sell overseas
        elif abs(self.spread_pct) <= 0.5:
            self.signal = "NO_ARB"        # within transaction cost band
        else:
            self.signal = "NEUTRAL"


# ---- Main calculator ----

class ArbitrageCalculator:
    """
    Cross-market copper arbitrage calculator.

    Usage:
        calc = ArbitrageCalculator(fx_rate=7.25)
        result = calc.shfe_lme_import(shfe_price=72000, lme_price=9000)
        print(result.signal)  # "BUY_IMPORT" or "NO_ARB"
    """

    def __init__(self, fx_rate: float = 7.25, costs: dict | None = None):
        """
        Args:
            fx_rate:  USD/CNY spot exchange rate.
            costs:    Override default trade cost assumptions.
        """
        self.fx = fx_rate
        self.costs = {**DEFAULT_COSTS, **(costs or {})}

    # ------------------------------------------------------------------
    # SHFE ↔ LME (domestic copper ↔ London)
    # ------------------------------------------------------------------

    def shfe_lme_import(
        self,
        shfe_price: float,     # CNY/tonne (SHFE CU front-month)
        lme_price: float,      # USD/tonne (LME Cash)
        lme_premium: float = 0.0,  # LME cash-3s spread (contango/backwardation)
    ) -> ArbitrageResult:
        """
        Calculate SHFE–LME import arbitrage.

        Import direction: Buy LME copper, ship to China, sell on SHFE.
        Break-even: LME × (1 + premium% ) × FX × (1 + VAT) + freight + insurance + handling
        """
        c = self.costs
        # LME → China landed cost
        lme_effective = lme_price + lme_premium + c["brand_premium_usd_per_tonne"]
        cargo_value_usd = lme_effective * (1 + (lme_premium / lme_price) if lme_price else 0)
        freight_insurance = c["freight_usd_per_tonne"] + (cargo_value_usd * c["insurance_pct"])
        landed_cny = lme_effective * self.fx + freight_insurance * self.fx + c["handling_cny_per_tonne"]
        import_cost = landed_cny * (1 + c["duty_pct"]) * (1 + c["vat_pct"])

        spread = shfe_price - import_cost
        spread_pct = (spread / (lme_effective * self.fx)) * 100 if lme_effective else 0

        return ArbitrageResult(
            home_contract="SHFE CU",
            foreign_contract="LME CA",
            home_price=shfe_price,
            foreign_price=lme_price,
            fx_rate=self.fx,
            import_cost_per_unit=import_cost,
            import_parity=shfe_price - import_cost,
            export_parity=0.0,  # not calculated for import-only
            spread=spread,
            spread_pct=spread_pct,
            costs_used=c,
        )

    def shfe_lme_ratio(self, shfe_price: float, lme_price: float) -> float:
        """Classic SHFE/LME ratio: (SHFE CNY/tonne) / (LME USD/tonne × FX)."""
        return shfe_price / (lme_price * self.fx) if lme_price else 0

    # ------------------------------------------------------------------
    # INE ↔ LME (bonded copper ↔ London)
    # ------------------------------------------------------------------

    def ine_lme_arb(
        self,
        ine_price: float,       # CNY/tonne (INE BC front-month)
        lme_price: float,       # USD/tonne (LME Cash)
        bonded_premium: float | None = None,
    ) -> ArbitrageResult:
        """
        INE BC ↔ LME arbitrage (bonded copper — no VAT/duty).

        The INE BC contract is physically settled in bonded warehouses, so
        VAT/duty are NOT applicable.  This is the cleaner cross-market pair.
        """
        c = self.costs
        prem = bonded_premium if bonded_premium is not None else c["bonded_premium_usd"]
        lme_effective = lme_price + prem
        # INE BC implied parity
        ine_implied = lme_effective * self.fx
        spread = ine_price - ine_implied
        spread_pct = (spread / ine_implied) * 100 if ine_implied else 0

        return ArbitrageResult(
            home_contract="INE BC",
            foreign_contract="LME CA",
            home_price=ine_price,
            foreign_price=lme_price,
            fx_rate=self.fx,
            import_cost_per_unit=ine_implied,
            import_parity=spread,
            export_parity=spread,
            spread=spread,
            spread_pct=spread_pct,
            costs_used=c,
        )

    # ------------------------------------------------------------------
    # SHFE ↔ COMEX (Shanghai ↔ New York)
    # ------------------------------------------------------------------

    def shfe_comex_import(
        self,
        shfe_price: float,      # CNY/tonne
        comex_price: float,     # USD/lb (COMEX HG)
    ) -> ArbitrageResult:
        """
        SHFE–COMEX import arbitrage.

        COMEX quotes in USD/lb. Convert to USD/tonne first.
        """
        c = self.costs
        comex_usd_per_tonne = comex_price * TONNE_TO_LBS  # × 2204.62
        cargo_value_usd = comex_usd_per_tonne + c["brand_premium_usd_per_tonne"]
        freight_insurance = c["freight_usd_per_tonne"] + (cargo_value_usd * c["insurance_pct"])
        landed_cny = cargo_value_usd * self.fx + freight_insurance * self.fx + c["handling_cny_per_tonne"]
        import_cost = landed_cny * (1 + c["duty_pct"]) * (1 + c["vat_pct"])

        spread = shfe_price - import_cost
        spread_pct = (spread / (cargo_value_usd * self.fx)) * 100 if cargo_value_usd else 0

        return ArbitrageResult(
            home_contract="SHFE CU",
            foreign_contract="COMEX HG",
            home_price=shfe_price,
            foreign_price=comex_price,
            fx_rate=self.fx,
            import_cost_per_unit=import_cost,
            import_parity=shfe_price - import_cost,
            export_parity=0.0,
            spread=spread,
            spread_pct=spread_pct,
            costs_used=c,
        )

    # ------------------------------------------------------------------
    # INE ↔ SHFE (bonded-spot ↔ domestic futures spread)
    # ------------------------------------------------------------------

    def ine_shfe_spread(
        self,
        ine_price: float,       # CNY/tonne (INE BC)
        shfe_price: float,      # CNY/tonne (SHFE CU)
    ) -> ArbitrageResult:
        """
        INE BC ↔ SHFE CU spread.

        SHFE = INE × (1 + VAT) + duty + handling → INE should trade below SHFE.
        Positive spread = SHFE is too expensive relative to INE (or INE too cheap).
        """
        c = self.costs
        ine_implied_shfe = ine_price * (1 + c["duty_pct"]) * (1 + c["vat_pct"]) + c["handling_cny_per_tonne"]
        spread = shfe_price - ine_implied_shfe
        spread_pct = (spread / ine_implied_shfe) * 100 if ine_implied_shfe else 0

        return ArbitrageResult(
            home_contract="SHFE CU",
            foreign_contract="INE BC",
            home_price=shfe_price,
            foreign_price=ine_price,
            fx_rate=self.fx,
            import_cost_per_unit=ine_implied_shfe,
            import_parity=spread,
            export_parity=spread,
            spread=spread,
            spread_pct=spread_pct,
            costs_used=c,
        )

    # ------------------------------------------------------------------
    # COMEX ↔ LME
    # ------------------------------------------------------------------

    def comex_lme_arb(
        self,
        comex_price: float,     # USD/lb
        lme_price: float,       # USD/tonne
    ) -> ArbitrageResult:
        """
        COMEX ↔ LME arbitrage (both USD-denominated).

        COMEX HG ≈ LME CA / 2204.62 × 100 (cents/lb)
        Or: LME $/tonne = COMEX ¢/lb × 22.0462
        """
        comex_usd_per_tonne = comex_price * TONNE_TO_LBS
        spread = comex_usd_per_tonne - lme_price
        spread_pct = (spread / lme_price) * 100 if lme_price else 0

        return ArbitrageResult(
            home_contract="COMEX HG",
            foreign_contract="LME CA",
            home_price=comex_price,
            foreign_price=lme_price,
            fx_rate=1.0,  # both USD
            import_cost_per_unit=lme_price,
            import_parity=0,
            export_parity=0,
            spread=spread,
            spread_pct=spread_pct,
            costs_used=self.costs,
        )

    # ------------------------------------------------------------------
    # Batch analysis
    # ------------------------------------------------------------------

    def scan_all(
        self,
        shfe_price: float,
        ine_price: float,
        lme_price: float,
        comex_price: float,
    ) -> dict[str, ArbitrageResult]:
        """Run all pairs and return a dict of results."""
        return {
            "SHFE-LME": self.shfe_lme_import(shfe_price, lme_price),
            "INE-LME": self.ine_lme_arb(ine_price, lme_price),
            "SHFE-COMEX": self.shfe_comex_import(shfe_price, comex_price),
            "INE-SHFE": self.ine_shfe_spread(ine_price, shfe_price),
            "COMEX-LME": self.comex_lme_arb(comex_price, lme_price),
        }
