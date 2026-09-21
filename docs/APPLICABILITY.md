# Applicability and limits

This is a convenience sample of managed/audited accounts plus a separate compilation of published statistics. It supports descriptions of the released cells, not population estimates, causal claims, or country-specific norms. This audit uses the checked-in CSVs, dictionary, provenance and ETL; it does not access private advertiser records or independently verify external reports. Publication remains the owner's decision.

**Business market:** the country of the advertised business is **not recorded** in any primary CSV. The README's geographic description is contextual, not a country variable. Do not infer a business country from account currency, ad language, publisher location or targeting geography. For the compilation, `region` is the source's label; it need not be the business's country. Labels containing “presumed US” remain assumptions.

**Independence:** primary `n_advertisers` counts refer to advertiser entities after the ETL's family collapse, not independently verified legal advertisers. MCC accounts use `family`, falling back to account code; audit accounts use a specific family merge and otherwise account codes. Completeness of family mapping, cross-source deduplication and independence cannot be checked from these CSVs. Counts across files, target kinds, years and devices must not be added. No CSV contains advertiser IDs; even `advertiser_level` is a distribution summary, not advertiser microdata.

## Definitions shared by the primary files

A conversion is the account's Google Ads attributed conversion event under its own settings at extraction time. Events can be purchases, leads, trials or other configured actions; attribution models, windows, conversion-action definitions and offline adjustments are not recorded in the public data. A **lead has no standardized dataset definition** and no harmonized lead count. A tracked conversion must not be relabelled a qualified lead, sale or incremental outcome. CTR, CPC and device share do not depend on a lead definition. Cross-advertiser conversion quality, CPA, ROAS and CVR cannot be made comparable from this release.

Primary money is described as USD at fixed mid-2026 FX; the annual table records `fx_basis=fixed-2026-07`. The ETL consumes warehouse `cost_usd` and supplies no exchange-rate table or conversion code. Historical FX, original currencies and the rate provenance cannot be reconstructed here. Gap ratios use native campaign cost and targets and are dimensionless; their optional covered-spend total is rounded USD. Compilation units are source-specific and must be read from `unit`; no common FX normalization is established for that file.

An advertiser median gives equal weight to each qualifying entity and answers “what is typical of these advertisers?”. A ratio of sums answers “what share of these measured dollars/clicks/impressions has this property?”. For waste, these are `median(zero_conversion_cost / tracked_cost)` and `sum(zero_conversion_cost) / sum(tracked_cost)`. For CTR/CPC, calculate entity ratios from summed impressions/clicks/cost before taking medians. A median of published medians cannot reconstruct either the full entity median or the pooled ratio. Campaign gap medians give more influence to advertisers with more campaigns; advertiser gap medians first collapse campaigns within each entity. Neither is a ratio of portfolio totals.

## File-specific scope and selection

All primary files inherit the market, independence, conversion/lead and currency limits above. MCC selection requires a mapped, non-excluded coarse class and positive all-time spend. The ETL excludes `mixed`, `arb`, `own`, `test` and `unknown`; unmapped MCC classes drop out of the mapping join. Audit selection retains only the prefixes mapped in the SQL; others are excluded. Absent or suppressed rows are not zero observations.

### `data/smart_bidding_promise_gap.csv`

Underlying unit: campaign over January–May 2026; output row: period × target kind. Counts of campaigns and entity proxies are in the coverage tables below. Performance is summed over the window, with at least five conversions and positive native cost. A positive target CPA or ROAS must exist in the July 2026 campaign snapshot. There is no Search-only filter here. Cells require at least five entities; quartiles require at least fifteen. Spend is rounded to the nearest USD 50,000. The ETL does not separately test campaign status or target history.

