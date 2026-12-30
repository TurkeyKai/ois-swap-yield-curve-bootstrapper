"""Unit tests for OIS / Swap Curve Bootstrapper."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from ois_bootstrap import (
    SwapQuote,
    bootstrap_par_swap_curve,
    default_sofr_swap_quotes,
    generate_rates_memo,
    price_interest_rate_swap,
    render_curve_report_html,
)
from ois_bootstrap.cli import main as cli_main


class TestOISBootstrap(unittest.TestCase):
    def test_bootstrapped_curve_reprices_every_par_swap_to_exact_zero_npv(self) -> None:
        quotes = default_sofr_swap_quotes()
        for q in quotes:
            val = price_interest_rate_swap(quotes, maturity_years=q.tenor_years, fixed_rate=q.par_rate, notional=1_000_000.0)
            self.assertAlmostEqual(val.npv_receive_fixed, 0.0, delta=0.5)
            self.assertAlmostEqual(val.par_swap_rate, q.par_rate, places=5)

    def test_discount_factors_strictly_decreasing_for_positive_rates(self) -> None:
        curve = bootstrap_par_swap_curve(default_sofr_swap_quotes())
        dfs = [p.discount_factor for p in curve.points]
        self.assertTrue(all(dfs[i] > dfs[i + 1] for i in range(len(dfs) - 1)))

    def test_receive_fixed_swap_has_negative_dv01(self) -> None:
        quotes = default_sofr_swap_quotes()
        val = price_interest_rate_swap(quotes, maturity_years=10, fixed_rate=0.045, notional=10_000_000.0)
        self.assertLess(val.dv01_parallel, -5_000.0)

    def test_flat_curve_produces_identical_zero_and_forward_rates(self) -> None:
        flat = [SwapQuote(t, 0.05) for t in range(1, 6)]
        curve = bootstrap_par_swap_curve(flat)
        for p in curve.points:
            self.assertAlmostEqual(p.zero_rate_cont, curve.points[0].zero_rate_cont, places=5)
            self.assertAlmostEqual(p.forward_1y_rate, curve.points[0].forward_1y_rate, places=5)

    def test_non_contiguous_tenors_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            bootstrap_par_swap_curve([SwapQuote(1, 0.04), SwapQuote(3, 0.045)])

    def test_warm_svg_report_renders(self) -> None:
        quotes = default_sofr_swap_quotes()
        curve = bootstrap_par_swap_curve(quotes)
        swap = price_interest_rate_swap(quotes, 7, 0.045)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ois.html"
            html = render_curve_report_html(curve, swap, out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", html)

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        quotes = default_sofr_swap_quotes()
        curve = bootstrap_par_swap_curve(quotes)
        swap = price_interest_rate_swap(quotes, 7, 0.045)
        fake_resp = MagicMock()
        fake_resp.read.return_value = json.dumps(
            {"model": "qwen2.5-7b", "choices": [{"message": {"content": "- Positive 2s10s slope supports roll-down."}}]}
        ).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp
        with patch("urllib.request.urlopen", return_value=fake_resp):
            live = generate_rates_memo(curve, swap, model="qwen2.5-7b")
        self.assertEqual(live.source, "lm_studio")
        self.assertIn("roll-down", live.memo_markdown)

        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            fb = generate_rates_memo(curve, swap)
        self.assertEqual(fb.source, "offline_fallback")
        self.assertIn("Term Structure", fb.memo_markdown)

    def test_cli_with_lm_studio_flag(self) -> None:
        buf = io.StringIO()
        with patch("urllib.request.urlopen", side_effect=OSError("offline")), patch("sys.stdout", buf):
            rc = cli_main(["--maturity", "7", "--lm-studio"])
        self.assertEqual(rc, 0)
        self.assertIn("Rates Desk Memo [offline_fallback", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
