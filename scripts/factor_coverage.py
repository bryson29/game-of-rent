"""Step 7: coverage and summary of the six data factors in data_clean/capstone_counties.csv.

Writes output/factor_coverage.csv (one row per factor) and output/rent_counties_lost_finance_pay.csv.
Percentile = percent of counties with a value whose value is below Benton County's value (strictly below).
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clean_qcew  # noqa: E402

C = HERE.parent
t = pd.read_csv(C / "data_clean/capstone_counties.csv", dtype={"GEOID": str})
q, _, _ = clean_qcew.clean(write_log=False, verbose=False)
q = q.set_index("GEOID")

F = [  # column, label, unit, direction, source and date
    ("rent_burden_pct", "Rent burden", "percent of income", "lower is better",
     "Zillow Observed Rent Index, Sept 2026 (pulled 2026-11-03); USDA ERS median household income, 2022"),
    ("finance_jobs_per_10k", "Finance establishments per 10,000 residents", "establishments per 10,000", "higher is better",
     "Census County Business Patterns 2023 (NAICS 52); Census population estimates 2024"),
    ("finance_pay", "Finance pay", "dollars per year", "higher is better",
     "BLS Quarterly Census of Employment and Wages, 2025 annual average, private NAICS 52"),
    ("unemployment_pct", "Unemployment rate", "percent", "lower is better", "USDA Economic Research Service, 2023"),
    ("disaster_count", "Disaster declarations", "count", "lower is better",
     "FEMA OpenFEMA disaster declarations naming the county, 2015 to Oct 2026 (pulled 2026-11-03)"),
    ("growth_per_1000", "Net domestic movers per 1,000", "per 1,000 residents", "higher is better",
     "Census population estimates, 2024"),
]
N = len(t)
b = t[t.GEOID == "05007"].iloc[0]
rows = []
for col, label, unit, direction, src in F:
    s = t[col].dropna()
    bv = b[col]
    pct = round(100 * (s < bv).sum() / len(s), 2) if pd.notna(bv) else None
    rows.append(dict(factor=col, label=label, unit=unit, direction=direction, source_and_date=src,
                     counties_with_value=len(s), counties_blank=N - len(s), min=s.min(), median=s.median(), max=s.max(),
                     benton_value=bv, benton_percentile_below=pct, percentile_n=len(s)))
cov = pd.DataFrame(rows)
cov.to_csv(C / "output/factor_coverage.csv", index=False)
pd.set_option("display.width", 250, "display.max_columns", 30, "display.float_format", lambda v: f"{v:,.4f}")
print(cov.drop(columns=["source_and_date", "label", "unit", "direction"]).to_string(index=False))

six = [c for c, *_ in F]
all6 = t[six].notna().all(axis=1)
print(f"\nCounties with a value for ALL six factors: {int(all6.sum()):,} of {N:,}; Benton included: {bool(all6[t.GEOID == '05007'].iloc[0])}")
rent = t[t.rent_burden_pct.notna()]
print(f"Rent counties: {len(rent):,}; with all six: {int(all6[rent.index].sum()):,}")
lost = rent[rent.finance_pay.isna()].copy()
lost["disclosure"] = lost.GEOID.map(q["disclosure_code"])
lost["status"] = lost.disclosure.map(lambda d: "withheld (disclosure N)" if d == "N" else "no QCEW row")
print(f"Rent counties lost because finance pay is blank: {len(lost):,}  ->", lost.status.value_counts().to_dict())
lost = lost.sort_values("POPESTIMATE2024", ascending=False)
lost[["GEOID", "USPS", "NAME", "POPESTIMATE2024", "status", "rent_burden_pct"]].to_csv(C / "output/rent_counties_lost_finance_pay.csv", index=False)
print(lost[["GEOID", "USPS", "NAME", "POPESTIMATE2024", "status"]].head(8).to_string(index=False))
# rent counties lost for any of the other factors
for c in six[1:]:
    print(f"  rent counties blank on {c}: {int(rent[c].isna().sum())}")
print("rent counties with all six lost for finance_jobs (CBP) too:", int((rent.finance_pay.isna() & rent.finance_jobs_per_10k.isna()).sum()))
print("rent counties lost with finance pay blank AND cbp blank:", int((rent.finance_pay.isna() & rent.finance_jobs_per_10k.isna()).sum()))
