-- =========================================================================
-- AMARCO BANK — Analytics Data Warehouse (PostgreSQL)
-- Star schema: dimension + fact tables for retail/commercial banking BI
-- =========================================================================

DROP SCHEMA IF EXISTS amarco CASCADE;
CREATE SCHEMA amarco;
SET search_path TO amarco;

-- -------------------------------------------------------------------------
-- DIMENSION: DATE
-- -------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_id             INT PRIMARY KEY,           -- YYYYMMDD
    full_date           DATE NOT NULL UNIQUE,
    day_name            VARCHAR(10),
    day_of_week         SMALLINT,                  -- 1=Mon .. 7=Sun
    is_weekend          BOOLEAN,                   -- Saudi weekend = Fri/Sat
    day_of_month        SMALLINT,
    month_num           SMALLINT,
    month_name          VARCHAR(10),
    quarter             SMALLINT,
    year                SMALLINT,
    year_month          VARCHAR(7),                -- YYYY-MM
    is_salary_window    BOOLEAN,                   -- 27th-3rd: salary disbursement spike
    is_ramadan          BOOLEAN,
    is_riyadh_season    BOOLEAN,                   -- Oct-Mar entertainment season
    is_public_holiday   BOOLEAN,
    fiscal_quarter_label VARCHAR(10)
);

