# Reproduction and version record

The public audit tables can be reproduced with the Python standard library. The primary CSVs need the owner's private warehouse; the repository alone cannot rebuild them. The industry compilation has no complete build script. Checksums establish the exact inputs audited here, not that the original extraction was independently reproduced.

## Version and environment

Dataset version: **1.0**, from [CITATION.cff](../CITATION.cff). Declared release date: **2026-07-11**; `_provenance.json` says generated **2026-07-10**. These are stored metadata, not this audit's verification of publication or extraction time. Documentation/audit addition: **2026-09-07**, under `Unreleased` in [CHANGELOG.md](../CHANGELOG.md); CSV version remains unchanged. DOI remains `10.5281/zenodo.XXXXXXX`, pending the owner's publication decision.

Audited starting revision: `431ed2e3cc546c1b4d8418c61f02fae8dd20b277`. Original Python and DuckDB versions, warehouse digest and upstream extraction revision are **not recorded**. There is no checked-in requirements or dependency lock file. The ETL imports `duckdb` plus the standard library. `eda/make_charts.py` imports Matplotlib and optionally pandas; its CSV fallback avoids pandas. The new audit scripts use only the standard library until an optional private ETL run imports DuckDB.

Audit execution environment: **CPython 3.14.7**; installed Matplotlib **3.11.0**, NumPy **2.5.1**; DuckDB and pandas absent from that `python3` environment. These observed versions are not claims about the original build. Check any chosen runtime mechanically:

The existing `eda/eda_notebook.ipynb` imports pandas and Matplotlib directly, so running that notebook requires both; this is separate from the dependency-free audit. The audit also passed `python3 -S eda/sensitivity_loo.py --check`, with site packages disabled.

```sh
python3 --version
python3 -c 'import importlib.metadata as m; print({p: m.version(p) for p in ("matplotlib", "numpy")})'
# In the original/private ETL environment, if available:
python3 -c 'import sys, duckdb; print(sys.version); print(duckdb.__version__)'
```

**Seed: not applicable.** The shipped ETL and new audit scripts perform no random sampling or stochastic computation; no seed is set or needed. Fixed row ordering and rounding in the ETL do not guarantee byte identity across unknown DuckDB versions or changing warehouse snapshots, especially with floating-point aggregates. Do not invent a dependency pin or use a new warehouse as evidence that the original release was reproduced.

## Public audit (does not write data)

From the repository root:

```sh
python3 eda/sensitivity_loo.py
python3 eda/sensitivity_loo.py --check
```

The script only assembles marked blocks in `docs/APPLICABILITY.md`, `docs/SENSITIVITY.md`, `docs/CONCENTRATION.md`, `docs/REPRODUCE.md` and `docs/HOW-TO-CITE.md`. All prose and translations are fixed authored text; the script reads CSV values, counts and hashes and formats them. `--check` is read-only and fails if a block differs. It checks the current CSV inventory and refuses to silently treat newly available identifiers as aggregates. It does not infer advertiser observations from summaries. A successful audit reports that LOO and concentration are unavailable, not that numerical robustness passed.

The checksum block below is a snapshot: the normal assembly command refreshes it from current files, while `--check` compares against the checked-in block. Run `--check` before refreshing when checking integrity of a received release. Existing charts can separately be rebuilt with `python3 eda/make_charts.py` in an environment with Matplotlib; chart generation is not necessary to run this audit.

## Primary CSV build from `etl/`

Do **not** run the original ETL directly in this working tree to verify reproduction: it hardcodes output into `~/Projects/ads-lab-benchmark-2026/data`, also writes a draft into `meta/`, and overwrites provenance. Use the added mechanical wrapper, which changes only `OUT` and `DB` assignments in memory, leaves SQL unchanged, opens the warehouse through the original read-only connection and rejects an output inside the repository or a nonempty output directory:

```sh
# Requires the owner-held snapshot and its DuckDB environment.
# This command was not run against private data during this audit.
audit_build_dir=$(mktemp -d /tmp/ads-lab-rebuild.XXXXXX)
python3 eda/rebuild_primary.py \
  --db "$HOME/Projects/ads-corpus-data/warehouse/corpus.duckdb" \
  --output "$audit_build_dir"
```

The same invocation emits every primary CSV listed below plus provenance and the explicitly non-release brand draft. The database must have the tables/columns used in the ETL (`mcc_accounts`, `mcc_campaign_monthly`, `mcc_campaigns`, `mcc_search_terms`, `campaigns`, `search_terms`, `mcc_ads`, `mcc_campaign_month_device`). Only a matching private snapshot can supply the original rows, target snapshot, family mapping and USD conversions. The wrapper does not create or obtain that warehouse and does not install dependencies.

| Output in scratch `data/` | ETL calculation / command coverage |
| --- | --- |
| `panel_ctr_cpc_by_vertical_year.csv` | Section 1, Search account/year floor → entity/year ratios → vertical/year medians; wrapper command above |
| `panel_ctr_cpc_seasonality.csv` | Section 2, entity/calendar-month pools → vertical/month medians; same command |
| `smart_bidding_promise_gap.csv` | Section 3, `gap_2026JanMay` → campaign-ratio distribution; same command |
| `smart_bidding_promise_gap_by_vertical.csv` | Section 3, same gap table → vertical/target-kind distribution; same command |
| `wasted_spend_rate.csv` | Section 4, MCC/audit retained windows → entity shares → vertical/ALL distributions; same command |
| `panel_device_mix_search.csv` | Section 6, entity/device spend shares → vertical/device medians; same command |
| `smart_bidding_promise_gap_advertiser_level.csv` | Section 7, entity campaign medians → target-kind distribution; same command |
| `industry_meta_benchmark.csv` | **Not emitted by this ETL; no complete reproducible command is supplied in the repository.** |

