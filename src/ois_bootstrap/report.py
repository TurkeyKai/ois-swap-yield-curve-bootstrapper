"""Warm editorial HTML + inline SVG report for OIS/Swap Curve Bootstrapper."""

from __future__ import annotations

from pathlib import Path

from .engine import BootstrappedCurve, SwapValuation


def render_curve_report_html(
    curve: BootstrappedCurve,
    swap: SwapValuation,
    output_path: str | Path | None = None,
) -> str:
    """Render standalone warm SVG Par, Zero, and 1Y Forward curve chart."""
    pts = curve.points
    w, h, pad_l, pad_r, pad_t, pad_b = 760, 280, 64, 28, 24, 42
    all_r = [p.par_rate for p in pts] + [p.zero_rate_cont for p in pts] + [p.forward_1y_rate for p in pts]
    lo, hi = min(all_r) - 0.002, max(all_r) + 0.002
    n = max(len(pts) - 1, 1)

    def xy(i: int, r: float) -> str:
        x = pad_l + (i / n) * (w - pad_l - pad_r)
        y = h - pad_b - ((r - lo) / max(hi - lo, 1e-6)) * (h - pad_t - pad_b)
        return f"{x:.1f},{y:.1f}"

    par_l = " ".join(xy(i, p.par_rate) for i, p in enumerate(pts))
    zero_l = " ".join(xy(i, p.zero_rate_cont) for i, p in enumerate(pts))
    fwd_l = " ".join(xy(i, p.forward_1y_rate) for i, p in enumerate(pts))

    rows = "\n".join(
        f"<tr><td>{p.tenor_years}Y</td><td>{p.par_rate:.3%}</td><td>{p.discount_factor:.6f}</td>"
        f"<td>{p.zero_rate_cont:.3%}</td><td>{p.forward_1y_rate:.3%}</td></tr>"
        for p in pts
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>OIS / Par Swap Curve Bootstrapper Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#fffaf4;color:#2c1d13;margin:0;padding:32px}}
.wrap{{max-width:920px;margin:0 auto;background:#fffdf9;border:1px solid #efd8c2;border-radius:16px;padding:28px}}
h1{{margin:0 0 6px;color:#7c2d12}} .sub{{color:#6b4c3b;margin:0 0 20px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}}
.kpi{{background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:14px}}
.kpi .lbl{{font-size:12px;color:#9a3412;text-transform:uppercase}} .kpi .val{{font-size:19px;font-weight:700;margin-top:4px}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:18px}}
th,td{{padding:8px 10px;border-bottom:1px solid #f1dfce;text-align:right}} th:first-child,td:first-child{{text-align:left}}
th{{background:#fff4e6;color:#7c2d12}}
</style></head><body><div class="wrap">
<h1>OIS / Par Swap Yield Curve Bootstrapper &amp; IRS Valuation</h1>
<p class="sub">${swap.notional/1e6:.1f}M {swap.maturity_years}Y Receive-Fixed {swap.fixed_rate:.2%} IRS · Exact Discount Factors, Zero Rates &amp; 1Y Forwards</p>
<div class="grid">
  <div class="kpi"><div class="lbl">{swap.maturity_years}Y Par Rate</div><div class="val">{swap.par_swap_rate:.3%}</div></div>
  <div class="kpi"><div class="lbl">Swap NPV</div><div class="val">${swap.npv_receive_fixed:+,.0f}</div></div>
  <div class="kpi"><div class="lbl">Parallel DV01</div><div class="val">${swap.dv01_parallel:+,.0f}/bp</div></div>
  <div class="kpi"><div class="lbl">Annuity PV01</div><div class="val">${swap.annuity_pv01:,.0f}</div></div>
</div>
<svg viewBox="0 0 {w} {h}" width="100%" style="background:#fffaf2;border:1px solid #f1dfce;border-radius:12px">
  <polyline fill="none" stroke="#7c2d12" stroke-width="2.5" points="{par_l}"/>
  <polyline fill="none" stroke="#15803d" stroke-width="2.5" points="{zero_l}"/>
  <polyline fill="none" stroke="#c2410c" stroke-width="2.5" stroke-dasharray="6,4" points="{fwd_l}"/>
  <text x="{pad_l+10}" y="{pad_t+14}" font-size="12" fill="#7c2d12">● Par Swap Rate</text>
  <text x="{pad_l+140}" y="{pad_t+14}" font-size="12" fill="#15803d">● Cont. Zero Rate</text>
  <text x="{pad_l+280}" y="{pad_t+14}" font-size="12" fill="#c2410c">-- Implied 1Y Forward</text>
</svg>
<table><thead><tr><th>Tenor</th><th>Par Swap Rate</th><th>Discount Factor P(0,T)</th><th>Zero Rate (Cont.)</th><th>1Y Forward Rate</th></tr></thead>
<tbody>{rows}</tbody></table>
</div></body></html>
"""
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
    return html