The ratio is `(cost / conversions) / target_cpa`, or `target_roas / (conversion_value / cost)`; above one means worse than target. If both targets exist, the code prioritizes a non-null CPA target. There is no explicit finite-value guard for zero ROAS value or inconsistent target fields: review these on the private snapshot before rebuilding. June is excluded for conversion maturation, but the CSV cannot establish final conversion completeness. Earlier performance is compared to a later target snapshot; target changes and unrealistic targets cannot be separated from bidding performance. The conversion floor omits completely failing/low-volume campaigns.

### `data/smart_bidding_promise_gap_advertiser_level.csv`

Underlying unit: advertiser entity × target kind; output row: the distribution of each entity's median campaign ratio. Period, campaign eligibility, conversion/lead definition and target-snapshot limitations are the same as the campaign file. Cells require at least five entities, quartiles fifteen. Ratios are dimensionless; there is no spend column. Counts do not establish that tCPA and tROAS advertisers are disjoint.

### `data/smart_bidding_promise_gap_by_vertical.csv`

Underlying unit: campaign in the same January–May 2026 eligible slice; output row: vertical × target kind. Only cells with at least seven entities are retained; campaign counts are rounded to the nearest five. Only ecommerce is published. No spend or currency-bearing measure is released; the ratio and conversion/lead definition are the same as above. Other verticals have no published gap benchmark, even if included in the global rows.

### `data/wasted_spend_rate.csv`

Underlying unit: advertiser entity with costs pooled over its retained search-term windows; output row: vertical or `ALL`. Numerator: tracked terms' USD cost where `coalesce(conversions, 0) = 0` (missing conversions are treated as zero). Denominator: all retained tracked terms' USD cost. This is not a lead rate and not demonstrated economic waste: attribution omissions, lag and untracked outcomes remain possible. No inference about the conversion performance of hidden terms, or a quantitative lower bound on total waste, follows from these CSVs.

The documented window is 2023–2025. **Implementation discrepancy:** MCC terms are restricted to those years, but the audit-source SQL has no date/window filter; actual audit dates are absent from this CSV. Treat 2023–2025 as the stated window, not an independently verified combined window. The USD 500 floor applies to each source/entity/vertical/window group **before** combining windows, rather than solely to the final entity total. Retained vertical cells need at least seven entities and USD 25,000 total tracked spend. Counts below ten are binned `7-9`; vertical quartiles require fifteen, pooled ratios ten and a largest-spender share no greater than 40%. The `ALL` branch does not apply these disclosure/dominance gates. Its counts include entities from verticals with no individually published cell.

### `data/panel_ctr_cpc_by_vertical_year.csv`

Underlying unit: entity × year, formed from Search campaign monthly data; output row: vertical × year. Published years and missing cells are listed below. The documented period is 2021–2026H1; `year=2026` alone cannot verify a half-year endpoint. **ETL has a lower bound of January 2021 and no upper bound**, so the actual endpoint depends on the private warehouse snapshot.

The implementation first requires at least 1,000 impressions at account × year level; retained accounts are then pooled into entity × year, which needs at least 100 clicks. These are not both entity-level thresholds. A cell needs at least five entities; quartiles fifteen. `n_advertisers_total_window` is a distinct count across the whole vertical/window, not a year-cell sample size. CTR is percent, CPC USD; neither measures conversions or leads.

### `data/panel_ctr_cpc_seasonality.csv`

Underlying unit: entity × calendar-month number, pooling across years; output row: vertical × calendar month. It is not a time series of individual account-months and not a balanced advertiser panel. The documented pool is 2022–2026H1; SQL starts in January 2022 with no upper bound. Each entity/month pool needs at least 500 impressions and 50 clicks; each published cell at least five entities. Medians only; window counts are not month counts. CTR is percent, CPC USD; conversions/leads are not measured. Differences between months can reflect changing years and advertisers, not seasonality alone.

### `data/panel_device_mix_search.csv`

Underlying unit: entity × device across the retained window; output row: vertical × device. Documented window: 2024–2026H1; SQL starts in January 2024 with no upper bound. Entities require at least USD 500 total device spend; cells at least seven entities with a row for that device. Missing device rows are not explicitly filled with zeros. The denominator is all device spend for the entity in the base table. Medians across devices need not add to 100%.

