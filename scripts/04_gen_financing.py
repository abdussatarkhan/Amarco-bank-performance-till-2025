"""
Generate fact_financing: loan/financing contracts with realistic NPL dynamics.
Lower risk_score customers have higher default probability. NPL ratio target ~2%.
"""
import pandas as pd
import numpy as np

rng = np.random.default_rng(11)
import os as _os
OUT = _os.path.join(_os.path.dirname(__file__), "..", "data")

cust = pd.read_csv(f"{OUT}/dim_customer.csv", parse_dates=["join_date"])
prod = pd.read_csv(f"{OUT}/dim_product.csv")
dates = pd.read_csv(f"{OUT}/dim_date.csv", parse_dates=["full_date"])
date_ids = dates.date_id.values
date_full = dates.full_date.values

fin_products = {
    "Retail": [("PF-PERS", 0.28, (15000, 150000), 0.18), ("PF-AUTO", 0.14, (40000, 220000), 0.14),
               ("PF-MORT", 0.09, (300000, 1800000), 0.06)],
    "SME": [("SME-WC", 0.55, (100000, 2000000), 0.11), ("SME-EQ", 0.30, (150000, 3000000), 0.10)],
    "Corporate": [("SME-WC", 0.40, (600000, 12000000), 0.08), ("SME-EQ", 0.35, (900000, 18000000), 0.075)],
    "Private": [("PF-MORT", 0.35, (800000, 6000000), 0.055), ("PF-PERS", 0.20, (100000, 900000), 0.12)],
}
prod_id_map = prod.set_index("product_code")["product_id"].to_dict()

rows = []
fin_id = 0
window_start, window_end = pd.Timestamp("2023-01-01"), pd.Timestamp("2025-12-31")

for seg, options in fin_products.items():
    seg_cust = cust[cust.segment == seg]
    for code, penetration, (lo, hi), rate in options:
        mask = rng.random(len(seg_cust)) < penetration
        selected = seg_cust[mask]
        n = len(selected)
        if n == 0:
            continue
        # origination date: uniform after join_date, within window, weighted toward recent (portfolio growth)
        earliest = np.maximum(selected.join_date.values.astype("datetime64[D]"), np.datetime64("2023-01-01"))
        span_days = (np.datetime64("2025-12-31") - earliest).astype(int)
        span_days = np.clip(span_days, 1, None)
        # growth-weighted offset: more originations later in the period
        u = rng.random(n) ** 0.7  # skews toward larger u -> later dates
        offset = (u * span_days).astype(int)
        origination = earliest + offset

        principal = rng.uniform(lo, hi, n) * rng.lognormal(0, 0.25, n)
        principal = np.round(principal, -2)
        tenor = rng.choice([12, 24, 36, 48, 60, 84, 120, 180], n,
                            p=[0.06,0.14,0.18,0.16,0.18,0.12,0.10,0.06] if code!="PF-MORT" else
                              [0.01,0.02,0.05,0.08,0.14,0.20,0.25,0.25])
        risk = selected.risk_score.values
        # default probability rises sharply for risk_score < 600
        default_p = np.clip(0.11 - (risk - 500) * 0.00022, 0.005, 0.20)

        months_elapsed = ((window_end - pd.to_datetime(origination)).days / 30.44)
        pct_through = np.clip(months_elapsed / tenor, 0, 1.3)

        is_defaulted = rng.random(n) < default_p * np.clip(pct_through, 0.05, 1)
        is_closed = (~is_defaulted) & (pct_through >= 1) & (rng.random(n) < 0.92)
        is_restructured = (~is_defaulted) & (~is_closed) & (rng.random(n) < 0.03)
        status = np.where(is_defaulted, "Defaulted", np.where(is_closed, "Closed",
                    np.where(is_restructured, "Restructured", "Active")))

        outstanding = principal * np.clip(1 - pct_through, 0, 1)
        outstanding = np.where(status == "Closed", 0, outstanding)
        outstanding = np.where(status == "Defaulted", outstanding * rng.uniform(0.6, 1.0, n), outstanding)

        dpd = np.where(status == "Defaulted", rng.integers(90, 540, n),
              np.where(status == "Restructured", rng.integers(30, 89, n), 0))
        is_npl = status == "Defaulted"

        orig_date_id = pd.to_datetime(origination).strftime("%Y%m%d").astype(int).values
        closed_date_id = np.where(status == "Closed",
                                   (pd.to_datetime(origination) + pd.to_timedelta(tenor*30.44, unit="D")).strftime("%Y%m%d").astype(int),
                                   0)

        rows.append(pd.DataFrame({
            "origination_date_id": orig_date_id,
            "customer_id": selected.customer_id.values,
            "branch_id": selected.home_branch_id.values,
            "product_id": prod_id_map[code],
            "principal_amount_sar": principal,
            "profit_rate_pct": np.round(rng.normal(rate*100, 0.6, n), 2),
            "tenor_months": tenor,
            "status": status,
            "outstanding_balance_sar": np.round(outstanding, 2),
            "is_npl": is_npl,
            "days_past_due": dpd,
            "closed_date_id": closed_date_id,
        }))

df = pd.concat(rows, ignore_index=True)
df.insert(0, "financing_id", range(1, len(df)+1))
df["closed_date_id"] = df["closed_date_id"].astype("Int64")
df.loc[df.closed_date_id == 0, "closed_date_id"] = pd.NA
df.to_csv(f"{OUT}/fact_financing.csv", index=False)
print("financing rows:", df.shape)
print(df.status.value_counts())
npl_ratio = df.loc[df.status.isin(["Active","Defaulted","Restructured"]), "is_npl"].mean()
print("NPL ratio (of open book):", round(npl_ratio*100,2), "%")
print("Total portfolio outstanding SAR:", df.outstanding_balance_sar.sum())