-- -------------------------------------------------------------------------
-- DIMENSION: BRANCH  (Amarco's physical + digital footprint across KSA)
-- -------------------------------------------------------------------------
CREATE TABLE dim_branch (
    branch_id           SERIAL PRIMARY KEY,
    branch_code         VARCHAR(10) UNIQUE,
    branch_name         VARCHAR(100),
    city                VARCHAR(50),
    region              VARCHAR(50),               -- Riyadh, Makkah, Eastern, etc.
    latitude            NUMERIC(9,6),
    longitude           NUMERIC(9,6),
    branch_type         VARCHAR(30),                -- Flagship / Standard / Digital Hub / SME Center
    open_date           DATE,
    is_active            BOOLEAN DEFAULT TRUE
);

-- -------------------------------------------------------------------------
-- DIMENSION: CUSTOMER
-- -------------------------------------------------------------------------
CREATE TABLE dim_customer (
    customer_id         SERIAL PRIMARY KEY,
    customer_code        VARCHAR(15) UNIQUE,
    segment              VARCHAR(20),               -- Retail / SME / Corporate / Private
    age_group             VARCHAR(10),               -- 18-24,25-34,35-44,45-54,55-64,65+
    gender                VARCHAR(10),
    nationality_group     VARCHAR(10),               -- Saudi / Expat
    city                  VARCHAR(50),
    region                VARCHAR(50),
    acquisition_channel   VARCHAR(30),               -- Branch, Digital, Referral, Partnership
    home_branch_id        INT REFERENCES dim_branch(branch_id),
    join_date              DATE,
    risk_score              SMALLINT,                  -- 300-900 internal credit score
    is_active                BOOLEAN DEFAULT TRUE
);

-- -------------------------------------------------------------------------
-- DIMENSION: PRODUCT
-- -------------------------------------------------------------------------
CREATE TABLE dim_product (
    product_id           SERIAL PRIMARY KEY,
    product_code           VARCHAR(15) UNIQUE,
    product_name           VARCHAR(60),
    product_category        VARCHAR(30),   -- Current Account, Savings, Personal Finance, Auto Finance, Mortgage (Murabaha), Credit Card, SME Finance, Time Deposit
    product_group           VARCHAR(20),   -- Deposit / Financing / Card
    is_shariah_compliant     BOOLEAN DEFAULT TRUE,
    launch_date              DATE
);

-- -------------------------------------------------------------------------
-- DIMENSION: EMPLOYEE
-- -------------------------------------------------------------------------
CREATE TABLE dim_employee (
    employee_id           SERIAL PRIMARY KEY,
    employee_code           VARCHAR(15) UNIQUE,
    full_name                VARCHAR(80),
    role                       VARCHAR(40),
    branch_id                 INT REFERENCES dim_branch(branch_id),
    hire_date                  DATE,
    is_saudi_national            BOOLEAN,
    is_active                    BOOLEAN DEFAULT TRUE
);

-- -------------------------------------------------------------------------
-- FACT: DAILY TRANSACTIONS  (grain: one row per transaction)
-- -------------------------------------------------------------------------
CREATE TABLE fact_transactions (
    transaction_id         BIGSERIAL PRIMARY KEY,
    date_id                 INT REFERENCES dim_date(date_id),
    customer_id              INT REFERENCES dim_customer(customer_id),
    branch_id                 INT REFERENCES dim_branch(branch_id),
    product_id                 INT REFERENCES dim_product(product_id),
    channel                     VARCHAR(20),      -- Branch, ATM, Mobile App, Internet Banking, POS, Contact Center
    transaction_type             VARCHAR(20),      -- Deposit, Withdrawal, Transfer, Bill Payment, POS Purchase, Finance Disbursement, Finance Repayment
    amount_sar                    NUMERIC(14,2),
    is_digital_channel               BOOLEAN
);

-- -------------------------------------------------------------------------
-- FACT: MONTHLY ACCOUNT BALANCE SNAPSHOT (grain: customer x product x month)
-- -------------------------------------------------------------------------
CREATE TABLE fact_account_balance_monthly (
    balance_id              BIGSERIAL PRIMARY KEY,
    date_id                  INT REFERENCES dim_date(date_id),   -- month-end snapshot date
    customer_id               INT REFERENCES dim_customer(customer_id),
    branch_id                  INT REFERENCES dim_branch(branch_id),
    product_id                  INT REFERENCES dim_product(product_id),
    opening_balance_sar            NUMERIC(14,2),
    closing_balance_sar             NUMERIC(14,2),
    avg_daily_balance_sar             NUMERIC(14,2)
);

-- -------------------------------------------------------------------------
-- FACT: FINANCING / LOANS BOOK  (grain: one row per financing contract)
-- -------------------------------------------------------------------------
CREATE TABLE fact_financing (
    financing_id              BIGSERIAL PRIMARY KEY,
    origination_date_id         INT REFERENCES dim_date(date_id),
    customer_id                  INT REFERENCES dim_customer(customer_id),
    branch_id                     INT REFERENCES dim_branch(branch_id),
    product_id                     INT REFERENCES dim_product(product_id),
    principal_amount_sar             NUMERIC(14,2),
    profit_rate_pct                   NUMERIC(5,2),     -- Shariah "profit rate" instead of interest
    tenor_months                       SMALLINT,
    status                               VARCHAR(20),      -- Active, Closed, Defaulted, Restructured
    outstanding_balance_sar               NUMERIC(14,2),
    is_npl                                  BOOLEAN DEFAULT FALSE,  -- Non-performing (90+ days past due)
    days_past_due                            SMALLINT DEFAULT 0,
    closed_date_id                            INT REFERENCES dim_date(date_id)
);

-- -------------------------------------------------------------------------
-- FACT: BRANCH FINANCIALS  (grain: branch x month — P&L rollup)
-- -------------------------------------------------------------------------
CREATE TABLE fact_branch_financials_monthly (
    record_id                BIGSERIAL PRIMARY KEY,
    date_id                    INT REFERENCES dim_date(date_id),
    branch_id                    INT REFERENCES dim_branch(branch_id),
    total_deposits_sar             NUMERIC(16,2),
    total_financing_sar             NUMERIC(16,2),
    net_profit_income_sar             NUMERIC(14,2),   -- "Net Financing Income" (Islamic banking equiv of NII)
    fee_income_sar                     NUMERIC(14,2),
    operating_expense_sar                NUMERIC(14,2),
    active_customers                       INT,
    new_customers                           INT,
    fte_count                                SMALLINT
);

-- -------------------------------------------------------------------------
-- FACT: CUSTOMER EXPERIENCE  (grain: branch x month survey rollup)
-- -------------------------------------------------------------------------
CREATE TABLE fact_customer_experience_monthly (
    record_id            BIGSERIAL PRIMARY KEY,
    date_id                INT REFERENCES dim_date(date_id),
    branch_id                INT REFERENCES dim_branch(branch_id),
    segment                    VARCHAR(20),
    nps_score                    NUMERIC(5,1),      -- -100 to 100
    csat_score                    NUMERIC(4,2),    -- 1-5
    complaints_count                INT,
    avg_resolution_hours             NUMERIC(6,2)
);

-- -------------------------------------------------------------------------
-- INDEXES for query performance
-- -------------------------------------------------------------------------
CREATE INDEX idx_txn_date       ON fact_transactions(date_id);
CREATE INDEX idx_txn_customer   ON fact_transactions(customer_id);
CREATE INDEX idx_txn_branch     ON fact_transactions(branch_id);
CREATE INDEX idx_txn_product    ON fact_transactions(product_id);
CREATE INDEX idx_bal_date       ON fact_account_balance_monthly(date_id);
CREATE INDEX idx_bal_customer   ON fact_account_balance_monthly(customer_id);
CREATE INDEX idx_fin_date       ON fact_financing(origination_date_id);
CREATE INDEX idx_fin_status     ON fact_financing(status);
CREATE INDEX idx_fin_branch     ON fact_financing(branch_id);
CREATE INDEX idx_brfin_date     ON fact_branch_financials_monthly(date_id);
CREATE INDEX idx_cust_segment   ON dim_customer(segment);
CREATE INDEX idx_cust_branch    ON dim_customer(home_branch_id);
