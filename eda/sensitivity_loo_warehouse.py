#!/usr/bin/env python3
"""sensitivity_loo_warehouse.py — leave-one-advertiser-out (LOO) on the private warehouse.

Recomputes the key published numbers of the dataset directly from the owner's
warehouse (`corpus.duckdb`) using the SAME selection rules as etl/dataset_build.py
(family collapse, k=5, vertical floors, windows, tracked-terms waste, miss_ratio),
then deletes one advertiser entity at a time (all of its accounts, campaigns and
search terms) and reports min / max / maximum relative shift / largest mover /
verdict per cell, plus spend concentration (top-1 share, HHI, >50% = dominated).

Run:
    python3 eda/sensitivity_loo_warehouse.py            # rewrite the WAREHOUSE block in docs/SENSITIVITY.md
    python3 eda/sensitivity_loo_warehouse.py --check    # recompute and compare, write nothing
    python3 eda/sensitivity_loo_warehouse.py --reveal   # print pseudonym -> entity map to stdout ONLY (owner use)

Requires the `duckdb` Python package and the private warehouse. Nothing that
identifies an advertiser is ever written to disk: the document receives
pseudonyms (A01, A02, ...) and aggregates only. Pseudonyms are deterministic
(sha256 order of the entity key), so the same advertiser keeps the same label
across tables and across runs on the same warehouse.

Verdict rule (docs/SENSITIVITY.md, "Specified calculation"): with full estimate T
and each retained estimate T_minus_i, movement = max|T_minus_i - T| / |T|.
Stable: < 10 %. Sensitive: >= 10 %. "Flips conclusion": any deletion moves the
estimate to the other side of the stated reference (1.0 for miss ratios, 50 % for
hit shares, the whole-sample median for vertical waste shares, the WordStream /
LocaliQ US-search market value for panel CTR/CPC).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import math
import os
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DOC = ROOT / "docs" / "SENSITIVITY.md"
DEFAULT_DB = Path("~/Projects/ads-corpus-data/warehouse/corpus.duckdb").expanduser()
MARK_START, MARK_END = "<!-- BEGIN SENSITIVITY-WAREHOUSE -->", "<!-- END SENSITIVITY-WAREHOUSE -->"

K = 5                 # k-anonymity floor (ETL)
VERT_FLOOR = 7        # vertical rows floor (ETL)
QUARTILE_FLOOR = 15   # quartile / LOO min-max disclosure floor (ETL)
SENSITIVE = 0.10      # relative movement threshold
DOMINANT = 0.50       # top-1 spend share > 50 % = single-advertiser-dominated (CONCENTRATION.md)
WASTE_WINDOWS = ("2023", "2024", "2025")
GAP_WINDOW = ("2026-01-01", "2026-05-31")
PANEL_START = "2021-01-01"
PANEL_YEARS = (2025, 2026)

# Public vertical taxonomy — copied verbatim from etl/dataset_build.py.
MCC_VERT = {
    "ecommerce": "ecommerce", "home-services": "home-services", "b2b": "b2b-industrial",
    "auto": "automotive", "medical": "healthcare", "dental": "dental",
    "edtech": "education", "leisure": "travel-leisure", "food": "food-beverage",
    "finance": "finance", "info-marketing": "info-products", "printing": "local-services",
    "services": "local-services", "beauty": "beauty-wellness", "quiz": "quiz-funnels",
    "hosting": "saas-utilities", "saas": "saas-utilities", "gaming": "digital-goods",
    "visa": "local-services", "nonprofit": "nonprofit", "mixed": "EXCLUDE",
    "arb": "EXCLUDE", "own": "EXCLUDE", "test": "EXCLUDE", "unknown": "EXCLUDE",
}
# Market reference (industry_meta_benchmark.csv): WordStream/LocaliQ, US, search.
MARKET_VERTICAL = {
    "ecommerce": "Shopping, Collectibles & Gifts",
    "b2b-industrial": "Industrial & Commercial",
    "home-services": "Home & Home Improvement",
    "healthcare": "Physicians & Surgeons",
}


# ── warehouse access ─────────────────────────────────────────────────────────
def connect(db: Path):
    try:
        import duckdb
    except ImportError:
        sys.exit("duckdb is not installed for this interpreter. Use the owner's ETL environment "
                 "(e.g. ~/Projects/ads-corpus-data/.venv/bin/python) or `pip install duckdb`.")
    if not db.is_file():
        sys.exit(f"warehouse not found: {db}")
    con = duckdb.connect(str(db), read_only=True)
    tables = {r[0] for r in con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='main'").fetchall()}
    needed = {"mcc_accounts", "mcc_campaigns", "mcc_campaign_monthly", "mcc_search_terms",
              "search_terms", "campaigns"}
    if not needed <= tables:
        sys.exit(f"warehouse schema does not match the ETL; missing tables: {sorted(needed - tables)}")
    return con, duckdb.__version__


# Family dedup for audited accounts: pseudonymous codes that belong to one advertiser
# collapse into one entity before any threshold is counted. The code->family mapping is
# private and is not shipped; this public copy carries an empty placeholder.
AUDIT_FAMILY = {}  # {"<account code>": "<family id>"}


def build_entities(con):
    """Temp tables exactly as in the ETL: mcc_accs (public vertical, family entity) and aud_accounts."""
    con.execute("CREATE TEMP TABLE vmap_mcc (v VARCHAR, pub VARCHAR)")
    con.executemany("INSERT INTO vmap_mcc VALUES (?,?)", list(MCC_VERT.items()))
    con.execute("CREATE TEMP TABLE aud_family (code VARCHAR, fam VARCHAR)")
    if AUDIT_FAMILY:
        con.executemany("INSERT INTO aud_family VALUES (?,?)", list(AUDIT_FAMILY.items()))
    con.execute("""
    CREATE TEMP TABLE aud_accounts AS
    SELECT DISTINCT acc_code,
           CASE regexp_extract(acc_code, '^([A-Z]+)-', 1)
             WHEN 'QR' THEN 'saas-utilities' WHEN 'TRK' THEN 'saas-utilities'
             WHEN 'PDF' THEN 'saas-utilities' WHEN 'UTIL' THEN 'saas-utilities'
             WHEN 'DOC' THEN 'saas-utilities' WHEN 'QUIZ' THEN 'quiz-funnels'
             WHEN 'EDU' THEN 'education' WHEN 'DENT' THEN 'dental'
             WHEN 'VISA' THEN 'local-services' ELSE 'EXCLUDE' END AS pub_vertical,
           coalesce((SELECT fam FROM aud_family f WHERE f.code = acc_code), acc_code) AS entity
    FROM campaigns""")
    con.execute("""
    CREATE TEMP TABLE mcc_accs AS
    SELECT a.acc_code, m.pub AS pub_vertical,
           coalesce(nullif(a.family,''), a.acc_code) AS entity
    FROM mcc_accounts a JOIN vmap_mcc m ON m.v = a.vertical
    WHERE m.pub != 'EXCLUDE' AND a.spend_usd_alltime > 0""")


def fetch_waste(con):
    """Per entity: tracked terms spend and zero-conversion spend (both sources, windows 2023-2025)."""
    rows = con.execute(f"""
    WITH mcc AS (
      SELECT x.pub_vertical, x.entity, s.data_window,
             sum(s.cost_usd) AS cost_all,
             sum(CASE WHEN coalesce(s.conversions,0) = 0 THEN s.cost_usd ELSE 0 END) AS cost_zeroconv
      FROM mcc_search_terms s JOIN mcc_accs x USING (acc_code)
      WHERE s.data_window IN {WASTE_WINDOWS}
      GROUP BY 1,2,3 HAVING sum(s.cost_usd) >= 500
    ), aud AS (
      SELECT a.pub_vertical, a.entity, s.data_window,
             sum(s.cost_usd) AS cost_all,
             sum(CASE WHEN coalesce(s.conversions,0) = 0 THEN s.cost_usd ELSE 0 END) AS cost_zeroconv
      FROM search_terms s JOIN aud_accounts a USING (acc_code)
      WHERE a.pub_vertical != 'EXCLUDE'
      GROUP BY 1,2,3 HAVING sum(s.cost_usd) >= 500
    ), w AS (SELECT * FROM mcc UNION ALL SELECT * FROM aud)
    SELECT pub_vertical, entity, sum(cost_all) AS cost_all, sum(cost_zeroconv) AS cz
    FROM w GROUP BY 1,2""").fetchall()
    return [{"vertical": v, "entity": e, "cost": c, "cz": z} for v, e, c, z in rows]


def fetch_gap(con):
    """Per campaign: miss_ratio for tCPA / tROAS campaigns with >=5 conversions in the window."""
    d1, d2 = GAP_WINDOW
    rows = con.execute(f"""
    WITH perf AS (
      SELECT m.acc_code, m.campaign_id, sum(m.cost) AS cost, sum(m.cost_usd) AS cost_usd,
             sum(m.conversions) AS conv, sum(m.conv_value) AS conv_value
      FROM mcc_campaign_monthly m
      WHERE m.month BETWEEN DATE '{d1}' AND DATE '{d2}'
      GROUP BY 1,2 HAVING sum(m.conversions) >= 5 AND sum(m.cost) > 0
    )
    SELECT x.pub_vertical, x.entity,
           CASE WHEN c.target_cpa IS NOT NULL THEN 'tCPA' ELSE 'tROAS' END AS target_kind,
           CASE WHEN c.target_cpa IS NOT NULL
                THEN (p.cost/p.conv)/c.target_cpa
                ELSE c.target_roas/(p.conv_value/p.cost) END AS miss_ratio,
           p.cost_usd
    FROM perf p
    JOIN mcc_campaigns c ON c.acc_code = p.acc_code AND c.campaign_id = p.campaign_id
    JOIN mcc_accs x ON x.acc_code = p.acc_code
    WHERE (c.target_cpa IS NOT NULL AND c.target_cpa > 0)
       OR (c.target_roas IS NOT NULL AND c.target_roas > 0)""").fetchall()
    out = [{"vertical": v, "entity": e, "kind": k, "ratio": r, "cost": c} for v, e, k, r, c in rows]
    bad = [r for r in out if r["ratio"] is None or not math.isfinite(r["ratio"])]
    if bad:
        sys.exit(f"{len(bad)} campaigns with undefined miss_ratio; refusing to proceed")
    return out


def fetch_panel(con, cap: str):
    """Per entity-year: search CTR %, CPC USD, spend. Cap bounds the last month (2026 = H1 in v1.0)."""
    rows = con.execute(f"""
    WITH base AS (
      SELECT x.pub_vertical, x.entity, m.acc_code, year(m.month) AS yr,
             sum(m.cost_usd) AS cost_usd, sum(m.clicks) AS clicks, sum(m.impressions) AS impr
      FROM mcc_campaign_monthly m JOIN mcc_accs x USING (acc_code)
      WHERE m.campaign_type = 'SEARCH' AND m.month >= DATE '{PANEL_START}' AND m.month <= DATE '{cap}'
      GROUP BY 1,2,3,4 HAVING sum(m.impressions) >= 1000
    )
    SELECT pub_vertical, entity, yr,
           100.0*sum(clicks)/sum(impr) AS ctr_pct, sum(cost_usd)/sum(clicks) AS cpc_usd,
           sum(cost_usd) AS cost_usd
    FROM base GROUP BY 1,2,3 HAVING sum(clicks) >= 100""").fetchall()
    return [{"vertical": v, "entity": e, "year": int(y), "ctr": ctr, "cpc": cpc, "cost": c}
            for v, e, y, ctr, cpc, c in rows if int(y) in PANEL_YEARS]


# ── estimators and LOO engine ────────────────────────────────────────────────
def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def pct(xs, pred):
    xs = [x for x in xs if x is not None]
    return 100.0 * sum(1 for x in xs if pred(x)) / len(xs) if xs else None


def pooled(rows):
    tot = sum(r["cost"] for r in rows)
    return 100.0 * sum(r["cz"] for r in rows) / tot if tot > 0 else None


def entity_medians(rows, value):
    per = {}
    for r in rows:
        per.setdefault(r["entity"], []).append(r[value])
    return [median(v) for v in per.values()]


def loo(rows, estimator):
    """Full estimate plus one estimate per deleted entity (all records of that entity removed)."""
    entities = sorted({r["entity"] for r in rows})
    full = estimator(rows)
    outs = {}
    for e in entities:
        rest = [r for r in rows if r["entity"] != e]
        outs[e] = estimator(rest) if rest else None
    return full, outs


def summarize(full, outs, refs=()):
    """min / max / max relative movement / movers / flips against reference thresholds."""
    vals = list(outs.values())
    if full is None or not vals or any(v is None or not math.isfinite(v) for v in vals):
        return {"ok": False}
    dev = {e: abs(v - full) for e, v in outs.items()}
    mx = max(dev.values())
    movers = sorted(e for e, d in dev.items() if abs(d - mx) <= 1e-12)
    if full == 0:
        rel = 0.0 if mx == 0 else math.inf
    else:
        rel = mx / abs(full)
    flips = []
    for label, thr in refs:
        if thr is None:
            continue
        side = full > thr
        crossers = sorted(e for e, v in outs.items() if (v > thr) != side)
        if crossers:
            flips.append((label, thr, crossers))
    return {"ok": True, "min": min(vals), "max": max(vals), "rel": rel, "movers": movers, "flips": flips}


def concentration(rows):
    """Top-1 share, HHI and dominance label on entity spend (after family collapse)."""
    spend = {}
    for r in rows:
        spend[r["entity"]] = spend.get(r["entity"], 0.0) + (r["cost"] or 0.0)
    tot = sum(spend.values())
    if tot <= 0 or any(v < 0 for v in spend.values()):
        return None
    shares = sorted((v / tot for v in spend.values()), reverse=True)
    top_entity = max(spend, key=spend.get)
    return {"n": len(spend), "top1": shares[0], "top1_entity": top_entity,
            "top3": sum(shares[:3]), "hhi": sum(s * s for s in shares), "dominated": shares[0] > DOMINANT}


# ── pseudonyms and published references ──────────────────────────────────────
def pseudonyms(entities):
    ordered = sorted(entities, key=lambda e: hashlib.sha256(e.encode("utf-8")).hexdigest())
    width = max(2, len(str(len(ordered))))
    return {e: f"A{i:0{width}d}" for i, e in enumerate(ordered, 1)}


def read_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def published():
    pub = {}
    for r in read_csv("wasted_spend_rate.csv"):
        pub[("waste", r["vertical"], "median")] = r["tracked_waste_share_pct_median"]
        pub[("waste", r["vertical"], "pooled")] = r["tracked_waste_share_pct_pooled"]
        pub[("waste", r["vertical"], "n")] = r["n_advertisers"]
    for r in read_csv("smart_bidding_promise_gap.csv"):
        k = r["target_kind"]
        pub[("gap", k, "median")] = r["miss_ratio_median"]
        pub[("gap", k, "miss20")] = r["pct_missing_by_20"]
        pub[("gap", k, "hit")] = r["pct_hitting_target"]
        pub[("gap", k, "n")] = f"{r['n_campaigns']} campaigns / {r['n_advertisers']} advertisers"
    for r in read_csv("smart_bidding_promise_gap_advertiser_level.csv"):
        k = r["target_kind"]
        pub[("gapadv", k, "median")] = r["entity_miss_ratio_median"]
        pub[("gapadv", k, "miss20")] = r["pct_advertisers_missing_by_20"]
        pub[("gapadv", k, "hit")] = r["pct_advertisers_hitting_target"]
        pub[("gapadv", k, "n")] = r["n_advertisers"]
    for r in read_csv("smart_bidding_promise_gap_by_vertical.csv"):
        key = (r["vertical"], r["target_kind"])
        pub[("gapvert", key, "median")] = r["miss_ratio_median"]
        pub[("gapvert", key, "miss20")] = r["pct_missing_by_20"]
        pub[("gapvert", key, "n")] = r["n_advertisers"]
    for r in read_csv("panel_ctr_cpc_by_vertical_year.csv"):
        key = (r["vertical"], int(r["year"]))
        pub[("panel", key, "ctr")] = r["ctr_pct_median"]
        pub[("panel", key, "cpc")] = r["cpc_usd_median"]
        pub[("panel", key, "n")] = f"window {r['n_advertisers_total_window']}"
    return pub


def market_refs():
    """WordStream/LocaliQ US search CTR/CPC by year: vertical-specific where mapped, plus all-industries."""
    refs = {}
    for r in read_csv("industry_meta_benchmark.csv"):
        if not r["publisher"].startswith("WordStream") or r["network"] != "search" or r["region"] != "US":
            continue
        if r["metric"] not in ("ctr", "cpc") or r["year"] not in {str(y) for y in PANEL_YEARS}:
            continue
        key = (int(r["year"]), r["vertical"], r["metric"])
        try:
            val = float(r["value"])
        except ValueError:
            continue
        # prefer verified rows; otherwise first occurrence
        if key not in refs or (r["verified"] == "true" and not refs[key][1]):
            refs[key] = (val, r["verified"] == "true")
    return refs


# ── formatting ───────────────────────────────────────────────────────────────
def fmt(v, kind):
    if v is None:
        return "n/a"
    if kind == "pct":
        return f"{v:.1f} %"
    if kind == "ratio":
        return f"{v:.3f}"
    if kind == "ctr":
        return f"{v:.2f} %"
    if kind == "cpc":
        return f"{v:.2f} USD"
    return str(v)


def fmt_pub(v, kind):
    if v in (None, ""):
        return "—"
    try:
        return fmt(float(v), kind)
    except ValueError:
        return str(v)


def bucket(rel):
    if rel == math.inf:
        return "∞"
    for edge, label in ((0.10, "<10 %"), (0.25, "10–25 %"), (0.50, "25–50 %")):
        if rel < edge:
            return label
    return ">50 %"


def verdict_text(summary, n):
    if not summary["ok"]:
        return "не вычислимо / not assessable"
    if summary["flips"]:
        labels = "; ".join(f"crosses {lab} {thr:g}" for lab, thr, _ in summary["flips"])
        return f"переворачивает вывод / flips conclusion ({labels})"
    if summary["rel"] >= SENSITIVE:
        return "чувствительно / sensitive"
    return "устойчиво / stable"


def table(headers, rows):
    def cell(v):
        return str(v).replace("|", "\\|").replace("\n", " ")
    return "\n".join("| " + " | ".join(map(cell, r)) + " |" for r in [headers, ["---"] * len(headers), *rows])


class Report:
    """Collects rows, verdict tallies and the norm/case list for the RU summary."""

    def __init__(self, pseudo):
        self.pseudo = pseudo
        self.tally = {"stable": 0, "sensitive": 0, "flip": 0, "na": 0, "rows": 0}
        self.cells, self.dominated_cells = set(), {}   # cell -> top-1 pseudonym
        self.lines = []      # dicts for the RU summary
        self.claims = []

    def movers_text(self, movers):
        names = [self.pseudo[e] for e in movers]
        if len(names) <= 3:
            return ", ".join(names)
        return f"tie: {len(names)} entities ({', '.join(names[:3])}, …)"

    def row(self, group, cell, metric, kind, n, pub, full, summary, conc, refs_note="", floor_note=""):
        self.tally["rows"] += 1
        self.cells.add((group, cell))
        v = verdict_text(summary, n)
        if not summary["ok"]:
            status = "na"
        elif summary["flips"]:
            status = "flip"
        elif summary["rel"] >= SENSITIVE:
            status = "sensitive"
        else:
            status = "stable"
        self.tally[status] += 1
        dominated = bool(conc and conc["dominated"])
        notes = []
        if dominated:
            notes.append(f"single-advertiser-dominated: {self.pseudo[conc['top1_entity']]} = "
                         f"{100*conc['top1']:.0f} % of cell spend")
            self.dominated_cells[(group, cell)] = self.pseudo[conc["top1_entity"]]
        if kind == "pct" and group in ("gapadv",):
            notes.append(f"share of {n} advertisers: one advertiser = {100/n:.1f} pp")
        if floor_note:
            notes.append(floor_note)
        if refs_note:
            notes.append(refs_note)
        drift = ""
        if pub not in (None, "") and summary["ok"]:
            try:
                if abs(float(pub) - full) > 0.5 * 10 ** -(3 if kind == "ratio" else 2 if kind in ("ctr", "cpc") else 1):
                    drift = " (drift)"
            except ValueError:
                pass
        if summary["ok"]:
            show_minmax = n >= QUARTILE_FLOOR
            mn = fmt(summary["min"], kind) if show_minmax else "withheld (n<15)"
            mx = fmt(summary["max"], kind) if show_minmax else "withheld (n<15)"
            rel = (f"{100*summary['rel']:.1f} %" if n >= VERT_FLOOR else bucket(summary["rel"])) \
                if summary["rel"] != math.inf else "∞"
            movers = self.movers_text(summary["movers"])
        else:
            mn = mx = rel = movers = "not computable"
        self.lines.append({"group": group, "cell": cell, "metric": metric, "status": status, "n": n,
                           "dominated": dominated, "conc": conc, "floor": floor_note, "full": full, "kind": kind,
                           "rel": summary.get("rel"), "flips": summary.get("flips", []),
                           "movers": summary.get("movers", [])})
        return [cell, metric, n, fmt_pub(pub, kind), fmt(full, kind) + drift, mn, mx, rel, movers, v,
                "; ".join(notes) or "—"]

    def claim(self, text, holds_full, breakers, extra=""):
        holds_all = holds_full and not breakers
        self.claims.append([text, "yes" if holds_full else "NO",
                            "yes" if holds_all else ("NO" if holds_full else "n/a"),
                            self.movers_text(sorted(breakers)) if breakers else "—", extra or "—"])


HEAD = ["Cell", "Metric", "n (entities)", "Published v1.0", "Full (warehouse today)", "LOO min", "LOO max",
        "Max rel. shift", "Largest mover", "Verdict", "Notes"]


# ── analyses ─────────────────────────────────────────────────────────────────
def analyse_waste(waste, rep, pub):
    out = []
    by_vert = {}
    for r in waste:
        by_vert.setdefault(r["vertical"], []).append(r)
    est_median = lambda rows: median([r["cz"] / r["cost"] * 100 for r in rows])
    # ALL
    full_all, outs_all = loo(waste, est_median)
    n_all = len({r["entity"] for r in waste})
    conc_all = concentration(waste)
    s = summarize(full_all, outs_all)
    out.append(rep.row("waste", "ALL", "tracked_waste_share_pct_median", "pct", n_all,
                       pub.get(("waste", "ALL", "median")), full_all, s, conc_all))
    full_pool, outs_pool = loo(waste, pooled)
    s_pool = summarize(full_pool, outs_pool, refs=[("ALL median", full_all)])
    out.append(rep.row("waste", "ALL", "tracked_waste_share_pct_pooled", "pct", n_all,
                       pub.get(("waste", "ALL", "pooled")), full_pool, s_pool, conc_all,
                       refs_note="flip reference = the whole-sample median (README: pooled share below the median)"))
    rep.claim("Waste ALL: spend-weighted (pooled) share is below the median advertiser share",
              full_pool < full_all,
              [e for e in outs_all if not (outs_pool[e] < outs_all[e])],
              f"pooled {full_pool:.1f} % vs median {full_all:.1f} %")
    # verticals passing the ETL floor
    for vert in sorted(by_vert):
        rows = by_vert[vert]
        n = len({r["entity"] for r in rows})
        if n < VERT_FLOOR or sum(r["cost"] for r in rows) < 25000:
            continue
        full, outs = loo(rows, est_median)
        # reference: whole-sample median recomputed without the same entity
        s = summarize(full, outs, refs=[("ALL median", full_all)])
        conc = concentration(rows)
        floor = f"LOO leaves {n-1} entities (< vertical floor {VERT_FLOOR})" if n - 1 < VERT_FLOOR else ""
        out.append(rep.row("waste", vert, "tracked_waste_share_pct_median", "pct", n,
                           pub.get(("waste", vert, "median")), full, s, conc,
                           refs_note="flip reference = whole-sample median (vertical above/below the sample)",
                           floor_note=floor))
        side = full > full_all
        breakers = [e for e in outs if (outs[e] > outs_all[e]) != side]
        rep.claim(f"Waste {vert}: median {'above' if side else 'below'} the whole-sample median "
                  "(both sides recomputed without the deleted advertiser)", True, breakers,
                  f"{full:.1f} % vs ALL {full_all:.1f} %")
        if pub.get(("waste", vert, "pooled")) not in (None, ""):
            fp, op = loo(rows, pooled)
            sp = summarize(fp, op)
            out.append(rep.row("waste", vert, "tracked_waste_share_pct_pooled", "pct", n,
                               pub.get(("waste", vert, "pooled")), fp, sp, conc, floor_note=floor))
    return out


def analyse_gap(gap, rep, pub):
    camp_rows, adv_rows, vert_rows = [], [], []
    by_kind = {}
    for r in gap:
        by_kind.setdefault(r["kind"], []).append(r)
    for kind in sorted(by_kind):
        rows = by_kind[kind]
        n = len({r["entity"] for r in rows})
        conc = concentration(rows)
        ncamp = len(rows)
        est = {
            "miss_ratio_median": ("ratio", lambda rr: median([x["ratio"] for x in rr]), [("1.0 (on target)", 1.0)]),
            "pct_missing_by_20": ("pct", lambda rr: pct([x["ratio"] for x in rr], lambda v: v > 1.2), []),
            "pct_hitting_target": ("pct", lambda rr: pct([x["ratio"] for x in rr], lambda v: v <= 1.0), [("50 % (majority)", 50.0)]),
        }
        pubkey = {"miss_ratio_median": "median", "pct_missing_by_20": "miss20", "pct_hitting_target": "hit"}
        camp_out = {}
        for metric, (kd, fn, refs) in est.items():
            full, outs = loo(rows, fn)
            camp_out[metric] = (full, outs)
            s = summarize(full, outs, refs=refs)
            camp_rows.append(rep.row("gap", f"2026JanMay / {kind}", metric, kd, n,
                                     pub.get(("gap", kind, pubkey[metric])), full, s, conc,
                                     refs_note=f"{ncamp} campaigns; largest advertiser holds "
                                               f"{100*max(sum(1 for x in rows if x['entity']==e) for e in {x['entity'] for x in rows})/ncamp:.0f} % of campaigns"))
        # advertiser level: entity median first
        est_adv = {
            "entity_miss_ratio_median": ("ratio", lambda rr: median(entity_medians(rr, "ratio")), [("1.0 (on target)", 1.0)]),
            "pct_advertisers_missing_by_20": ("pct", lambda rr: pct(entity_medians(rr, "ratio"), lambda v: v > 1.2), []),
            "pct_advertisers_hitting_target": ("pct", lambda rr: pct(entity_medians(rr, "ratio"), lambda v: v <= 1.0), [("50 % (majority)", 50.0)]),
        }
        pubkey_adv = {"entity_miss_ratio_median": "median", "pct_advertisers_missing_by_20": "miss20",
                      "pct_advertisers_hitting_target": "hit"}
        adv_out = {}
        for metric, (kd, fn, refs) in est_adv.items():
            full, outs = loo(rows, fn)
            adv_out[metric] = (full, outs)
            s = summarize(full, outs, refs=refs)
            adv_rows.append(rep.row("gapadv", f"2026JanMay / {kind}", metric, kd, n,
                                    pub.get(("gapadv", kind, pubkey_adv[metric])), full, s, conc))
        # README claim: campaigns miss by >20 % more often than advertiser portfolios do
        fc, oc = camp_out["pct_missing_by_20"]
        fa, oa = adv_out["pct_advertisers_missing_by_20"]
        rep.claim(f"{kind}: share of campaigns missing by >20 % exceeds the share of advertisers missing by >20 % "
                  f"(README states this for tCPA; tROAS checked for symmetry)",
                  fc > fa, [e for e in oc if not (oc[e] > oa[e])], f"campaigns {fc:.1f} % vs advertisers {fa:.1f} %")
    # by vertical (ETL floor 7 entities)
    by_vk = {}
    for r in gap:
        by_vk.setdefault((r["vertical"], r["kind"]), []).append(r)
    for (vert, kind), rows in sorted(by_vk.items()):
        n = len({r["entity"] for r in rows})
        if n < VERT_FLOOR:
            continue
        conc = concentration(rows)
        floor = f"LOO leaves {n-1} entities (< vertical floor {VERT_FLOOR})" if n - 1 < VERT_FLOOR else ""
        for metric, kd, fn, refs, pk in (
            ("miss_ratio_median", "ratio", lambda rr: median([x["ratio"] for x in rr]), [("1.0 (on target)", 1.0)], "median"),
            ("pct_missing_by_20", "pct", lambda rr: pct([x["ratio"] for x in rr], lambda v: v > 1.2), [], "miss20"),
        ):
            full, outs = loo(rows, fn)
            s = summarize(full, outs, refs=refs)
            vert_rows.append(rep.row("gapvert", f"2026JanMay / {vert} / {kind}", metric, kd, n,
                                     pub.get(("gapvert", (vert, kind), pk)), full, s, conc, floor_note=floor))
    return camp_rows, adv_rows, vert_rows


def analyse_panel(panel, rep, pub, refs):
    out = []
    by_cell = {}
    for r in panel:
        by_cell.setdefault((r["vertical"], r["year"]), []).append(r)
    for (vert, year), rows in sorted(by_cell.items()):
        n = len({r["entity"] for r in rows})
        if n < K:
            continue
        conc = concentration(rows)
        floor = f"LOO leaves {n-1} entities (< k={K}); diagnostic only" if n - 1 < K else \
            (f"cell n={n} < {VERT_FLOOR}: below the vertical floor, diagnostic" if n < VERT_FLOOR else "")
        for metric, kd, col in (("ctr_pct_median", "ctr", "ctr"), ("cpc_usd_median", "cpc", "cpc")):
            full, outs = loo(rows, lambda rr, c=col: median([x[c] for x in rr]))
            mref = []
            mv = MARKET_VERTICAL.get(vert)
            for label, vname in ((f"market {year} all-industries", "all"), (f"market {year} {mv}", mv)):
                if vname and (year, vname, col) in refs:
                    mref.append((label, refs[(year, vname, col)][0]))
            s = summarize(full, outs, refs=mref)
            note = "; ".join(f"{lab} = {fmt(thr, kd)}" for lab, thr in mref) or "no market reference"
            out.append(rep.row("panel", f"{vert} / {year}", metric, kd, n,
                               pub.get(("panel", (vert, year), col)), full, s, conc,
                               refs_note=note, floor_note=floor))
            for lab, thr in mref:
                if col == "ctr":
                    rep.claim(f"Panel {vert} {year}: median CTR above {lab} ({fmt(thr, kd)})", full > thr,
                              [e for e, v in outs.items() if not (v > thr)], f"panel {fmt(full, kd)}; n={n}")
                else:
                    rep.claim(f"Panel {vert} {year}: median CPC below {lab} ({fmt(thr, kd)})", full < thr,
                              [e for e, v in outs.items() if not (v < thr)], f"panel {fmt(full, kd)}; n={n}")
    return out


def concentration_table(waste, gap, panel, pseudo):
    rows = []
    def add(cell, recs):
        c = concentration(recs)
        if not c:
            return
        rows.append([cell, c["n"], f"{100*c['top1']:.0f} %", f"{100*c['top3']:.0f} %", f"{c['hhi']:.2f}",
                     pseudo[c["top1_entity"]], "single-advertiser-dominated" if c["dominated"] else "—"])
    add("waste / ALL", waste)
    for v in sorted({r["vertical"] for r in waste}):
        recs = [r for r in waste if r["vertical"] == v]
        if len({r["entity"] for r in recs}) >= VERT_FLOOR and sum(r["cost"] for r in recs) >= 25000:
            add(f"waste / {v}", recs)
    for k in sorted({r["kind"] for r in gap}):
        add(f"gap / 2026JanMay / {k}", [r for r in gap if r["kind"] == k])
    for (v, k) in sorted({(r["vertical"], r["kind"]) for r in gap}):
        recs = [r for r in gap if r["vertical"] == v and r["kind"] == k]
        if len({r["entity"] for r in recs}) >= VERT_FLOOR:
            add(f"gap / 2026JanMay / {v} / {k}", recs)
    for (v, y) in sorted({(r["vertical"], r["year"]) for r in panel}):
        recs = [r for r in panel if r["vertical"] == v and r["year"] == y]
        if len({r["entity"] for r in recs}) >= K:
            add(f"panel / {v} / {y}", recs)
    return table(["Cell", "n", "Top-1 spend share", "Top-3", "HHI (0–1)", "Top-1 advertiser", "Label"], rows)


def whale_text(rep):
    """Which pseudonym dominates the most cells (spend basis)."""
    counts = {}
    for p in rep.dominated_cells.values():
        counts[p] = counts.get(p, 0) + 1
    if not counts:
        return ""
    top = max(counts, key=counts.get)
    return f" (the same advertiser {top} is the top-1 spender in {counts[top]} of them)"


SHORT_METRIC = {
    "tracked_waste_share_pct_median": "median", "tracked_waste_share_pct_pooled": "pooled",
    "miss_ratio_median": "median miss_ratio", "pct_missing_by_20": "% campaigns missing >20 %",
    "pct_hitting_target": "% campaigns on target", "entity_miss_ratio_median": "median miss_ratio",
    "pct_advertisers_missing_by_20": "% advertisers missing >20 %",
    "pct_advertisers_hitting_target": "% advertisers on target",
    "ctr_pct_median": "CTR", "cpc_usd_median": "CPC",
}


def status_ru(line):
    """Short RU status with the numbers that justify it."""
    st, rel, n = line["status"], line["rel"], line["n"]
    rel_txt = ("∞" if rel == math.inf else (f"{100*rel:.0f} %" if n >= VERT_FLOOR else bucket(rel))) if rel is not None else "?"
    if st == "na":
        return "не вычислимо"
    if st == "flip":
        refs = "; ".join(lab for lab, _, _ in line["flips"])
        return f"КЕЙС — переворот ({refs}; n={n})"
    if st == "sensitive":
        return f"КЕЙС — сдвиг {rel_txt} (n={n})"
    dom = f", dominated {100*line['conc']['top1']:.0f} % у {rep_pseudo(line)}" if line["dominated"] else ""
    return f"норма (сдвиг {rel_txt}, n={n}{dom})"


def rep_pseudo(line):
    return line["conc"]["top1_pseudo"]


def ru_findings(rep):
    flips = [l for l in rep.lines if l["status"] == "flip"]
    sens = [l for l in rep.lines if l["status"] == "sensitive"]
    parts = ["**Главные находки.**"]
    if flips:
        parts.append("Перевороты вывода при удалении одного клиента: " + "; ".join(
            f"{l['cell']} ({SHORT_METRIC.get(l['metric'], l['metric'])}, n={l['n']})" for l in flips) + ".")
    if sens:
        parts.append("Сдвиг ≥10 %: " + "; ".join(
            f"{l['cell']} ({SHORT_METRIC.get(l['metric'], l['metric'])})" for l in sens) + ".")
    parts.append(f"Ячейки с одним плательщиком >50 % расходов: {len(rep.dominated_cells)} из {len(rep.cells)}"
                 f"{whale_text(rep).replace('the same advertiser', 'один и тот же клиент').replace('is the top-1 spender in', 'лидирует в').replace('of them', 'из них')}. "
                 "Для медиан это не смещает число (медиана не взвешена), но для pooled/взвешенных и для любых "
                 "«по вертикали» формулировок это кейс одного клиента, не норма.")
    return " ".join(parts)


def norm_case_summary(rep):
    """Ten lines: which numbers can be called a sample norm, which only a case."""
    for l in rep.lines:
        if l["conc"]:
            l["conc"]["top1_pseudo"] = rep.pseudo[l["conc"]["top1_entity"]]
    groups = {}
    for l in rep.lines:
        groups.setdefault(l["group"], []).append(l)
    lines = []

    def pick(group, metric_filter, label, cell_short=lambda c: c):
        items = [l for l in groups.get(group, []) if metric_filter(l["metric"])]
        if not items:
            return
        parts = [f"{cell_short(l['cell'])} {SHORT_METRIC.get(l['metric'], l['metric'])}: {status_ru(l)}" for l in items]
        lines.append(f"{label} — " + "; ".join(parts) + ".")

    strip_period = lambda c: c.replace("2026JanMay / ", "")
    pick("waste", lambda m: m.endswith("median"), "1. Waste, медиана по клиентам")
    pick("waste", lambda m: m.endswith("pooled"), "2. Waste, pooled (взвешено расходами)")
    pick("gap", lambda m: m == "miss_ratio_median", "3. Promise gap, кампании, медиана", strip_period)
    pick("gap", lambda m: m.startswith("pct_"), "4. Promise gap, кампании, доли", strip_period)
    pick("gapadv", lambda m: m.endswith("median"), "5. Promise gap, рекламодатели, медиана", strip_period)
    pick("gapadv", lambda m: m.startswith("pct_"), "6. Promise gap, рекламодатели, доли", strip_period)
    pick("gapvert", lambda m: True, "7. Promise gap по вертикалям", strip_period)
    pick("panel", lambda m: m.startswith("ctr"), "8. Панель CTR 2025/2026")
    pick("panel", lambda m: m.startswith("cpc"), "9. Панель CPC 2025/2026")
    t = rep.tally
    lines.append(f"10. Итого: {t['rows']} строк метрик в {len(rep.cells)} ячейках — норма {t['stable']}, сдвиг ≥10 % "
                 f"{t['sensitive']}, переворот {t['flip']}, не вычислимо {t['na']}; dominated ячеек "
                 f"{len(rep.dominated_cells)}. Правило цитирования: «норма выборки» = устойчиво и без переворота "
                 f"(медиану можно называть даже в dominated-ячейке, pooled — нет); всё помеченное КЕЙС публиковать "
                 f"как кейс с n и долей лидера, не как норму.")
    return "\n".join(lines)


# ── document assembly ────────────────────────────────────────────────────────
def build_block(db, duck_version, cap, waste, gap, panel, pseudo, pub, refs):
    rep = Report(pseudo)
    waste_rows = analyse_waste(waste, rep, pub)
    camp_rows, adv_rows, vert_rows = analyse_gap(gap, rep, pub)
    panel_rows = analyse_panel(panel, rep, pub, refs)
    conc_tbl = concentration_table(waste, gap, panel, pseudo)
    t = rep.tally
    mtime = dt.datetime.fromtimestamp(db.stat().st_mtime).strftime("%Y-%m-%d")
    parts = [
        f"## Warehouse leave-one-advertiser-out results (run {dt.date.today().isoformat()})",
        "",
        f"**Status.** Computed by `python3 eda/sensitivity_loo_warehouse.py` from the private warehouse "
        f"(`corpus.duckdb`, file dated {mtime}, duckdb {duck_version}) with the selection rules of "
        f"`etl/dataset_build.py`: family collapse (one client = one entity), k = {K}, vertical floor {VERT_FLOOR}, "
        f"tracked-terms waste windows {'/'.join(WASTE_WINDOWS)} with USD 500+ per entity, promise gap "
        f"{GAP_WINDOW[0]} to {GAP_WINDOW[1]} with 5+ conversions per campaign, panel search CTR/CPC per entity-year "
        f"(1000+ impressions, 100+ clicks) with months capped at {cap} (2026 = H1 as in the dictionary). "
        "Deleting an advertiser removes every account, campaign and search term of that entity. "
        "Pseudonyms A01… are stable within this report and are never mapped to names in any file.",
        "",
        "**Reading the tables.** *Published v1.0* is the shipped CSV; *Full* is today's recomputation from the "
        "warehouse. The warehouse has moved since the July 2026 build (refreshed accounts, target snapshot, "
        "family mapping), so some cells differ from the CSV and are marked `(drift)`; the LOO verdict applies to "
        "today's microdata, which is the only microdata that exists. Disclosure follows the dataset's own rule: "
        f"LOO min/max are shown only where the cell has ≥{QUARTILE_FLOOR} entities (the quartile rule; the LOO "
        "extremes of a median are neighbouring order statistics), the exact relative shift is shown at "
        f"≥{VERT_FLOOR} entities and as a bucket below, and a deletion that leaves fewer than k = {K} entities is "
        "diagnostic only. *Flips conclusion* means at least one deletion moves the estimate across the stated "
        "reference (1.0 for miss ratios, 50 % for hit shares, the whole-sample median for vertical waste, the "
        "WordStream/LocaliQ US-search value for panel CTR/CPC). Concentration uses each cell's own spend basis "
        "(tracked terms spend, included campaign spend, search spend) after family collapse; top-1 share above "
        f"{100*DOMINANT:.0f} % = `single-advertiser-dominated` (same rule as CONCENTRATION.md).",
        "",
        f"**Tally.** Metric rows audited: **{t['rows']}** in {len(rep.cells)} cells. Stable: **{t['stable']}**. "
        f"Sensitive (≥10 %): **{t['sensitive']}**. Flips conclusion: **{t['flip']}**. Not assessable: **{t['na']}**. "
        f"Single-advertiser-dominated cells: **{len(rep.dominated_cells)}** of {len(rep.cells)}"
        f"{whale_text(rep)}. Advertiser entities in scope: "
        f"{len(pseudo)} (waste {len({r['entity'] for r in waste})}, promise gap "
        f"{len({r['entity'] for r in gap})}, panel 2025/2026 {len({r['entity'] for r in panel})}).",
        "",
        "### 1. `wasted_spend_rate.csv` — tracked zero-conversion share (entity level, windows 2023–2025)",
        "",
        table(HEAD, waste_rows),
        "",
        "### 2. `smart_bidding_promise_gap.csv` — campaign level, 2026 Jan–May",
        "",
        table(HEAD, camp_rows),
        "",
        "### 3. `smart_bidding_promise_gap_advertiser_level.csv` — advertiser level (median of each advertiser's campaigns)",
        "",
        table(HEAD, adv_rows),
        "",
        f"### 4. `smart_bidding_promise_gap_by_vertical.csv` — cells with ≥{VERT_FLOOR} entities",
        "",
        table(HEAD, vert_rows),
        "",
        f"### 5. `panel_ctr_cpc_by_vertical_year.csv` — search, {' and '.join(map(str, PANEL_YEARS))}, every cell passing k = {K}",
        "",
        "Per-cell entity counts are 5–6 for every vertical except ecommerce, so only ecommerce reaches the "
        f"≥{VERT_FLOOR} floor per year; `n_advertisers_total_window` in the CSV counts the whole 2021–2026 window, "
        "not the year cell. Market references are WordStream/LocaliQ US search values for the same year from "
        "`industry_meta_benchmark.csv` (all-industries row verified; vertical rows transcribed). Automotive and "
        "local-services have no unambiguous WordStream category and are compared with the all-industries value only. "
        "For 2026 cells part of any `(drift)` is the month cap: the July build had no cap and included the first "
        "days of July 2026, this run stops at June as the dictionary defines 2026 = H1.",
        "",
        table(HEAD, panel_rows),
        "",
        "### 6. Headline claims under every deletion",
        "",
        table(["Claim", "Holds on full sample", "Holds under every deletion", "Breaker(s)", "Values"],
              rep.claims),
        "",
        "### 7. Spend concentration per cell (after family collapse)",
        "",
        conc_tbl,
        "",
        "### RU-резюме",
        "",
        "Проверка «убери одного рекламодателя» сделана прямо на приватном складе по правилам ETL, а не по "
        "опубликованным CSV (там идентификаторов нет). Псевдонимы A01… одинаковы во всех таблицах, имён нигде "
        "нет. Столбец «Published v1.0» — что лежит в датасете, «Full» — пересчёт сегодня; склад с июля "
        "обновился, поэтому часть чисел разошлась (помечено `drift`) — это отдельный вывод: релиз v1.0 уже "
        "не воспроизводится байт-в-байт, нужна заморозка снапшота склада перед публикацией.",
        "",
        ru_findings(rep),
        "",
        "### Итог: норма выборки или кейс (10 строк)",
        "",
        norm_case_summary(rep),
    ]
    return "\n".join(parts)


def write_doc(block, check):
    source = DOC.read_text(encoding="utf-8")
    if source.count(MARK_START) != 1 or source.count(MARK_END) != 1:
        sys.exit(f"markers {MARK_START} / {MARK_END} must appear exactly once in {DOC}")
    before, tail = source.split(MARK_START)
    _, after = tail.split(MARK_END)
    updated = before + MARK_START + "\n\n" + block + "\n\n" + MARK_END + after
    if check:
        if updated != source:
            sys.exit(f"stale warehouse block in {DOC.relative_to(ROOT)} (run without --check to refresh)")
        print("warehouse block is current")
        return
    if updated != source:
        DOC.write_text(updated, encoding="utf-8")
        print(f"updated {DOC.relative_to(ROOT)}")
    else:
        print("no change")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="private warehouse (duckdb)")
    parser.add_argument("--check", action="store_true", help="recompute and compare with the doc, write nothing")
    parser.add_argument("--reveal", action="store_true", help="print pseudonym -> entity map to stdout only")
    parser.add_argument("--panel-cap", default="2026-06-30", help="last month included in the panel (2026 = H1)")
    args = parser.parse_args()
    con, duck_version = connect(args.db.expanduser())
    build_entities(con)
    waste, gap, panel = fetch_waste(con), fetch_gap(con), fetch_panel(con, args.panel_cap)
    con.close()
    entities = {r["entity"] for r in waste} | {r["entity"] for r in gap} | {r["entity"] for r in panel}
    pseudo = pseudonyms(entities)
    if args.reveal:
        for e, p in sorted(pseudo.items(), key=lambda kv: kv[1]):
            print(p, e)
        return
    block = build_block(args.db.expanduser(), duck_version, args.panel_cap, waste, gap, panel, pseudo,
                        published(), market_refs())
    write_doc(block, args.check)


if __name__ == "__main__":
    main()
