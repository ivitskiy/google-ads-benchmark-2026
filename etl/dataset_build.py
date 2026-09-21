#!/usr/bin/env python3
"""dataset_build.py — primary-слой открытого датасета «Ivitskiy Ads Lab Benchmark 2026».

Читает склад ads-corpus (два источника: mcc-api + audit-ui), выпускает ТОЛЬКО
агрегаты, прошедшие приватность-гейты:
  • k-анонимность: ячейка публикуется при ≥5 сущностях-клиентах (family-дедуп);
  • никакие acc_code/family/cid/домены/имена в выход не попадают;
  • публичные вертикали — огрублённые классы; красный класс (subscription
    utilities) отдаётся только как объединённый T3-агрегат 'saas-utilities';
  • округление значений (CPC/CTR 2 знака, доли 1 знак).

Кросс-аккаунт публикуются только валидные метрики: CTR, CPC, waste-share,
brand-share, promise-gap (отношение внутри кампании). CPA/ROAS/CVR кросс-аккаунт
НЕ публикуются (несопоставимые события конверсии) — заявлено в методологии.

Выход: ~/Projects/ads-lab-benchmark-2026/data/*.csv + _provenance.json
"""
import json
import os

import duckdb

# Family dedup for audited accounts: pseudonymous codes that belong to one advertiser
# collapse into one entity before any threshold is counted. The code->family mapping is
# private and is not shipped; this public copy carries an empty placeholder.
AUDIT_FAMILY = {}  # {"<account code>": "<family id>"}

OUT = os.path.expanduser("~/Projects/ads-lab-benchmark-2026/data")
os.makedirs(OUT, exist_ok=True)
DB = os.path.expanduser("~/Projects/ads-corpus-data/warehouse/corpus.duckdb")
con = duckdb.connect(DB, read_only=True)

K = 5  # порог k-анонимности

# ── публичная таксономия вертикалей ──────────────────────────────────────────
# mcc-вертикали → публичные классы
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
# аудит-вертикали (PRIVATE-mapping) → публичные классы
AUD_VERT = {
    "QR": "saas-utilities", "tracking": "saas-utilities", "pdf": "saas-utilities",
    "util": "saas-utilities", "docs": "saas-utilities", "quiz": "quiz-funnels",
    "edtech": "education", "dental": "dental", "visa": "local-services",
    "arb": "EXCLUDE", "unk": "EXCLUDE",
}

con.execute("CREATE TEMP TABLE vmap_mcc (v VARCHAR, pub VARCHAR)")
con.executemany("INSERT INTO vmap_mcc VALUES (?,?)", list(MCC_VERT.items()))
# аудит: vertical в складе бывает с '?'/уточнениями → нормализуем по префиксу кода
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
FROM campaigns
""")
con.execute("""
CREATE TEMP TABLE mcc_accs AS
SELECT a.acc_code, m.pub AS pub_vertical,
       coalesce(nullif(a.family,''), a.acc_code) AS entity
