"""
Generate fact_transactions: event-level daily transactions, 2023-2025.
Digital channel share rises over time (Vision 2030 digital-adoption story).
Ramadan and salary-window days show volume spikes.
"""
import pandas as pd
import numpy as np

rng = np.random.default_rng(99)
import os as _os
OUT = _os.path.join(_os.path.dirname(__file__), "..", "data")

cust = pd.read_csv(f"{OUT}/dim_customer.csv", parse_dates=["join_date"])
prod = pd.read_csv(f"{OUT}/dim_product.csv")
dates = pd.read_csv(f"{OUT}/dim_date.csv", parse_dates=["full_date"])

seg_lambda = {"Retail": 3.4, "SME": 11.0, "Corporate": 22.0, "Private": 9.0}  # avg txns/month

txn_types = ["Deposit","Withdrawal","Transfer","Bill Payment","POS Purchase","Salary Credit","Finance Repayment"]
type_probs_by_seg = {
    "Retail":    [0.12,0.10,0.20,0.13,0.34,0.06,0.05],
    "SME":       [0.18,0.10,0.28,0.10,0.10,0.00,0.24],
    "Corporate": [0.22,0.06,0.38,0.06,0.04,0.00,0.24],
    "Private":   [0.16,0.10,0.30,0.10,0.20,0.02,0.12],
}
amount_lognorm_by_type = {  # (mean_log_base, sigma) scaled by segment factor
    "Deposit": (8.5, 1.1), "Withdrawal": (7.3, 0.9), "Transfer": (8.0, 1.3),
    "Bill Payment": (5.8, 0.7), "POS Purchase": (5.2, 0.9),
    "Salary Credit": (9.3, 0.5), "Finance Repayment": (8.1, 0.8),
}
seg_amount_factor = {"Retail": 1.0, "SME": 6.0, "Corporate": 18.0, "Private": 4.5}

CUR = prod.loc[prod.product_code=="CUR-STD","product_id"].iloc[0]
DIGW = prod.loc[prod.product_code=="DIG-WLT","product_id"].iloc[0]

months = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
dim_date_idx = dates.set_index("full_date")
ramadan_months = {"2023-03","2023-04","2024-03","2024-04","2025-03"}

CHUNK = 5000
n_cust = len(cust)
out_frames = []
total_rows = 0

for start in range(0, n_cust, CHUNK):
    chunk = cust.iloc[start:start+CHUNK].reset_index(drop=True)
    n = len(chunk)
    lam_base = np.array([seg_lambda[s] for s in chunk.segment])
    amt_factor = np.array([seg_amount_factor[s] for s in chunk.segment])

    for mo in months:
        active = chunk.join_date.values <= np.datetime64(mo)
        if not active.any():
            continue
        ym = mo.strftime("%Y-%m")
        year_progress = (mo.year - 2023) + (mo.month-1)/12  # 0..~3 across the window
        digital_share = np.clip(0.42 + 0.11*year_progress, 0.35, 0.86)  # rising digital adoption
        seasonal_mult = 1.28 if ym in ramadan_months else (1.10 if mo.month==12 else 1.0)

        lam = lam_base * seasonal_mult
        lam = np.where(active, lam, 0)
        counts = rng.poisson(lam)
        m = counts.sum()
        if m == 0:
            continue
        total_rows += m

        cust_idx = np.repeat(np.arange(n), counts)
        c_ids = chunk.customer_id.values[cust_idx]
        b_ids = chunk.home_branch_id.values[cust_idx]
        segs = chunk.segment.values[cust_idx]

        # day of month (weighted: salary window heavier for Salary Credit, handled after type draw)
        days_in_month = mo.days_in_month
        day_pick = rng.integers(1, days_in_month+1, m)

        # transaction type per segment
        ttype = np.empty(m, dtype=object)
        for seg, probs in type_probs_by_seg.items():
            mask = segs == seg
            k = mask.sum()
            if k:
                ttype[mask] = rng.choice(txn_types, k, p=probs)

        # push Salary Credit to salary window days (27-31 or 1-3)
        sal_mask = ttype == "Salary Credit"
        sal_days = rng.choice([27,28,29,30,1,2,3], sal_mask.sum())
        sal_days = np.minimum(sal_days, days_in_month)
        day_pick[sal_mask] = sal_days

        # channel: digital vs traditional, digital share rises over time; POS is always "POS" channel
        is_pos = ttype == "POS Purchase"
        chan_roll = rng.random(m)
        # refine channel categories (digital_share is a scalar for this segment-month)
        chan2 = rng.random(m)
        channel = np.select(
            [is_pos, (~is_pos) & (chan_roll < digital_share) & (chan2 < 0.65),
             (~is_pos) & (chan_roll < digital_share) & (chan2 >= 0.65),
             (~is_pos) & (chan_roll >= digital_share) & (chan2 < 0.6),
             (~is_pos) & (chan_roll >= digital_share) & (chan2 >= 0.6)],
            ["POS", "Mobile App", "Internet Banking", "Branch", "ATM"],
            default="Branch")
        is_digital = np.isin(channel, ["Mobile App", "Internet Banking"])

        # amount
        amt = np.zeros(m)
        for t, (mu, sigma) in amount_lognorm_by_type.items():
            mask = ttype == t
            k = mask.sum()
            if k:
                amt[mask] = rng.lognormal(mu, sigma, k) * amt_factor[cust_idx][mask] / 8.0
        amt = np.round(np.clip(amt, 10, 50_000_000), 2)

        date_str = (mo + pd.to_timedelta(day_pick-1, unit="D")).strftime("%Y%m%d").astype(int)
        # product: mostly current account, some digital wallet for digital-heavy customers
        pid = np.where((is_digital) & (rng.random(m) < 0.25), DIGW, CUR)

        out_frames.append(pd.DataFrame({
            "date_id": date_str, "customer_id": c_ids, "branch_id": b_ids,
            "product_id": pid, "channel": channel, "transaction_type": ttype,
            "amount_sar": amt, "is_digital_channel": is_digital,
        }))
    if start % 15000 == 0:
        print("processed customers:", start, "/", n_cust, "| running rows:", total_rows)

df = pd.concat(out_frames, ignore_index=True)
df.insert(0, "transaction_id", range(1, len(df)+1))
df.to_csv(f"{OUT}/fact_transactions.csv", index=False)
print("transactions rows:", df.shape)
print(df.channel.value_counts(normalize=True).round(3))
