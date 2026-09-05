#!/usr/bin/env bash
# =============================================================================
# Amarco Bank — one-command database setup
# Usage:  ./scripts/00_setup_database.sh [db_name] [pg_user]
# Requires: PostgreSQL server running and accessible; psql on PATH.
# =============================================================================
set -euo pipefail

DB_NAME="${1:-amarco_bank}"
PG_USER="${2:-postgres}"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="$PROJECT_ROOT/data"
SQL_DIR="$PROJECT_ROOT/sql"

echo ">> Creating database '$DB_NAME' (if it doesn't already exist)..."
psql -U "$PG_USER" -tc "SELECT 1 FROM pg_database WHERE datname = '$DB_NAME'" | grep -q 1 \
  || psql -U "$PG_USER" -c "CREATE DATABASE $DB_NAME"

echo ">> Building schema..."
psql -U "$PG_USER" -d "$DB_NAME" -f "$SQL_DIR/01_schema.sql"

echo ">> Decompressing large transaction file (kept gzipped in the repo for GitHub's 100MB limit)..."
TMP_TXN="$(mktemp -t amarco_fact_transactions_XXXX.csv)"
gunzip -k -c "$DATA_DIR/fact_transactions.csv.gz" > "$TMP_TXN"
CLEANUP_TXN=1

echo ">> Loading dimension tables..."
psql -U "$PG_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 <<SQL
SET search_path TO amarco;
\copy dim_date FROM '$DATA_DIR/dim_date.csv' WITH (FORMAT csv, HEADER true);
\copy dim_branch(branch_id,branch_code,branch_name,city,region,latitude,longitude,branch_type,open_date,is_active) FROM '$DATA_DIR/dim_branch.csv' WITH (FORMAT csv, HEADER true);
\copy dim_product(product_id,product_code,product_name,product_category,product_group,is_shariah_compliant,launch_date) FROM '$DATA_DIR/dim_product.csv' WITH (FORMAT csv, HEADER true);
\copy dim_employee(employee_id,employee_code,full_name,role,branch_id,hire_date,is_saudi_national,is_active) FROM '$DATA_DIR/dim_employee.csv' WITH (FORMAT csv, HEADER true);
\copy dim_customer(customer_id,customer_code,segment,age_group,gender,nationality_group,acquisition_channel,home_branch_id,join_date,risk_score,city,region,is_active) FROM '$DATA_DIR/dim_customer.csv' WITH (FORMAT csv, HEADER true);
SQL

echo ">> Loading fact tables (this includes ~2.7M rows — may take a minute)..."
psql -U "$PG_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 <<SQL
SET search_path TO amarco;
\copy fact_account_balance_monthly(balance_id,date_id,customer_id,branch_id,product_id,opening_balance_sar,closing_balance_sar,avg_daily_balance_sar) FROM '$DATA_DIR/fact_account_balance_monthly.csv' WITH (FORMAT csv, HEADER true);
\copy fact_financing(financing_id,origination_date_id,customer_id,branch_id,product_id,principal_amount_sar,profit_rate_pct,tenor_months,status,outstanding_balance_sar,is_npl,days_past_due,closed_date_id) FROM '$DATA_DIR/fact_financing.csv' WITH (FORMAT csv, HEADER true, NULL '');
\copy fact_branch_financials_monthly(record_id,date_id,branch_id,total_deposits_sar,total_financing_sar,net_profit_income_sar,fee_income_sar,operating_expense_sar,active_customers,new_customers,fte_count) FROM '$DATA_DIR/fact_branch_financials_monthly.csv' WITH (FORMAT csv, HEADER true);
\copy fact_customer_experience_monthly(record_id,date_id,branch_id,segment,nps_score,csat_score,complaints_count,avg_resolution_hours) FROM '$DATA_DIR/fact_customer_experience_monthly.csv' WITH (FORMAT csv, HEADER true);
\copy fact_transactions(transaction_id,date_id,customer_id,branch_id,product_id,channel,transaction_type,amount_sar,is_digital_channel) FROM '$TMP_TXN' WITH (FORMAT csv, HEADER true);
SQL

if [ "$CLEANUP_TXN" = "1" ]; then rm -f "$TMP_TXN"; fi

echo ">> Resetting sequences..."
psql -U "$PG_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 <<SQL
SET search_path TO amarco;
SELECT setval('dim_branch_branch_id_seq', (SELECT max(branch_id) FROM dim_branch));
SELECT setval('dim_product_product_id_seq', (SELECT max(product_id) FROM dim_product));
SELECT setval('dim_employee_employee_id_seq', (SELECT max(employee_id) FROM dim_employee));
SELECT setval('dim_customer_customer_id_seq', (SELECT max(customer_id) FROM dim_customer));
SELECT setval('fact_transactions_transaction_id_seq', (SELECT max(transaction_id) FROM fact_transactions));
SELECT setval('fact_account_balance_monthly_balance_id_seq', (SELECT max(balance_id) FROM fact_account_balance_monthly));
SELECT setval('fact_financing_financing_id_seq', (SELECT max(financing_id) FROM fact_financing));
SELECT setval('fact_branch_financials_monthly_record_id_seq', (SELECT max(record_id) FROM fact_branch_financials_monthly));
SELECT setval('fact_customer_experience_monthly_record_id_seq', (SELECT max(record_id) FROM fact_customer_experience_monthly));
SQL

echo ">> Building BI views..."
psql -U "$PG_USER" -d "$DB_NAME" -f "$SQL_DIR/02_bi_views.sql"

echo ""
echo "✅ Done. Database '$DB_NAME' is ready."
echo "   Connect Power BI to it, or open dashboard/index.html for the web dashboard."
