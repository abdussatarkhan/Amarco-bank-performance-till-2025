"""
Generate fact_branch_financials_monthly and fact_customer_experience_monthly.
Financials are reconciled loosely to the balance/financing facts already
generated, so KPIs computed in Power BI/SQL tell a consistent growth story.
"""
import pandas as pd
import numpy as np

rng = np.random.default_rng(21)
import os as _os
OUT = _os.path.join(_os.path.dirname(__file__), "..", "data")

branch = pd.read_csv(f"{OUT}/dim_branch.csv", parse_dates=["open_date"])
emp = pd.read_csv(f"{OUT}/dim_employee.csv")
cust = pd.read_csv(f"{OUT}/dim_customer.csv", parse_dates=["join_date"])
bal = pd.read_csv(f"{OUT}/fact_account_balance_monthly.csv")
fin = pd.read_csv(f"{OUT}/fact_financing.csv")

months = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
month_ends = months + pd.offsets.MonthEnd(0)

# aggregate deposits per branch-month from balances
bal["year_month"] = pd.to_datetime(bal.date_id.astype(str), format="%Y%m%d").dt.strftime("%Y-%m")
dep_agg = bal.groupby(["branch_id", "year_month"])["closing_balance_sar"].sum().reset_index()

fin["orig_ym"] = pd.to_datetime(fin.origination_date_id.astype(str), format="%Y%m%d").dt.strftime("%Y-%m")
fin_open = fin[fin.status.isin(["Active", "Restructured", "Defaulted"])]

emp_counts = emp.groupby("branch_id").size().rename("fte_total")
cust_counts = cust.groupby("home_branch_id").size().rename("cust_total")

rows = []
for _, b in branch.iterrows():
    bid = b.branch_id
    fte = int(emp_counts.get(bid, 8))
    dep_series = dep_agg[dep_agg.branch_id == bid].set_index("year_month")["closing_balance_sar"]
    cum_fin_by_month = fin_open[fin_open.branch_id == bid].groupby("orig_ym")["principal_amount_sar"].sum()
    running_fin = 0.0
    running_cust_new = 0
    for mo, mend in zip(months, month_ends):
        if pd.Timestamp(mo) < pd.Timestamp(b.open_date).replace(day=1):
            continue
        ym = mo.strftime("%Y-%m")
        deposits = float(dep_series.get(ym, dep_series.mean() if len(dep_series) else rng.uniform(2e6,5e7)))
        running_fin += float(cum_fin_by_month.get(ym, 0))
        financing_book = running_fin * rng.uniform(0.85, 0.98)
        nfi = max(financing_book * rng.uniform(0.0028, 0.0042) + deposits * rng.uniform(0.0001,0.0003), 5000)
        fee_income = deposits * rng.uniform(0.00015, 0.0004) + financing_book * rng.uniform(0.00005,0.00015)
        opex = fte * rng.uniform(24000, 32000) + rng.uniform(50000, 250000)
        new_cust = max(int(rng.normal(fte*1.6, fte*0.5)), 0)
        running_cust_new += new_cust
        active_cust = min(int(cust_counts.get(bid, 500) * rng.uniform(0.55,0.95)), int(cust_counts.get(bid,500)))

        rows.append({
            "date_id": int(mend.strftime("%Y%m%d")),
            "branch_id": bid,
            "total_deposits_sar": round(deposits, 2),
            "total_financing_sar": round(financing_book, 2),
            "net_profit_income_sar": round(nfi, 2),
            "fee_income_sar": round(fee_income, 2),
            "operating_expense_sar": round(opex, 2),
            "active_customers": active_cust,
            "new_customers": new_cust,
            "fte_count": fte,
        })

df_fin = pd.DataFrame(rows)
df_fin.insert(0, "record_id", range(1, len(df_fin)+1))
df_fin.to_csv(f"{OUT}/fact_branch_financials_monthly.csv", index=False)
print("branch financials:", df_fin.shape)

# ---------------- Customer Experience ----------------
segments = ["Retail","SME","Corporate","Private"]
cx_rows = []
rid = 0
for _, b in branch.iterrows():
    bid = b.branch_id
    if pd.Timestamp(b.open_date) > pd.Timestamp("2025-12-01"):
        continue
    base_nps = rng.uniform(18, 38)
    for mo, mend in zip(months, month_ends):
        if pd.Timestamp(mo) < pd.Timestamp(b.open_date).replace(day=1):
            continue
        # NPS improves over time (transformation story) with noise; dips slightly in Ramadan (branch congestion)
        year_progress = (mo.year - 2023) + (mo.month-1)/12
        ym = mo.strftime("%Y-%m")
        ramadan_dip = -4 if ym in {"2023-03","2023-04","2024-03","2024-04","2025-03"} else 0
        nps = base_nps + year_progress*6.5 + ramadan_dip + rng.normal(0, 5)
        nps = float(np.clip(nps, -40, 78))
        for seg in segments:
            csat = np.clip(3.2 + (nps+40)/118*1.6 + rng.normal(0,0.25), 1, 5)
            complaints = max(int(rng.poisson(6 - year_progress*0.8 + (2 if ramadan_dip else 0))), 0)
            resolution = np.clip(rng.normal(30 - year_progress*4, 6), 3, 72)
            rid += 1
            cx_rows.append({
                "date_id": int(mend.strftime("%Y%m%d")), "branch_id": bid, "segment": seg,
                "nps_score": round(nps + rng.normal(0,3),1), "csat_score": round(float(csat),2),
                "complaints_count": complaints, "avg_resolution_hours": round(float(resolution),1),
            })

df_cx = pd.DataFrame(cx_rows)
df_cx.insert(0, "record_id", range(1, len(df_cx)+1))
df_cx.to_csv(f"{OUT}/fact_customer_experience_monthly.csv", index=False)
print("customer experience:", df_cx.shape)
