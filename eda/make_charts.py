"""Regenerate the ten charts used in the benchmark EDA notebook.

Run from the repository root with:
    python eda/make_charts.py

Pandas is used when available. A standard-library CSV fallback keeps the chart
build reproducible in restricted environments where pandas cannot be installed.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    import pandas as pd
except ImportError:  # pragma: no cover - only used in restricted environments
    pd = None


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
CHART_DIR = Path(__file__).resolve().parent / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

NUMERIC_COLUMNS = {
    "year",
    "cal_month",
    "n_advertisers",
    "n_advertisers_total_window",
    "n_campaigns",
    "cost_usd_covered",
    "miss_ratio_median",
    "miss_ratio_q1",
    "miss_ratio_q3",
    "pct_missing_by_20",
    "pct_hitting_target",
    "tracked_waste_share_pct_median",
    "tracked_waste_share_pct_q1",
    "tracked_waste_share_pct_q3",
    "tracked_waste_share_pct_pooled",
    "ctr_pct_median",
    "ctr_pct_q1",
    "ctr_pct_q3",
    "cpc_usd_median",
    "cpc_usd_q1",
    "cpc_usd_q3",
    "cost_share_pct_median",
}


def load_records(filename: str) -> list[dict]:
    """Read a dataset with pandas, with a CSV fallback for restricted hosts."""
    path = DATA_DIR / filename
    if pd is not None:
        return pd.read_csv(path).to_dict("records")
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for key, value in row.items():
            if key in NUMERIC_COLUMNS and value != "":
                row[key] = float(value)
    return rows


def is_missing(value) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def num(value) -> float | None:
    if is_missing(value):
        return None
    return float(value)


def rows_where(rows: list[dict], **conditions) -> list[dict]:
    def equal(left, right) -> bool:
        if isinstance(left, (int, float)) and isinstance(right, (int, float)):
            return float(left) == float(right)
        return str(left) == str(right)

    return [
        row
        for row in rows
        if all(equal(row[key], value) for key, value in conditions.items())
    ]


def label_vertical(value: str) -> str:
    return value.replace("-", " ").title()


def label_period(period: str) -> str:
    if period == "2026JanMay":
        return "2026 Jan-May"
    return str(period)


def error_bounds(rows: list[dict], med_key: str, q1_key: str, q3_key: str) -> tuple[list[float], list[float]]:
    """Return lower/upper error lengths; zeros when quartiles are withheld."""
    lower: list[float] = []
    upper: list[float] = []
    for row in rows:
        med = float(row[med_key])
        q1 = num(row.get(q1_key))
        q3 = num(row.get(q3_key))
        if q1 is None or q3 is None:
            lower.append(0.0)
            upper.append(0.0)
        else:
            lower.append(med - q1)
            upper.append(q3 - med)
    return lower, upper


def finish(
    fig,
    ax,
    filename: str,
    ylabel: str | None = None,
    grid_axis: str = "y",
) -> None:
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis=grid_axis, alpha=0.2)
    fig.tight_layout()
    fig.savefig(CHART_DIR / filename, dpi=160, bbox_inches="tight")
    plt.close(fig)


def chart_01_promise_gap_distribution(rows: list[dict]) -> None:
    labels = [f"{label_period(r['period'])} {r['target_kind']}" for r in rows]
    med = [r["miss_ratio_median"] for r in rows]
    lower, upper = error_bounds(rows, "miss_ratio_median", "miss_ratio_q1", "miss_ratio_q3")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.errorbar(labels, med, yerr=[lower, upper], fmt="o", capsize=5)
    ax.axhline(1.0, linestyle="--", linewidth=1, label="Target")
    ax.set_title("Smart Bidding miss ratio: median and interquartile range")
    ax.legend(frameon=False)
    ax.tick_params(axis="x", rotation=15)
    finish(fig, ax, "01_promise_gap_distribution.png", "Miss ratio, above 1 is worse")


def chart_02_target_hit_rate(rows: list[dict]) -> None:
    labels = [f"{label_period(r['period'])} {r['target_kind']}" for r in rows]
    values = [r["pct_hitting_target"] for r in rows]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = ax.bar(labels, values)
    ax.bar_label(bars, fmt="%.1f%%", padding=3)
    ax.axhline(50, linestyle="--", linewidth=1, label="Half of campaigns")
    ax.set_ylim(0, 75)
    ax.set_title("Share of campaigns at or better than target")
    ax.legend(frameon=False)
    ax.tick_params(axis="x", rotation=15)
    finish(fig, ax, "02_target_hit_rate.png", "Campaigns (%)")


def chart_03_ecommerce_gap(rows: list[dict], vertical_rows: list[dict]) -> None:
    overall = rows_where(rows, period="2026JanMay")
    ecommerce = rows_where(vertical_rows, period="2026JanMay", vertical="ecommerce")
    kinds = ["tCPA", "tROAS"]
    overall_values = [next(r["pct_missing_by_20"] for r in overall if r["target_kind"] == k) for k in kinds]
    ecommerce_values = [next(r["pct_missing_by_20"] for r in ecommerce if r["target_kind"] == k) for k in kinds]
    x = list(range(len(kinds)))
    width = 0.36
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    bars1 = ax.bar([v - width / 2 for v in x], overall_values, width, label="All eligible")
    bars2 = ax.bar([v + width / 2 for v in x], ecommerce_values, width, label="Ecommerce")
    ax.bar_label(bars1, fmt="%.1f%%", padding=3)
    ax.bar_label(bars2, fmt="%.1f%%", padding=3)
    ax.set_xticks(x, kinds)
    ax.set_ylim(0, 45)
    ax.set_title("Jan to May 2026 campaigns missing target by more than 20%")
    ax.legend(frameon=False)
    finish(fig, ax, "03_ecommerce_promise_gap.png", "Campaigns (%)")


def chart_04_waste_median_vs_pooled(rows: list[dict]) -> None:
    verticals = [r for r in rows if r["vertical"] != "ALL"]
    verticals.sort(key=lambda r: r["tracked_waste_share_pct_median"])
    labels = [label_vertical(r["vertical"]) for r in verticals]
    medians = [r["tracked_waste_share_pct_median"] for r in verticals]
    pooled = [num(r["tracked_waste_share_pct_pooled"]) for r in verticals]
    y = list(range(len(labels)))
    height = 0.36
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    ax.barh([v + height / 2 for v in y], medians, height, label="Advertiser median")
    pooled_y = [v - height / 2 for v, p in zip(y, pooled) if p is not None]
    pooled_vals = [p for p in pooled if p is not None]
    if pooled_vals:
        ax.barh(pooled_y, pooled_vals, height, label="Spend-weighted pooled (n >= 10)")
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 100)
    ax.set_title("Tracked waste of visible search spend by aggregation")
    ax.set_xlabel("Tracked waste share of visible spend (%)")
    ax.legend(frameon=False)
    finish(fig, ax, "04_waste_median_vs_pooled.png", None, grid_axis="x")


def chart_05_waste_distribution(rows: list[dict]) -> None:
    ordered = sorted(rows, key=lambda r: r["tracked_waste_share_pct_median"])
    labels = ["All advertisers" if r["vertical"] == "ALL" else label_vertical(r["vertical"]) for r in ordered]
    med = [r["tracked_waste_share_pct_median"] for r in ordered]
    lower, upper = error_bounds(
        ordered,
        "tracked_waste_share_pct_median",
        "tracked_waste_share_pct_q1",
        "tracked_waste_share_pct_q3",
    )
    y = list(range(len(labels)))
    fig, ax = plt.subplots(figsize=(8.5, 5.8))
    ax.errorbar(med, y, xerr=[lower, upper], fmt="o", capsize=4)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 100)
    ax.set_title("Advertiser tracked-waste median and interquartile range")
    ax.set_xlabel("Tracked waste share of visible spend (%)")
    finish(fig, ax, "05_waste_distribution.png", None, grid_axis="x")


def chart_06_ctr_vertical_2026(rows: list[dict]) -> None:
    subset = rows_where(rows, year=2026)
    subset.sort(key=lambda r: r["ctr_pct_median"])
    labels = [label_vertical(r["vertical"]) for r in subset]
    med = [r["ctr_pct_median"] for r in subset]
    lower, upper = error_bounds(subset, "ctr_pct_median", "ctr_pct_q1", "ctr_pct_q3")
    y = list(range(len(labels)))
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.errorbar(med, y, xerr=[lower, upper], fmt="o", capsize=4)
    ax.set_yticks(y, labels)
    ax.set_xlim(left=0)
    ax.set_title("2026 H1 search CTR by vertical")
    ax.set_xlabel("CTR (%)")
    finish(fig, ax, "06_ctr_vertical_2026.png", None, grid_axis="x")


def chart_07_cpc_vertical_2026(rows: list[dict]) -> None:
    subset = rows_where(rows, year=2026)
    subset.sort(key=lambda r: r["cpc_usd_median"])
    labels = [label_vertical(r["vertical"]) for r in subset]
    med = [r["cpc_usd_median"] for r in subset]
    lower, upper = error_bounds(subset, "cpc_usd_median", "cpc_usd_q1", "cpc_usd_q3")
    y = list(range(len(labels)))
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.errorbar(med, y, xerr=[lower, upper], fmt="o", capsize=4)
    ax.set_yticks(y, labels)
    ax.set_xlim(left=0)
    ax.set_title("2026 H1 search CPC by vertical")
    ax.set_xlabel("CPC (USD)")
    finish(fig, ax, "07_cpc_vertical_2026.png", None, grid_axis="x")


def chart_08_ecommerce_ctr_trend(rows: list[dict]) -> None:
    subset = rows_where(rows, vertical="ecommerce")
    subset.sort(key=lambda r: r["year"])
    labels = ["2026 H1" if int(r["year"]) == 2026 else str(int(r["year"])) for r in subset]
    values = [r["ctr_pct_median"] for r in subset]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot(labels, values, marker="o")
    ax.set_ylim(bottom=0)
    ax.set_title("Ecommerce median search CTR by year")
    finish(fig, ax, "08_ecommerce_ctr_trend.png", "CTR (%)")


def chart_09_ecommerce_seasonality(rows: list[dict]) -> None:
    subset = rows_where(rows, vertical="ecommerce")
    subset.sort(key=lambda r: r["cal_month"])
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    values = [r["ctr_pct_median"] for r in subset]
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.plot(month_names, values, marker="o")
    ax.set_ylim(bottom=0)
    ax.set_title("Ecommerce search CTR seasonality, pooled 2022 to 2026 H1")
    finish(fig, ax, "09_ecommerce_seasonality.png", "Median CTR (%)")


def chart_10_device_mix(rows: list[dict]) -> None:
    verticals = sorted({r["vertical"] for r in rows})
    devices = ["MOBILE", "DESKTOP", "TABLET"]
    values = {
        device: [
            next(
                (r["cost_share_pct_median"] for r in rows if r["vertical"] == v and r["device"] == device),
                0,
            )
            for v in verticals
        ]
        for device in devices
    }
    labels = [label_vertical(v) for v in verticals]
    bottom = [0.0] * len(verticals)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    for device in devices:
        ax.bar(labels, values[device], bottom=bottom, label=device.title())
        bottom = [a + b for a, b in zip(bottom, values[device])]
    ax.set_ylim(0, 105)
    ax.set_title("Median search spend share by device, 2024 to 2026 H1")
    ax.legend(frameon=False, ncol=3)
    ax.tick_params(axis="x", rotation=25)
    finish(fig, ax, "10_device_mix.png", "Median spend share (%)")


def main() -> None:
    promise = load_records("smart_bidding_promise_gap.csv")
    promise_vertical = load_records("smart_bidding_promise_gap_by_vertical.csv")
    waste = load_records("wasted_spend_rate.csv")
    annual = load_records("panel_ctr_cpc_by_vertical_year.csv")
    seasonality = load_records("panel_ctr_cpc_seasonality.csv")
    device = load_records("panel_device_mix_search.csv")

    chart_01_promise_gap_distribution(promise)
    chart_02_target_hit_rate(promise)
    chart_03_ecommerce_gap(promise, promise_vertical)
    chart_04_waste_median_vs_pooled(waste)
    chart_05_waste_distribution(waste)
    chart_06_ctr_vertical_2026(annual)
    chart_07_cpc_vertical_2026(annual)
    chart_08_ecommerce_ctr_trend(annual)
    chart_09_ecommerce_seasonality(seasonality)
    chart_10_device_mix(device)
    print(f"Wrote 10 charts to {CHART_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
