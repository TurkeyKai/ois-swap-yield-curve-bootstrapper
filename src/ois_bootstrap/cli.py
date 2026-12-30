"""CLI entrypoint for OIS / Swap Curve Bootstrapper."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import bootstrap_par_swap_curve, default_sofr_swap_quotes, price_interest_rate_swap
from .lm_studio import generate_rates_memo
from .report import render_curve_report_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ois-bootstrap", description="OIS Par Swap Yield Curve Bootstrapper & IRS Pricer.")
    parser.add_argument("--maturity", type=int, default=7)
    parser.add_argument("--fixed-rate", type=float, default=0.045)
    parser.add_argument("--notional", type=float, default=10_000_000.0)
    parser.add_argument("--report", type=str, default=None)
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", type=str, default="http://localhost:1234/v1")
    parser.add_argument("--model", type=str, default="local-model")
    args = parser.parse_args(argv)

    quotes = default_sofr_swap_quotes()
    curve = bootstrap_par_swap_curve(quotes)
    swap = price_interest_rate_swap(quotes, maturity_years=args.maturity, fixed_rate=args.fixed_rate, notional=args.notional)
    print(
        f"OIS Bootstrap (1Y-10Y): {args.maturity}Y Par={swap.par_swap_rate:.3%}, "
        f"SwapNPV=${swap.npv_receive_fixed:+,.0f}, DV01=${swap.dv01_parallel:+,.0f}/bp"
    )
    if args.lm_studio:
        memo = generate_rates_memo(curve, swap, base_url=args.lm_studio_url, model=args.model)
        print(f"\n--- Rates Desk Memo [{memo.source} / {memo.model}] ---\n{memo.memo_markdown}")
    if args.report:
        render_curve_report_html(curve, swap, args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