FROM mcc_accounts a JOIN vmap_mcc m ON m.v = a.vertical
WHERE m.pub != 'EXCLUDE' AND a.spend_usd_alltime > 0
""")

PROV = {"k_threshold": K, "generated": "2026-07-10", "notes": []}

def emit(name, sql, note=""):
    p = os.path.join(OUT, name)
    con.execute(f"COPY ({sql}) TO '{p}' (FORMAT CSV, HEADER)")
    n = con.execute(f"SELECT count(*) FROM read_csv('{p}', header=true)").fetchone()[0]
    PROV[name] = {"rows": n, "note": note}
    print(f"{name:42s} {n:>7,} rows", flush=True)

# ── 1. Бенчмарк CTR/CPC: вертикаль × год (mcc, помесячная база) ──────────────
emit("panel_ctr_cpc_by_vertical_year.csv", f"""
WITH base AS (
  SELECT x.pub_vertical, x.entity, m.acc_code, year(m.month) AS year,
         sum(m.cost_usd) AS cost_usd, sum(m.clicks) AS clicks, sum(m.impressions) AS impr
  FROM mcc_campaign_monthly m JOIN mcc_accs x USING (acc_code)
  WHERE m.campaign_type = 'SEARCH' AND m.month >= DATE '2021-01-01'
  GROUP BY 1,2,3,4
  HAVING sum(m.impressions) >= 1000
), acc AS (
  SELECT pub_vertical, entity, year,
         100.0*sum(clicks)/sum(impr) AS ctr_pct, sum(cost_usd)/sum(clicks) AS cpc_usd,
         sum(cost_usd) AS cost_usd
  FROM base GROUP BY 1,2,3 HAVING sum(clicks) >= 100
)
SELECT a.pub_vertical AS vertical, a.year, 'search' AS network,
       t.n_total AS n_advertisers_total_window,
       round(median(a.ctr_pct),2) AS ctr_pct_median,
       CASE WHEN count(DISTINCT a.entity) >= 15 THEN round(quantile_cont(a.ctr_pct,0.25),2) END AS ctr_pct_q1,
       CASE WHEN count(DISTINCT a.entity) >= 15 THEN round(quantile_cont(a.ctr_pct,0.75),2) END AS ctr_pct_q3,
       round(median(a.cpc_usd),2) AS cpc_usd_median,
       CASE WHEN count(DISTINCT a.entity) >= 15 THEN round(quantile_cont(a.cpc_usd,0.25),2) END AS cpc_usd_q1,
       CASE WHEN count(DISTINCT a.entity) >= 15 THEN round(quantile_cont(a.cpc_usd,0.75),2) END AS cpc_usd_q3,
       'fixed-2026-07' AS fx_basis
FROM acc a
JOIN (SELECT pub_vertical, count(DISTINCT entity) AS n_total FROM acc GROUP BY 1) t USING (pub_vertical)
GROUP BY 1,2,3,4 HAVING count(DISTINCT a.entity) >= {K}
ORDER BY 1,2""", "Search, аккаунт-год ≥1000 impr/≥100 кликов; квартили только n≥15 (анти-утечка); n публикуется на вертикаль за всё окно (анти-differencing)")

# ── 2. Сезонность: вертикаль × календарный месяц (mcc) ───────────────────────
emit("panel_ctr_cpc_seasonality.csv", f"""
WITH base AS (
  SELECT x.pub_vertical, x.entity, month(m.month) AS cal_month,
         sum(m.cost_usd) AS cost_usd, sum(m.clicks) AS clicks, sum(m.impressions) AS impr
  FROM mcc_campaign_monthly m JOIN mcc_accs x USING (acc_code)
  WHERE m.campaign_type = 'SEARCH' AND m.month >= DATE '2022-01-01'
  GROUP BY 1,2,3 HAVING sum(m.impressions) >= 500 AND sum(m.clicks) >= 50
)
SELECT b.pub_vertical AS vertical, b.cal_month,
       t.n_total AS n_advertisers_total_window,
       round(median(100.0*b.clicks/b.impr),2) AS ctr_pct_median,
       round(median(b.cost_usd/b.clicks),2) AS cpc_usd_median
