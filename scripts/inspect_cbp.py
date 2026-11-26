"""Ten-check inspection of the raw CBP 2023 county file. Writes
output/inspection_cbp23co_<pull date>.md. Reads data_raw/ only."""
import sys
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_util import inspect_table, numeric_and_text_tables  # noqa: E402

CAPSTONE = HERE.parent
RAW_NAME = sys.argv[1] if len(sys.argv) > 1 else "cbp23co_2026-11-24.zip"

NUMERIC = ["emp", "qp1", "ap", "est", "n<5", "n5_9", "n10_19", "n20_49",
           "n50_99", "n100_249", "n250_499", "n500_999", "n1000", "n1000_1",
           "n1000_2", "n1000_3", "n1000_4"]

with zipfile.ZipFile(CAPSTONE / "data_raw" / RAW_NAME) as z:
    inner = [n for n in z.namelist() if n.endswith(".txt")][0]
    df = pd.read_csv(z.open(inner), dtype=str, keep_default_na=False)

head, code = inspect_table(
    df, f"CBP 2023 county file ({RAW_NAME})",
    unit_sentence=("One row is one industry (NAICS code, from the all-industry "
                   "total down to 6 digits) in one county or in the "
                   "'statewide, not allocated to a county' group (county code 999)."),
    key_cols=["fipstate", "fipscty"],
    key_builder=lambda d: d["fipstate"] + d["fipscty"],
    numeric=NUMERIC,
    period_cols=None,
    period_text=("Data year 2023 only (employment for the week of March 12, "
                 "payroll and establishments for calendar 2023). A single year, "
                 "so there are no gaps in time."),
    date_like_note=("No date-like columns; the file has no year column, the "
                    "year 2023 comes from the file name."),
    shape_sentence="")

key_dups = int(df.duplicated(subset=["fipstate", "fipscty", "naics"]).sum())
head += (f"Duplicate keys (state + county + NAICS): {key_dups:,}.\n\n")
body = numeric_and_text_tables(df, NUMERIC)
tail = ("\n## 10. Wide or long\nLong in industry (one row per county and NAICS "
        "code); the establishment-size counts (n<5 to n1000_4) are spread "
        "wide across columns.\n")
out = HERE.parent / "output" / f"inspection_{RAW_NAME.rsplit('.', 1)[0]}.md"
out.write_text(head + body + tail, encoding="utf-8")
print(out)
