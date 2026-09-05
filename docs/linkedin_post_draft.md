# LinkedIn Post Draft

Three versions — pick the length that fits how you want to show up. Swap in
your own voice; this is a starting point, not a script.

---

## Option A — Short & punchy

I built a full banking analytics stack from scratch: PostgreSQL data
warehouse → Power BI semantic model → a custom interactive dashboard.

The dataset: a fictional Saudi bank ("Amarco"), 3 years of data, 2.7M+ rows —
deposits, financing, transactions, customer experience — with realistic
seasonality (Ramadan spending patterns, salary-day deposit spikes) baked in,
not just random noise.

The part I'm most proud of isn't the dashboard — it's catching two data
quality bugs during QA that would've made the story wrong: an NPL ratio
miscalculation, and a loan book so oversized it pushed loan-to-deposit past
200%. Fixing those and re-validating the whole model end to end is the part
of analytics work that doesn't make it into most portfolio projects.

🔗 [link to your dashboard/repo]

#dataanalytics #powerbi #postgresql #sql #datavisualization

---

## Option B — Mid-length, more narrative

Wanted to build something closer to what a bank's analytics team actually
ships than a typical portfolio dashboard — so I built the whole pipeline:

📊 Designed a star-schema data warehouse in PostgreSQL (5 dimensions, 5 fact
tables, ~2.7M rows) modeling 3 years of a fictional Saudi bank's operations —
deposits, financing/loans, transactions, branch financials, customer
experience.

🕌 Baked in realistic local seasonality: salary-window deposit clustering,
Ramadan spending shifts, a portfolio that seasons and dilutes its NPL ratio
the way a real loan book does — not flat assumptions.

📈 Built the Power BI semantic layer with 30+ DAX measures (CASA ratio,
NIM proxy, cost-to-income, cohort retention) — and then, because I wanted
something genuinely shareable, exported the aggregates into a standalone
interactive dashboard (D3.js) with a branch network map, fund-flow diagram,
and cohort retention heatmap.

The most useful part of the whole exercise: QA. I found and fixed two
realism bugs — an NPL ratio computed on the wrong grain, and a corporate
loan book so large it broke the loan-to-deposit ratio. Re-deriving,
re-validating, and re-loading the whole model after each fix is the actual
job, more than any single chart.

Everything's reproducible from a seeded generator — full repo linked below.

🔗 [link]

#dataanalytics #sql #postgresql #powerbi #dax #d3js #portfolio

---

## Option C — Carousel / video caption (shorter, points to a demo)

Built an end-to-end banking analytics project: PostgreSQL → Power BI → a
custom interactive dashboard, for a fictional Saudi bank with 3 years and
2.7M+ rows of synthetic transaction data.

Swipe through / watch for:
→ the data model (star schema, 10 tables)
→ the DAX measure library (30+ measures)
→ the dashboard — branch network map, capital flow diagram, cohort retention

Link to the live dashboard + full repo in comments 👇

#dataanalyst #sql #powerbi #dataengineering
