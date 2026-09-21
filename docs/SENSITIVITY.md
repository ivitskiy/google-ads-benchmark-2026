# Leave-one-advertiser-out sensitivity

**Result (warehouse run, 2026-09-07): computed.** The released CSVs still carry no advertiser identifiers, so LOO cannot be assembled from them (public-CSV audit kept at the bottom of this file). The owner's private warehouse does hold the microdata, and `python3 eda/sensitivity_loo_warehouse.py` recomputes every key cell with the ETL's own selection rules, deletes one advertiser entity at a time and writes the tables in the section **Warehouse leave-one-advertiser-out results** below (pseudonyms only, aggregates only). `python3 eda/sensitivity_loo.py` (dependency-free) maintains the public-CSV block; `--check` on either script verifies without writing.

## Specified calculation when adequate data exist

For each published eligible cell, hold its original period, inclusion filters and estimator fixed. Sequentially remove **all records of each advertiser entity**, retaining all other entities. Waste uses the median of entity zero-conversion tracked-cost shares. Campaign gap uses the median of remaining campaign ratios; advertiser gap uses the median of remaining entity campaign-median ratios. Annual CTR/CPC uses entity/year ratios; seasonal CTR/CPC uses entity/calendar-month ratios pooled over the original years. Do not delete individual campaigns/accounts belonging to a retained entity, and do not replace advertiser medians with ratios of totals.

For full estimate `T` and each retained estimate `T_minus_i`, compute `max(abs(T_minus_i - T)) / abs(T)`. Report the minimum and maximum retained estimate and the advertiser(s) causing the largest absolute movement, including ties. Use unrounded values. **Устойчиво / stable** means every deletion is defined and the maximum relative shift is strictly below **10%**; **чувствительно / sensitive** means it is at least **10%**. This is relative change, not percentage-point change. If the full estimate is zero, a nonzero deletion has infinite relative movement; if every estimate is zero, define movement as zero. Missing/nonfinite estimates or an empty remaining sample mean “not assessable”. This is a descriptive influence diagnostic, not a confidence interval or proof of external validity.

CTR/CPC cells below an original effective advertiser count of five would be excluded. The shipped ETL gates all published CTR/CPC cells at five, so all released cells are listed here. Their exact per-cell counts are withheld: `n_advertisers_total_window` must not be used as the actual cell count. Deletions from a five-entity cell would leave fewer entities than the public disclosure threshold; private calculation and any release of resulting ranges would need to respect that distinction. This script does not expose private contributions or attempt a raw-warehouse run.

<!-- BEGIN SENSITIVITY-WAREHOUSE -->

## Warehouse leave-one-advertiser-out results (run 2026-09-07)

**Status.** Computed by `python3 eda/sensitivity_loo_warehouse.py` from the private warehouse (`corpus.duckdb`, file dated 2026-09-03, duckdb 1.5.4) with the selection rules of `etl/dataset_build.py`: family collapse (one client = one entity), k = 5, vertical floor 7, tracked-terms waste windows 2023/2024/2025 with USD 500+ per entity, promise gap 2026-01-01 to 2026-05-31 with 5+ conversions per campaign, panel search CTR/CPC per entity-year (1000+ impressions, 100+ clicks) with months capped at 2026-06-30 (2026 = H1 as in the dictionary). Deleting an advertiser removes every account, campaign and search term of that entity. Pseudonyms A01… are stable within this report and are never mapped to names in any file.

**Reading the tables.** *Published v1.0* is the shipped CSV; *Full* is today's recomputation from the warehouse. The warehouse has moved since the July 2026 build (refreshed accounts, target snapshot, family mapping), so some cells differ from the CSV and are marked `(drift)`; the LOO verdict applies to today's microdata, which is the only microdata that exists. Disclosure follows the dataset's own rule: LOO min/max are shown only where the cell has ≥15 entities (the quartile rule; the LOO extremes of a median are neighbouring order statistics), the exact relative shift is shown at ≥7 entities and as a bucket below, and a deletion that leaves fewer than k = 5 entities is diagnostic only. *Flips conclusion* means at least one deletion moves the estimate across the stated reference (1.0 for miss ratios, 50 % for hit shares, the whole-sample median for vertical waste, the WordStream/LocaliQ US-search value for panel CTR/CPC). Concentration uses each cell's own spend basis (tracked terms spend, included campaign spend, search spend) after family collapse; top-1 share above 50 % = `single-advertiser-dominated` (same rule as CONCENTRATION.md).

**Tally.** Metric rows audited: **41** in 20 cells. Stable: **17**. Sensitive (≥10 %): **16**. Flips conclusion: **8**. Not assessable: **0**. Single-advertiser-dominated cells: **15** of 20 (the same advertiser A050 is the top-1 spender in 9 of them). Advertiser entities in scope: 102 (waste 85, promise gap 32, panel 2025/2026 69).

### 1. `wasted_spend_rate.csv` — tracked zero-conversion share (entity level, windows 2023–2025)

