# Changelog

## v1.0 documentation update (2026-12-24)

* `docs/SENSITIVITY.md` and `eda/sensitivity_loo_warehouse.py`: advertiser labels and exact shares of a single advertiser are no longer reported; the stable / sensitive / flips verdicts, the single-advertiser-dominated flag and all estimates are unchanged. CSV bytes and dataset version 1.0 are unchanged.

## v1.0 public release (2026-09-21)

* Published on Hugging Face (https://huggingface.co/datasets/ivitskiy/google-ads-benchmark-2026) and GitHub (https://github.com/ivitskiy/google-ads-benchmark-2026); canonical page https://ivitskiy.com/blog/en/google-ads-benchmarks-2026/. CSV bytes unchanged from v1.0 (hashes in docs/REPRODUCE.md).
* Owner decision: no Zenodo DOI for this release and no fixed annual update cadence; the requested citation points to the Hugging Face record.
* Public copy of the ETL and the warehouse LOO script: internal pseudonymous account codes replaced by a neutral family-map placeholder (private mapping is not shipped); logic unchanged. ETL hash in docs/REPRODUCE.md updated accordingly.

## Unreleased — documentation audit (2026-09-07)

* Added per-file applicability and coverage limits, public-CSV LOO/concentration availability audit, SHA-256 reproduction record, safe scratch ETL wrapper and EN/UK/RU citation examples. Advertiser contributions are absent, so stability and spend dominance remain unassessed; ETL period/network/FX and compilation-build gaps are documented. CSV bytes and dataset version 1.0 are unchanged; publication remains the owner's decision.

## v1.0 (2026-07-11, first public release)

* Primary panel: 124 spend-active advertisers (2018-01 to 2026-07) + 33 audited accounts (2023 to 2026 windows).
* Novel metrics: Smart Bidding promise gap (campaign- and advertiser-level, Jan to May 2026) and tracked wasted spend rate (2023 to 2025).
* Panel CTR/CPC by vertical x year and by calendar month; device mix.
* Industry meta-benchmark compilation with per-value source URL and quote; 30 headline values independently re-verified.
* Privacy design: layered thresholds (5/10/15), entity family dedup, no per-cell counts, no vertical spend totals, PII-masked terms.
* Two pre-release adversarial reviews (privacy + methodology) and a multi-model council review are incorporated; review-driven changes: quartile suppression for small cells, promise-gap window narrowed to Jan-May 2026, waste renamed tracked_waste, panel_ prefix on CTR/CPC files, advertiser-level promise gap added.
