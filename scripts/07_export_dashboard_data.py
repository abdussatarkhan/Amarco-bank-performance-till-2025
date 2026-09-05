"""
Query PostgreSQL and export compact JSON aggregates that power the
advanced interactive dashboard (self-contained, no live DB needed to view).
"""
import psycopg2
import psycopg2.extras
import json
import decimal

conn = psycopg2.connect(host="localhost", dbname="amarco_bank", user="postgres", password="postgres")
conn.autocommit = True
cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
cur.execute("SET search_path TO amarco;")

def q(sql):
    cur.execute(sql)
    return cur.fetchall()

def clean(rows):
    out = []
    for r in rows:
        d = {}
        for k, v in r.items():
            if isinstance(v, decimal.Decimal):
                d[k] = float(v)
            else:
                d[k] = v
        out.append(d)
    return out

data = {}

# 1) Executive monthly KPI trend
data["monthly_kpi"] = clean(q("""
    SELECT year_month,
           round(total_deposits_sar/1e6,2) AS deposits_mn,
           round(open_book_sar/1e6,2) AS financing_book_mn,
           round(npl_ratio*100,3) AS npl_pct,
           round(digital_txn_share*100,2) AS digital_pct,
           round(avg_nps,1) AS nps,
           round(avg_csat,2) AS csat,
           round((net_profit_income_sar+fee_income_sar-operating_expense_sar)/1e6,2) AS net_income_mn,
           active_customers, new_customers, txn_count
    FROM vw_executive_monthly_kpi ORDER BY year_month;
"""))

# 2) Branch snapshot (latest month) with geo + KPIs for the map
data["branches"] = clean(q("""
    WITH latest AS (SELECT max(date_id) AS d FROM fact_branch_financials_monthly)
    SELECT b.branch_id, b.branch_name, b.city, b.region, b.branch_type,
           b.latitude, b.longitude,
           round(bf.total_deposits_sar/1e6,2) AS deposits_mn,
           round(bf.total_financing_sar/1e6,2) AS financing_mn,
           bf.active_customers,
           round(bf.operating_expense_sar/1e3,1) AS opex_k,
           round((bf.net_profit_income_sar+bf.fee_income_sar-bf.operating_expense_sar)/1e3,1) AS net_income_k
    FROM fact_branch_financials_monthly bf
    JOIN dim_branch b ON bf.branch_id = b.branch_id
    JOIN latest l ON bf.date_id = l.d
    ORDER BY deposits_mn DESC;
"""))

# 3) Regional NPS (latest quarter avg) for map coloring
data["branch_nps"] = clean(q("""
    WITH latest3 AS (SELECT date_id FROM dim_date WHERE year_month >= '2025-10')
    SELECT branch_id, round(avg(nps_score),1) AS nps
    FROM fact_customer_experience_monthly
    WHERE date_id IN (SELECT date_id FROM latest3)
    GROUP BY branch_id;
"""))

# 4) Product mix: deposits by product_category (latest month)
data["deposit_mix"] = clean(q("""
    WITH latest AS (SELECT max(date_id) AS d FROM fact_account_balance_monthly)
    SELECT p.product_category, round(SUM(ab.closing_balance_sar)/1e6,2) AS balance_mn
    FROM fact_account_balance_monthly ab
    JOIN dim_product p ON ab.product_id = p.product_id
    JOIN latest l ON ab.date_id = l.d
    WHERE p.product_group = 'Deposit'
    GROUP BY p.product_category ORDER BY balance_mn DESC;
"""))

# 5) Financing mix: outstanding by product_category (open book)
data["financing_mix"] = clean(q("""
    SELECT p.product_category, round(SUM(f.outstanding_balance_sar)/1e6,2) AS balance_mn,
           round(100.0*SUM(CASE WHEN f.is_npl THEN f.outstanding_balance_sar ELSE 0 END)/NULLIF(SUM(f.outstanding_balance_sar),0),2) AS npl_pct
    FROM fact_financing f
    JOIN dim_product p ON f.product_id = p.product_id
    WHERE f.status IN ('Active','Restructured','Defaulted')
    GROUP BY p.product_category ORDER BY balance_mn DESC;
"""))

