# Amarco Bank — DAX Measures Library

Organized into a `_Measures` table (best practice: create a disconnected
measure table in Power BI so these aren't scattered across fact tables).
Copy these into a new table via `Enter Data` (empty), name it `_Measures`,
then add each measure below to it.

Assumes `dim_date` is marked as the model's Date Table on `full_date`.

---

## Deposits & Balance Sheet

```dax
Total Deposits (SAR) =
SUM ( vw_balances[closing_balance_sar] )
```

```dax
Total Deposits (SAR mn) =
DIVIDE ( [Total Deposits (SAR)], 1000000 )
```

```dax
Deposits YoY Growth % =
VAR CurrentVal = [Total Deposits (SAR)]
VAR PriorVal =
    CALCULATE ( [Total Deposits (SAR)], SAMEPERIODLASTYEAR ( dim_date[full_date] ) )
RETURN
    DIVIDE ( CurrentVal - PriorVal, PriorVal )
```

```dax
Deposits MoM Growth % =
VAR CurrentVal = [Total Deposits (SAR)]
VAR PriorVal =
    CALCULATE ( [Total Deposits (SAR)], DATEADD ( dim_date[full_date], -1, MONTH ) )
RETURN
    DIVIDE ( CurrentVal - PriorVal, PriorVal )
```

```dax
CASA Ratio % =
-- Current + Savings Accounts as a share of total deposits (a core banking KPI:
-- higher CASA = cheaper funding cost, since current/savings pay little to no profit rate)
VAR CASA =
    CALCULATE (
        [Total Deposits (SAR)],
        vw_balances[product_category] IN { "Current Account", "Savings" }
    )
RETURN
    DIVIDE ( CASA, [Total Deposits (SAR)] )
```

---

## Financing / Loan Book

```dax
Total Financing Book (SAR) =
CALCULATE (
    SUM ( vw_financing[outstanding_balance_sar] ),
    vw_financing[status] IN { "Active", "Restructured", "Defaulted" }
)
```

```dax
Loan-to-Deposit Ratio % =
DIVIDE ( [Total Financing Book (SAR)], [Total Deposits (SAR)] )
```

```dax
NPL Balance (SAR) =
CALCULATE (
    SUM ( vw_financing[outstanding_balance_sar] ),
    vw_financing[is_npl] = TRUE
)
```

```dax
NPL Ratio % =
DIVIDE ( [NPL Balance (SAR)], [Total Financing Book (SAR)] )
```

```dax
NPL Ratio % (Flag) =
-- Traffic-light helper for conditional formatting: Saudi banking sector
-- comfort zone is roughly <2.5%; flag anything above.
VAR R = [NPL Ratio %]
RETURN
    IF ( R > 0.025, "⚠ Above threshold", "✓ Within range" )
```

```dax
Average Financing Ticket Size (SAR) =
AVERAGE ( vw_financing[principal_amount_sar] )
```

```dax
Financing Originations (Count) =
CALCULATE (
    DISTINCTCOUNT ( vw_financing[financing_id] ),
    USERELATIONSHIP ( dim_date[full_date], vw_financing[origination_date] )
)
```

---

## Profitability

```dax
Net Financing Income (SAR) =
SUM ( vw_branch_financials[net_profit_income_sar] )
```

```dax
Fee Income (SAR) =
SUM ( vw_branch_financials[fee_income_sar] )
```

```dax
Total Revenue (SAR) =
[Net Financing Income (SAR)] + [Fee Income (SAR)]
```

```dax
Operating Expense (SAR) =
SUM ( vw_branch_financials[operating_expense_sar] )
```

```dax
Net Income (SAR) =
[Total Revenue (SAR)] - [Operating Expense (SAR)]
```

```dax
Cost-to-Income Ratio % =
DIVIDE ( [Operating Expense (SAR)], [Total Revenue (SAR)] )
```

```dax
Net Interest Margin Proxy % =
-- NII as a % of the financing book — a simplified proxy for NIM since we
-- don't model average earning-asset balances at daily granularity.
DIVIDE ( [Net Financing Income (SAR)], [Total Financing Book (SAR)] )
```

---

## Digital Adoption & Channels

```dax
Digital Transaction Share % =
VAR DigitalTxns =
    CALCULATE ( COUNTROWS ( vw_transactions ), vw_transactions[is_digital_channel] = TRUE )
VAR AllTxns = COUNTROWS ( vw_transactions )
RETURN
    DIVIDE ( DigitalTxns, AllTxns )
```

```dax
Total Transactions =
COUNTROWS ( vw_transactions )
```

```dax
Total Transaction Value (SAR) =
SUM ( vw_transactions[amount_sar] )
```

```dax
Avg Transaction Value (SAR) =
AVERAGE ( vw_transactions[amount_sar] )
```

```dax
Digital Adoption YoY (pp) =
-- "pp" = percentage points, the correct unit for comparing two percentages
VAR CurrentShare = [Digital Transaction Share %]
VAR PriorShare =
    CALCULATE ( [Digital Transaction Share %], SAMEPERIODLASTYEAR ( dim_date[full_date] ) )
RETURN
    ( CurrentShare - PriorShare ) * 100
```

---

## Customer & Segment

```dax
Active Customers =
DISTINCTCOUNT ( vw_transactions[customer_id] )
```

```dax
New Customers (Period) =
CALCULATE (
    DISTINCTCOUNT ( dim_customer[customer_id] ),
    dim_customer[join_date] >= MIN ( dim_date[full_date] ),
    dim_customer[join_date] <= MAX ( dim_date[full_date] )
)
```

```dax
Customer Acquisition Rate =
DIVIDE ( [New Customers (Period)], [Active Customers] )
```

```dax
Avg NPS =
AVERAGE ( vw_customer_experience[nps_score] )
```

```dax
Avg CSAT =
AVERAGE ( vw_customer_experience[csat_score] )
```

```dax
Complaint Rate (per 1,000 customers) =
DIVIDE ( SUM ( vw_customer_experience[complaints_count] ), [Active Customers] ) * 1000
```

```dax
Avg Resolution Time (Hours) =
AVERAGE ( vw_customer_experience[avg_resolution_hours] )
```

---

## Seasonality Callouts (great for narrative annotations in the report)

```dax
Ramadan Spend Uplift % =
VAR RamadanAvg =
    CALCULATE ( [Avg Transaction Value (SAR)], dim_date[is_ramadan] = TRUE )
VAR NonRamadanAvg =
    CALCULATE ( [Avg Transaction Value (SAR)], dim_date[is_ramadan] = FALSE )
RETURN
    DIVIDE ( RamadanAvg - NonRamadanAvg, NonRamadanAvg )
```

```dax
Salary Window Txn Share % =
VAR SalaryTxns =
    CALCULATE ( COUNTROWS ( vw_transactions ), dim_date[is_salary_window] = TRUE )
RETURN
    DIVIDE ( SalaryTxns, [Total Transactions] )
```

---

## Time Intelligence (require `dim_date` marked as Date Table)

```dax
Deposits YTD (SAR) =
TOTALYTD ( [Total Deposits (SAR)], dim_date[full_date] )
```

```dax
Deposits Rolling 3M Avg (SAR) =
AVERAGEX (
    DATESINPERIOD ( dim_date[full_date], MAX ( dim_date[full_date] ), -3, MONTH ),
    [Total Deposits (SAR)]
)
```

```dax
Deposits 12M CAGR % =
VAR StartVal =
    CALCULATE ( [Total Deposits (SAR)], DATEADD ( dim_date[full_date], -12, MONTH ) )
VAR EndVal = [Total Deposits (SAR)]
RETURN
    DIVIDE ( EndVal, StartVal ) - 1
```

---

## Notes on measure design

- Every ratio measure uses `DIVIDE()` instead of `/` to avoid divide-by-zero
  errors silently breaking visuals — this is a habit worth calling out
  explicitly if you're walking a recruiter through the file.
- `SAMEPERIODLASTYEAR` / `DATEADD` requires an unbroken, contiguous date
  table — `dim_date` covers every calendar day 2023-01-01 to 2025-12-31, so
  this works out of the box.
- Where a fact view has two date roles (e.g. `vw_financing` has both an
  origination date and a closed date), only one relationship can be *active*
  at a time. Use `USERELATIONSHIP()` inside a measure to activate the
  inactive one when you need it (see `Financing Originations (Count)` above).