| Cell | Metric | n (entities) | Published v1.0 | Full (warehouse today) | LOO min | LOO max | Max rel. shift | Largest mover | Verdict | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ALL | tracked_waste_share_pct_median | 85 | 39.4 % | 39.0 % (drift) | 39.0 % | 39.4 % | 1.1 % | tie: 42 entities (A031, A098, A054, …) | устойчиво / stable | — |
| ALL | tracked_waste_share_pct_pooled | 85 | 22.3 % | 22.5 % (drift) | 19.6 % | 24.4 % | 13.0 % | A060 | чувствительно / sensitive | flip reference = the whole-sample median (README: pooled share below the median) |
| ecommerce | tracked_waste_share_pct_median | 15 | 61.9 % | 56.6 % (drift) | 52.5 % | 61.9 % | 9.3 % | tie: 7 entities (A050, A063, A023, …) | устойчиво / stable | single-advertiser-dominated: A050 = 91 % of cell spend; flip reference = whole-sample median (vertical above/below the sample) |
| local-services | tracked_waste_share_pct_median | 7 | 57.7 % | 57.7 % | withheld (n<15) | withheld (n<15) | 12.5 % | A095, A086, A042 | чувствительно / sensitive | single-advertiser-dominated: A060 = 85 % of cell spend; LOO leaves 6 entities (< vertical floor 7); flip reference = whole-sample median (vertical above/below the sample) |
| quiz-funnels | tracked_waste_share_pct_median | 7 | 14.9 % | 14.9 % | withheld (n<15) | withheld (n<15) | 12.3 % | A074, A036, A022 | чувствительно / sensitive | single-advertiser-dominated: A010 = 65 % of cell spend; LOO leaves 6 entities (< vertical floor 7); flip reference = whole-sample median (vertical above/below the sample) |
| saas-utilities | tracked_waste_share_pct_median | 17 | 29.6 % | 29.6 % | 29.0 % | 29.9 % | 1.8 % | tie: 8 entities (A004, A045, A079, …) | устойчиво / stable | flip reference = whole-sample median (vertical above/below the sample) |
| saas-utilities | tracked_waste_share_pct_pooled | 17 | 22.3 % | 22.3 % | 21.1 % | 24.0 % | 7.5 % | A030 | устойчиво / stable | — |

### 2. `smart_bidding_promise_gap.csv` — campaign level, 2026 Jan–May

| Cell | Metric | n (entities) | Published v1.0 | Full (warehouse today) | LOO min | LOO max | Max rel. shift | Largest mover | Verdict | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / tCPA | miss_ratio_median | 24 | 1.029 | 1.039 (drift) | 1.023 | 1.052 | 1.6 % | A084 | устойчиво / stable | single-advertiser-dominated: A050 = 64 % of cell spend; 256 campaigns; largest advertiser holds 39 % of campaigns |
| 2026JanMay / tCPA | pct_missing_by_20 | 24 | 33.5 % | 33.6 % (drift) | 27.6 % | 36.5 % | 17.9 % | A087 | чувствительно / sensitive | single-advertiser-dominated: A050 = 64 % of cell spend; 256 campaigns; largest advertiser holds 39 % of campaigns |
| 2026JanMay / tCPA | pct_hitting_target | 24 | 47.3 % | 45.7 % (drift) | 44.4 % | 47.3 % | 3.5 % | A084 | устойчиво / stable | single-advertiser-dominated: A050 = 64 % of cell spend; 256 campaigns; largest advertiser holds 39 % of campaigns |
| 2026JanMay / tROAS | miss_ratio_median | 16 | 0.959 | 0.959 | 0.912 | 0.992 | 4.9 % | A087 | устойчиво / stable | single-advertiser-dominated: A050 = 58 % of cell spend; 66 campaigns; largest advertiser holds 26 % of campaigns |
| 2026JanMay / tROAS | pct_missing_by_20 | 16 | 31.3 % | 30.3 % (drift) | 20.4 % | 33.3 % | 32.7 % | A087 | чувствительно / sensitive | single-advertiser-dominated: A050 = 58 % of cell spend; 66 campaigns; largest advertiser holds 26 % of campaigns |
| 2026JanMay / tROAS | pct_hitting_target | 16 | 56.3 % | 56.1 % (drift) | 51.7 % | 65.3 % | 16.5 % | A087 | чувствительно / sensitive | single-advertiser-dominated: A050 = 58 % of cell spend; 66 campaigns; largest advertiser holds 26 % of campaigns |

### 3. `smart_bidding_promise_gap_advertiser_level.csv` — advertiser level (median of each advertiser's campaigns)

| Cell | Metric | n (entities) | Published v1.0 | Full (warehouse today) | LOO min | LOO max | Max rel. shift | Largest mover | Verdict | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / tCPA | entity_miss_ratio_median | 24 | 0.977 | 0.980 (drift) | 0.977 | 0.983 | 0.3 % | tie: 24 entities (A050, A063, A023, …) | устойчиво / stable | single-advertiser-dominated: A050 = 64 % of cell spend |
| 2026JanMay / tCPA | pct_advertisers_missing_by_20 | 24 | 8.7 % | 8.3 % (drift) | 4.3 % | 8.7 % | 47.8 % | A084, A078 | чувствительно / sensitive | single-advertiser-dominated: A050 = 64 % of cell spend; share of 24 advertisers: one advertiser = 4.2 pp |
| 2026JanMay / tCPA | pct_advertisers_hitting_target | 24 | 60.9 % | 58.3 % (drift) | 56.5 % | 60.9 % | 4.3 % | tie: 10 entities (A050, A037, A087, …) | устойчиво / stable | single-advertiser-dominated: A050 = 64 % of cell spend; share of 24 advertisers: one advertiser = 4.2 pp |
| 2026JanMay / tROAS | entity_miss_ratio_median | 16 | 0.977 | 0.981 (drift) | 0.977 | 0.985 | 0.4 % | tie: 16 entities (A057, A089, A096, …) | устойчиво / stable | single-advertiser-dominated: A050 = 58 % of cell spend |
| 2026JanMay / tROAS | pct_advertisers_missing_by_20 | 16 | 33.3 % | 31.2 % (drift) | 26.7 % | 33.3 % | 14.7 % | tie: 5 entities (A069, A029, A035, …) | чувствительно / sensitive | single-advertiser-dominated: A050 = 58 % of cell spend; share of 16 advertisers: one advertiser = 6.2 pp |
| 2026JanMay / tROAS | pct_advertisers_hitting_target | 16 | 53.3 % | 56.2 % (drift) | 53.3 % | 60.0 % | 6.7 % | tie: 7 entities (A069, A029, A035, …) | устойчиво / stable | single-advertiser-dominated: A050 = 58 % of cell spend; share of 16 advertisers: one advertiser = 6.2 pp |

### 4. `smart_bidding_promise_gap_by_vertical.csv` — cells with ≥7 entities

