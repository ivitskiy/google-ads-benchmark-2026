#!/usr/bin/env python3
"""Mechanically assemble the public-CSV audit tables; never infer microdata.

Run without dependencies: python3 eda/sensitivity_loo.py [--check]
Narrative and translated sentences are authored templates, not generated text.
Only marked blocks in docs/ are replaced. --check is read-only.
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
KEYS = {
    "industry_meta_benchmark.csv": ("publisher", "title", "year", "metric", "vertical"),
    "panel_ctr_cpc_by_vertical_year.csv": ("vertical", "year"),
    "panel_ctr_cpc_seasonality.csv": ("vertical", "cal_month"),
    "panel_device_mix_search.csv": ("vertical", "device"),
    "smart_bidding_promise_gap.csv": ("period", "target_kind"),
    "smart_bidding_promise_gap_advertiser_level.csv": ("period", "target_kind"),
    "smart_bidding_promise_gap_by_vertical.csv": ("period", "vertical", "target_kind"),
    "wasted_spend_rate.csv": ("vertical",),
}
METRICS = {
    "wasted_spend_rate.csv": ("tracked_waste_share_pct_median",),
    "smart_bidding_promise_gap.csv": ("miss_ratio_median",),
    "smart_bidding_promise_gap_advertiser_level.csv": ("entity_miss_ratio_median",),
    "smart_bidding_promise_gap_by_vertical.csv": ("miss_ratio_median",),
    "panel_ctr_cpc_by_vertical_year.csv": ("ctr_pct_median", "cpc_usd_median"),
    "panel_ctr_cpc_seasonality.csv": ("ctr_pct_median", "cpc_usd_median"),
}
ID_COLUMNS = {"advertiser_id", "entity", "entity_id", "acc_code", "account_id", "family", "cid"}
NA = "not computable"


def table(headers, rows):
    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ")
    return "\n".join(
        "| " + " | ".join(map(cell, row)) + " |"
        for row in [headers, ["---"] * len(headers), *rows]
    )


def read_data():
    paths = sorted(DATA.glob("*.csv"))
    if {p.name for p in paths} != set(KEYS):
        raise ValueError("CSV inventory changed: review file coverage before updating reports")
    result = {}
    for path in paths:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = set(reader.fieldnames or ())
            if fields & ID_COLUMNS:
                raise ValueError(f"{path.name}: identifiers now present; implement and review actual LOO before reporting")
            required = set(KEYS[path.name]) | set(METRICS.get(path.name, ()))
            if not required <= fields:
                raise ValueError(f"{path.name}: missing columns {required - fields}")
            rows = list(reader)
        if not rows:
            raise ValueError(f"{path.name}: empty input")
        result[path.name] = rows
    return result


def row_key(name, row):
    return " / ".join(row[k] for k in KEYS[name])


def sample(row):
    if "n_advertisers_total_window" in row:
        return f"window {row['n_advertisers_total_window']}; cell withheld (ETL ≥5)"
    return row.get("n_advertisers", "not recorded")


def sensitivity(data):
    sections, count = [], 0
    for name, metrics in METRICS.items():
        rows = []
        for row in data[name]:
            for metric in metrics:
                unit = " %" if "pct" in metric else " USD" if "usd" in metric else " ratio"
                rows.append([row_key(name, row), metric, sample(row), row[metric] + unit,
                             NA, NA, NA, "не вычислимо / not assessable"])
        count += len(rows)
        sections.append(f"### `{name}`\n\n" + table(
            ["Cell", "Metric", "Advertisers", "Full (published)", "LOO min", "LOO max",
             "Largest mover / relative shift", "Verdict"], rows))
    return (f"Audited metric/cell combinations: **{count}**. Stable: **0 established**; "
            f"sensitive: **0 established**; not assessable: **{count}**.\n\n" + "\n\n".join(sections))


def concentration(data):
    overview = []
    sections = []
    for name, rows in data.items():
        overview.append([f"`{name}`", len(rows), "absent", "absent", NA, NA, NA, NA, "unknown"])
        if name == "industry_meta_benchmark.csv":
            continue
        details = []
        for row in rows:
            note = "no advertiser spend breakdown"
            if name == "wasted_spend_rate.csv" and row["vertical"] != "ALL":
                n = row["n_advertisers"]
                if n.isdigit() and int(n) >= 10:
                    note = ("ETL-conditional top-1 ≤40%; not independently verified"
                            if row["tracked_waste_share_pct_pooled"] else
                            "ETL-conditional top-1 >40%; >50% unresolved")
            details.append([row_key(name, row), NA, NA, NA, NA, "unknown", note])
        sections.append(f"### `{name}`\n\n" + table(
            ["Cell", "Top-1", "Top-3", "Top-5", "HHI", "Dominance >50%", "Evidence / limit"], details))
    return table(["File", "Rows", "Advertiser ID", "Advertiser spend", "Top-1", "Top-3",
                  "Top-5", "HHI", "Dominance >50%"], overview) + "\n\n" + "\n\n".join(sections)


def coverage(data):
    rows = []
    for name, records in data.items():
        verticals = sorted({r["vertical"] for r in records if "vertical" in r})
        rows.append([f"`{name}`", len(records), ", ".join(verticals) if name != "industry_meta_benchmark.csv"
                     else "source-specific; see CSV", "absent"])
    output = table(["File", "Published rows", "Published verticals", "Advertiser ID"], rows)
    for name, axis, universe in (
        ("panel_ctr_cpc_by_vertical_year.csv", "year", range(2021, 2027)),
        ("panel_ctr_cpc_seasonality.csv", "cal_month", range(1, 13)),
    ):
        details = []
        for vertical in sorted({r["vertical"] for r in data[name]}):
            subset = [r for r in data[name] if r["vertical"] == vertical]
            present = {int(r[axis]) for r in subset}
            counts = {r["n_advertisers_total_window"] for r in subset}
            if len(counts) != 1:
                raise ValueError(f"Inconsistent window count: {name}, {vertical}")
            details.append([vertical, next(iter(counts)), ", ".join(map(str, sorted(present))),
                            ", ".join(map(str, sorted(set(universe) - present))) or "none"])
        output += f"\n\n### `{name}` coverage\n\n" + table(
            ["Vertical", "Advertisers in whole window", f"Published {axis}", f"Absent {axis}"], details)
    for name in ("wasted_spend_rate.csv", "smart_bidding_promise_gap.csv",
                 "smart_bidding_promise_gap_advertiser_level.csv", "smart_bidding_promise_gap_by_vertical.csv",
                 "panel_device_mix_search.csv"):
        output += f"\n\n### `{name}` sample counts\n\n" + table(
            ["Cell", "Reported advertiser entities", "Count scope"],
            [[row_key(name, r), r.get("n_advertisers", r.get("n_advertisers_total_window")),
              "whole vertical/window; device cell ≥7 per ETL" if "device" in r else "cell; binned where shown"]
             for r in data[name]])
    tree = ast.parse((ROOT / "etl/dataset_build.py").read_text())
    taxonomy = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in {"MCC_VERT", "AUD_VERT"}
                                              for t in node.targets):
            taxonomy.update(ast.literal_eval(node.value).values())
    taxonomy.discard("EXCLUDE")
    missing = []
    for name, records in data.items():
        if name == "industry_meta_benchmark.csv" or "vertical" not in records[0]:
            continue
        absent = taxonomy - {r["vertical"] for r in records}
        missing.append([f"`{name}`", ", ".join(sorted(absent)) or "none"])
    output += "\n\n### Mapped classes with no published vertical cell\n\n" + table(
        ["File", "Absent coarse classes (not evidence of zero raw accounts)"], missing)
    meta = data["industry_meta_benchmark.csv"]
    output += "\n\n### Compilation coverage as recorded\n\n" + table(["Field", "Values"], [
        ["year labels", ", ".join(sorted({r["year"] for r in meta}))],
        ["region labels", "; ".join(sorted({r["region"] for r in meta}))],
        ["publisher labels (not independent samples)", len({r["publisher"] for r in meta})],
        ["verified=true rows (stored flag, not a fresh verification)", sum(r["verified"].lower() == "true" for r in meta)],
    ])
    return output


def checksums():
    paths = [*sorted(DATA.glob("*.csv")), DATA / "DICTIONARY.md", DATA / "_provenance.json",
             ROOT / "etl/dataset_build.py"]
    return table(["File", "SHA-256"], [[str(p.relative_to(ROOT)), hashlib.sha256(p.read_bytes()).hexdigest()]
                                        for p in paths])


def citation_examples(data):
    waste = next(r for r in data["wasted_spend_rate.csv"] if r["vertical"] == "ALL")
    campaign = next(r for r in data["smart_bidding_promise_gap.csv"] if r["target_kind"] == "tCPA")
    entity = next(r for r in data["smart_bidding_promise_gap_advertiser_level.csv"] if r["target_kind"] == "tCPA")
    w, n, pooled = (waste[k] for k in ("tracked_waste_share_pct_median", "n_advertisers", "tracked_waste_share_pct_pooled"))
    c, cn, an, e = campaign["miss_ratio_median"], campaign["n_campaigns"], campaign["n_advertisers"], entity["entity_miss_ratio_median"]
    if an != entity["n_advertisers"] or cn != entity["n_campaigns"]:
        raise ValueError("Campaign/advertiser citation samples differ")
    # These are fixed, model-authored translations with CSV values substituted mechanically.
    return {
        "EN": f"""1. In the release's stated 2023–2025 waste window, the median tracked zero-attributed-conversion spend share was {w}% across {n} advertiser entities (pooled share {pooled}%) in a convenience sample with business country not recorded; the audit-source dates are not independently verifiable from the CSV ([Ivitskiy, 2026](#reference)).
