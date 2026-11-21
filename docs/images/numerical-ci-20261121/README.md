# Real Linux repeat-run captures (2026-11-21)

Source: [Numerical Reproduction run 44841171924](https://github.com/lidonmiguel/eth-volatility-lab/actions/runs/44841171924), checkout/workflow **`4892b1509fcadfc7df9954f653b91c7fde0dbd0d`**. These are fresh screenshots of the actual Streamlit app in Chrome **157.0.8103.78**, Node **v24.22.3**, viewport **1560 × 1400**. The app used only local reconstructed artifacts; browser requests were restricted to loopback and no external page request was observed.

All three captures were visually reviewed after download. The charts and independent-reconstruction warning are legible, with no personal paths, credentials or browser/account chrome. The mode is a **preview**, not acceptance by the unchanged original exact-evidence guard. [Current outcomes and remaining gap](../../ci/numerical-reproduction.md#latest-execution).

| Capture | Passing browser check | SHA-256 |
| --- | --- | --- |
| [Final evaluation](final-evaluation.png) | 365 paired dates, displayed QLIKE difference and secondary volatility MAE agree with saved values | `bce4e9a9fb0639edd235f212b51e12725cb255cccb1cdc4c4f0bc09840bf661d` |
| [Forecast explorer](forecast-explorer.png) | Q3 selected; July 1–September 30 controls, 92 dates, saved diagnostic MAEs and chart/day detail rendered | `3749dda1905bd3a02881684bef248396e8bc9a5e5291274791c4483e2931bbab` |
| [Training correlations](correlations.png) | Both matrices rendered, 740 included/356 excluded, provenance expansion passed | `6259677280b86115637b915783bbd6b2297454c3f36edd0dc0c6b1a06dfa2228` |

All downloaded artifact file hashes matched the private run manifest. The unchanged copied [full summary](../../numerical-ci-results-20261121.json) SHA-256 is `e6b4b4cebda253719c0143ce34495abcbfe8a39204b456b7d4faf8d6e6f0edd4`. The former [2026-11-20 captures](../numerical-ci/README.md) remain preserved; identical image hashes for explorer/correlations indicate identical PNG content despite the browser-version change.

The [data notice](NOTICE.md) supplies Binance attribution and CC BY-NC-SA 4.0 conditions for these derived displays. Private inclusion is authorized; public/commercial hosting, software licensing and author-history disclosure are separate owner decisions. No market archives, daily tables, prediction files or models are included here.