FROM base b
JOIN (SELECT pub_vertical, count(DISTINCT entity) AS n_total FROM base GROUP BY 1) t USING (pub_vertical)
GROUP BY 1,2,3 HAVING count(DISTINCT b.entity) >= {K}
ORDER BY 1,2""", "Пул 2022–2026H1; per-cell n скрыт (анти-differencing)")

# ── 3. Smart Bidding promise gap (фирменный срез №1) ─────────────────────────
# ТОЛЬКО 2026 Jan-May: (а) снапшот-таргеты июля-2026 против давних окон = фикция
# (Gemini-ревью BLOCKER №4) → 2025 исключён; (б) июнь исключён от лага конверсий
# (MAJOR №5: ≥25 дней матурации к дате пула 2026-07-10).
for label, d1, d2 in (("2026JanMay", "2026-01-01", "2026-05-31"),):
    con.execute(f"""
    CREATE OR REPLACE TEMP TABLE gap_{label} AS
    WITH perf AS (
      SELECT m.acc_code, m.campaign_id, sum(m.cost) AS cost, sum(m.cost_usd) AS cost_usd,
             sum(m.conversions) AS conv, sum(m.conv_value) AS conv_value
      FROM mcc_campaign_monthly m
      WHERE m.month BETWEEN DATE '{d1}' AND DATE '{d2}'
      GROUP BY 1,2 HAVING sum(m.conversions) >= 5 AND sum(m.cost) > 0
    )
    SELECT x.pub_vertical, x.entity, c.bid_strategy_type,
           CASE WHEN c.target_cpa IS NOT NULL THEN 'tCPA' ELSE 'tROAS' END AS target_kind,
           CASE WHEN c.target_cpa IS NOT NULL
                THEN (p.cost/p.conv)/c.target_cpa           -- >1 = промах (дороже таргета)
                ELSE c.target_roas/(p.conv_value/p.cost) END AS miss_ratio,
           p.cost_usd
    FROM perf p
    JOIN mcc_campaigns c ON c.acc_code = p.acc_code AND c.campaign_id = p.campaign_id
    JOIN mcc_accs x ON x.acc_code = p.acc_code
    WHERE (c.target_cpa IS NOT NULL AND c.target_cpa > 0)
       OR (c.target_roas IS NOT NULL AND c.target_roas > 0)
    """)
emit("smart_bidding_promise_gap.csv", f"""
WITH u AS (
  SELECT '2026JanMay' AS period, * FROM gap_2026JanMay
)
SELECT period, target_kind,
       count(*) AS n_campaigns, count(DISTINCT entity) AS n_advertisers,
       round(sum(cost_usd)/50000)*50000 AS cost_usd_covered_rounded_50k,
       round(median(miss_ratio),3) AS miss_ratio_median,
       CASE WHEN count(DISTINCT entity) >= 15 THEN round(quantile_cont(miss_ratio,0.25),3) END AS miss_ratio_q1,
       CASE WHEN count(DISTINCT entity) >= 15 THEN round(quantile_cont(miss_ratio,0.75),3) END AS miss_ratio_q3,
       round(100.0*sum(CASE WHEN miss_ratio > 1.2 THEN 1 ELSE 0 END)/count(*),1) AS pct_missing_by_20,
       round(100.0*sum(CASE WHEN miss_ratio <= 1.0 THEN 1 ELSE 0 END)/count(*),1) AS pct_hitting_target
FROM u GROUP BY 1,2 HAVING count(DISTINCT entity) >= {K}
ORDER BY 1,2""", "miss_ratio: achieved/target (tCPA) либо target/achieved (tROAS); >1 = промах; квартили только n≥15; квартили тут — распределение КАМПАНИЙ, но порог держим по сущностям")

emit("smart_bidding_promise_gap_by_vertical.csv", f"""
SELECT '2026JanMay' AS period, pub_vertical AS vertical, target_kind,
       round(count(*)/5)*5 AS n_campaigns_rounded5, count(DISTINCT entity) AS n_advertisers,
       round(median(miss_ratio),3) AS miss_ratio_median,
       round(100.0*sum(CASE WHEN miss_ratio > 1.2 THEN 1 ELSE 0 END)/count(*),1) AS pct_missing_by_20
