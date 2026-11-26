"""Clean the raw QCEW annual file (industry 52) into data_clean/qcew_fin_2025.csv.

Raw: data_raw/qcew_<year>_annual_industry52_<pull date>.csv (never changed).
One step per rule, each logged in output/cleaning_log.md. Control total on every
step: the sum of annual_avg_estabs (published for withheld rows too).
Meaning of the codes (BLS): own_code 5 = Private; agglvl_code 74 = County, NAICS
Sector, by ownership sector; disclosure_code N = not disclosed (wages, employment
and pay read 0 in the file); area_fips ending 999 = unknown or undefined county.
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pull_util import CAPSTONE, write_log_section  # noqa: E402

RAW_NAME = "qcew_2025_annual_industry52_2026-11-24.csv"


def clean(raw_name=RAW_NAME, write_log=True, verbose=True):
    """Return (cleaned county table, step table, facts). Writes the log only if write_log."""
    st = {"df": pd.read_csv(CAPSTONE / "data_raw" / raw_name, dtype=str, keep_default_na=False)}
    log, steps = [], []

    def control(d):
        return int(pd.to_numeric(d["annual_avg_estabs"]).sum())

    def record(step, d):
        steps.append(dict(step=step, rows=len(d), cols=d.shape[1], control=control(d)))
        if verbose:
            print(f"{step}: rows={len(d):,} cols={d.shape[1]} sum(annual_avg_estabs)={control(d):,}")

    def filt(num, label, mask, why):
        d = st["df"]
        n0 = len(d)
        d = d[mask(d)].copy()
        st["df"] = d
        record(f"{num} FILTER {label}", d)
        log.append(f"- QCEW step {num}, FILTER {why}: rows before {n0:,}, after {len(d):,}, removed {n0 - len(d):,}; "
                   f"columns {d.shape[1]}; annual_avg_estabs total after {control(d):,}.")

    record("start (raw file)", st["df"])
    filt(1, "agglvl_code 74", lambda d: d["agglvl_code"] == "74",
         "on `agglvl_code` = 74 (County, NAICS Sector; drops the US and state rows)")
    filt(2, "own_code 5", lambda d: d["own_code"] == "5",
         "on `own_code` = 5 (Private ownership; drops federal, state and local government rows)")
    filt(3, "area_fips ending 999", lambda d: ~d["area_fips"].str.endswith("999"),
         "out `area_fips` ending in 999 ('unknown or undefined county' of each state, not a county; "
         "added by me beyond the handoff's own_code/agglvl_code filter, and none could match the spine)")

    df = st["df"]
    assert df["area_fips"].is_unique and (df["area_fips"].str.len() == 5).all()

    # Step 4 (cleaning): GEOID as text.
    df["GEOID"] = df["area_fips"]
    record("4 GEOID", df)
    log.append(f"- QCEW step 4, `GEOID` built as text from `area_fips` (5 characters, leading zeros kept); rows affected: {len(df):,} (all).")

    withheld = df["disclosure_code"] == "N"
    n_w = int(withheld.sum())
    assert int((~df["disclosure_code"].isin(["", "N"])).sum()) == 0

    def to_whole(col, new, num, what):
        v = pd.to_numeric(df[col]).astype("Int64")
        zero_in_withheld = int(((v == 0) & withheld).sum())
        nonzero_in_withheld = int(((v != 0) & withheld).sum())
        nonwithheld_zero = int(((v == 0) & ~withheld).sum())
        df[new] = v.where(~withheld, pd.NA)
        record(f"{num} {new}", df)
        log.append(f"- QCEW step {num}, `{col}` kept; `{new}` added ({what}) as a whole number with the code N made missing; "
                   f"rows affected: {n_w:,} set to missing (disclosure_code N: {zero_in_withheld:,} of them read 0 in `{col}`, "
                   f"{nonzero_in_withheld:,} carried a value that was also set missing); {len(df) - n_w:,} rows converted as they are "
                   f"({nonwithheld_zero:,} zeros among them); no row removed.")

    to_whole("avg_annual_pay", "qcew_fin_pay", 5, "dollars")
    to_whole("annual_avg_emplvl", "qcew_fin_emp", 6, "jobs")

    # Step 7: establishments. N rows still carry a published count, except where every field reads 0.
    v = pd.to_numeric(df["annual_avg_estabs"]).astype("Int64")
    all_zero = withheld & (v == 0)
    df["qcew_fin_estab"] = v.where(~all_zero, pd.NA)
    record("7 qcew_fin_estab", df)
    log.append(f"- QCEW step 7, `annual_avg_estabs` kept; `qcew_fin_estab` added as a whole number; rows affected: {int(all_zero.sum())} "
               f"set to missing (disclosure_code N and the establishment count reads 0, like every other field of the row); "
               f"{n_w - int(all_zero.sum()):,} withheld rows keep their published count; {len(df) - int(all_zero.sum()):,} rows "
               f"converted as they are; no row removed.")

    df["qcew_year"] = pd.to_numeric(df["year"]).astype("Int64")
    record("8 qcew_year", df)
    log.append(f"- QCEW step 8, `year` kept; `qcew_year` added as a whole number ({', '.join(str(y) for y in sorted(df['qcew_year'].unique().tolist()))}); "
               f"rows affected: {len(df):,} (all); no row removed.")

    out = df[["GEOID", "area_fips", "own_code", "agglvl_code", "disclosure_code", "year",
              "annual_avg_estabs", "annual_avg_emplvl", "avg_annual_pay",
              "qcew_fin_pay", "qcew_fin_emp", "qcew_fin_estab", "qcew_year"]].reset_index(drop=True)
    if write_log:
        write_log_section("qcew", log)
    facts = dict(withheld=n_w, all_zero=all_zero[all_zero].index.size, rows=len(out))
    return out, pd.DataFrame(steps), facts


if __name__ == "__main__":
    out, steps_df, facts = clean()
    (CAPSTONE / "data_clean").mkdir(exist_ok=True)
    out.to_csv(CAPSTONE / "data_clean" / "qcew_fin_2025.csv", index=False)
    steps_df.to_csv(CAPSTONE / "output" / "qcew_cleaning_steps.csv", index=False)
    print(facts)
    print("Benton:", out[out.GEOID == "05007"].to_dict("records"))
