"""Count FEMA declaration rows (since 2015) that use county codes the 2025 spine no longer has.

Reads data_lab/fema_disaster_declarations_2026-11-03.csv (copied from the lab in handoff 02 through copy_from_lab.py).
The file's SHA-256 is checked against data_lab/copy_log.csv.
Writes output/fema_old_codes.csv. Same rows the lab used: county rows only (county code not 000).
"""
import csv
import hashlib
from pathlib import Path

import pandas as pd

C = Path(__file__).resolve().parent.parent
LAB = C / "data_lab"
name = "fema_disaster_declarations_2026-11-03.csv"
log = {Path(r["copied_to"]).name: r["sha256"] for r in csv.DictReader(open(LAB / "copy_log.csv", newline=""))}
assert hashlib.sha256((LAB / name).read_bytes()).hexdigest() == log[name], "FEMA file differs from copy_log.csv"
f = pd.read_csv(LAB / name, dtype=str, keep_default_na=False)
f["GEOID"] = f["fipsStateCode"] + f["fipsCountyCode"]
f["date"] = f["declarationDate"].str[:10]
county = f[f["fipsCountyCode"] != "000"]
print(f"file {name}: {len(f):,} rows; county rows {len(county):,}; dates {county.date.min()} to {county.date.max()}; rows before 2015: {int((county.date < '2015-01-01').sum())}")
since = county[county.date >= "2015-01-01"]
groups = {
    "02261 Valdez-Cordova (old; split 2019)": ["02261"],
    "02063 Chugach (new)": ["02063"], "02066 Copper River (new)": ["02066"],
    "46113 Shannon (old; renamed 2015)": ["46113"], "46102 Oglala Lakota (new)": ["46102"],
    "09001-09015 Connecticut old counties": [f"090{n:02d}" for n in range(1, 16, 2)],
    "09110-09190 Connecticut planning regions (new)": [f"091{n}0" for n in range(1, 10)],
}
rows = []
for label, codes in groups.items():
    g = since[since.GEOID.isin(codes)]
    rows.append(dict(codes=label, fema_rows_since_2015=len(g), distinct_disasters=g.disasterNumber.nunique(),
                     latest=g.date.max() if len(g) else ""))
out = pd.DataFrame(rows)
out.to_csv(C / "output/fema_old_codes.csv", index=False)
print(out.to_string(index=False))
