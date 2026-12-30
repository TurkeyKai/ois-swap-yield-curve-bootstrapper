# OIS / Par Swap Yield Curve Bootstrapper & IRS Valuation Engine (+ LM Studio)

[![CI](https://github.com/TurkeyKai/ois-swap-yield-curve-bootstrapper/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/ois-swap-yield-curve-bootstrapper/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Exact Discount Factors $P(0,T)$, Zero Rates, 1Y Implied Forwards, IRS MTM & DV01 (EN + 中文详解)**  
> Pure-Python institutional OIS/SOFR par swap curve bootstrapper solving exact discount factors $P(0,T) = (1 - S_T\sum_{k=1}^{T-1}P(0,k))/(1+S_T)$, zero-coupon rates, 1Y forward rates, plain-vanilla IRS mark-to-market & parallel DV01, plus an optional **local LM Studio** rates-desk brief.  
> 机构级 OIS/SOFR 利率互换曲线自举（Bootstrapping）与 IRS 定价引擎：精确反推贴现因子、零息曲线、1 年期隐含远期利率与互换 DV01，并接入本地 LM Studio 生成利率交易台分析简报。

```bash
PYTHONPATH=src python3 -m ois_bootstrap --maturity 7 --fixed-rate 0.045 --report docs/sample_report.html
PYTHONPATH=src python3 -m ois_bootstrap --lm-studio
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
