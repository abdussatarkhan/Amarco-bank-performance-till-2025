-- =========================================================================
-- AMARCO BANK — BI Views
-- Power BI should connect to these views (not raw fact tables) for a
-- clean star schema, pre-joined descriptive attributes, and lighter
-- refresh footprint on the biggest fact (transactions).
-- =========================================================================
SET search_path TO amarco;

-- -------------------------------------------------------------------------
-- 1) vw_transactions — transaction grain enriched with descriptive attrs
-- -------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_transactions AS
SELECT
    t.transaction_id, t.amount_sar, t.channel, t.transaction_type, t.is_digital_channel,
    d.full_date, d.year, d.month_num, d.month_name, d.year_month, d.quarter,
    d.is_weekend, d.is_ramadan, d.is_riyadh_season, d.is_salary_window,
    c.customer_id, c.segment, c.age_group, c.gender, c.nationality_group, c.acquisition_channel,
    b.branch_id, b.branch_name, b.city, b.region, b.branch_type,
    p.product_id, p.product_name, p.product_category, p.product_group
FROM fact_transactions t
JOIN dim_date d      ON t.date_id = d.date_id
JOIN dim_customer c   ON t.customer_id = c.customer_id
JOIN dim_branch b      ON t.branch_id = b.branch_id
JOIN dim_product p      ON t.product_id = p.product_id;

-- -------------------------------------------------------------------------
-- 2) vw_daily_txn_summary — pre-aggregated daily volumes (fast Power BI import)
-- -------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_daily_txn_summary AS
SELECT
    d.date_id, d.full_date, d.year, d.month_num, d.year_month, d.quarter,
    d.is_weekend, d.is_ramadan, d.is_riyadh_season, d.is_salary_window,
    b.branch_id, b.city, b.region, b.branch_type,
    t.channel, t.transaction_type, t.is_digital_channel,
    COUNT(*)                    AS txn_count,
    SUM(t.amount_sar)            AS txn_amount_sar,
    COUNT(DISTINCT t.customer_id) AS active_customers
FROM fact_transactions t
JOIN dim_date d   ON t.date_id = d.date_id
JOIN dim_branch b  ON t.branch_id = b.branch_id
GROUP BY d.date_id, d.full_date, d.year, d.month_num, d.year_month, d.quarter,
         d.is_weekend, d.is_ramadan, d.is_riyadh_season, d.is_salary_window,
         b.branch_id, b.city, b.region, b.branch_type,
         t.channel, t.transaction_type, t.is_digital_channel;

-- -------------------------------------------------------------------------
-- 3) vw_balances — monthly balances enriched
-- -------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_balances AS
SELECT
    ab.balance_id, d.full_date AS snapshot_date, d.year, d.month_num, d.year_month, d.quarter,
    c.customer_id, c.segment, c.age_group, c.acquisition_channel, c.join_date,
    b.branch_id, b.branch_name, b.city, b.region,
    p.product_id, p.product_name, p.product_category, p.product_group,
    ab.opening_balance_sar, ab.closing_balance_sar, ab.avg_daily_balance_sar
FROM fact_account_balance_monthly ab
JOIN dim_date d     ON ab.date_id = d.date_id
JOIN dim_customer c  ON ab.customer_id = c.customer_id
JOIN dim_branch b     ON ab.branch_id = b.branch_id
JOIN dim_product p     ON ab.product_id = p.product_id;

-- -------------------------------------------------------------------------
-- 4) vw_financing — loan book enriched with days-since-origination
-- -------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_financing AS
SELECT
    f.financing_id, f.status, f.principal_amount_sar, f.profit_rate_pct, f.tenor_months,
    f.outstanding_balance_sar, f.is_npl, f.days_past_due,
    d.full_date AS origination_date, d.year AS origination_year, d.year_month AS origination_year_month,
    c.customer_id, c.segment, c.age_group, c.risk_score,
    b.branch_id, b.branch_name, b.city, b.region,
    p.product_id, p.product_name, p.product_category
FROM fact_financing f
JOIN dim_date d     ON f.origination_date_id = d.date_id
JOIN dim_customer c  ON f.customer_id = c.customer_id
JOIN dim_branch b     ON f.branch_id = b.branch_id
JOIN dim_product p     ON f.product_id = p.product_id;

-- -------------------------------------------------------------------------
-- 5) vw_branch_financials — monthly P&L per branch enriched
-- -------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_branch_financials AS
SELECT
    bf.record_id, d.full_date AS period_end, d.year, d.month_num, d.year_month, d.quarter,
    b.branch_id, b.branch_name, b.city, b.region, b.branch_type,
    bf.total_deposits_sar, bf.total_financing_sar, bf.net_profit_income_sar,
    bf.fee_income_sar, bf.operating_expense_sar,
    (bf.net_profit_income_sar + bf.fee_income_sar - bf.operating_expense_sar) AS net_income_sar,
    bf.active_customers, bf.new_customers, bf.fte_count,
    CASE WHEN bf.total_deposits_sar > 0
         THEN bf.total_financing_sar / bf.total_deposits_sar END AS loan_to_deposit_ratio,
    CASE WHEN (bf.net_profit_income_sar + bf.fee_income_sar) > 0
         THEN bf.operating_expense_sar / (bf.net_profit_income_sar + bf.fee_income_sar) END AS cost_to_income_ratio
