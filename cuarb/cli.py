#!/usr/bin/env python3
"""
cuarb — Copper Cross-Market Arbitrage Calculator CLI

Usage:
  cuarb scan     SHFE INE LME COMEX [--fx RATE]  — full cross-market scan
  cuarb shfe-lme SHFE LME [--fx RATE]             — SHFE↔LME import parity
  cuarb ine-lme  INE  LME [--fx RATE]             — INE bonded↔LME
  cuarb ine-shfe INE  SHFE                        — INE↔SHFE spread
  cuarb comex    COMEX LME                        — COMEX↔LME (both USD)
  cuarb specs                                     — print contract specs

Examples:
  cuarb scan 72000 68000 9000 4.20 --fx 7.25
  cuarb shfe-lme 72000 9000
"""

import argparse
import sys
from .arbitrage import ArbitrageCalculator, ArbitrageResult
from .contracts import ALL_CONTRACTS, SHFE_CU, INE_BC, LME_CA, COMEX_HG


_SIGNAL_ICONS = {
    "BUY_IMPORT": "📈",
    "BUY_EXPORT": "📉",
    "NO_ARB": "➖",
    "NEUTRAL": "⚖️",
}

_SIGNAL_ZH = {
    "BUY_IMPORT": "买进口 — 海外买、国内卖",
    "BUY_EXPORT": "买出口 — 国内买、海外卖",
    "NO_ARB": "无套利空间",
    "NEUTRAL": "中性 — 价差在成本区间内",
}


def _fmt_result(r: ArbitrageResult, label: str = "") -> str:
    icon = _SIGNAL_ICONS.get(r.signal, "❓")
    return (
        f"  {label:<14} {icon} {r.signal:<12} "
        f"Spread: {r.spread:>+.1f} ({r.spread_pct:>+.2f}%)  "
        f"Home: {r.home_price:>8.1f}  Foreign: {r.foreign_price:>8.2f}"
    )


def cmd_scan(args):
    calc = ArbitrageCalculator(fx_rate=args.fx)
    results = calc.scan_all(
        shfe_price=args.shfe,
        ine_price=args.ine,
        lme_price=args.lme,
        comex_price=args.comex,
    )
    print(f"\n  🔍 铜跨市套利扫描  (FX: {args.fx} USD/CNY)")
    print(f"  {'─' * 70}")
    print(f"  SHFE {args.shfe} · INE {args.ine} · LME {args.lme} · COMEX {args.comex:.2f}")
    print()
    for label, r in results.items():
        print(_fmt_result(r, label))
    print()


def cmd_shfe_lme(args):
    calc = ArbitrageCalculator(fx_rate=args.fx)
    r = calc.shfe_lme_import(shfe_price=args.shfe, lme_price=args.lme)
    print(_fmt_result(r, "SHFE-LME"))
    print(f"  SHFE/LME Ratio: {calc.shfe_lme_ratio(args.shfe, args.lme):.2f}")
    print(f"  Import Cost:    {r.import_cost_per_unit:,.0f} CNY/tonne")
    print(f"  Break-even:     LME ≥ {r.import_cost_per_unit / args.fx:,.0f} USD/tonne @ {args.fx}")


def cmd_ine_lme(args):
    calc = ArbitrageCalculator(fx_rate=args.fx)
    r = calc.ine_lme_arb(ine_price=args.ine, lme_price=args.lme)
    print(_fmt_result(r, "INE-LME"))


def cmd_ine_shfe(args):
    calc = ArbitrageCalculator()
    r = calc.ine_shfe_spread(ine_price=args.ine, shfe_price=args.shfe)
    print(_fmt_result(r, "INE-SHFE"))


def cmd_comex(args):
    calc = ArbitrageCalculator()
    r = calc.comex_lme_arb(comex_price=args.comex, lme_price=args.lme)
    print(_fmt_result(r, "COMEX-LME"))


def cmd_specs(args):
    print(f"\n  {'Symbol':<6} {'Name':<32} {'Lot':>8} {'Tick':>8} {'Currency':>8} {'Margin':>10}")
    print(f"  {'─' * 80}")
    for sym, c in ALL_CONTRACTS.items():
        print(
            f"  {c.symbol:<6} {c.name:<32} "
            f"{c.lot_size:>6.0f} {c.unit:<3} {c.tick_size:>8.2f} "
            f"{c.currency:>8} {c.margin:>10,.0f}"
        )
    print()


def main():
    parser = argparse.ArgumentParser(
        prog="cuarb",
        description="Copper Cross-Market Arbitrage — 铜市场跨市套利计算器",
    )
    sub = parser.add_subparsers(dest="command")

    # cuarb scan SHFE INE LME COMEX
    p_scan = sub.add_parser("scan", help="Full cross-market arbitrage scan")
    p_scan.add_argument("shfe", type=float, help="SHFE CU price (CNY/tonne)")
    p_scan.add_argument("ine", type=float, help="INE BC price (CNY/tonne)")
    p_scan.add_argument("lme", type=float, help="LME Cash price (USD/tonne)")
    p_scan.add_argument("comex", type=float, help="COMEX HG price (USD/lb)")
    p_scan.add_argument("--fx", type=float, default=7.25, help="USD/CNY rate (default 7.25)")
    p_scan.set_defaults(func=cmd_scan)

    # cuarb shfe-lme SHFE LME
    p_sl = sub.add_parser("shfe-lme", help="SHFE↔LME import parity")
    p_sl.add_argument("shfe", type=float)
    p_sl.add_argument("lme", type=float)
    p_sl.add_argument("--fx", type=float, default=7.25)
    p_sl.set_defaults(func=cmd_shfe_lme)

    # cuarb ine-lme INE LME
    p_il = sub.add_parser("ine-lme", help="INE BC↔LME (bonded)")
    p_il.add_argument("ine", type=float)
    p_il.add_argument("lme", type=float)
    p_il.add_argument("--fx", type=float, default=7.25)
    p_il.set_defaults(func=cmd_ine_lme)

    # cuarb ine-shfe INE SHFE
    p_is = sub.add_parser("ine-shfe", help="INE↔SHFE spread")
    p_is.add_argument("ine", type=float)
    p_is.add_argument("shfe", type=float)
    p_is.set_defaults(func=cmd_ine_shfe)

    # cuarb comex COMEX LME
    p_cm = sub.add_parser("comex", help="COMEX↔LME")
    p_cm.add_argument("comex", type=float)
    p_cm.add_argument("lme", type=float)
    p_cm.set_defaults(func=cmd_comex)

    # cuarb specs
    p_sp = sub.add_parser("specs", help="Print contract specifications")
    p_sp.set_defaults(func=cmd_specs)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