| Cell | Metric | n (entities) | Published v1.0 | Full (warehouse today) | LOO min | LOO max | Max rel. shift | Largest mover | Verdict | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / ecommerce / tCPA | miss_ratio_median | 9 | 0.958 | 1.004 (drift) | withheld (n<15) | withheld (n<15) | 4.6 % | A050 | переворачивает вывод / flips conclusion (crosses 1.0 (on target) 1) | single-advertiser-dominated: A050 = 92 % of cell spend |
| 2026JanMay / ecommerce / tCPA | pct_missing_by_20 | 9 | 27.3 % | 29.2 % (drift) | withheld (n<15) | withheld (n<15) | 20.0 % | A003 | чувствительно / sensitive | single-advertiser-dominated: A050 = 92 % of cell spend |
| 2026JanMay / ecommerce / tROAS | miss_ratio_median | 10 | 0.920 | 0.925 (drift) | withheld (n<15) | withheld (n<15) | 7.0 % | A069 | устойчиво / stable | single-advertiser-dominated: A050 = 69 % of cell spend |
| 2026JanMay / ecommerce / tROAS | pct_missing_by_20 | 10 | 25.0 % | 23.7 % (drift) | withheld (n<15) | withheld (n<15) | 31.9 % | A069 | чувствительно / sensitive | single-advertiser-dominated: A050 = 69 % of cell spend |

### 5. `panel_ctr_cpc_by_vertical_year.csv` — search, 2025 and 2026, every cell passing k = 5

Per-cell entity counts are 5–6 for every vertical except ecommerce, so only ecommerce reaches the ≥7 floor per year; `n_advertisers_total_window` in the CSV counts the whole 2021–2026 window, not the year cell. Market references are WordStream/LocaliQ US search values for the same year from `industry_meta_benchmark.csv` (all-industries row verified; vertical rows transcribed). Automotive and local-services have no unambiguous WordStream category and are compared with the all-industries value only. For 2026 cells part of any `(drift)` is the month cap: the July build had no cap and included the first days of July 2026, this run stops at June as the dictionary defines 2026 = H1.

| Cell | Metric | n (entities) | Published v1.0 | Full (warehouse today) | LOO min | LOO max | Max rel. shift | Largest mover | Verdict | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| automotive / 2026 | ctr_pct_median | 6 | 10.60 % | 10.61 % (drift) | withheld (n<15) | withheld (n<15) | <10 % | tie: 6 entities (A093, A031, A094, …) | устойчиво / stable | cell n=6 < 7: below the vertical floor, diagnostic; market 2026 all-industries = 6.64 % |
| automotive / 2026 | cpc_usd_median | 6 | 0.23 USD | 0.22 USD (drift) | withheld (n<15) | withheld (n<15) | <10 % | tie: 6 entities (A093, A031, A094, …) | устойчиво / stable | cell n=6 < 7: below the vertical floor, diagnostic; market 2026 all-industries = 5.42 USD |
| b2b-industrial / 2025 | ctr_pct_median | 6 | 6.62 % | 6.62 % | withheld (n<15) | withheld (n<15) | <10 % | tie: 6 entities (A057, A007, A026, …) | переворачивает вывод / flips conclusion (crosses market 2025 all-industries 6.66; crosses market 2025 Industrial & Commercial 6.23) | cell n=6 < 7: below the vertical floor, diagnostic; market 2025 all-industries = 6.66 %; market 2025 Industrial & Commercial = 6.23 % |
| b2b-industrial / 2025 | cpc_usd_median | 6 | 0.28 USD | 0.28 USD | withheld (n<15) | withheld (n<15) | 10–25 % | tie: 6 entities (A057, A007, A026, …) | чувствительно / sensitive | cell n=6 < 7: below the vertical floor, diagnostic; market 2025 all-industries = 5.26 USD; market 2025 Industrial & Commercial = 5.70 USD |
| b2b-industrial / 2026 | ctr_pct_median | 6 | 7.03 % | 7.01 % (drift) | withheld (n<15) | withheld (n<15) | <10 % | tie: 6 entities (A057, A007, A026, …) | переворачивает вывод / flips conclusion (crosses market 2026 all-industries 6.64) | cell n=6 < 7: below the vertical floor, diagnostic; market 2026 all-industries = 6.64 %; market 2026 Industrial & Commercial = 6.57 % |
| b2b-industrial / 2026 | cpc_usd_median | 6 | 0.49 USD | 0.49 USD | withheld (n<15) | withheld (n<15) | 25–50 % | tie: 6 entities (A057, A007, A026, …) | чувствительно / sensitive | cell n=6 < 7: below the vertical floor, diagnostic; market 2026 all-industries = 5.42 USD; market 2026 Industrial & Commercial = 5.87 USD |
| ecommerce / 2025 | ctr_pct_median | 16 | 12.43 % | 12.07 % (drift) | 11.71 % | 12.43 % | 3.0 % | tie: 16 entities (A050, A063, A058, …) | устойчиво / stable | single-advertiser-dominated: A050 = 88 % of cell spend; market 2025 all-industries = 6.66 %; market 2025 Shopping, Collectibles & Gifts = 8.92 % |
| ecommerce / 2025 | cpc_usd_median | 16 | 0.43 USD | 0.43 USD | 0.43 USD | 0.44 USD | 0.6 % | tie: 16 entities (A050, A063, A058, …) | устойчиво / stable | single-advertiser-dominated: A050 = 88 % of cell spend; market 2025 all-industries = 5.26 USD; market 2025 Shopping, Collectibles & Gifts = 3.49 USD |
| ecommerce / 2026 | ctr_pct_median | 14 | 17.36 % | 14.72 % (drift) | withheld (n<15) | withheld (n<15) | 20.5 % | tie: 14 entities (A050, A063, A058, …) | чувствительно / sensitive | single-advertiser-dominated: A050 = 84 % of cell spend; market 2026 all-industries = 6.64 %; market 2026 Shopping, Collectibles & Gifts = 8.28 % |
| ecommerce / 2026 | cpc_usd_median | 14 | 0.42 USD | 0.47 USD (drift) | withheld (n<15) | withheld (n<15) | 12.3 % | tie: 14 entities (A050, A063, A058, …) | чувствительно / sensitive | single-advertiser-dominated: A050 = 84 % of cell spend; market 2026 all-industries = 5.42 USD; market 2026 Shopping, Collectibles & Gifts = 4.14 USD |
| healthcare / 2025 | ctr_pct_median | 5 | 9.83 % | 9.83 % | withheld (n<15) | withheld (n<15) | <10 % | A090, A040 | устойчиво / stable | single-advertiser-dominated: A012 = 62 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2025 all-industries = 6.66 %; market 2025 Physicians & Surgeons = 6.73 % |
| healthcare / 2025 | cpc_usd_median | 5 | 0.91 USD | 0.91 USD | withheld (n<15) | withheld (n<15) | 25–50 % | A001, A040 | чувствительно / sensitive | single-advertiser-dominated: A012 = 62 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2025 all-industries = 5.26 USD; market 2025 Physicians & Surgeons = 5.00 USD |
| home-services / 2025 | ctr_pct_median | 5 | 4.57 % | 4.57 % | withheld (n<15) | withheld (n<15) | >50 % | A052, A002 | переворачивает вывод / flips conclusion (crosses market 2025 all-industries 6.66; crosses market 2025 Home & Home Improvement 6.37) | single-advertiser-dominated: A084 = 82 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2025 all-industries = 6.66 %; market 2025 Home & Home Improvement = 6.37 % |
| home-services / 2025 | cpc_usd_median | 5 | 1.84 USD | 1.84 USD | withheld (n<15) | withheld (n<15) | >50 % | A049, A002 | переворачивает вывод / flips conclusion (crosses market 2025 all-industries 5.26) | single-advertiser-dominated: A084 = 82 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2025 all-industries = 5.26 USD; market 2025 Home & Home Improvement = 7.85 USD |
| home-services / 2026 | ctr_pct_median | 5 | 6.37 % | 6.37 % | withheld (n<15) | withheld (n<15) | >50 % | A084, A052 | переворачивает вывод / flips conclusion (crosses market 2026 all-industries 6.64; crosses market 2026 Home & Home Improvement 6.47) | single-advertiser-dominated: A084 = 73 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2026 all-industries = 6.64 %; market 2026 Home & Home Improvement = 6.47 % |
| home-services / 2026 | cpc_usd_median | 5 | 2.22 USD | 2.22 USD | withheld (n<15) | withheld (n<15) | >50 % | A046, A049 | переворачивает вывод / flips conclusion (crosses market 2026 all-industries 5.42) | single-advertiser-dominated: A084 = 73 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2026 all-industries = 5.42 USD; market 2026 Home & Home Improvement = 8.33 USD |
| local-services / 2025 | ctr_pct_median | 5 | 5.28 % | 5.28 % | withheld (n<15) | withheld (n<15) | >50 % | A055, A081 | переворачивает вывод / flips conclusion (crosses market 2025 all-industries 6.66) | single-advertiser-dominated: A095 = 68 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2025 all-industries = 6.66 % |
| local-services / 2025 | cpc_usd_median | 5 | 0.51 USD | 0.51 USD | withheld (n<15) | withheld (n<15) | >50 % | A095, A055 | чувствительно / sensitive | single-advertiser-dominated: A095 = 68 % of cell spend; LOO leaves 4 entities (< k=5); diagnostic only; market 2025 all-industries = 5.26 USD |

