"""Zero-dependency local LM Studio Rates Desk Curve & Swap Hedging Brief."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .engine import BootstrappedCurve, SwapValuation


@dataclass(frozen=True)
class RatesDeskMemo:
    """Structured Rates Desk memo from LM Studio or deterministic offline fallback."""

    source: str
    model: str
    memo_markdown: str


def build_rates_prompt(curve: BootstrappedCurve, swap: SwapValuation) -> str:
    """Build a concise SOFR/OIS curve & IRS risk prompt."""
    p2 = curve.points[1]
    p10 = curve.points[-1]
    slope_2s10s = (p10.par_rate - p2.par_rate) * 1e4
    return (
        "You are an Interest Rate Swaps (IRS) Desk Strategist reviewing a bootstrapped OIS curve.\n"
        f"2Y Par={p2.par_rate:.2%} | 10Y Par={p10.par_rate:.2%} | 2s10s Slope={slope_2s10s:+.1f} bps | "
        f"10Y Zero={p10.zero_rate_cont:.2%} | 9Y1Y Fwd={p10.forward_1y_rate:.2%}.\n"
        f"Position: Receive-Fixed {swap.fixed_rate:.2%} {swap.maturity_years}Y IRS on ${swap.notional:,.0f} "
        f"(Par={swap.par_swap_rate:.2%}, MTM=${swap.npv_receive_fixed:+,.0f}, Parallel DV01=${swap.dv01_parallel:+,.0f}/bp).\n\n"
        "Provide 3 concise bullets on: (1) curve shape & implied forward-rate path, "
        "(2) carry/roll-down dynamics of the receive-fixed position, and (3) DV01 hedging guidance."
    )


def _offline_memo(curve: BootstrappedCurve, swap: SwapValuation, model: str, reason: str) -> RatesDeskMemo:
    p2 = curve.points[1]
    p10 = curve.points[-1]
    slope_bps = (p10.par_rate - p2.par_rate) * 1e4
    shape = "upward-sloping (positive carry/roll-down)" if slope_bps > 0 else "inverted (negative carry)"
    md = (
        "### OIS Curve & IRS Rates Desk Brief (Offline Fallback)\n"
        f"- **Term Structure**: 2s10s par slope is **{slope_bps:+.1f} bps** ({shape}), with 10Y continuous zero at "
        f"**{p10.zero_rate_cont:.2%}** and 9Y1Y forward at **{p10.forward_1y_rate:.2%}**.\n"
        f"- **Swap Valuation**: ${swap.notional/1e6:.1f}M {swap.maturity_years}Y Receive-Fixed ({swap.fixed_rate:.2%} vs "
        f"par {swap.par_swap_rate:.2%}) marks at **${swap.npv_receive_fixed:+,.0f}** with parallel DV01 of "
        f"**${swap.dv01_parallel:+,.0f}/bp**.\n"
        "- **Hedging**: Monitor 2s10s steepening risk and verify zero-coupon forward smoothness before pricing exotic Bermudan swaptions.\n"
        f"- *Note: Local LM Studio server unavailable ({reason}); deterministic rates desk note used.*"
    )
    return RatesDeskMemo(source="offline_fallback", model=model, memo_markdown=md)


def generate_rates_memo(
    curve: BootstrappedCurve,
    swap: SwapValuation,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> RatesDeskMemo:
    """Query local LM Studio server with graceful offline fallback."""
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 380,
        "messages": [
            {"role": "system", "content": "You are a quantitative rates & swaps strategist. Be concise."},
            {"role": "user", "content": build_rates_prompt(curve, swap)},
        ],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer lm-studio"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"].strip()
        if not content:
            return _offline_memo(curve, swap, model, "empty completion")
        return RatesDeskMemo(source="lm_studio", model=str(body.get("model") or model), memo_markdown=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError) as exc:
        return _offline_memo(curve, swap, model, str(exc))
