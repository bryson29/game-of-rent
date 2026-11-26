"""Ten-check inspection of the raw QCEW annual-average file for industry 52.
Writes output/inspection_<raw file name>.md. Reads data_raw/ only."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_util import inspect_table, numeric_and_text_tables  # noqa: E402

CAPSTONE = HERE.parent
RAW_NAME = sys.argv[1] if len(sys.argv) > 1 else "qcew_2025_annual_industry52_2026-11-24.csv"

df = pd.read_csv(CAPSTONE / "data_raw" / RAW_NAME, dtype=str, keep_default_na=False)
TEXT = ["area_fips", "own_code", "industry_code", "agglvl_code", "size_code",
        "year", "qtr", "disclosure_code", "lq_disclosure_code", "oty_disclosure_code"]
NUMERIC = [c for c in df.columns if c not in TEXT]

head, code = inspect_table(
    df, f"BLS QCEW annual averages, industry 52 ({RAW_NAME})",
    unit_sentence=("One row is one area (the U.S., a state, or a county) and one "
                   "ownership type (federal, state, local, or private) for "
                   "NAICS sector 52 (finance and insurance), with annual averages "
                   "for one year."),
    key_cols=["area_fips"],
    key_builder=lambda d: d["area_fips"],
    numeric=NUMERIC,
    period_cols=["year"],
    period_text=(f"Year {', '.join(sorted(df.year.unique()))}, quarter code "
                 f"{', '.join(sorted(df.qtr.unique()))} (A = annual average). "
                 "One year only, so no gaps in time."),
    date_like_note=("Date-like columns, both read as text: `year` (example 2025) "
                    "and `qtr` (always A, for annual)."),
    shape_sentence="")

full_key = ["area_fips", "own_code", "industry_code", "agglvl_code", "size_code"]
head += f"Duplicate keys (area + ownership + industry + level + size): {int(df.duplicated(subset=full_key).sum()):,}.\n\n"
body = numeric_and_text_tables(df, NUMERIC)
# value counts of the code columns with many distinct values are skipped by check 9; add the level mix
mix = df.groupby(["own_code", "agglvl_code"]).size().rename("rows").reset_index()
body += "\n**Rows by ownership code and aggregation level:** " + "; ".join(
    f"own {r.own_code} / level {r.agglvl_code} = {r.rows:,}" for r in mix.itertuples()) + "\n"
tail = ("\n## 10. Wide or long\nLong in area and ownership (one row per area and "
        "ownership type); the measures (establishments, employment, wages, pay) "
        "are separate columns.\n")
out = CAPSTONE / "output" / f"inspection_{RAW_NAME.rsplit('.', 1)[0]}.md"
out.write_text(head + body + tail, encoding="utf-8")
print(out)