After a successful private build, compare each emitted primary CSV to the audited release without changing either:

```sh
python3 - "$audit_build_dir" <<'PY'
import hashlib
import pathlib
import sys
reference = pathlib.Path("data")
rebuilt = pathlib.Path(sys.argv[1]) / "data"
failed = False
for original in sorted(reference.glob("*.csv")):
    if original.name == "industry_meta_benchmark.csv":
        print(original.name, "NOT BUILT: final compilation recipe missing")
        continue
    candidate = rebuilt / original.name
    matches = candidate.is_file() and (
        hashlib.sha256(candidate.read_bytes()).digest()
        == hashlib.sha256(original.read_bytes()).digest()
    )
    print(original.name, "MATCH" if matches else "DIFFERS / MISSING")
    failed |= not matches
raise SystemExit(int(failed))
PY
```

If files differ, inspect snapshot, SQL scope, dependencies and serialization; do not overwrite the reference CSVs to make verification pass. Even byte matches would not validate external source accuracy or advertiser independence.

## Reproduction gaps to resolve before claiming a complete rebuild

- The immutable private warehouse snapshot/hash and original Python/DuckDB environment are absent from the repository. This audit did not run the warehouse ETL; only public report assembly and wrapper safeguards were tested.
- Panel year/month/device queries have no upper date bound despite documented half-year endpoints. Audit-source waste has no year filter despite the stated combined window. Device mix has no explicit Search filter. See [APPLICABILITY.md](APPLICABILITY.md) for exact selection discrepancies; the wrapper preserves them rather than silently changing the release definition.
- FX normalization happens upstream: no fixed-rate table or historical FX transformation is implemented here. Targets' collection history and exact per-source data endpoints are not recoverable from CSVs.
- `meta/harvest_rows_raw.csv`, `meta/harvest_extension.csv` and `meta/verify_results.csv` are preparation artifacts, not a documented deterministic final merge/dedup/correction pipeline. `_provenance.json` has no `industry_meta_benchmark.csv` entry. A concatenation cannot be presented as the original build. The meta files and brand draft are not additional release CSVs for this audit.
- No advertiser-level contributions are released, so LOO ranges, largest movers, spend shares and HHI cannot be recreated publicly. The exact private contribution tables and mapping would be needed for an internal calculation; exposing real identities is not required.

## SHA-256 of audited inputs

CSV bytes are hashed without newline or encoding normalization. Dictionary, provenance and ETL hashes record the definitions examined alongside the data. Recompute with the audit script or `shasum -a 256 data/*.csv data/DICTIONARY.md data/_provenance.json etl/dataset_build.py`.

<!-- BEGIN SHA256 -->

| File | SHA-256 |
| --- | --- |
| data/industry_meta_benchmark.csv | f097ce267fc9ab65b7dff413b3823854c388032536fa65720d1906494641dbea |
| data/panel_ctr_cpc_by_vertical_year.csv | 0187d0f59819b6d3f51566f7ddd4c6921d69dc41e394a59041232f90c46d702c |
| data/panel_ctr_cpc_seasonality.csv | 04d4cc9096dca8e73eb8f3bd7a8a43084ad90587ba539b0ab290ea4a749b05bd |
| data/panel_device_mix_search.csv | 0b26fe0fa3ec3fda34009d3f0e1a31d06703482d7a4fed5ef592d7b35a1f4afa |
| data/smart_bidding_promise_gap.csv | 0348a78aeaecfd16c742eb11f39ba4211d3ddb7b255e78c5c4cced5ae7f3d90e |
| data/smart_bidding_promise_gap_advertiser_level.csv | 4f728620c1ff8e16063e77ecf968031cc304d0537b461f659c23b8ce06e40952 |
| data/smart_bidding_promise_gap_by_vertical.csv | a413a39bf3a910e682e2317c0b81b126412b08fba4be9e7802438d5d636c98ac |
| data/wasted_spend_rate.csv | 523907797b3a066a6d7b43f07c81fc92d98cfe6f3c97091df03b6441ee04ef68 |
| data/DICTIONARY.md | c65934df672190f82e4c2abc1de829ffaa703ea5ccc048c6eb7cd2c3dbbf0455 |
| data/_provenance.json | d4db5c9951ff90cab43434d346e447cae3ead618bdc679f55e01c55d36d9244d |
| etl/dataset_build.py | 4c7e7c4f33c1c8abdf80d39388859973d0c2c2eba24b945645d0e683ef764295 |

<!-- END SHA256 -->

Note (2026-09-21): the `etl/dataset_build.py` hash above is for the public copy in which private pseudonymous account codes were replaced by an empty `AUDIT_FAMILY` placeholder; aggregation logic is unchanged and CSV hashes are unaffected.