### 6. Headline claims under every deletion

| Claim | Holds on full sample | Holds under every deletion | Breaker(s) | Values |
| --- | --- | --- | --- | --- |
| Waste ALL: spend-weighted (pooled) share is below the median advertiser share | yes | yes | — | pooled 22.5 % vs median 39.0 % |
| Waste ecommerce: median above the whole-sample median (both sides recomputed without the deleted advertiser) | yes | yes | — | 56.6 % vs ALL 39.0 % |
| Waste local-services: median above the whole-sample median (both sides recomputed without the deleted advertiser) | yes | yes | — | 57.7 % vs ALL 39.0 % |
| Waste quiz-funnels: median below the whole-sample median (both sides recomputed without the deleted advertiser) | yes | yes | — | 14.9 % vs ALL 39.0 % |
| Waste saas-utilities: median below the whole-sample median (both sides recomputed without the deleted advertiser) | yes | yes | — | 29.6 % vs ALL 39.0 % |
| tCPA: share of campaigns missing by >20 % exceeds the share of advertisers missing by >20 % (README states this for tCPA; tROAS checked for symmetry) | yes | yes | — | campaigns 33.6 % vs advertisers 8.3 % |
| tROAS: share of campaigns missing by >20 % exceeds the share of advertisers missing by >20 % (README states this for tCPA; tROAS checked for symmetry) | NO | n/a | tie: 12 entities (A057, A089, A096, …) | campaigns 30.3 % vs advertisers 31.2 % |
| Panel automotive 2026: median CTR above market 2026 all-industries (6.64 %) | yes | yes | — | panel 10.61 %; n=6 |
| Panel automotive 2026: median CPC below market 2026 all-industries (5.42 USD) | yes | yes | — | panel 0.22 USD; n=6 |
| Panel b2b-industrial 2025: median CTR above market 2025 all-industries (6.66 %) | NO | n/a | A007, A026, A034 | panel 6.62 %; n=6 |
| Panel b2b-industrial 2025: median CTR above market 2025 Industrial & Commercial (6.23 %) | yes | NO | A007, A026, A034 | panel 6.62 %; n=6 |
| Panel b2b-industrial 2025: median CPC below market 2025 all-industries (5.26 USD) | yes | yes | — | panel 0.28 USD; n=6 |
| Panel b2b-industrial 2025: median CPC below market 2025 Industrial & Commercial (5.70 USD) | yes | yes | — | panel 0.28 USD; n=6 |
| Panel b2b-industrial 2026: median CTR above market 2026 all-industries (6.64 %) | yes | NO | A057, A007, A026 | panel 7.01 %; n=6 |
| Panel b2b-industrial 2026: median CTR above market 2026 Industrial & Commercial (6.57 %) | yes | yes | — | panel 7.01 %; n=6 |
| Panel b2b-industrial 2026: median CPC below market 2026 all-industries (5.42 USD) | yes | yes | — | panel 0.49 USD; n=6 |
| Panel b2b-industrial 2026: median CPC below market 2026 Industrial & Commercial (5.87 USD) | yes | yes | — | panel 0.49 USD; n=6 |
| Panel ecommerce 2025: median CTR above market 2025 all-industries (6.66 %) | yes | yes | — | panel 12.07 %; n=16 |
| Panel ecommerce 2025: median CTR above market 2025 Shopping, Collectibles & Gifts (8.92 %) | yes | yes | — | panel 12.07 %; n=16 |
| Panel ecommerce 2025: median CPC below market 2025 all-industries (5.26 USD) | yes | yes | — | panel 0.43 USD; n=16 |
| Panel ecommerce 2025: median CPC below market 2025 Shopping, Collectibles & Gifts (3.49 USD) | yes | yes | — | panel 0.43 USD; n=16 |
| Panel ecommerce 2026: median CTR above market 2026 all-industries (6.64 %) | yes | yes | — | panel 14.72 %; n=14 |
| Panel ecommerce 2026: median CTR above market 2026 Shopping, Collectibles & Gifts (8.28 %) | yes | yes | — | panel 14.72 %; n=14 |
| Panel ecommerce 2026: median CPC below market 2026 all-industries (5.42 USD) | yes | yes | — | panel 0.47 USD; n=14 |
| Panel ecommerce 2026: median CPC below market 2026 Shopping, Collectibles & Gifts (4.14 USD) | yes | yes | — | panel 0.47 USD; n=14 |
| Panel healthcare 2025: median CTR above market 2025 all-industries (6.66 %) | yes | yes | — | panel 9.83 %; n=5 |
| Panel healthcare 2025: median CTR above market 2025 Physicians & Surgeons (6.73 %) | yes | yes | — | panel 9.83 %; n=5 |
| Panel healthcare 2025: median CPC below market 2025 all-industries (5.26 USD) | yes | yes | — | panel 0.91 USD; n=5 |
| Panel healthcare 2025: median CPC below market 2025 Physicians & Surgeons (5.00 USD) | yes | yes | — | panel 0.91 USD; n=5 |
| Panel home-services 2025: median CTR above market 2025 all-industries (6.66 %) | NO | n/a | A046, A049 | panel 4.57 %; n=5 |
| Panel home-services 2025: median CTR above market 2025 Home & Home Improvement (6.37 %) | NO | n/a | A046, A049 | panel 4.57 %; n=5 |
| Panel home-services 2025: median CPC below market 2025 all-industries (5.26 USD) | yes | NO | A046, A049, A002 | panel 1.84 USD; n=5 |
| Panel home-services 2025: median CPC below market 2025 Home & Home Improvement (7.85 USD) | yes | yes | — | panel 1.84 USD; n=5 |
| Panel home-services 2026: median CTR above market 2026 all-industries (6.64 %) | NO | n/a | A046, A049 | panel 6.37 %; n=5 |
| Panel home-services 2026: median CTR above market 2026 Home & Home Improvement (6.47 %) | NO | n/a | A046, A049 | panel 6.37 %; n=5 |
| Panel home-services 2026: median CPC below market 2026 all-industries (5.42 USD) | yes | NO | A046, A049, A066 | panel 2.22 USD; n=5 |
| Panel home-services 2026: median CPC below market 2026 Home & Home Improvement (8.33 USD) | yes | yes | — | panel 2.22 USD; n=5 |
| Panel local-services 2025: median CTR above market 2025 all-industries (6.66 %) | NO | n/a | A095, A009 | panel 5.28 %; n=5 |
| Panel local-services 2025: median CPC below market 2025 all-industries (5.26 USD) | yes | yes | — | panel 0.51 USD; n=5 |