**Network discrepancy:** despite the filename, SQL has no Search campaign-type filter or join enforcing Search. Search-only scope depends on upstream warehouse content and cannot be certified here. Device share is a percentage of USD-normalized spend; no conversion or lead outcome is measured. Whole-window counts do not identify per-device effective sample sizes.

### `data/industry_meta_benchmark.csv`

Unit: a published statistic, not a campaign/account/month. Each row has a source year label, metric, vertical, region, network, value/unit, sample description, URL, quote and stored verification flag. Year may mean a data year or a report edition: consult the row's `sample` and `quote`, and do not assign a common observation window. The recorded year and region labels are enumerated below. They do not establish continuous yearly or country coverage.

Independent advertiser count: **not recorded in a harmonized, deduplicated form**. Sample descriptions can count campaigns, accounts, advertisers, spend or other units; reports can overlap. Publisher counts are not advertiser counts. Source-defined conversions and leads differ by report and are not normalized; inspect the quote/source before using CPA/CPL/CVR. Monetary units, including USD scales, are per row. Source selection was a curated compilation, not a probability sample or systematic coverage of all industries. Extraction/verification claims are recorded in the dictionary, but there is no checked-in final build recipe, source snapshot set or complete row-level inclusion/exclusion log. `verified=false` means not independently checked in that workflow, not proven false; `verified=true` is not this audit's fresh verification. This file should not automatically be called representative.

## Observable coverage and gaps

The following blocks are mechanically assembled from CSV fields and the ETL's declared coarse taxonomy by `python3 eda/sensitivity_loo.py`. Counts are reported entity proxies, not a new independence audit.

<!-- BEGIN COVERAGE -->

| File | Published rows | Published verticals | Advertiser ID |
| --- | --- | --- | --- |
| `industry_meta_benchmark.csv` | 1516 | source-specific; see CSV | absent |
| `panel_ctr_cpc_by_vertical_year.csv` | 20 | automotive, b2b-industrial, ecommerce, healthcare, home-services, local-services | absent |
| `panel_ctr_cpc_seasonality.csv` | 58 | automotive, b2b-industrial, ecommerce, healthcare, home-services, local-services | absent |
| `panel_device_mix_search.csv` | 11 | b2b-industrial, ecommerce, home-services | absent |
| `smart_bidding_promise_gap.csv` | 2 |  | absent |
| `smart_bidding_promise_gap_advertiser_level.csv` | 2 |  | absent |
| `smart_bidding_promise_gap_by_vertical.csv` | 2 | ecommerce | absent |
| `wasted_spend_rate.csv` | 5 | ALL, ecommerce, local-services, quiz-funnels, saas-utilities | absent |

### `panel_ctr_cpc_by_vertical_year.csv` coverage

| Vertical | Advertisers in whole window | Published year | Absent year |
| --- | --- | --- | --- |
| automotive | 7 | 2026 | 2021, 2022, 2023, 2024, 2025 |
| b2b-industrial | 11 | 2021, 2022, 2023, 2024, 2025, 2026 | none |
| ecommerce | 20 | 2021, 2022, 2023, 2024, 2025, 2026 | none |
| healthcare | 5 | 2025 | 2021, 2022, 2023, 2024, 2026 |
| home-services | 11 | 2021, 2023, 2024, 2025, 2026 | 2022 |
| local-services | 6 | 2025 | 2021, 2022, 2023, 2024, 2026 |

### `panel_ctr_cpc_seasonality.csv` coverage

| Vertical | Advertisers in whole window | Published cal_month | Absent cal_month |
| --- | --- | --- | --- |
| automotive | 7 | 3, 4, 5, 6, 7, 9 | 1, 2, 8, 10, 11, 12 |
| b2b-industrial | 10 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 | none |
| ecommerce | 21 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 | none |
| healthcare | 6 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 | none |
| home-services | 9 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 | none |
| local-services | 6 | 1, 6, 7, 8 | 2, 3, 4, 5, 9, 10, 11, 12 |