FROM gap_2026JanMay GROUP BY 1,2,3 HAVING count(DISTINCT entity) >= 7
ORDER BY 2,3""")

# ── 4. Wasted spend rate (фирменный срез №2) — оба источника ─────────────────
con.execute(f"""
CREATE TEMP TABLE waste AS
WITH mcc AS (
  SELECT x.pub_vertical, x.entity, s.data_window,
         sum(s.cost_usd) AS cost_all,
         sum(CASE WHEN coalesce(s.conversions,0) = 0 THEN s.cost_usd ELSE 0 END) AS cost_zeroconv
  FROM mcc_search_terms s JOIN mcc_accs x USING (acc_code)
  WHERE s.data_window IN ('2023','2024','2025')  -- 2026H1 исключён: лаг конверсий (Gemini MAJOR №5)
  GROUP BY 1,2,3 HAVING sum(s.cost_usd) >= 500
), aud AS (
  SELECT a.pub_vertical, a.entity, s.data_window,
         sum(s.cost_usd) AS cost_all,
         sum(CASE WHEN coalesce(s.conversions,0) = 0 THEN s.cost_usd ELSE 0 END) AS cost_zeroconv
  FROM search_terms s JOIN aud_accounts a USING (acc_code)
  WHERE a.pub_vertical != 'EXCLUDE'
  GROUP BY 1,2,3 HAVING sum(s.cost_usd) >= 500
)
SELECT *, 'mcc' AS src FROM mcc UNION ALL SELECT *, 'audit' FROM aud
""")
emit("wasted_spend_rate.csv", f"""
WITH per_entity AS (
  SELECT pub_vertical, entity, sum(cost_all) AS cost_all, sum(cost_zeroconv) AS cz
  FROM waste GROUP BY 1,2
)
SELECT pub_vertical AS vertical,
       CASE WHEN count(DISTINCT entity) >= 10 THEN CAST(count(DISTINCT entity) AS VARCHAR) ELSE '7-9' END AS n_advertisers,
       round(100.0*median(cz/cost_all),1) AS tracked_waste_share_pct_median,
       CASE WHEN count(DISTINCT entity) >= 15 THEN round(100.0*quantile_cont(cz/cost_all,0.25),1) END AS tracked_waste_share_pct_q1,
       CASE WHEN count(DISTINCT entity) >= 15 THEN round(100.0*quantile_cont(cz/cost_all,0.75),1) END AS tracked_waste_share_pct_q3,
       CASE WHEN count(DISTINCT entity) >= 10 AND max(cost_all)/sum(cost_all) <= 0.4
            THEN round(100.0*sum(cz)/sum(cost_all),1) END AS tracked_waste_share_pct_pooled
FROM per_entity GROUP BY 1
HAVING count(DISTINCT entity) >= 7 AND sum(cost_all) >= 25000
UNION ALL
SELECT 'ALL', CAST(count(DISTINCT entity) AS VARCHAR),
       round(100.0*median(cz/cost_all),1), round(100.0*quantile_cont(cz/cost_all,0.25),1),
       round(100.0*quantile_cont(cz/cost_all,0.75),1), round(100.0*sum(cz)/sum(cost_all),1)
FROM per_entity
ORDER BY 1""", "tracked_waste = доля ОТСЛЕЖЕННОГО терм-спенда с нулём конверсий; окна 2023-2025; "
               "cost_usd_covered убран из вертикалей (кит-защита, Gemini BLOCKER №2); pooled только n≥10; квартили n≥15")

# ── 5. Brand share of success (фирменный срез №3) — mcc ──────────────────────
# бренд-токены: из доменов final_urls объявлений аккаунта (домены наружу не выходят)
con.execute(r"""
CREATE TEMP TABLE brand_tokens AS
WITH doms AS (
  SELECT acc_code,
         lower(regexp_extract(unnest(from_json(final_urls, '["VARCHAR"]')),
               'https?://(?:www\.)?([^/\.]+)', 1)) AS tok
  FROM mcc_ads WHERE final_urls IS NOT NULL AND final_urls != ''
)
SELECT DISTINCT acc_code, tok FROM doms
WHERE tok IS NOT NULL AND length(tok) >= 4
  AND tok NOT IN ('google','youtube','facebook','smartcampaignplaceholder','amazon','walmart')
""")
# v1.1-драфт: домен-токен детекция НЕ ловит кириллические брендовые запросы →
# медианы занижены. НЕ-релизный артефакт: пишем в meta/, не в data/.
emit("../meta/brand_traffic_share_DRAFT.csv", f"""
WITH terms AS (
  SELECT s.acc_code, x.pub_vertical, x.entity, s.search_term,
         s.cost_usd, s.clicks, s.conversions,
         max(CASE WHEN bt.tok IS NOT NULL
                   AND replace(s.search_term,' ','') LIKE '%'||bt.tok||'%'
             THEN 1 ELSE 0 END) AS is_brand
  FROM mcc_search_terms s
  JOIN mcc_accs x USING (acc_code)
  LEFT JOIN brand_tokens bt USING (acc_code)
  GROUP BY 1,2,3,4,5,6,7
), per_entity AS (
  SELECT pub_vertical, entity,
         sum(cost_usd) AS cost, sum(conversions) AS conv,
         sum(CASE WHEN is_brand=1 THEN cost_usd ELSE 0 END) AS b_cost,
         sum(CASE WHEN is_brand=1 THEN conversions ELSE 0 END) AS b_conv
  FROM terms GROUP BY 1,2 HAVING sum(conversions) >= 20
)
SELECT pub_vertical AS vertical, count(DISTINCT entity) AS n_advertisers,
       round(100.0*median(b_cost/nullif(cost,0)),1) AS brand_cost_share_pct_median,
       round(100.0*median(b_conv/nullif(conv,0)),1) AS brand_conv_share_pct_median,
       round(100.0*quantile_cont(b_conv/nullif(conv,0),0.75),1) AS brand_conv_share_pct_q3
