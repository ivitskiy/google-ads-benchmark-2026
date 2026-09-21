# Advertiser spend concentration

**No advertiser spend-concentration estimate is identifiable from these CSVs.** Advertiser IDs and advertiser-level cost are absent in every file. Counts, medians and rounded total spend do not identify a spend distribution. Unknown concentration is not zero concentration and is not a pass of the dominance test.

For a cell with advertiser spend `s_i`, first combine all accounts belonging to the same advertiser, then define `p_i = s_i / sum(s_i)` using the same eligibility rules and window as that cell. Sort shares in descending order. Top-1, top-3 and top-5 are the sums of the largest respective shares (all available advertisers if fewer exist). **HHI = sum(p_i ** 2)**, on the zero-to-one scale; multiply by 10,000 for the alternative scale. A zero spend denominator or invalid/negative spend makes this computation undefined. Label a cell **`single-advertiser-dominated`** if and only if its top-1 share is strictly greater than **50%**.

Each table requires its own spend scope: included campaign spend for both gap levels and vertical gap; retained tracked-term spend for waste; eligible Search entity/year or entity/calendar-month spend for CTR/CPC; spend on the specified device for a device row. For device mix, all-device entity spend is the metric's denominator, but it is a different concentration scope and should be separately labelled if analyzed. Do not sum `ALL` with vertical rows, combine the two gap levels, or count entities afresh for every year/month to estimate whole-file concentration. Whole-file deduplicated concentration is also unavailable.

For the compilation, each row is a source statistic whose contributing advertisers and spend are unavailable. There is no common advertiser universe across reports. All compilation rows inherit “unknown / not computable”; publisher shares of CSV row counts or quoted report budgets are not advertiser spend shares.

## Limited evidence from the waste suppression rule

The shipped ETL publishes a vertical pooled waste ratio only if the cell has at least ten entities and top-1 tracked-spend share is no greater than **40%**. Conditional on exact correspondence between this ETL and valid private inputs, a populated pooled value therefore bounds top-1 from above; a missing pooled value with an adequate published count bounds it from below. This is a code-based inference, not a reconstructed spend measurement. Neither implication provides top-3, top-5 or HHI. Missing pooled values in binned small samples do not imply concentration. The `ALL` branch has no dominance guard.

In particular, the ecommerce waste row cannot be labelled `single-advertiser-dominated` from its suppressed pooled value: greater than 40% does not establish greater than 50%. The conditional bounds below have not been validated against the private warehouse.

## File and cell audit

Reassembled by `python3 eda/sensitivity_loo.py`. The overview covers every CSV; primary cell rows follow. `not computable` is a missing result, not a numerical estimate.

<!-- BEGIN CONCENTRATION -->

| File | Rows | Advertiser ID | Advertiser spend | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `industry_meta_benchmark.csv` | 1516 | absent | absent | not computable | not computable | not computable | not computable | unknown |
| `panel_ctr_cpc_by_vertical_year.csv` | 20 | absent | absent | not computable | not computable | not computable | not computable | unknown |
| `panel_ctr_cpc_seasonality.csv` | 58 | absent | absent | not computable | not computable | not computable | not computable | unknown |
| `panel_device_mix_search.csv` | 11 | absent | absent | not computable | not computable | not computable | not computable | unknown |
| `smart_bidding_promise_gap.csv` | 2 | absent | absent | not computable | not computable | not computable | not computable | unknown |
| `smart_bidding_promise_gap_advertiser_level.csv` | 2 | absent | absent | not computable | not computable | not computable | not computable | unknown |
| `smart_bidding_promise_gap_by_vertical.csv` | 2 | absent | absent | not computable | not computable | not computable | not computable | unknown |
| `wasted_spend_rate.csv` | 5 | absent | absent | not computable | not computable | not computable | not computable | unknown |

### `panel_ctr_cpc_by_vertical_year.csv`

| Cell | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% | Evidence / limit |
| --- | --- | --- | --- | --- | --- | --- |
| automotive / 2026 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 2021 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 2022 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 2023 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 2024 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 2025 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 2026 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 2021 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 2022 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 2023 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 2024 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 2025 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 2026 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 2025 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 2021 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 2023 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 2024 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 2025 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 2026 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| local-services / 2025 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |

### `panel_ctr_cpc_seasonality.csv`

| Cell | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% | Evidence / limit |
| --- | --- | --- | --- | --- | --- | --- |
| automotive / 3 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| automotive / 4 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| automotive / 5 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| automotive / 6 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| automotive / 7 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| automotive / 9 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 1 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 2 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 3 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 4 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 5 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 6 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 7 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 8 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 9 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 10 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 11 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / 12 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 1 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 2 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 3 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 4 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 5 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 6 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 7 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 8 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 9 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 10 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 11 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / 12 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 1 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 2 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 3 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 4 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 5 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 6 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 7 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 8 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 9 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 10 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 11 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| healthcare / 12 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 1 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 2 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 3 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 4 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 5 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 6 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 7 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 8 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 9 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 10 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 11 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / 12 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| local-services / 1 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| local-services / 6 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| local-services / 7 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| local-services / 8 | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |

### `panel_device_mix_search.csv`

| Cell | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% | Evidence / limit |
| --- | --- | --- | --- | --- | --- | --- |
| b2b-industrial / DESKTOP | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / MOBILE | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| b2b-industrial / TABLET | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / CONNECTED_TV | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / DESKTOP | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / MOBILE | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / OTHER | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce / TABLET | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / DESKTOP | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / MOBILE | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| home-services / TABLET | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |

### `smart_bidding_promise_gap.csv`

| Cell | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% | Evidence / limit |
| --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / tCPA | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| 2026JanMay / tROAS | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |

### `smart_bidding_promise_gap_advertiser_level.csv`

| Cell | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% | Evidence / limit |
| --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / tCPA | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| 2026JanMay / tROAS | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |

### `smart_bidding_promise_gap_by_vertical.csv`

| Cell | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% | Evidence / limit |
| --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / ecommerce / tCPA | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| 2026JanMay / ecommerce / tROAS | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |

### `wasted_spend_rate.csv`

| Cell | Top-1 | Top-3 | Top-5 | HHI | Dominance >50% | Evidence / limit |
| --- | --- | --- | --- | --- | --- | --- |
| ALL | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| ecommerce | not computable | not computable | not computable | not computable | unknown | ETL-conditional top-1 >40%; >50% unresolved |
| local-services | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| quiz-funnels | not computable | not computable | not computable | not computable | unknown | no advertiser spend breakdown |
| saas-utilities | not computable | not computable | not computable | not computable | unknown | ETL-conditional top-1 ≤40%; not independently verified |

<!-- END CONCENTRATION -->

## Case status

**Confirmed single-advertiser-dominated files/cells: not determinable.** No file is certified free of dominance. Consequently [APPLICABILITY.md](APPLICABILITY.md) contains the “case, not norm / кейс, не норма” rule and the unknown status, without inventing flagged cases. Actual classification requires private, deduplicated advertiser spend for each cell; rounded global campaign spend is insufficient.