### `wasted_spend_rate.csv` sample counts

| Cell | Reported advertiser entities | Count scope |
| --- | --- | --- |
| ALL | 84 | cell; binned where shown |
| ecommerce | 14 | cell; binned where shown |
| local-services | 7-9 | cell; binned where shown |
| quiz-funnels | 7-9 | cell; binned where shown |
| saas-utilities | 17 | cell; binned where shown |

### `smart_bidding_promise_gap.csv` sample counts

| Cell | Reported advertiser entities | Count scope |
| --- | --- | --- |
| 2026JanMay / tCPA | 23 | cell; binned where shown |
| 2026JanMay / tROAS | 15 | cell; binned where shown |

### `smart_bidding_promise_gap_advertiser_level.csv` sample counts

| Cell | Reported advertiser entities | Count scope |
| --- | --- | --- |
| 2026JanMay / tCPA | 23 | cell; binned where shown |
| 2026JanMay / tROAS | 15 | cell; binned where shown |

### `smart_bidding_promise_gap_by_vertical.csv` sample counts

| Cell | Reported advertiser entities | Count scope |
| --- | --- | --- |
| 2026JanMay / ecommerce / tCPA | 8 | cell; binned where shown |
| 2026JanMay / ecommerce / tROAS | 9 | cell; binned where shown |

### `panel_device_mix_search.csv` sample counts

| Cell | Reported advertiser entities | Count scope |
| --- | --- | --- |
| b2b-industrial / DESKTOP | 7 | whole vertical/window; device cell ≥7 per ETL |
| b2b-industrial / MOBILE | 7 | whole vertical/window; device cell ≥7 per ETL |
| b2b-industrial / TABLET | 7 | whole vertical/window; device cell ≥7 per ETL |
| ecommerce / CONNECTED_TV | 22 | whole vertical/window; device cell ≥7 per ETL |
| ecommerce / DESKTOP | 22 | whole vertical/window; device cell ≥7 per ETL |
| ecommerce / MOBILE | 22 | whole vertical/window; device cell ≥7 per ETL |
| ecommerce / OTHER | 22 | whole vertical/window; device cell ≥7 per ETL |
| ecommerce / TABLET | 22 | whole vertical/window; device cell ≥7 per ETL |
| home-services / DESKTOP | 7 | whole vertical/window; device cell ≥7 per ETL |
| home-services / MOBILE | 7 | whole vertical/window; device cell ≥7 per ETL |
| home-services / TABLET | 7 | whole vertical/window; device cell ≥7 per ETL |

### Mapped classes with no published vertical cell

| File | Absent coarse classes (not evidence of zero raw accounts) |
| --- | --- |
| `panel_ctr_cpc_by_vertical_year.csv` | beauty-wellness, dental, digital-goods, education, finance, food-beverage, info-products, nonprofit, quiz-funnels, saas-utilities, travel-leisure |
| `panel_ctr_cpc_seasonality.csv` | beauty-wellness, dental, digital-goods, education, finance, food-beverage, info-products, nonprofit, quiz-funnels, saas-utilities, travel-leisure |
| `panel_device_mix_search.csv` | automotive, beauty-wellness, dental, digital-goods, education, finance, food-beverage, healthcare, info-products, local-services, nonprofit, quiz-funnels, saas-utilities, travel-leisure |
| `smart_bidding_promise_gap_by_vertical.csv` | automotive, b2b-industrial, beauty-wellness, dental, digital-goods, education, finance, food-beverage, healthcare, home-services, info-products, local-services, nonprofit, quiz-funnels, saas-utilities, travel-leisure |
| `wasted_spend_rate.csv` | automotive, b2b-industrial, beauty-wellness, dental, digital-goods, education, finance, food-beverage, healthcare, home-services, info-products, nonprofit, travel-leisure |

