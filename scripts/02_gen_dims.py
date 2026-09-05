"""
Generate dim_branch, dim_product, dim_employee, dim_customer for Amarco Bank.
"""
import pandas as pd
import numpy as np
from faker import Faker

rng = np.random.default_rng(42)
fake = Faker()
Faker.seed(42)

import os as _os
OUT = _os.path.join(_os.path.dirname(__file__), "..", "data")

# -------------------------------------------------------------------------
# dim_branch — 35 branches weighted toward Riyadh/Jeddah/Dammam metro areas
# -------------------------------------------------------------------------
cities = [
    ("Riyadh", "Riyadh", 24.7136, 46.6753, 9),
    ("Jeddah", "Makkah", 21.4858, 39.1925, 6),
    ("Makkah", "Makkah", 21.3891, 39.8579, 2),
    ("Dammam", "Eastern", 26.4207, 50.0888, 4),
    ("Khobar", "Eastern", 26.2172, 50.1971, 2),
    ("Dhahran", "Eastern", 26.2361, 50.0393, 1),
    ("Medina", "Madinah", 24.5247, 39.5692, 2),
    ("Taif", "Makkah", 21.2703, 40.4158, 1),
    ("Abha", "Aseer", 18.2164, 42.5053, 2),
    ("Tabuk", "Tabuk", 28.3998, 36.5715, 1),
    ("Buraidah", "Qassim", 26.3260, 43.9750, 2),
    ("Hail", "Hail", 27.5219, 41.6907, 1),
    ("Jazan", "Jazan", 16.8892, 42.5611, 1),
    ("Najran", "Najran", 17.4924, 44.1277, 1),
]
branch_types_pool = ["Flagship", "Standard", "Standard", "Standard", "Digital Hub", "SME Center"]

branches = []
bcode = 100
for city, region, lat, lon, n in cities:
    for i in range(n):
        btype = "Flagship" if i == 0 and city in ("Riyadh", "Jeddah", "Dammam") else rng.choice(branch_types_pool)
        # Digital Hubs mostly opened later (2024) reflecting Amarco's digital push
        if btype == "Digital Hub":
            open_date = pd.Timestamp("2024-01-01") + pd.Timedelta(days=int(rng.integers(0, 500)))
        else:
            open_date = pd.Timestamp("2010-01-01") + pd.Timedelta(days=int(rng.integers(0, 4000)))
        jitter_lat = lat + rng.normal(0, 0.03)
        jitter_lon = lon + rng.normal(0, 0.03)
        bcode += 1
        branches.append({
            "branch_code": f"AMB{bcode}",
            "branch_name": f"Amarco {city} {['Main','North','South','East','West','Central'][i % 6]}",
            "city": city, "region": region,
            "latitude": round(jitter_lat, 6), "longitude": round(jitter_lon, 6),
            "branch_type": btype,
            "open_date": open_date.strftime("%Y-%m-%d"),
            "is_active": True,
        })

df_branch = pd.DataFrame(branches)
df_branch.insert(0, "branch_id", range(1, len(df_branch) + 1))
df_branch.to_csv(f"{OUT}/dim_branch.csv", index=False)
print("branches:", df_branch.shape)

# -------------------------------------------------------------------------
# dim_product
# -------------------------------------------------------------------------
products = [
    ("CUR-STD", "Amarco Current Account", "Current Account", "Deposit"),
    ("SAV-STD", "Amarco Smart Saver", "Savings", "Deposit"),
    ("SAV-JNR", "Amarco Junior Saver", "Savings", "Deposit"),
    ("TD-6M", "Time Deposit 6M (Murabaha)", "Time Deposit", "Deposit"),
    ("TD-12M", "Time Deposit 12M (Murabaha)", "Time Deposit", "Deposit"),
    ("PF-PERS", "Personal Finance", "Personal Finance", "Financing"),
    ("PF-AUTO", "Auto Finance (Ijarah)", "Auto Finance", "Financing"),
    ("PF-MORT", "Home Finance (Murabaha)", "Mortgage", "Financing"),
    ("SME-WC", "SME Working Capital Finance", "SME Finance", "Financing"),
    ("SME-EQ", "SME Equipment Finance", "SME Finance", "Financing"),
    ("CC-CLSC", "Amarco Classic Credit Card", "Credit Card", "Card"),
    ("CC-PLAT", "Amarco Platinum Credit Card", "Credit Card", "Card"),
    ("CC-INFT", "Amarco Infinite Credit Card", "Credit Card", "Card"),
    ("DIG-WLT", "Amarco Digital Wallet", "Digital", "Deposit"),
]
df_product = pd.DataFrame(products, columns=["product_code", "product_name", "product_category", "product_group"])
df_product.insert(0, "product_id", range(1, len(df_product) + 1))
df_product["is_shariah_compliant"] = True
df_product["launch_date"] = "2015-01-01"
df_product.loc[df_product.product_code == "DIG-WLT", "launch_date"] = "2023-06-01"
df_product.loc[df_product.product_code == "CC-INFT", "launch_date"] = "2024-02-01"
df_product.to_csv(f"{OUT}/dim_product.csv", index=False)
print("products:", df_product.shape)