# 6) Fund flow (sankey): Deposit product -> total pool -> Financing product
data["fund_flow"] = {
    "deposit_sources": data["deposit_mix"],
    "financing_uses": data["financing_mix"],
}

# 7) Channel mix trend by quarter (for stacked area / heatmap)
data["channel_trend"] = clean(q("""
    SELECT d.year_month, t.channel, COUNT(*) AS txn_count
    FROM fact_transactions t JOIN dim_date d ON t.date_id = d.date_id
    GROUP BY d.year_month, t.channel ORDER BY d.year_month, t.channel;
"""))

# 8) Region x month digital adoption heatmap
data["region_digital_heatmap"] = clean(q("""
    SELECT b.region, d.year_month,
           round(100.0*AVG(CASE WHEN t.is_digital_channel THEN 1 ELSE 0 END),1) AS digital_pct
    FROM fact_transactions t
    JOIN dim_date d ON t.date_id = d.date_id
    JOIN dim_branch b ON t.branch_id = b.branch_id
    GROUP BY b.region, d.year_month ORDER BY b.region, d.year_month;
"""))

# 9) Segment breakdown: customers, deposits, financing, NPL by segment
data["segment_summary"] = clean(q("""
    WITH dep AS (
        SELECT c.segment, SUM(ab.closing_balance_sar) AS deposits
        FROM fact_account_balance_monthly ab
        JOIN dim_customer c ON ab.customer_id = c.customer_id
        JOIN (SELECT max(date_id) d FROM fact_account_balance_monthly) l ON ab.date_id = l.d
        GROUP BY c.segment
    ),
    finb AS (
        SELECT c.segment, SUM(f.outstanding_balance_sar) AS financing,
               SUM(CASE WHEN f.is_npl THEN f.outstanding_balance_sar ELSE 0 END) AS npl_bal
        FROM fact_financing f JOIN dim_customer c ON f.customer_id = c.customer_id
        WHERE f.status IN ('Active','Restructured','Defaulted')
        GROUP BY c.segment
    ),
    cnt AS (SELECT segment, COUNT(*) AS n FROM dim_customer GROUP BY segment)
    SELECT cnt.segment, cnt.n AS customers,
           round(dep.deposits/1e6,1) AS deposits_mn,
           round(finb.financing/1e6,1) AS financing_mn,
           round(100.0*finb.npl_bal/NULLIF(finb.financing,0),2) AS npl_pct
    FROM cnt LEFT JOIN dep ON cnt.segment=dep.segment LEFT JOIN finb ON cnt.segment=finb.segment
    ORDER BY deposits_mn DESC;
"""))

# 10) Cohort retention: join-quarter cohort x months-since-join activity rate
data["cohort"] = clean(q("""
    WITH cohorts AS (
        SELECT customer_id, to_char(date_trunc('quarter', join_date), 'YYYY-"Q"Q') AS cohort_q, join_date
        FROM dim_customer WHERE join_date >= '2023-01-01'
    ),
    activity AS (
        SELECT DISTINCT t.customer_id, d.year_month, d.full_date
        FROM fact_transactions t JOIN dim_date d ON t.date_id = d.date_id
    ),
    joined AS (
        SELECT c.cohort_q, c.customer_id,
               FLOOR((a.full_date - c.join_date)/30.44)::int AS month_offset
        FROM cohorts c JOIN activity a ON c.customer_id = a.customer_id
        WHERE a.full_date >= c.join_date
    )
    SELECT cohort_q, month_offset, COUNT(DISTINCT customer_id) AS active_customers
    FROM joined
    WHERE month_offset BETWEEN 0 AND 11
    GROUP BY cohort_q, month_offset ORDER BY cohort_q, month_offset;
"""))
data["cohort_sizes"] = clean(q("""
    SELECT to_char(date_trunc('quarter', join_date), 'YYYY-"Q"Q') AS cohort_q, COUNT(*) AS cohort_size
    FROM dim_customer WHERE join_date >= '2023-01-01' GROUP BY 1 ORDER BY 1;
"""))