### Compilation coverage as recorded

| Field | Values |
| --- | --- |
| year labels | 2016, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026 |
| region labels | Europe; Ireland; North America; Thailand; US; global; not explicitly stated (WordStream/LocaliQ user base, presumed US); not stated; not stated (presumed US) |
| publisher labels (not independent samples) | 13 |
| verified=true rows (stored flag, not a fresh verification) | 30 |

<!-- END COVERAGE -->

## What this dataset does not show

- Service niches with no published cell in the relevant table: see the explicit absent-class lists above. Coarse `home-services`, `healthcare` or `local-services` cells cannot establish results for plumbing, legal services, a particular clinic specialty or another unrecorded subniche. A missing class can reflect zero observations, insufficient sample/spend, mapping exclusion or suppression; the release cannot distinguish them.
- Country-specific primary results for any country: business country is not recorded. The compilation's explicitly stated US, Ireland, Thailand and regional labels are source scopes, not proof that other countries or businesses are represented; presumed/unstated labels do not establish a country.
- Continuous coverage of every vertical/year/month: use the missing-cell tables. Primary annual CTR/CPC before the displayed years, a verified full 2026 year, gap periods outside January–May 2026 and a separately measured 2026 waste window are not supplied. No CSV certifies an exact last observed day for the panel pools or the audit waste source.
- Balanced-panel year effects, historical-FX-adjusted CPC trends, conversion-action/lead comparability, lead quality, profitability, incrementality, hidden-search-term outcomes or the cause of target misses.
- Verified advertiser independence, spend concentration or leave-one-advertiser-out stability. Published counts/quantiles cannot substitute for the omitted advertiser contributions.

## Concentrated cells are cases, not norms

Rule: a cell where one advertiser supplies **more than 50%** of included spend must be labelled **`single-advertiser-dominated` — case, not norm** (RU: **кейс, не норма**). See [CONCENTRATION.md](CONCENTRATION.md). **No current file or row can be confirmed or cleared at this threshold from the released CSVs.** This is an unknown status, not evidence that none are dominated. The ecommerce waste suppression only supports a conditional greater-than-40% bound if the shipped ETL and data are consistent; it does not prove greater than 50%. No case label is fabricated. Even a future stable LOO result would not establish representativeness.

## Кратко по-русски

Это неслучайная выборка управляемых/аудируемых аккаунтов и отдельная подборка опубликованных статистик. Для основных CSV страна рекламируемого бизнеса **не записана**. Конверсия определяется настройками аккаунта; единого определения лида нет. Число сущностей после family-дедупликации не доказывает независимость рекламодателей; количества по годам и файлам нельзя складывать.

Точные опубликованные вертикали, периоды и количества приведены выше. Отсутствующая строка не означает ноль. Узкие сервисные ниши, страны без наблюдений, непредставленные периоды и причинные эффекты не описаны. Медиана рекламодателей отвечает на вопрос о типичном участнике выборки, отношение сумм — о доле измеренных расходов; это разные показатели.

ETL расходится с описанием: у панельных срезов нет верхней границы даты, у аудиторской части waste нет фильтра годов, у device mix не задан Search-фильтр. Курс валют поступает из склада; таблицы курсов в репозитории нет. Эти границы нельзя подтвердить по публичным CSV.

Идентификаторов и вкладов рекламодателей нет ни в одном CSV. Поэтому LOO, top-1/top-3/top-5 и HHI не вычислимы; устойчивость, чувствительность и превышение половины расходов не установлены. При подтверждённой доле одного рекламодателя выше 50% строка должна получить отметку `single-advertiser-dominated`: **кейс, не норма**. Сейчас подтверждённых строк нет, статус всех — неизвестен. Документы готовят материал к решению владельца о публикации; сами по себе публикацией не являются.
