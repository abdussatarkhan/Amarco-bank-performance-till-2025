# Amarco Bank — Enterprise Performance Analytics

**A full-stack banking analytics project:** synthetic data engineering → PostgreSQL
data warehouse → Power BI semantic layer → a custom interactive dashboard.

> Amarco Bank is a **fictional** Saudi retail/commercial bank. Every figure in
> this project is synthetically generated (see [Methodology](#methodology))
> to demonstrate an end-to-end analytics workflow without using any real
> institution's data.

---

## 📊 Dashboard Preview

> **[▶ Open the live dashboard](dashboard/index.html)** — a fully interactive, self-contained HTML page powered by D3.js.

### Command Center — KPI Overview
![KPI hero section showing SAR 13.63 Bn deposits, 10.9 Bn financing book, 62.7% digital share, and NPS 47.0](screenshots/01_dashboard_hero.png)

### Branch Network & Capital Flow
![KSA branch footprint bubble map across 14 cities and deposits-to-financing allocation Sankey diagram](screenshots/03_branch_network.png)

### Growth Trajectory
![3-year deposits and financing book growth chart with Ramadan seasonality bands and branch profitability milestone](screenshots/04_growth_trajectory.png)

### Digital Transformation
![62.7% digital adoption donut gauge and channel mix stacked area chart showing Mobile App overtaking Branch](screenshots/05_digital_transformation.png)

### Portfolio Health & Customer Retention
![NPL ratio at 0.61%, financing mix by product, cohort retention heatmap, and regional digital adoption bars](screenshots/06_portfolio_retention.png)

### Segment Mix & Branch Leaders
![Customer segment positioning scatter plot and top branches by deposit growth bar chart](screenshots/07_segment_leaders.png)

<details>
<summary>📸 Full Dashboard View (click to expand)</summary>

![Full end-to-end dashboard view showing all 7 sections](screenshots/02_dashboard_full.png)

</details>

---

## The story the data tells

Over a simulated 3-year period (Jan 2023 – Dec 2025), Amarco Bank:

| Metric | Jan 2023 | Dec 2025 | Change |
|---|---|---|---|
| Total deposits | SAR 3.9 Bn | SAR 13.6 Bn | **+249%** |
| Financing book (open) | ~SAR 0 (new) | SAR 10.9 Bn | Loan-to-deposit ratio settles at ~80% |
| NPL ratio | — | 0.6%* | Well inside the ~2.5% sector comfort zone |
| Digital transaction share | 35.8% | 63.0% | +27.2 points, tracking a Vision 2030-style digital push |
| Net Promoter Score | 26.8 | 47.5 | +20.7 points |
| Branch network profitability | Investment phase | **Breakeven reached mid-2025** | Path-to-profitability arc |

*NPL ratio rises to ~1.9% as the book seasons in year one, then dilutes down as
volume scales faster than defaults — a realistic portfolio-maturity curve,
not a flat assumption.

This narrative arc (rapid deposit growth, a book that scales responsibly,
digital transformation, improving customer sentiment, a path to branch
profitability) is what every visual in this project is built to surface.

---

## Architecture

```
                     ┌─────────────────────────┐
                     │   Python data engine     │
                     │  (NumPy/Pandas, seeded)  │
                     │  realistic seasonality:  │
                     │  Ramadan, salary windows,│
                     │  digital-adoption curve, │
                     │  portfolio-seasoning NPL │
                     └───────────┬─────────────┘
                                 │ CSV
                                 ▼
                     ┌─────────────────────────┐
                     │      PostgreSQL 16       │
                     │   star schema warehouse  │
                     │  5 dims · 5 facts · 7 BI │
                     │          views           │
                     └───────────┬─────────────┘
                     ┌───────────┴─────────────┐
                     ▼                         ▼
          ┌─────────────────────┐   ┌───────────────────────┐
          │      Power BI        │   │  Standalone JSON       │
          │  semantic model +    │   │  export → custom D3.js │
          │  30+ DAX measures    │   │  interactive dashboard │
          └─────────────────────┘   └───────────────────────┘
```

**Why two front ends?** Power BI is the tool recruiters expect to see named
on a data analyst résumé, and the `/powerbi` folder gives you a real,
working semantic model to build from. The **web dashboard** (`/dashboard`)
exists because Power BI's native visual library can't do bespoke sankey fund
flows, cohort heatmaps, or a branch constellation map — and because a link
you can drop straight into a LinkedIn post beats a screenshot of a `.pbix`
file every time.

---

## Data model

Star schema, 5 dimensions + 5 facts (`/sql/01_schema.sql`):

- **`dim_date`** — every day 2023–2025, with Saudi-specific flags: weekend
  (Fri/Sat), Ramadan windows, Riyadh Season, salary-disbursement window.
- **`dim_branch`** — 35 branches across 14 Saudi cities, with lat/long,
  branch format (Flagship / Standard / Digital Hub / SME Center).
- **`dim_customer`** — 12,000 customers across Retail/SME/Corporate/Private
  segments, with acquisition channel, risk score, join date.
- **`dim_product`** — 14 products spanning deposit, financing, and card
  lines (Shariah-compliant naming: Murabaha, Ijarah).
- **`dim_employee`** — 560 staff across roles and branches.
- **`fact_transactions`** — 2.2M event-level transactions (channel,
  type, amount, digital flag).
- **`fact_account_balance_monthly`** — 507K monthly balance snapshots.
- **`fact_financing`** — 7,443 financing contracts with realistic
  risk-scored default dynamics.
- **`fact_branch_financials_monthly`** — monthly branch-level P&L.
- **`fact_customer_experience_monthly`** — NPS/CSAT/complaints by branch
  and segment.

Seven pre-built **BI views** (`/sql/02_bi_views.sql`) sit on top for Power BI
to consume directly — including `vw_executive_monthly_kpi`, a single-row-per-month
rollup purpose-built for headline dashboard cards.

---

## Quick start

### 1. Stand up the database
```bash
# Requires PostgreSQL running locally
./scripts/00_setup_database.sh amarco_bank postgres
```
This creates the database, builds the schema, loads ~2.7M rows, and builds
the BI views — fully automated, takes about a minute.

Prefer not to regenerate from CSV? Restore directly from the dump:
```bash
pg_restore -U postgres -d amarco_bank --create --clean db_dump/amarco_bank.dump
```

### 2. Open the interactive dashboard
No build step — it's a static, self-contained page.
```bash
open dashboard/index.html      # macOS
xdg-open dashboard/index.html  # Linux
```
(It needs an internet connection on first load, to pull D3.js and the Google
Fonts used — everything else, including the data, is embedded in the file.)

### 3. Build the Power BI report
Follow `powerbi/01_setup_guide.md` to connect Power BI Desktop to the
database, then copy in the measures from `powerbi/02_dax_measures.md`.
Import `powerbi/amarco_theme.json` for a matching visual theme.

### 4. Regenerate the data yourself (optional)
Every number is reproducible from a seeded random generator:
```bash
cd scripts
python3 01_gen_dim_date.py
python3 02_gen_dims.py
python3 03_gen_balances.py
python3 04_gen_financing.py
python3 05_gen_transactions.py
python3 06_gen_branch_financials_cx.py
python3 07_export_dashboard_data.py   # refreshes dashboard/data.json
```

---

## Repository structure

```
amarco_project/
├── README.md                    ← you are here
├── sql/
│   ├── 01_schema.sql            ← star schema DDL
│   └── 02_bi_views.sql          ← 7 BI-ready views
├── scripts/
│   ├── 00_setup_database.sh     ← one-command DB build
│   ├── 01_gen_dim_date.py … 07_export_dashboard_data.py
├── data/                        ← generated CSVs (transactions gzipped for GitHub's 100MB cap)
├── db_dump/                     ← pg_dump custom + plain-SQL (gzipped) restore files
├── powerbi/
│   ├── 01_setup_guide.md
│   ├── 02_dax_measures.md
│   └── amarco_theme.json
├── dashboard/
│   ├── index.html               ← the interactive dashboard (open this)
│   ├── dashboard.js
│   └── data.json                ← aggregates exported from Postgres
├── screenshots/                 ← dashboard preview images for README
│   ├── 01_dashboard_hero.png
│   ├── 02_dashboard_full.png
│   └── 03–07 section crops
└── docs/
    └── linkedin_post_draft.md
```

---

## Methodology

All data is generated by seeded NumPy/Pandas simulations, not sampled from
any real institution. Realism choices worth calling out (these are the kind
of modeling decisions worth discussing in an interview):

- **Salary-window clustering**: salary credits concentrate on the 27th–3rd
  of each month, matching real Gulf payroll cycles.
- **Ramadan effect**: POS spending and branch balance patterns shift during
  the (Gregorian-approximated) Ramadan window each year.
- **Digital adoption curve**: rises from ~36% to ~63% of transactions over
  the period — modeled as a linear ramp with monthly noise, not a step change.
- **Portfolio-seasoning NPL**: default probability is a function of
  individual customer risk score, and the *ratio* is computed as a true
  point-in-time cumulative-book calculation (loans originated to date,
  current status), not a naive per-month-of-origination average — an easy
  mistake that would make the NPL trend meaningless, and one I caught and
  fixed during QA (see commit history / build notes for the two data-realism
  bugs found and corrected: an NPL calculation error and an oversized
  corporate loan book that had pushed the loan-to-deposit ratio past 200%).
- **Loan-to-deposit ratio** deliberately tuned to land near 80%, the range
  a real retail/commercial bank operates in.

## Disclaimer

"Amarco Bank" is not a real entity. This project is built for skills
demonstration only, and should be labeled as such wherever it's shared.
