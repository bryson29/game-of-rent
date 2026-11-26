"""Build data_clean/rent_history.csv (long form) from data_lab/zillow_zori_county_2026-11-03.csv.

GEOID = StateCodeFIPS (2 characters) + MunicipalCodeFIPS (3 characters), built as text.
month = the month-end date in the column header. Blank months are left out, never written as zero.
  python build_rent_history.py [--out DIR]
"""
import argparse
from pathlib import Path

import pandas as pd

C = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--out", default=None)
out_dir = Path(ap.parse_args().out) if ap.parse_args().out else C / "data_clean"
out_dir.mkdir(parents=True, exist_ok=True)

raw = pd.read_csv(C / "data_lab/zillow_zori_county_2026-11-03.csv", dtype=str, keep_default_na=False)
date_cols = [c for c in raw.columns if c[:2] == "20" and c[4] == "-"]
print("rows", len(raw), "columns", raw.shape[1], "month columns", len(date_cols), "RegionType:", raw.RegionType.value_counts().to_dict())
print("state code lengths:", raw.StateCodeFIPS.str.len().value_counts().to_dict(), "county code lengths:", raw.MunicipalCodeFIPS.str.len().value_counts().to_dict())
raw["GEOID"] = raw["StateCodeFIPS"].str.zfill(2) + raw["MunicipalCodeFIPS"].str.zfill(3)
assert raw["GEOID"].is_unique and (raw["GEOID"].str.len() == 5).all()
long = raw.melt(id_vars=["GEOID"], value_vars=date_cols, var_name="month", value_name="rent")
n_cells = len(long)
blank = long["rent"] == ""
long = long[~blank].copy()
long["month"] = pd.to_datetime(long["month"]).dt.strftime("%Y-%m-%d")
long = long.sort_values(["GEOID", "month"]).reset_index(drop=True)
long.to_csv(out_dir / "rent_history.csv", index=False, lineterminator="\n")
r = pd.to_numeric(long["rent"])
spine = pd.read_csv(C / "data_lab/county_table.csv", dtype=str, keep_default_na=False)["GEOID"]
print(f"cells before dropping blanks: {n_cells:,}; blank months left out: {int(blank.sum()):,}; rows written: {len(long):,}")
print(f"counties: {long.GEOID.nunique():,} (in the spine: {long.GEOID.isin(set(spine)).groupby(long.GEOID).first().sum():,}; not in the spine: {int((~pd.Series(sorted(set(long.GEOID))).isin(set(spine))).sum())})")
print("first month:", long.month.min(), "last month:", long.month.max(), "min rent", r.min(), "max rent", r.max(), "zeros", int((r == 0).sum()))
b = long[long.GEOID == "05007"]
print("Benton months:", len(b), "first", b.month.min(), "last", b.month.max())
print("Benton 2015-01:", b[b.month.str.startswith("2015-01")].rent.tolist(), " 2026-09:", b[b.month.str.startswith("2026-09")].rent.tolist())
print("counties missing from the spine:", sorted(set(long.GEOID) - set(spine))[:5])