# -------------------------------------------------------------------------
# dim_employee — ~ 620 staff distributed across branches, scaled by branch type
# -------------------------------------------------------------------------
roles = ["Relationship Manager", "Teller", "Branch Manager", "Financial Advisor",
         "Customer Service Officer", "Credit Analyst", "SME Advisor", "Digital Banking Specialist"]
emp_rows = []
ecode = 1000
for _, b in df_branch.iterrows():
    staff_n = {"Flagship": 28, "Standard": 14, "Digital Hub": 9, "SME Center": 12}[b.branch_type]
    for _ in range(staff_n):
        ecode += 1
        hire_earliest = max(pd.Timestamp(b.open_date), pd.Timestamp("2015-01-01"))
        hire_date = hire_earliest + pd.Timedelta(days=int(rng.integers(0, max(1, (pd.Timestamp("2025-12-01") - hire_earliest).days))))
        role = "Branch Manager" if _ == 0 else rng.choice(roles[1:] if _ != 0 else roles)
        emp_rows.append({
            "employee_code": f"EMP{ecode}",
            "full_name": fake.name(),
            "role": rng.choice(roles, p=[0.14,0.22,0.03,0.12,0.20,0.10,0.09,0.10]),
            "branch_id": b.branch_id,
            "hire_date": hire_date.strftime("%Y-%m-%d"),
            "is_saudi_national": bool(rng.random() < 0.72),
            "is_active": True,
        })
df_emp = pd.DataFrame(emp_rows)
df_emp.insert(0, "employee_id", range(1, len(df_emp) + 1))
df_emp.to_csv(f"{OUT}/dim_employee.csv", index=False)
print("employees:", df_emp.shape)

# -------------------------------------------------------------------------
# dim_customer — 45,000 customers, growth-weighted join dates, segment mix
# -------------------------------------------------------------------------
N_CUST = 12000
segments = rng.choice(["Retail", "Retail", "Retail", "Retail", "SME", "Corporate", "Private"],
                       size=N_CUST, p=[0.60,0.0,0.0,0.0,0.22,0.13,0.05])
age_groups = rng.choice(["18-24","25-34","35-44","45-54","55-64","65+"], size=N_CUST,
                         p=[0.12,0.32,0.27,0.16,0.09,0.04])
genders = rng.choice(["Male", "Female"], size=N_CUST, p=[0.62, 0.38])
nationality = rng.choice(["Saudi", "Expat"], size=N_CUST, p=[0.68, 0.32])
channels = rng.choice(["Branch", "Digital App", "Referral", "Employer Partnership", "Call Center"],
                       size=N_CUST, p=[0.30,0.38,0.16,0.11,0.05])

# join dates: growth curve — accelerating in 2023-2025 (digital acquisition ramp),
# with a long tail of legacy customers going back to 2012
legacy_n = int(N_CUST * 0.42)
new_n = N_CUST - legacy_n
legacy_dates = pd.Timestamp("2012-01-01") + pd.to_timedelta(rng.integers(0, (pd.Timestamp("2022-12-31") - pd.Timestamp("2012-01-01")).days, legacy_n), unit="D")
# accelerating within 2023-2025: weight later days higher
days_range = (pd.Timestamp("2025-12-31") - pd.Timestamp("2023-01-01")).days
weights = np.linspace(0.5, 1.8, days_range + 1)
weights = weights / weights.sum()
new_offsets = rng.choice(np.arange(days_range + 1), size=new_n, p=weights)
new_dates = pd.Timestamp("2023-01-01") + pd.to_timedelta(new_offsets, unit="D")
join_dates = np.concatenate([legacy_dates.values, new_dates.values])
rng.shuffle(join_dates)

branch_ids = rng.choice(df_branch.branch_id, size=N_CUST)
city_map = df_branch.set_index("branch_id")[["city", "region"]]

cust = pd.DataFrame({
    "customer_code": [f"AMC{100000+i}" for i in range(N_CUST)],
    "segment": segments,
    "age_group": age_groups,
    "gender": genders,
    "nationality_group": nationality,
    "acquisition_channel": channels,
    "home_branch_id": branch_ids,
    "join_date": pd.to_datetime(join_dates).strftime("%Y-%m-%d"),
    "risk_score": np.clip(rng.normal(680, 90, N_CUST), 300, 900).astype(int),
})
cust = cust.join(city_map, on="home_branch_id")
cust.insert(0, "customer_id", range(1, N_CUST + 1))
cust["is_active"] = True
cust.to_csv(f"{OUT}/dim_customer.csv", index=False)
print("customers:", cust.shape)
print(cust.segment.value_counts())