# 11) Top branches by growth (deposits Jan2023-ish vs latest)
data["branch_growth"] = clean(q("""
    WITH first_m AS (SELECT min(date_id) d FROM fact_branch_financials_monthly),
         last_m  AS (SELECT max(date_id) d FROM fact_branch_financials_monthly)
    SELECT b.branch_name, b.city,
           round(f.total_deposits_sar/1e6,1) AS start_mn,
           round(l.total_deposits_sar/1e6,1) AS end_mn,
           round(100.0*(l.total_deposits_sar - f.total_deposits_sar)/NULLIF(f.total_deposits_sar,0),1) AS growth_pct
    FROM dim_branch b
    JOIN fact_branch_financials_monthly f ON f.branch_id=b.branch_id AND f.date_id=(SELECT d FROM first_m)
    JOIN fact_branch_financials_monthly l ON l.branch_id=b.branch_id AND l.date_id=(SELECT d FROM last_m)
    ORDER BY growth_pct DESC LIMIT 8;
"""))

# 12) Salary-window vs normal day transaction volume (proof point for a callout stat)
data["salary_effect"] = clean(q("""
    SELECT d.is_salary_window, round(AVG(daily_amt),1) AS avg_daily_amount_mn
    FROM (
        SELECT t.date_id, SUM(t.amount_sar)/1e6 AS daily_amt
        FROM fact_transactions t GROUP BY t.date_id
    ) x JOIN dim_date d ON x.date_id = d.date_id
    GROUP BY d.is_salary_window;
"""))

# 13) Ramadan effect
data["ramadan_effect"] = clean(q("""
    SELECT d.is_ramadan, t.transaction_type, COUNT(*) AS n, round(AVG(t.amount_sar),1) AS avg_amt
    FROM fact_transactions t JOIN dim_date d ON t.date_id=d.date_id
    WHERE t.transaction_type='POS Purchase'
    GROUP BY d.is_ramadan, t.transaction_type;
"""))

# 14) Age group x product ownership (for treemap/heat)
data["age_segment_mix"] = clean(q("""
    SELECT age_group, segment, COUNT(*) AS n FROM dim_customer GROUP BY age_group, segment;
"""))

# 15) Latest headline totals for hero cards
data["headline"] = clean(q("""
    SELECT
      (SELECT round(SUM(closing_balance_sar)/1e6,1) FROM fact_account_balance_monthly WHERE date_id=(SELECT max(date_id) FROM fact_account_balance_monthly)) AS total_deposits_mn,
      (SELECT round(SUM(outstanding_balance_sar)/1e6,1) FROM fact_financing WHERE status IN ('Active','Restructured','Defaulted')) AS total_financing_mn,
      (SELECT COUNT(*) FROM dim_customer) AS total_customers,
      (SELECT COUNT(*) FROM dim_branch) AS total_branches,
      (SELECT round(100.0*AVG(CASE WHEN is_digital_channel THEN 1 ELSE 0 END),1) FROM fact_transactions WHERE date_id >= 20251101) AS digital_pct_recent,
      (SELECT round(AVG(nps_score),1) FROM fact_customer_experience_monthly WHERE date_id >= 20251101) AS nps_recent,
      (SELECT round(100.0*SUM(CASE WHEN is_npl THEN outstanding_balance_sar ELSE 0 END)/NULLIF(SUM(outstanding_balance_sar),0),2)
         FROM fact_financing WHERE status IN ('Active','Restructured','Defaulted')) AS npl_pct_current;
"""))[0]

import os
_base = os.path.join(os.path.dirname(__file__), "..")
_json_path = os.path.join(_base, "dashboard", "data.json")
with open(_json_path, "w") as f:
    json.dump(data, f, default=str)

print("Exported keys:", list(data.keys()))
for k, v in data.items():
    if isinstance(v, list):
        print(f"  {k}: {len(v)} rows")
print("file size KB:", round(os.path.getsize(_json_path)/1024,1))
