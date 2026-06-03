def test_contracts():
    from cuarb.contracts import SHFE_CU, INE_BC, LME_CA, COMEX_HG, ALL_CONTRACTS

    assert SHFE_CU.lot_size == 5.0
    assert LME_CA.lot_size == 25.0
    assert COMEX_HG.lot_size == 25000.0
    assert len(ALL_CONTRACTS) == 4
    assert SHFE_CU.vat_applicable is True
    assert INE_BC.vat_applicable is False


def test_shfe_lme_arb():
    from cuarb.arbitrage import ArbitrageCalculator

    calc = ArbitrageCalculator(fx_rate=7.25)
    r = calc.shfe_lme_import(shfe_price=72000, lme_price=9000)

    assert r.home_contract == "SHFE CU"
    assert r.foreign_contract == "LME CA"
    assert r.fx_rate == 7.25
    # Import cost should be ~LME*FX*(1+VAT) + freight ≈ 9000*7.25*1.13 + ...
    expected_import = 9000 * 7.25 * 1.13 + 40 * 7.25  # rough
    assert 73000 < r.import_cost_per_unit < 75000
    assert r.signal in ("BUY_IMPORT", "BUY_EXPORT", "NO_ARB", "NEUTRAL")


def test_ine_lme_arb():
    from cuarb.arbitrage import ArbitrageCalculator

    calc = ArbitrageCalculator(fx_rate=7.25)
    r = calc.ine_lme_arb(ine_price=68000, lme_price=9000)

    # INE BC implied ≈ LME × FX
    implied = 9000 * 7.25  # 65,250
    assert 64000 < r.import_cost_per_unit < 67000
    assert r.spread < 5000  # INE premium should be limited


def test_ratio():
    from cuarb.arbitrage import ArbitrageCalculator

    calc = ArbitrageCalculator(fx_rate=7.25)
    ratio = calc.shfe_lme_ratio(72000, 9000)
    assert 1.05 < ratio < 1.15  # ~1.10 typical range


def test_comex_conversion():
    from cuarb.arbitrage import TONNE_TO_LBS

    assert 2200 < TONNE_TO_LBS < 2210  # 2204.62


def test_signal_classification():
    from cuarb.arbitrage import ArbitrageResult

    # Large positive spread → BUY_IMPORT
    r1 = ArbitrageResult("SHFE CU", "LME CA", 72000, 9000, 7.25, 70000, 2000, 0, 2000, 2.8)
    assert r1.signal == "BUY_IMPORT"

    # Small spread → NO_ARB
    r2 = ArbitrageResult("SHFE CU", "LME CA", 72000, 9000, 7.25, 71900, 100, 0, 100, 0.14)
    assert r2.signal == "NO_ARB"