2. For January–May 2026, the median achieved CPA / target CPA ratio was {c} across {cn} eligible campaigns from {an} advertiser entities, relative to a July 2026 target snapshot; this convenience sample does not isolate an algorithm effect ([Ivitskiy, 2026](#reference)).
3. For January–May 2026, the median of advertiser campaign-median tCPA ratios was {e} across {an} advertiser entities in the same eligible sample, relative to a July 2026 target snapshot; business country is not recorded and advertiser LOO sensitivity is unavailable ([Ivitskiy, 2026](#reference)).""",
        "UK": f"""1. У заявленому в релізі вікні waste за 2023–2025 роки медіанна частка витрат на видимі пошукові запити без атрибутованих конверсій становила {w}% для {n} сутностей рекламодавців (відношення сум — {pooled}%) у невипадковій вибірці, де країну бізнесу не записано; дати аудиторської частини неможливо незалежно перевірити за CSV ([Ivitskiy, 2026](#reference)).
2. За січень–травень 2026 року медіана відношення фактичної CPA до цільової CPA становила {c} для {cn} відібраних кампаній від {an} сутностей рекламодавців відносно знімка цілей за липень 2026 року; ця невипадкова вибірка не дає змоги відокремити ефект алгоритму ([Ivitskiy, 2026](#reference)).
3. За січень–травень 2026 року медіана індивідуальних медіан кампаній за відношенням tCPA становила {e} для {an} сутностей рекламодавців у тій самій відібраній вибірці відносно знімка цілей за липень 2026 року; країну бізнесу не записано, а чутливість до виключення одного рекламодавця не визначено ([Ivitskiy, 2026](#reference)).""",
        "RU": f"""1. В заявленном в релизе окне waste за 2023–2025 годы медианная доля расходов на видимые поисковые запросы без атрибутированных конверсий составила {w}% для {n} сущностей рекламодателей (отношение сумм — {pooled}%) в неслучайной выборке, где страна бизнеса не записана; даты аудиторской части нельзя независимо проверить по CSV ([Ivitskiy, 2026](#reference)).
2. За январь–май 2026 года медиана отношения фактической CPA к целевой CPA составила {c} для {cn} отобранных кампаний от {an} сущностей рекламодателей относительно снимка целей за июль 2026 года; эта неслучайная выборка не позволяет выделить эффект алгоритма ([Ivitskiy, 2026](#reference)).
3. За январь–май 2026 года медиана индивидуальных медиан кампаний по отношению tCPA составила {e} для {an} сущностей рекламодателей в той же отобранной выборке относительно снимка целей за июль 2026 года; страна бизнеса не записана, а чувствительность к исключению одного рекламодателя не определена ([Ivitskiy, 2026](#reference)).""",
    }


def replace_block(path, label, content, check):
    start, end = f"<!-- BEGIN {label} -->", f"<!-- END {label} -->"
    source = path.read_text(encoding="utf-8")
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError(f"Missing or duplicate markers {label}: {path}")
    before, tail = source.split(start)
    _, after = tail.split(end)
    updated = before + start + "\n\n" + content + "\n\n" + end + after
    if check and updated != source:
        raise ValueError(f"Stale generated block {label}: {path.relative_to(ROOT)}")
    if not check and updated != source:
        path.write_text(updated, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify marked tables without writing")
    args = parser.parse_args()
    data = read_data()
    blocks = [("SENSITIVITY.md", "SENSITIVITY", sensitivity(data)),
              ("CONCENTRATION.md", "CONCENTRATION", concentration(data)),
              ("APPLICABILITY.md", "COVERAGE", coverage(data)),
              ("REPRODUCE.md", "SHA256", checksums())]
    blocks.extend(("HOW-TO-CITE.md", "EXAMPLES_" + lang, text)
                  for lang, text in citation_examples(data).items())
    for filename, label, content in blocks:
        replace_block(ROOT / "docs" / filename, label, content, args.check)
    print(f"{'Checked' if args.check else 'Updated'} audit blocks for {len(data)} CSVs. "
          "LOO and advertiser spend concentration are NOT COMPUTABLE: advertiser IDs/microdata absent.")


if __name__ == "__main__":
    main()