### 7. Spend concentration per cell (after family collapse)

| Cell | n | Top-1 spend share | Top-3 | HHI (0–1) | Top-1 advertiser | Label |
| --- | --- | --- | --- | --- | --- | --- |
| waste / ALL | 85 | 12 % | 32 % | 0.06 | A062 | — |
| waste / ecommerce | 15 | 91 % | 96 % | 0.83 | A050 | single-advertiser-dominated |
| waste / local-services | 7 | 85 % | 100 % | 0.74 | A060 | single-advertiser-dominated |
| waste / quiz-funnels | 7 | 65 % | 93 % | 0.47 | A010 | single-advertiser-dominated |
| waste / saas-utilities | 17 | 18 % | 44 % | 0.11 | A091 | — |
| gap / 2026JanMay / tCPA | 24 | 64 % | 80 % | 0.43 | A050 | single-advertiser-dominated |
| gap / 2026JanMay / tROAS | 16 | 58 % | 76 % | 0.36 | A050 | single-advertiser-dominated |
| gap / 2026JanMay / ecommerce / tCPA | 9 | 92 % | 99 % | 0.86 | A050 | single-advertiser-dominated |
| gap / 2026JanMay / ecommerce / tROAS | 10 | 69 % | 81 % | 0.49 | A050 | single-advertiser-dominated |
| panel / automotive / 2026 | 6 | 45 % | 92 % | 0.32 | A094 | — |
| panel / b2b-industrial / 2025 | 6 | 42 % | 87 % | 0.29 | A007 | — |
| panel / b2b-industrial / 2026 | 6 | 49 % | 91 % | 0.33 | A096 | — |
| panel / ecommerce / 2025 | 16 | 88 % | 96 % | 0.78 | A050 | single-advertiser-dominated |
| panel / ecommerce / 2026 | 14 | 84 % | 95 % | 0.72 | A050 | single-advertiser-dominated |
| panel / healthcare / 2025 | 5 | 62 % | 85 % | 0.43 | A012 | single-advertiser-dominated |
| panel / home-services / 2025 | 5 | 82 % | 99 % | 0.69 | A084 | single-advertiser-dominated |
| panel / home-services / 2026 | 5 | 73 % | 99 % | 0.59 | A084 | single-advertiser-dominated |
| panel / local-services / 2025 | 5 | 68 % | 87 % | 0.49 | A095 | single-advertiser-dominated |

