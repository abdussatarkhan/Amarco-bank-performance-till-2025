# Amarco Bank — Power BI Setup Guide

This guide gets you from the PostgreSQL database to a working Power BI report.
Everything here assumes you've already run the SQL scripts in `/sql` against a
PostgreSQL instance (see `README.md` in the project root for the full setup).

---

## 1. Connect Power BI Desktop to PostgreSQL

1. Install the **Npgsql** driver if prompted (Power BI will ask on first connect).
2. `Get Data` → `More...` → `Database` → `PostgreSQL database`.
3. Server: `localhost` (or your host), Database: `amarco_bank`.
4. Data Connectivity mode: **Import** (recommended for this data volume — ~2.7M
   rows total fits comfortably in Import mode with room to spare; DirectQuery
   works too if you want live refresh against Postgres, but the visuals in
   this report don't need real-time data).
5. In the Navigator, expand the `amarco` schema and select the **views**, not
   the raw tables:
   - `vw_transactions` *(or, for large-scale performance, `vw_daily_txn_summary` — see note below)*
   - `vw_balances`
   - `vw_financing`
   - `vw_branch_financials`
   - `vw_customer_experience`
   - `vw_executive_monthly_kpi`
   - `dim_date`, `dim_branch`, `dim_customer`, `dim_product`, `dim_employee`

> **Performance note:** `vw_transactions` is transaction-grain (2.2M+ rows
> pre-joined). It's fine to import directly at this scale, but if you extend
> the generator to a larger dataset, switch to `vw_daily_txn_summary`
> (pre-aggregated to day × branch × channel × type) for a much lighter model,
> and drop down to transaction grain only when a visual truly needs it.

---

## 2. Build the data model (star schema)

Power BI will auto-detect some relationships from the views' shared column
names, but **verify and correct them manually** in Model view. Since the views
already carry descriptive attributes (branch name, product category, etc.),
the cleanest approach is actually a **hybrid model**:

- Keep `dim_date`, `dim_branch`, `dim_customer`, `dim_product` as proper
  dimension tables.
- Connect each fact view to those dimensions via the `_id` keys.

Relationships to create (all **one-to-many**, single direction, dimension →
fact):

| From (dimension)     | To (fact)                        | Key            |
|---|---|---|
| `dim_date`            | `vw_transactions`                 | `full_date` ↔ snapshot date field* |
| `dim_branch`          | `vw_transactions`                 | `branch_id`    |
| `dim_customer`        | `vw_transactions`                 | `customer_id`  |
| `dim_product`         | `vw_transactions`                 | `product_id`   |
| `dim_date`            | `vw_balances`                     | `full_date`    |
| `dim_date`            | `vw_financing`                    | `full_date` (origination) |
| `dim_date`            | `vw_branch_financials`            | `full_date`    |
| `dim_date`            | `vw_customer_experience`          | `full_date`    |

\* Since the views already denormalize the date attributes, the simplest
option is actually to **mark `dim_date` as a Date Table** (Modeling → Mark as
date table → pick `full_date`) and relate it to each fact view on the
matching date column. This gives you native time-intelligence functions
(`TOTALYTD`, `SAMEPERIODLASTYEAR`, etc.) without re-deriving year/month logic
in DAX.

Alternatively — and this is what the DAX measures below assume — treat
**`vw_executive_monthly_kpi`** as a standalone, already-aggregated fact table
for headline KPI cards, and use the grain-level views only for the
drill-down visuals (branch map, transaction detail, cohort analysis, etc.).
This two-speed model (one pre-aggregated "fast" table for cards + trends, one
detailed set of views for exploration) is exactly what a real bank BI team
would do to keep report load times low.

Set relationship cardinality to **Single** direction, dimension-to-fact, to
avoid ambiguous filter paths — especially important once both `dim_branch`
and `dim_date` touch multiple fact views.

---

## 3. Recommended visual-to-table mapping

| Visual | Source |
|---|---|
| Executive KPI cards (Deposits, Financing, NPL%, Digital%, NPS) | `vw_executive_monthly_kpi` |
| Deposits/Financing trend line | `vw_executive_monthly_kpi` |
| Branch map (bubble map, filled map) | `vw_branch_financials` + `dim_branch` lat/long |
| Transaction channel/type breakdown | `vw_daily_txn_summary` |
| Loan book / NPL drill-down | `vw_financing` |
| Customer segment analysis | `vw_balances` + `dim_customer` |
| NPS / CSAT trend | `vw_customer_experience` |
| Cohort retention | Build from `vw_transactions` + `dim_customer.join_date` using the DAX cohort pattern below, or import the `cohort` table already computed in `/dashboard/data.json` as a static reference table |

---

## 4. Suggested report pages

1. **Executive Summary** — headline KPI cards, deposits/financing trend,
   NPL gauge, digital adoption gauge, YoY comparison cards.
2. **Branch Performance** — map, branch ranking table, cost-to-income /
   loan-to-deposit by branch, drill-through to branch detail page.
3. **Digital & Channels** — channel mix over time, digital adoption by
   region, Ramadan/salary-window seasonality callouts.
4. **Portfolio & Risk** — financing mix by product, NPL trend, risk-score
   distribution, days-past-due buckets.
5. **Customer Insights** — segment positioning, cohort retention, NPS/CSAT
   trend, acquisition channel effectiveness.

Use a consistent theme (see `/dashboard` for the color palette used in the
companion web dashboard — ink navy background works for a "dark mode"
executive report; for a client-facing report, a light theme with the same
gold/jade accent works too). Import a custom Power BI theme JSON with:
`"dataColors": ["#C9A227","#279073","#4FD1C5","#C1554A","#D8C39C","#8B93A1"]`.
