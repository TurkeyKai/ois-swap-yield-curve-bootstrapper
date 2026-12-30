"""Exact Par-Swap Yield Curve Bootstrapping, Forward Rates & IRS PV01 Engine."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SwapQuote:
    """Annual-pay OIS / par swap market quote."""

    tenor_years: int
    par_rate: float


@dataclass(frozen=True)
class CurvePoint:
    """Bootstrapped curve node at integer tenor T."""

    tenor_years: int
    par_rate: float
    discount_factor: float
    zero_rate_cont: float
    forward_1y_rate: float


@dataclass(frozen=True)
class BootstrappedCurve:
    """Complete bootstrapped discount, zero, and 1Y forward curve."""

    points: list[CurvePoint]

    def discount_factor(self, tenor_years: int) -> float:
        by_t = {p.tenor_years: p.discount_factor for p in self.points}
        if tenor_years in by_t:
            return by_t[tenor_years]
        raise KeyError(f"Tenor {tenor_years}Y not present on bootstrapped curve.")


@dataclass(frozen=True)
class SwapValuation:
    """Mark-to-market valuation & DV01 of a Receive-Fixed Interest Rate Swap."""

    notional: float
    maturity_years: int
    fixed_rate: float
    par_swap_rate: float
    npv_receive_fixed: float
    dv01_parallel: float
    annuity_pv01: float


def default_sofr_swap_quotes() -> list[SwapQuote]:
    """Representative USD SOFR/OIS annual par swap quotes from 1Y to 10Y."""
    return [
        SwapQuote(1, 0.0435),
        SwapQuote(2, 0.0410),
        SwapQuote(3, 0.0402),
        SwapQuote(4, 0.0405),
        SwapQuote(5, 0.0412),
        SwapQuote(6, 0.0420),
        SwapQuote(7, 0.0428),
        SwapQuote(8, 0.0435),
        SwapQuote(9, 0.0442),
        SwapQuote(10, 0.0448),
    ]


def bootstrap_par_swap_curve(quotes: list[SwapQuote]) -> BootstrappedCurve:
    """Bootstrap exact discount factors P(0,T) from annual par swaps S_T: 1 = S_T * sum_{k=1..T} P(0,k) + P(0,T)."""
    if not quotes:
        raise ValueError("Quotes list cannot be empty.")
    sorted_q = sorted(quotes, key=lambda q: q.tenor_years)
    expected_tenors = list(range(1, len(sorted_q) + 1))
    if [q.tenor_years for q in sorted_q] != expected_tenors:
        raise ValueError("Quotes must cover contiguous integer tenors 1Y..NY.")

    dfs: list[float] = []
    points: list[CurvePoint] = []
    cum_df = 0.0
    prev_df = 1.0

    for q in sorted_q:
        if q.par_rate <= -0.05:
            raise ValueError("Par rate below -5% is unsupported.")
        df = (1.0 - q.par_rate * cum_df) / (1.0 + q.par_rate)
        if df <= 0:
            raise ValueError("Non-positive discount factor encountered during bootstrapping.")
        zero_c = -math.log(df) / q.tenor_years
        fwd_1y = math.log(prev_df / df)
        dfs.append(df)
        cum_df += df
        prev_df = df
        points.append(
            CurvePoint(
                tenor_years=q.tenor_years,
                par_rate=round(q.par_rate, 6),
                discount_factor=round(df, 8),
                zero_rate_cont=round(zero_c, 6),
                forward_1y_rate=round(fwd_1y, 6),
            )
        )
    return BootstrappedCurve(points=points)


def price_interest_rate_swap(
    quotes: list[SwapQuote],
    maturity_years: int,
    fixed_rate: float,
    notional: float = 10_000_000.0,
) -> SwapValuation:
    """Value a Receive-Fixed / Pay-Floating IRS and compute exact parallel +1bp DV01."""
    if notional <= 0 or maturity_years < 1:
        raise ValueError("Notional and maturity must be positive.")
    curve = bootstrap_par_swap_curve(quotes)
    annuity = sum(curve.discount_factor(t) for t in range(1, maturity_years + 1))
    df_T = curve.discount_factor(maturity_years)
    par_rate = (1.0 - df_T) / annuity
    npv = notional * (fixed_rate - par_rate) * annuity

    # Parallel +1 bp bump across par swap quotes for exact desk DV01
    bumped_quotes = [SwapQuote(q.tenor_years, q.par_rate + 1e-4) for q in quotes]
    c_up = bootstrap_par_swap_curve(bumped_quotes)
    ann_up = sum(c_up.discount_factor(t) for t in range(1, maturity_years + 1))
    par_up = (1.0 - c_up.discount_factor(maturity_years)) / ann_up
    npv_up = notional * (fixed_rate - par_up) * ann_up
    dv01 = npv_up - npv  # Receive-fixed loses value when rates rise

    return SwapValuation(
        notional=notional,
        maturity_years=maturity_years,
        fixed_rate=fixed_rate,
        par_swap_rate=round(par_rate, 6),
        npv_receive_fixed=round(npv, 2),
        dv01_parallel=round(dv01, 2),
        annuity_pv01=round(notional * annuity * 1e-4, 2),
    )