### RU-резюме

Проверка «убери одного рекламодателя» сделана прямо на приватном складе по правилам ETL, а не по опубликованным CSV (там идентификаторов нет). Псевдонимы A01… одинаковы во всех таблицах, имён нигде нет. Столбец «Published v1.0» — что лежит в датасете, «Full» — пересчёт сегодня; склад с июля обновился, поэтому часть чисел разошлась (помечено `drift`) — это отдельный вывод: релиз v1.0 уже не воспроизводится байт-в-байт, нужна заморозка снапшота склада перед публикацией.

**Главные находки.** Перевороты вывода при удалении одного клиента: 2026JanMay / ecommerce / tCPA (median miss_ratio, n=9); b2b-industrial / 2025 (CTR, n=6); b2b-industrial / 2026 (CTR, n=6); home-services / 2025 (CTR, n=5); home-services / 2025 (CPC, n=5); home-services / 2026 (CTR, n=5); home-services / 2026 (CPC, n=5); local-services / 2025 (CTR, n=5). Сдвиг ≥10 %: ALL (pooled); local-services (median); quiz-funnels (median); 2026JanMay / tCPA (% campaigns missing >20 %); 2026JanMay / tCPA (% advertisers missing >20 %); 2026JanMay / tROAS (% campaigns missing >20 %); 2026JanMay / tROAS (% campaigns on target); 2026JanMay / tROAS (% advertisers missing >20 %); 2026JanMay / ecommerce / tCPA (% campaigns missing >20 %); 2026JanMay / ecommerce / tROAS (% campaigns missing >20 %); b2b-industrial / 2025 (CPC); b2b-industrial / 2026 (CPC); ecommerce / 2026 (CTR); ecommerce / 2026 (CPC); healthcare / 2025 (CPC); local-services / 2025 (CPC). Ячейки с одним плательщиком >50 % расходов: 15 из 20 (один и тот же клиент A050 лидирует в 9 из них). Для медиан это не смещает число (медиана не взвешена), но для pooled/взвешенных и для любых «по вертикали» формулировок это кейс одного клиента, не норма.

### Итог: норма выборки или кейс (10 строк)

1. Waste, медиана по клиентам — ALL median: норма (сдвиг 1 %, n=85); ecommerce median: норма (сдвиг 9 %, n=15, dominated 91 % у A050); local-services median: КЕЙС — сдвиг 13 % (n=7); quiz-funnels median: КЕЙС — сдвиг 12 % (n=7); saas-utilities median: норма (сдвиг 2 %, n=17).
2. Waste, pooled (взвешено расходами) — ALL pooled: КЕЙС — сдвиг 13 % (n=85); saas-utilities pooled: норма (сдвиг 7 %, n=17).
3. Promise gap, кампании, медиана — tCPA median miss_ratio: норма (сдвиг 2 %, n=24, dominated 64 % у A050); tROAS median miss_ratio: норма (сдвиг 5 %, n=16, dominated 58 % у A050).
4. Promise gap, кампании, доли — tCPA % campaigns missing >20 %: КЕЙС — сдвиг 18 % (n=24); tCPA % campaigns on target: норма (сдвиг 4 %, n=24, dominated 64 % у A050); tROAS % campaigns missing >20 %: КЕЙС — сдвиг 33 % (n=16); tROAS % campaigns on target: КЕЙС — сдвиг 16 % (n=16).
5. Promise gap, рекламодатели, медиана — tCPA median miss_ratio: норма (сдвиг 0 %, n=24, dominated 64 % у A050); tROAS median miss_ratio: норма (сдвиг 0 %, n=16, dominated 58 % у A050).
6. Promise gap, рекламодатели, доли — tCPA % advertisers missing >20 %: КЕЙС — сдвиг 48 % (n=24); tCPA % advertisers on target: норма (сдвиг 4 %, n=24, dominated 64 % у A050); tROAS % advertisers missing >20 %: КЕЙС — сдвиг 15 % (n=16); tROAS % advertisers on target: норма (сдвиг 7 %, n=16, dominated 58 % у A050).
7. Promise gap по вертикалям — ecommerce / tCPA median miss_ratio: КЕЙС — переворот (1.0 (on target); n=9); ecommerce / tCPA % campaigns missing >20 %: КЕЙС — сдвиг 20 % (n=9); ecommerce / tROAS median miss_ratio: норма (сдвиг 7 %, n=10, dominated 69 % у A050); ecommerce / tROAS % campaigns missing >20 %: КЕЙС — сдвиг 32 % (n=10).
8. Панель CTR 2025/2026 — automotive / 2026 CTR: норма (сдвиг <10 %, n=6); b2b-industrial / 2025 CTR: КЕЙС — переворот (market 2025 all-industries; market 2025 Industrial & Commercial; n=6); b2b-industrial / 2026 CTR: КЕЙС — переворот (market 2026 all-industries; n=6); ecommerce / 2025 CTR: норма (сдвиг 3 %, n=16, dominated 88 % у A050); ecommerce / 2026 CTR: КЕЙС — сдвиг 21 % (n=14); healthcare / 2025 CTR: норма (сдвиг <10 %, n=5, dominated 62 % у A012); home-services / 2025 CTR: КЕЙС — переворот (market 2025 all-industries; market 2025 Home & Home Improvement; n=5); home-services / 2026 CTR: КЕЙС — переворот (market 2026 all-industries; market 2026 Home & Home Improvement; n=5); local-services / 2025 CTR: КЕЙС — переворот (market 2025 all-industries; n=5).
9. Панель CPC 2025/2026 — automotive / 2026 CPC: норма (сдвиг <10 %, n=6); b2b-industrial / 2025 CPC: КЕЙС — сдвиг 10–25 % (n=6); b2b-industrial / 2026 CPC: КЕЙС — сдвиг 25–50 % (n=6); ecommerce / 2025 CPC: норма (сдвиг 1 %, n=16, dominated 88 % у A050); ecommerce / 2026 CPC: КЕЙС — сдвиг 12 % (n=14); healthcare / 2025 CPC: КЕЙС — сдвиг 25–50 % (n=5); home-services / 2025 CPC: КЕЙС — переворот (market 2025 all-industries; n=5); home-services / 2026 CPC: КЕЙС — переворот (market 2026 all-industries; n=5); local-services / 2025 CPC: КЕЙС — сдвиг >50 % (n=5).
10. Итого: 41 строк метрик в 20 ячейках — норма 17, сдвиг ≥10 % 16, переворот 8, не вычислимо 0; dominated ячеек 15. Правило цитирования: «норма выборки» = устойчиво и без переворота (медиану можно называть даже в dominated-ячейке, pooled — нет); всё помеченное КЕЙС публиковать как кейс с n и долей лидера, не как норму.

