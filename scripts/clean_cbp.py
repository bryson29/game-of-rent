"""Clean the raw CBP 2023 county file into data_clean/cbp_fin_estab_2023.csv.

Raw: data_raw/cbp23co_<pull date>.zip (never changed). One step per rule; each
logged in output/cleaning_log.md. Control total on every step: the sum of the
establishment column `est`. A county absent from CBP is NOT filled with zero.
"""
import sys
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pull_util import CAPSTONE, write_log_section  # noqa: E402

RAW_NAME = "cbp23co_2026-11-24.zip"

def clean(raw_name=RAW_NAME, write_log=True):
    """Return (cleaned county table, step table). Writes the log section only if write_log."""
    with zipfile.ZipFile(CAPSTONE / "data_raw" / raw_name) as z:
        inner = [n for n in z.namelist() if n.endswith(".txt")][0]
        df = pd.read_csv(z.open(inner), dtype=str, keep_default_na=False)

    log, steps = [], []


    def control(d):
        return int(pd.to_numeric(d["est"]).sum())


    def record(step, d, extra=""):
        steps.append(dict(step=step, rows=len(d), cols=d.shape[1], control=control(d)))
        print(f"{step}: rows={len(d):,} cols={d.shape[1]} sum(est)={control(d):,} {extra}")


    record("start (raw file)", df)

    # Step 1 (cleaning): GEOID as text, state code (2) + county code (3).
    before_cols = df.shape[1]
    df["GEOID"] = df["fipstate"] + df["fipscty"]
    assert (df["GEOID"].str.len() == 5).all()
    record("1 build GEOID", df)
    log.append(f"- CBP step 1, `GEOID` built as text from `fipstate` (2 characters) + `fipscty` (3 characters); "
               f"rows affected: {len(df):,} (all; every code is 5 characters; no row removed).")

    # Step 2 (FILTER): county rows only. County code 999 is the statewide group not allocated to a county.
    n0 = len(df)
    statewide = (df["fipscty"] == "999").sum()
    df = df[df["fipscty"] != "999"].copy()
    record("2 FILTER county rows only", df)
    log.append(f"- CBP step 2, FILTER on `fipscty` != 999 (drop 'statewide, not allocated to a county' rows): "
               f"rows before {n0:,}, after {len(df):,}, removed {n0 - len(df):,}; columns {df.shape[1]}; est total after {control(df):,}.")

    # Step 3 (FILTER): sector 52 only.
    n0 = len(df)
    df = df[df["naics"] == "52----"].copy()
    record("3 FILTER naics 52----", df)
    log.append(f"- CBP step 3, FILTER on `naics` = 52---- (finance and insurance, sector level): "
               f"rows before {n0:,}, after {len(df):,}, removed {n0 - len(df):,}; columns {df.shape[1]}; est total after {control(df):,}.")

    # Step 4 (FILTER): all-sizes, all-legal-forms total only. The county flat file holds only totals
    # (size classes are separate columns, there is no legal-form column), so nothing is removed.
    n0 = len(df)
    df = df.copy()
    record("4 FILTER all-sizes total", df)
    log.append(f"- CBP step 4, FILTER all-sizes, all-legal-forms totals only: the flat file has no size-class or "
               f"legal-form rows (size classes are the n<5..n1000_4 columns), so rows before {n0:,}, after {len(df):,}, "
               f"removed 0; columns {df.shape[1]}; est total after {control(df):,}.")

    # Step 5 (cleaning): keep `est`, add whole-number cbp_fin_estab_2023. No NA/exempt codes exist in `est`.
    codes = df["est"][~df["est"].str.fullmatch(r"\d+")]
    df["cbp_fin_estab_2023"] = pd.to_numeric(df["est"]).astype("Int64")
    record("5 cbp_fin_estab_2023", df)
    log.append(f"- CBP step 5, `est` kept; `cbp_fin_estab_2023` added as a whole number; rows affected: {len(df):,}; "
               f"codes treated as missing: {len(codes)} (est holds no N/NA/exempt codes). A county absent from CBP is "
               f"not filled with zero here.")

    assert df["GEOID"].is_unique
    out = df[["GEOID", "fipstate", "fipscty", "naics", "est", "cbp_fin_estab_2023"]].reset_index(drop=True)
    if write_log:
        write_log_section("cbp", log)
    return out, pd.DataFrame(steps)


if __name__ == "__main__":
    out, steps_df = clean()
    (CAPSTONE / "data_clean").mkdir(exist_ok=True)
    out.to_csv(CAPSTONE / "data_clean" / "cbp_fin_estab_2023.csv", index=False)
    steps_df.to_csv(CAPSTONE / "output" / "cbp_cleaning_steps.csv", index=False)
    print("unique GEOID:", out.GEOID.is_unique, "rows:", len(out))
    print("Benton:", out[out.GEOID == "05007"].to_dict("records"))
