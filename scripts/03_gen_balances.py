"""
Generate fact_account_balance_monthly: customer x product x month-end snapshot.
Balances grow with tenure, dip slightly in Ramadan (spending season), carry
segment-driven scale and a random walk for realism.
"""
import pandas as pd
import numpy as np

rng = np.random.default_rng(7)
import os as _os
OUT = _os.path.join(_os.path.dirname(__file__), "..", "data")

cust = pd.read_csv(f"{OUT}/dim_customer.csv", parse_dates=["join_date"])
prod = pd.read_csv(f"{OUT}/dim_product.csv")
dates = pd.read_csv(f"{OUT}/dim_date.csv", parse_dates=["full_date"])

months = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
month_ends = months + pd.offsets.MonthEnd(0)
ramadan_months = {"2023-03","2023-04","2024-03","2024-04","2025-03"}

# map month-end to date_id from dim_date (nearest existing date_id, use month_end)
date_lookup = dates.set_index("full_date")["date_id"]

seg_base = {"Retail": 9000, "SME": 180000, "Corporate": 2200000, "Private": 650000}
seg_vol  = {"Retail": 0.35, "SME": 0.30, "Corporate": 0.22, "Private": 0.25}   # monthly random-walk volatility
seg_growth = {"Retail": 0.010, "SME": 0.014, "Corporate": 0.016, "Private": 0.012}  # monthly drift

# product ownership: everyone gets Current Account; probabilistic extra products
CUR = prod.loc[prod.product_code=="CUR-STD","product_id"].iloc[0]
SAV = prod.loc[prod.product_code=="SAV-STD","product_id"].iloc[0]
TD6 = prod.loc[prod.product_code=="TD-6M","product_id"].iloc[0]
TD12 = prod.loc[prod.product_code=="TD-12M","product_id"].iloc[0]
DIGW = prod.loc[prod.product_code=="DIG-WLT","product_id"].iloc[0]

rows_out = []
CHUNK = 5000
n_cust = len(cust)

for start in range(0, n_cust, CHUNK):
    chunk = cust.iloc[start:start+CHUNK]
    n = len(chunk)
    # decide product set per customer
    has_sav = rng.random(n) < np.where(chunk.segment=="Retail", 0.55, np.where(chunk.segment=="Private",0.8,0.35))
    has_td  = rng.random(n) < np.where(chunk.segment.isin(["Corporate","Private"]), 0.45, 0.12)
    has_dig = (rng.random(n) < 0.5) & (chunk.join_date >= "2023-06-01").values

    base = np.array([seg_base[s] for s in chunk.segment]) * rng.lognormal(0, 0.6, n)
    vol = np.array([seg_vol[s] for s in chunk.segment])
    growth = np.array([seg_growth[s] for s in chunk.segment])

    for pid, active_mask in [(CUR, np.ones(n, dtype=bool)), (SAV, has_sav),
                               (TD6, (has_td & (rng.random(n)<0.5))),
                               (TD12, (has_td & (rng.random(n)>=0.5))),
                               (DIGW, has_dig)]:
        if not active_mask.any():
            continue
        idx = np.where(active_mask)[0]
        m = len(idx)
        cur_bal = base[idx] * (0.9 if pid==SAV else (2.2 if pid in (TD6,TD12) else 0.5))
        c_ids = chunk.customer_id.values[idx]
        b_ids = chunk.home_branch_id.values[idx]
        j_dates = chunk.join_date.values[idx]
        g = growth[idx]; v = vol[idx]

        for mo, mend in zip(months, month_ends):
            active_now = pd.Timestamp(mo) >= pd.to_datetime(j_dates)
            if not active_now.any():
                cur_bal = np.where(active_now, cur_bal, cur_bal)
                continue
            shock = rng.normal(g, v, m)
            seasonal = -0.06 if mo.strftime("%Y-%m") in ramadan_months and pid==CUR else 0.0
            if mo.month == 12 and pid == CUR:
                seasonal += 0.03  # year-end inflow
            cur_bal = np.where(active_now, np.maximum(cur_bal * (1 + shock + seasonal), 50), cur_bal)
            opening = cur_bal / (1 + shock + seasonal + 1e-9)
            date_id = int(mend.strftime("%Y%m%d"))
            sel = active_now
            n_sel = sel.sum()
            rows_out.append(pd.DataFrame({
                "date_id": date_id,
                "customer_id": c_ids[sel],
                "branch_id": b_ids[sel],
                "product_id": pid,
                "opening_balance_sar": np.round(opening[sel], 2),
                "closing_balance_sar": np.round(cur_bal[sel], 2),
                "avg_daily_balance_sar": np.round((opening[sel]+cur_bal[sel])/2 * rng.uniform(0.92,1.05,n_sel), 2),
            }))
    if start % 20000 == 0:
        print("processed", start, "/", n_cust)

df = pd.concat(rows_out, ignore_index=True)
df.insert(0, "balance_id", range(1, len(df)+1))
df.to_csv(f"{OUT}/fact_account_balance_monthly.csv", index=False)
print("balances rows:", df.shape)