FROM fact_branch_financials_monthly bf
JOIN dim_date d   ON bf.date_id = d.date_id
JOIN dim_branch b  ON bf.branch_id = b.branch_id;

-- -------------------------------------------------------------------------
-- 6) vw_customer_experience — CX enriched
-- -------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_customer_experience AS
SELECT
    cx.record_id, d.full_date AS period_end, d.year, d.month_num, d.year_month, d.quarter,
    b.branch_id, b.branch_name, b.city, b.region,
    cx.segment, cx.nps_score, cx.csat_score, cx.complaints_count, cx.avg_resolution_hours
FROM fact_customer_experience_monthly cx
JOIN dim_date d   ON cx.date_id = d.date_id
JOIN dim_branch b  ON cx.branch_id = b.branch_id;

-- -------------------------------------------------------------------------
-- 7) vw_executive_monthly_kpi — bank-wide monthly KPI rollup (one row/month)
--    This is the single most useful table for headline dashboard cards.
-- -------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_executive_monthly_kpi AS
WITH deposits AS (
    SELECT d.year_month,
           SUM(ab.closing_balance_sar) AS total_deposits_sar
    FROM fact_account_balance_monthly ab
    JOIN dim_date d ON ab.date_id = d.date_id
    JOIN dim_product p ON ab.product_id = p.product_id AND p.product_group = 'Deposit'
    GROUP BY d.year_month
),
financing AS (
    SELECT d.year_month,
           SUM(bf.total_financing_sar) AS total_financing_sar,
           SUM(bf.net_profit_income_sar) AS net_profit_income_sar,
           SUM(bf.fee_income_sar) AS fee_income_sar,
           SUM(bf.operating_expense_sar) AS operating_expense_sar,
           SUM(bf.active_customers) AS active_customers,
           SUM(bf.new_customers) AS new_customers
    FROM fact_branch_financials_monthly bf
    JOIN dim_date d ON bf.date_id = d.date_id
    GROUP BY d.year_month
),
months AS (
    SELECT DISTINCT year_month, (date_trunc('month', full_date) + INTERVAL '1 month - 1 day')::date AS month_end
    FROM dim_date
),
npl AS (
    -- cumulative book as of each month-end: every loan originated on/before that
    -- month whose (current, final) status keeps it on the books
    SELECT m.year_month,
           SUM(CASE WHEN f.status IN ('Active','Restructured','Defaulted')
                     AND fo.full_date <= m.month_end THEN f.outstanding_balance_sar ELSE 0 END) AS open_book_sar,
           SUM(CASE WHEN f.is_npl
                     AND fo.full_date <= m.month_end THEN f.outstanding_balance_sar ELSE 0 END) AS npl_balance_sar
    FROM months m
    CROSS JOIN fact_financing f
    JOIN dim_date fo ON f.origination_date_id = fo.date_id
    GROUP BY m.year_month
),
digital AS (
    SELECT d.year_month,
           AVG(CASE WHEN t.is_digital_channel THEN 1.0 ELSE 0 END) AS digital_txn_share,
           COUNT(*) AS txn_count,
           SUM(t.amount_sar) AS txn_amount_sar
    FROM fact_transactions t
    JOIN dim_date d ON t.date_id = d.date_id
    GROUP BY d.year_month
),
cx AS (
    SELECT d.year_month, AVG(cx.nps_score) AS avg_nps, AVG(cx.csat_score) AS avg_csat
    FROM fact_customer_experience_monthly cx
    JOIN dim_date d ON cx.date_id = d.date_id
    GROUP BY d.year_month
)
SELECT
    dep.year_month, dep.total_deposits_sar,
    fin.total_financing_sar, fin.net_profit_income_sar, fin.fee_income_sar, fin.operating_expense_sar,
    fin.active_customers, fin.new_customers,
    npl.open_book_sar, npl.npl_balance_sar,
    CASE WHEN npl.open_book_sar > 0 THEN npl.npl_balance_sar / npl.open_book_sar END AS npl_ratio,
    dig.digital_txn_share, dig.txn_count, dig.txn_amount_sar,
    cxv.avg_nps, cxv.avg_csat
FROM deposits dep
LEFT JOIN financing fin ON dep.year_month = fin.year_month
LEFT JOIN npl        ON dep.year_month = npl.year_month
LEFT JOIN digital dig ON dep.year_month = dig.year_month
LEFT JOIN cx cxv      ON dep.year_month = cxv.year_month
ORDER BY dep.year_month;
