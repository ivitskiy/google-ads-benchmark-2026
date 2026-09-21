# Data dictionary

Common conventions: percentages are stored in 0 to 100 units (a CTR of 3.2% is `3.2`); money is USD at fixed mid-2026 FX; advertiser counts are entity counts after family dedup (one client = one entity); every cell aggregates at least 5 entities. Layered disclosure: quartile columns are empty for cells with fewer than 15 entities, pooled (spend-weighted) columns for fewer than 10; `n_advertisers_total_window` is the entity count for the whole vertical and window, per-cell counts are withheld by design.

## smart_bidding_promise_gap.csv
| column | meaning |
|---|---|
| period | performance window: `2026JanMay` (Jan 1 to May 31, 2026; targets are a July 2026 snapshot, June excluded for conversion maturation) |
| target_kind | `tCPA` (target CPA) or `tROAS` (target ROAS) |
| n_campaigns | campaigns with an active target and >= 5 conversions in window |
| n_advertisers | distinct advertiser entities behind those campaigns |
| cost_usd_covered | total USD spend of included campaigns in window |
| miss_ratio_median / _q1 / _q3 | distribution of miss_ratio = achieved CPA / target CPA (tCPA) or target ROAS / achieved ROAS (tROAS); 1.0 = exactly on target, above 1.0 = worse than target |
| pct_missing_by_20 | share of campaigns with miss_ratio > 1.2, percent |
| pct_hitting_target | share of campaigns with miss_ratio <= 1.0, percent |

## smart_bidding_promise_gap_advertiser_level.csv
Advertiser as the unit: each advertiser is first collapsed to the median miss_ratio of their campaigns (`entity_miss_ratio`), then the distribution across advertisers is reported. Columns mirror the campaign-level file with the `entity_` prefix; `pct_advertisers_*` are shares of advertisers, not campaigns.

## smart_bidding_promise_gap_by_vertical.csv
Campaign-level miss_ratio distribution by vertical; only vertical x target_kind cells with 7+ entities. Period: 2026JanMay. This file carries NO spend column (per-vertical spend totals are withheld by design) and `n_campaigns_rounded5` is rounded to the nearest 5 to prevent campaign-count fingerprinting. The global file's `cost_usd_covered_rounded_50k` is rounded to the nearest USD 50K by design.

## wasted_spend_rate.csv
| column | meaning |
|---|---|
| vertical | coarse vertical class; `ALL` = whole sample; vertical rows require 7+ entities and USD 25K+ tracked spend |
| n_advertisers | entities with >= USD 500 tracked search-terms spend, windows 2023 to 2025; binned as `7-9` below 10 (anti-fingerprinting). Both samples (MCC panel + audited accounts) are pooled; each entity's costs are summed across its windows before shares are computed |
| tracked_waste_share_pct_median / _q1 / _q3 | per-entity share of tracked terms spend on zero-conversion terms: median, quartiles (quartiles only where n >= 15) |
| tracked_waste_share_pct_pooled | spend-weighted waste share, only where n >= 10 |

Tracked terms cover ~67% of total search spend (Google hides low-volume terms); shares are of visible spend.

## panel_ctr_cpc_by_vertical_year.csv
| column | meaning |
|---|---|
| vertical, year | coarse vertical class; calendar year (2021 to 2026, 2026 = H1) |
| network | `search` (search campaigns only) |
| n_advertisers_total_window | entities in this vertical across the whole 2021 to 2026 window (per-year counts withheld) |
| ctr_pct_median / _q1 / _q3 | per-entity CTR distribution, percent (quartiles only where the year cell has >= 15 entities) |
| cpc_usd_median / _q1 / _q3 | per-entity average CPC distribution, USD (same quartile rule) |

Entity floors per year cell: >= 1000 impressions and >= 100 clicks.

## panel_ctr_cpc_seasonality.csv
`cal_month` = calendar month 1 to 12, pooled 2022 to 2026H1; `n_advertisers_total_window` as above; medians only. Month cells can have effective n below the window total (not every entity is active every month); medians only, threshold enforced per cell.

## panel_device_mix_search.csv
`device` = Google Ads device enum; `cost_share_pct_median` = median per-entity share of spend on that device, 2024 to 2026H1; cells require 7+ entities; `n_advertisers_total_window` as above.

Panel files describe THIS panel (Eastern-Europe-heavy convenience sample); they are not global norms. For US-style industry levels see `industry_meta_benchmark.csv`.

## industry_meta_benchmark.csv
| column | meaning |
|---|---|
| publisher, title, year | source report; `year` = the year the source itself attaches to the number: the data year where the source distinguishes data year from report year, otherwise the report year (the exact wording is always in `quote`) |
| metric | ctr / cpc / cvr / cpa / roas / waste_share / budget_lost / other:<name> |
| vertical, region, network | as stated by the source (`all` when not split) |
| value, unit | the published number and its unit (% / USD / ratio / x) |
| sample | source sample description as stated (accounts, advertisers, spend) |
| url | deepest page containing the number |
| quote | short exact sentence from the source containing the number |
| verified | `true` = independently re-fetched and confirmed during compilation; `false` = transcribed from the cited source with URL and quote but not independently re-checked (NOT "checked and found wrong": values that failed verification were removed) |

Extraction methodology: values were extracted by LLM agents required to record the source URL and an exact quote for every number; a verification pass over 24 headline values confirmed 23 and removed 1 (an undatable figure), suggesting a low single-digit transcription error rate for the unverified remainder. Corrections are welcome via repository issues. Values are reproduced verbatim from cited sources under quotation right; the compilation itself is CC BY 4.0.