<!-- END SENSITIVITY-WAREHOUSE -->

## Public-CSV audit (released files carry no advertiser identifiers)

<details><summary>167 public cells, all not assessable from the CSVs alone; generated by `eda/sensitivity_loo.py` and kept for its `--check`</summary>

<!-- BEGIN SENSITIVITY -->

Audited metric/cell combinations: **167**. Stable: **0 established**; sensitive: **0 established**; not assessable: **167**.

### `wasted_spend_rate.csv`

| Cell | Metric | Advertisers | Full (published) | LOO min | LOO max | Largest mover / relative shift | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ALL | tracked_waste_share_pct_median | 84 | 39.4 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce | tracked_waste_share_pct_median | 14 | 61.9 % | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services | tracked_waste_share_pct_median | 7-9 | 57.7 % | not computable | not computable | not computable | не вычислимо / not assessable |
| quiz-funnels | tracked_waste_share_pct_median | 7-9 | 14.9 % | not computable | not computable | not computable | не вычислимо / not assessable |
| saas-utilities | tracked_waste_share_pct_median | 17 | 29.6 % | not computable | not computable | not computable | не вычислимо / not assessable |

### `smart_bidding_promise_gap.csv`

| Cell | Metric | Advertisers | Full (published) | LOO min | LOO max | Largest mover / relative shift | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / tCPA | miss_ratio_median | 23 | 1.029 ratio | not computable | not computable | not computable | не вычислимо / not assessable |
| 2026JanMay / tROAS | miss_ratio_median | 15 | 0.959 ratio | not computable | not computable | not computable | не вычислимо / not assessable |

### `smart_bidding_promise_gap_advertiser_level.csv`

| Cell | Metric | Advertisers | Full (published) | LOO min | LOO max | Largest mover / relative shift | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / tCPA | entity_miss_ratio_median | 23 | 0.977 ratio | not computable | not computable | not computable | не вычислимо / not assessable |
| 2026JanMay / tROAS | entity_miss_ratio_median | 15 | 0.977 ratio | not computable | not computable | not computable | не вычислимо / not assessable |

### `smart_bidding_promise_gap_by_vertical.csv`

| Cell | Metric | Advertisers | Full (published) | LOO min | LOO max | Largest mover / relative shift | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026JanMay / ecommerce / tCPA | miss_ratio_median | 8 | 0.958 ratio | not computable | not computable | not computable | не вычислимо / not assessable |
| 2026JanMay / ecommerce / tROAS | miss_ratio_median | 9 | 0.92 ratio | not computable | not computable | not computable | не вычислимо / not assessable |

### `panel_ctr_cpc_by_vertical_year.csv`

| Cell | Metric | Advertisers | Full (published) | LOO min | LOO max | Largest mover / relative shift | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| automotive / 2026 | ctr_pct_median | window 7; cell withheld (ETL ≥5) | 10.6 % | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 2026 | cpc_usd_median | window 7; cell withheld (ETL ≥5) | 0.23 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2021 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 10.12 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2021 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.15 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2022 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 9.45 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2022 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.16 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2023 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 10.44 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2023 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.34 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2024 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 8.57 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2024 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.32 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2025 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 6.62 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2025 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.28 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2026 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 7.03 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2026 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.49 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2021 | ctr_pct_median | window 20; cell withheld (ETL ≥5) | 6.17 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2021 | cpc_usd_median | window 20; cell withheld (ETL ≥5) | 0.06 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2022 | ctr_pct_median | window 20; cell withheld (ETL ≥5) | 11.73 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2022 | cpc_usd_median | window 20; cell withheld (ETL ≥5) | 0.06 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2023 | ctr_pct_median | window 20; cell withheld (ETL ≥5) | 8.6 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2023 | cpc_usd_median | window 20; cell withheld (ETL ≥5) | 0.19 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2024 | ctr_pct_median | window 20; cell withheld (ETL ≥5) | 9.03 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2024 | cpc_usd_median | window 20; cell withheld (ETL ≥5) | 0.34 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2025 | ctr_pct_median | window 20; cell withheld (ETL ≥5) | 12.43 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2025 | cpc_usd_median | window 20; cell withheld (ETL ≥5) | 0.43 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2026 | ctr_pct_median | window 20; cell withheld (ETL ≥5) | 17.36 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2026 | cpc_usd_median | window 20; cell withheld (ETL ≥5) | 0.42 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 2025 | ctr_pct_median | window 5; cell withheld (ETL ≥5) | 9.83 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 2025 | cpc_usd_median | window 5; cell withheld (ETL ≥5) | 0.91 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2021 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 9.07 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2021 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.8 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2023 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 10.15 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2023 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 0.24 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2024 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 6.26 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2024 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 8.07 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2025 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 4.57 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2025 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 1.84 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2026 | ctr_pct_median | window 11; cell withheld (ETL ≥5) | 6.37 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2026 | cpc_usd_median | window 11; cell withheld (ETL ≥5) | 2.22 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 2025 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 5.28 % | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 2025 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.51 USD | not computable | not computable | not computable | не вычислимо / not assessable |