FROM per_entity GROUP BY 1 HAVING count(DISTINCT entity) >= {K}
UNION ALL
SELECT 'ALL', count(DISTINCT entity),
       round(100.0*median(b_cost/nullif(cost,0)),1),
       round(100.0*median(b_conv/nullif(conv,0)),1),
       round(100.0*quantile_cont(b_conv/nullif(conv,0),0.75),1)
FROM per_entity
ORDER BY 1""", "Бренд-детекция: вхождение доменного токена аккаунта в термин (без пробелов)")

# ── 6. Довесок: device mix и lost-IS (валидные доли) ─────────────────────────
emit("panel_device_mix_search.csv", f"""
WITH base AS (
  SELECT x.pub_vertical, x.entity, d.device, sum(d.cost_usd) AS cost_usd
  FROM mcc_campaign_month_device d JOIN mcc_accs x USING (acc_code)
  WHERE d.month >= DATE '2024-01-01' GROUP BY 1,2,3
), tot AS (
  SELECT pub_vertical, entity, sum(cost_usd) AS t FROM base GROUP BY 1,2 HAVING sum(cost_usd) >= 500
)
SELECT b.pub_vertical AS vertical, b.device,
       nt.n_total AS n_advertisers_total_window,
       round(100.0*median(b.cost_usd/t.t),1) AS cost_share_pct_median
FROM base b JOIN tot t USING (pub_vertical, entity)
JOIN (SELECT pub_vertical, count(DISTINCT entity) AS n_total FROM tot GROUP BY 1) nt USING (pub_vertical)
GROUP BY 1,2,3 HAVING count(DISTINCT b.entity) >= 7 ORDER BY 1,2""", "2024–2026H1; per-cell n скрыт; пол n≥7")

# ── 7. Promise gap на уровне РЕКЛАМОДАТЕЛЯ (анти-«multi-campaign double-counting») ──
emit("smart_bidding_promise_gap_advertiser_level.csv", """
WITH per_entity AS (
  SELECT entity, target_kind, median(miss_ratio) AS entity_miss_ratio,
         count(*) AS n_campaigns
  FROM gap_2026JanMay GROUP BY 1,2
)
SELECT '2026JanMay' AS period, target_kind,
       count(*) AS n_advertisers, sum(n_campaigns) AS n_campaigns,
       round(median(entity_miss_ratio),3) AS entity_miss_ratio_median,
       CASE WHEN count(*) >= 15 THEN round(quantile_cont(entity_miss_ratio,0.25),3) END AS entity_miss_ratio_q1,
       CASE WHEN count(*) >= 15 THEN round(quantile_cont(entity_miss_ratio,0.75),3) END AS entity_miss_ratio_q3,
       round(100.0*sum(CASE WHEN entity_miss_ratio > 1.2 THEN 1 ELSE 0 END)/count(*),1) AS pct_advertisers_missing_by_20,
       round(100.0*sum(CASE WHEN entity_miss_ratio <= 1.0 THEN 1 ELSE 0 END)/count(*),1) AS pct_advertisers_hitting_target
FROM per_entity GROUP BY 1,2 HAVING count(*) >= 5 ORDER BY 2""",
     "Единица = рекламодатель (медиана его кампаний); ответ на атаку «кампании ≠ аккаунты»")

with open(os.path.join(OUT, "_provenance.json"), "w") as fh:
    json.dump(PROV, fh, ensure_ascii=False, indent=1)
print("\nDATASET BUILD DONE →", OUT, flush=True)
