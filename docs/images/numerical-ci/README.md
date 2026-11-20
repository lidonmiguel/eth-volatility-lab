# Real Linux reconstruction-preview captures

Captured **2026-11-20** by [Numerical Reproduction run 44746190859](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44746190859), checkout/workflow **`daf1984b742ddf479a61c524ed33737e066f7c70`**. These are actual Streamlit/Chromium screenshots, not generated mockups. Google Chrome **157.0.8103.50**, Node **v24.22.2**, viewport **1560 × 1400**. Page requests were restricted to loopback; no external page request was observed.

The persistent warning identifies an **independent reconstruction preview**. All original-report values match within the existing tolerance, but all 11 exact canonical output checks fail; normal original-evidence acceptance is preserved. The preview does not establish per-cell identity of original prediction tables. [Complete verification and limitations](../../ci/numerical-reproduction.md#latest-execution).

| Screenshot | Real check | SHA-256 |
| --- | --- | --- |
| [Final evaluation](final-evaluation.png) | 365 dates, primary effect/interval and secondary MAE match displayed reference values | `f988ca0c253973fa104bced56c390341ccd7fb8524ca3e9ea130301dcc5b3d85` |
| [Forecast explorer](forecast-explorer.png) | Q3 selection updates dates to July 1–September 30, 92 paired dates and saved MAEs; chart/day detail rendered | `3749dda1905bd3a02881684bef248396e8bc9a5e5291274791c4483e2931bbab` |
| [Training correlations](correlations.png) | Both charts rendered, 740 included/356 excluded rows, provenance panel opened | `6259677280b86115637b915783bbd6b2297454c3f36edd0dc0c6b1a06dfa2228` |

All three were visually inspected after download: chart content and warnings are legible; no browser/account chrome, credentials or personal paths are visible. The complete four-variable tables can require horizontal scrolling; their underlying matrix and sample checks passed. The PNGs are unchanged copies from the private run's allowlisted artifact; all downloaded artifact file hashes matched its manifest. The exact copied [summary](../../numerical-ci-results.json) SHA-256 is `2dd0668b17b053369affadc16b6f41f172bc24c89793f4b7ce4f4a07d8a6182c`.

These dataset-derived displays carry the [Binance attribution and CC BY-NC-SA 4.0 notice](NOTICE.md). Keeping them in the existing private repository is authorized. Public release, commercial/promotional hosting, software licensing and author-history disclosure remain separate owner decisions. Raw archives, daily tables, fitted models and unsanitized logs are not included here.
