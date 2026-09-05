"""
Generate dim_date for Amarco Bank warehouse: 2023-01-01 .. 2025-12-31
Encodes Saudi-specific calendar signal: Fri/Sat weekend, Ramadan windows,
Riyadh Season, salary disbursement window (27th-3rd of month).
"""
import pandas as pd
import numpy as np

start, end = "2023-01-01", "2025-12-31"
dates = pd.date_range(start, end, freq="D")

# Approximate Gregorian windows for Ramadan (varies each year ~11 days earlier)
ramadan_windows = [
    ("2023-03-23", "2023-04-20"),
    ("2024-03-11", "2024-04-08"),
    ("2025-03-01", "2025-03-29"),
]
riyadh_season_windows = [
    ("2023-01-01", "2023-03-18"), ("2023-10-20", "2023-12-31"),
    ("2024-01-01", "2024-03-16"), ("2024-10-18", "2024-12-31"),
    ("2025-01-01", "2025-03-15"), ("2025-10-17", "2025-12-31"),
]
# National Day (Sep 23) + Founding Day (Feb 22) + Eid windows (approx, tied to Ramadan)
public_holidays = set()
for y in [2023, 2024, 2025]:
    public_holidays.add(f"{y}-09-23")
    public_holidays.add(f"{y}-02-22")
eid_al_fitr = [("2023-04-21", "2023-04-25"), ("2024-04-09", "2024-04-13"), ("2025-03-30", "2025-04-03")]
eid_al_adha = [("2023-06-27", "2023-07-01"), ("2024-06-16", "2024-06-20"), ("2025-06-05", "2025-06-09")]

def in_windows(d, windows):
    for s, e in windows:
        if pd.Timestamp(s) <= d <= pd.Timestamp(e):
            return True
    return False

rows = []
for d in dates:
    dow = d.isoweekday()  # 1 Mon .. 7 Sun
    is_weekend = dow in (5, 6)  # Friday=5, Saturday=6
    is_ramadan = in_windows(d, ramadan_windows)
    is_riyadh_season = in_windows(d, riyadh_season_windows)
    is_holiday = (d.strftime("%Y-%m-%d") in public_holidays) or in_windows(d, eid_al_fitr) or in_windows(d, eid_al_adha)
    is_salary_window = d.day >= 27 or d.day <= 3
    q = (d.month - 1) // 3 + 1
    rows.append({
        "date_id": int(d.strftime("%Y%m%d")),
        "full_date": d.strftime("%Y-%m-%d"),
        "day_name": d.strftime("%A"),
        "day_of_week": dow,
        "is_weekend": is_weekend,
        "day_of_month": d.day,
        "month_num": d.month,
        "month_name": d.strftime("%B"),
        "quarter": q,
        "year": d.year,
        "year_month": d.strftime("%Y-%m"),
        "is_salary_window": is_salary_window,
        "is_ramadan": is_ramadan,
        "is_riyadh_season": is_riyadh_season,
        "is_public_holiday": is_holiday,
        "fiscal_quarter_label": f"{d.year}-Q{q}",
    })

df = pd.DataFrame(rows)
import os
_base = os.path.join(os.path.dirname(__file__), "..")
df.to_csv(os.path.join(_base, "data", "dim_date.csv"), index=False)
print(df.shape)
print(df.head())
print("Ramadan days:", df.is_ramadan.sum(), "Weekend days:", df.is_weekend.sum())