### `panel_ctr_cpc_seasonality.csv`

| Cell | Metric | Advertisers | Full (published) | LOO min | LOO max | Largest mover / relative shift | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| automotive / 3 | ctr_pct_median | window 7; cell withheld (ETL ≥5) | 8.15 % | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 3 | cpc_usd_median | window 7; cell withheld (ETL ≥5) | 0.27 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 4 | ctr_pct_median | window 7; cell withheld (ETL ≥5) | 9.89 % | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 4 | cpc_usd_median | window 7; cell withheld (ETL ≥5) | 0.14 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 5 | ctr_pct_median | window 7; cell withheld (ETL ≥5) | 9.43 % | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 5 | cpc_usd_median | window 7; cell withheld (ETL ≥5) | 0.3 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 6 | ctr_pct_median | window 7; cell withheld (ETL ≥5) | 9.4 % | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 6 | cpc_usd_median | window 7; cell withheld (ETL ≥5) | 0.39 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 7 | ctr_pct_median | window 7; cell withheld (ETL ≥5) | 8.58 % | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 7 | cpc_usd_median | window 7; cell withheld (ETL ≥5) | 0.29 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 9 | ctr_pct_median | window 7; cell withheld (ETL ≥5) | 9.54 % | not computable | not computable | not computable | не вычислимо / not assessable |
| automotive / 9 | cpc_usd_median | window 7; cell withheld (ETL ≥5) | 0.21 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 1 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 8.07 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 1 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.37 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 8.24 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 2 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.36 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 3 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 8.71 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 3 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.39 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 4 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 8.12 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 4 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.37 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 5 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 7.5 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 5 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.28 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 6 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 7.62 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 6 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.19 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 7 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 8.52 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 7 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.26 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 8 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 10.52 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 8 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.19 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 9 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 9.19 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 9 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.22 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 10 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 6.86 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 10 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.19 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 11 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 9.69 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 11 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.21 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 12 | ctr_pct_median | window 10; cell withheld (ETL ≥5) | 8.39 % | not computable | not computable | not computable | не вычислимо / not assessable |
| b2b-industrial / 12 | cpc_usd_median | window 10; cell withheld (ETL ≥5) | 0.32 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 1 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 8.3 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 1 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.34 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 9.64 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 2 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.33 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 3 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 9.77 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 3 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.35 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 4 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 15.48 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 4 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.35 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 5 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 9.15 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 5 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.34 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 6 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 10.73 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 6 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.36 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 7 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 7.91 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 7 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.4 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 8 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 8.68 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 8 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.32 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 9 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 9.83 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 9 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.32 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 10 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 11.75 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 10 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.25 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 11 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 10.6 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 11 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.35 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 12 | ctr_pct_median | window 21; cell withheld (ETL ≥5) | 8.8 % | not computable | not computable | not computable | не вычислимо / not assessable |
| ecommerce / 12 | cpc_usd_median | window 21; cell withheld (ETL ≥5) | 0.4 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 1 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.7 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 1 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.83 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 2 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 11.28 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 2 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 1.04 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 3 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 9.4 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 3 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 1.02 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 4 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.04 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 4 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.68 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 5 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.12 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 5 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.93 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 6 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.48 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 6 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 1.06 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 7 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.43 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 7 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.5 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 8 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 9.22 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 8 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.31 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 9 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 9.33 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 9 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.57 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 10 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 11.34 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 10 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.74 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 11 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.67 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 11 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 1.07 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 12 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.97 % | not computable | not computable | not computable | не вычислимо / not assessable |
| healthcare / 12 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.87 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 1 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 7.64 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 1 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.32 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 7.86 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 2 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.38 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 3 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 6.09 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 3 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.45 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 4 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 6.03 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 4 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 5.7 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 5 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 5.57 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 5 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.47 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 6 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 6.71 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 6 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.49 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 7 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 6.2 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 7 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.54 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 8 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 7.7 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 8 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.62 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 9 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 7.52 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 9 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 6.21 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 10 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 7.7 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 10 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 6.84 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 11 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 10.63 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 11 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 6.32 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 12 | ctr_pct_median | window 9; cell withheld (ETL ≥5) | 9.28 % | not computable | not computable | not computable | не вычислимо / not assessable |
| home-services / 12 | cpc_usd_median | window 9; cell withheld (ETL ≥5) | 1.36 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 1 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 14.22 % | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 1 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.47 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 6 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 6.26 % | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 6 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.41 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 7 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 7.6 % | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 7 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.48 USD | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 8 | ctr_pct_median | window 6; cell withheld (ETL ≥5) | 10.87 % | not computable | not computable | not computable | не вычислимо / not assessable |
| local-services / 8 | cpc_usd_median | window 6; cell withheld (ETL ≥5) | 0.46 USD | not computable | not computable | not computable | не вычислимо / not assessable |

<!-- END SENSITIVITY -->

</details>

## Other files and missing inputs

`panel_device_mix_search.csv` has no advertiser ID or advertiser-level spend; it cannot support advertiser LOO either (device mix is outside the requested key metrics). `industry_meta_benchmark.csv` has source-statistic rows, no harmonized advertiser IDs or observations and potentially overlapping source samples. Deleting publishers would answer a different question and is not done here.

Actual recalculation requires family-collapsed pseudonymous advertiser IDs and exact entity contributions for each original cell: tracked cost and zero-conversion cost for waste; campaign ratios linked to entities for campaign gap; entity campaign medians for advertiser gap; impressions, clicks and USD cost for CTR/CPC. An advertiser identifier alone is insufficient. The public report therefore names no “largest mover” and establishes neither stable nor sensitive metrics. See [APPLICABILITY.md](APPLICABILITY.md) for sample definitions and [REPRODUCE.md](REPRODUCE.md) for ETL limits.
