"""Build data_clean/capstone_counties.csv: one row per county, every factor.

Rebuilds from data_lab/ (copies of the lab files) and data_raw/ (the two new
downloads, cleaned here by clean_cbp.py and clean_qcew.py) alone.

Spine: data_lab/county_table.csv (3,222 rows, GEOID text, unique). Every join is
a LEFT join on GEOID onto the spine, checked one-to-one so no spine row can be
added, duplicated or lost. All values are read as text so identifiers keep
their leading zeros and lab values are copied exactly; blanks stay blank.

  python build_capstone_counties.py            # writes data_clean/ and the reports in output/
  python build_capstone_counties.py --out DIR  # writes only DIR/capstone_counties.csv
"""
import argparse
import hashlib
import io
import sys
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clean_cbp  # noqa: E402
import clean_qcew  # noqa: E402

CAPSTONE = HERE.parent
LAB = CAPSTONE / "data_lab"
GAZ_ZIP = LAB / "2025_Gaz_counties_national_2026-10-13.zip"
BENTON = "05007"

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=None, help="folder for capstone_counties.csv (default data_clean/)")
args = ap.parse_args()
DEFAULT_RUN = args.out is None
OUT_DIR = Path(args.out) if args.out else CAPSTONE / "data_clean"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_text(path, **kw):
    return pd.read_csv(path, dtype=str, keep_default_na=False, **kw)


def as_text(df):
    """Nullable numbers to text, missing to an empty string."""
    return df.astype("string").fillna("").astype(str)


report, join_rows = [], []


def say(line=""):
    report.append(line)
    print(line)


def join(spine, other, name, key_other, keep, other_label, rename=None, example_cols=None):
    """LEFT join of `other` onto `spine` on GEOID, with the before/after report."""
    rename = rename or {}
    o = other[[key_other] + keep].copy()
    if key_other != "GEOID":
        o = o.rename(columns={key_other: "GEOID"})
    o = o.rename(columns=rename)
    new_cols = [rename.get(c, c) for c in keep]
    rows_in_spine, rows_in_other = len(spine), len(o)
    su, ou = spine["GEOID"].is_unique, o["GEOID"].is_unique
    say(f"### Join {name}: {other_label}")
    say(f"- Before: key on the spine side `GEOID` (text, {spine['GEOID'].str.len().unique().tolist()} characters, unique: {su}); "
        f"key on the other side `{key_other}` (text, {o['GEOID'].str.len().unique().tolist()} characters, unique: {ou}).")
    say(f"- Kind: LEFT join onto the spine, one to one. Columns kept: {', '.join(new_cols)}.")
    say(f"- Expected rows after: {rows_in_spine:,} (the spine's rows; the other side is unique, so no row can be added).")
    assert su and ou
    merged = spine.merge(o, on="GEOID", how="left", validate="one_to_one", indicator="_m")
    matched_mask = merged["_m"] == "both"
    matched = int(matched_mask.sum())
    spine_keys, other_keys = set(spine["GEOID"]), set(o["GEOID"])
    un_spine = sorted(spine_keys - other_keys)
    un_other = sorted(other_keys - spine_keys)
    name_of = spine.set_index("GEOID")["NAME"] + ", " + spine.set_index("GEOID")["USPS"]
    ex_s = "; ".join(f"{k} ({name_of[k]})" for k in un_spine[:3]) or "none"
    ex_o = ", ".join(un_other[:3]) or "none"
    merged = merged.drop(columns="_m")
    for c in new_cols:
        merged[c] = merged[c].fillna("")
    assert len(merged) == rows_in_spine and merged["GEOID"].is_unique
    received = {c: int((merged[c] != "").sum()) for c in new_cols}
    b = merged[merged["GEOID"] == BENTON].iloc[0]
    say(f"- After: rows in {rows_in_spine:,} (spine) and {rows_in_other:,} (other side); rows out {len(merged):,}; "
        f"rows matched {matched:,}.")
    say(f"- Unmatched on the spine side: {len(un_spine):,} (examples: {ex_s}).")
    say(f"- Unmatched on the other side: {len(un_other):,} (examples: {ex_o}).")
    say("- Counties that received a value: " + "; ".join(f"{c} {n:,}" for c, n in received.items()) + ".")
    say(f"- Benton County, Arkansas (05007): " + "; ".join(f"{c} = {b[c] if b[c] != '' else '(blank)'}" for c in new_cols) + ".")
    say()
    join_rows.append(dict(join=name, other_side=other_label, key="GEOID (text)", kind="left, one to one",
                          rows_spine=rows_in_spine, rows_other=rows_in_other, rows_out=len(merged), rows_matched=matched,
                          unmatched_spine=len(un_spine), unmatched_other=len(un_other),
                          examples_unmatched_spine=ex_s, examples_unmatched_other=ex_o,
                          columns_kept=" ".join(new_cols),
                          counties_with_value=" ".join(f"{c}={n}" for c, n in received.items()),
                          benton=" ".join(f"{c}={b[c]}" for c in new_cols)))
    return merged


say("# Joins for capstone_counties.csv")
say()
# --- the spine
spine = read_text(LAB / "county_table.csv")
say(f"Spine: data_lab/county_table.csv, {len(spine):,} rows, {spine.shape[1]} columns, GEOID text and unique: {spine['GEOID'].is_unique}.")
say()

# --- cleaned new sources (from data_raw/, through the cleaning scripts)
with redirect_stdout(io.StringIO()):
    cbp, _ = clean_cbp.clean(write_log=False)
    qcew, _, _ = clean_qcew.clean(write_log=False, verbose=False)
cbp, qcew = as_text(cbp), as_text(qcew)

# --- gazetteer from the zip (pipe separated)
with zipfile.ZipFile(GAZ_ZIP) as z:
    gaz = read_text(z.open([n for n in z.namelist() if n.endswith(".txt")][0]), sep="|")
gaz.columns = [c.strip() for c in gaz.columns]
for c in ("GEOID", "INTPTLAT", "INTPTLONG"):
    gaz[c] = gaz[c].str.strip()

t = spine
t = join(t, read_text(LAB / "county_table_labor.csv"), "1", "GEOID",
         ["Metro_2023", "Civilian_labor_force_2023", "Unemployment_rate_2023", "Median_Household_Income_2022"],
         "data_lab/county_table_labor.csv")
t = join(t, read_text(LAB / "county_table_rent.csv"), "2", "GEOID", ["rent_2026_09"], "data_lab/county_table_rent.csv")
t = join(t, read_text(LAB / "county_table_fema.csv"), "3", "GEOID",
         ["fema_distinct_disasters", "fema_latest_declaration_date"], "data_lab/county_table_fema.csv")
t = join(t, read_text(LAB / "county_table_cbsa.csv"), "4", "GEOID", ["cbsa_title", "cbsa_area_type"],
         "data_lab/county_table_cbsa.csv")
t = join(t, gaz, "5", "GEOID", ["INTPTLAT", "INTPTLONG"], "gazetteer 2025 (zip, pipe-separated)",
         rename={"INTPTLAT": "lat", "INTPTLONG": "lon"})
t = join(t, cbp, "6", "GEOID", ["cbp_fin_estab_2023"], "County Business Patterns 2023, NAICS 52 (cleaned from data_raw/)")
t = join(t, qcew, "7", "GEOID", ["qcew_fin_pay", "qcew_fin_emp", "qcew_fin_estab", "qcew_year"],
         "BLS QCEW 2025 annual averages, private, NAICS 52 (cleaned from data_raw/)")

# --- factor columns, computed row by row, blank where an input is blank
num = lambda c: pd.to_numeric(t[c].where(t[c] != ""), errors="coerce")  # blank -> NaN (never zero)
rent, income, pop = num("rent_2026_09"), num("Median_Household_Income_2022"), num("POPESTIMATE2024")

say("### Factor columns")
check = 12 * rent / income * 100
share = num("rent_share")
both = check.notna() & share.notna()
say(f"- rent_burden_pct = rent_share. Check against 12 x rent_2026_09 / Median_Household_Income_2022 x 100: "
    f"compared on {int(both.sum()):,} counties; largest absolute difference {float((check - share).abs()[both].max()):.2e}; "
    f"counties where the formula has both inputs but rent_share is blank: {int((check.notna() & share.isna()).sum())}; "
    f"counties with rent_share but a blank input: {int((share.notna() & check.isna()).sum())}.")
ratio = (num("cbp_fin_estab_2023") / pop.where(pop > 0) * 10000)
say(f"- finance_jobs_per_10k = cbp_fin_estab_2023 / POPESTIMATE2024 x 10,000; blank where either input is blank "
    f"(population blank in {int(pop.isna().sum())} counties; zero population in {int((pop == 0).sum())}).")


def fmt(s):
    return s.map(lambda v: "" if pd.isna(v) else repr(float(v)))


t["rent_burden_pct"] = t["rent_share"]
t["finance_jobs_per_10k"] = fmt(ratio)
t["finance_pay"] = t["qcew_fin_pay"]
t["unemployment_pct"] = t["Unemployment_rate_2023"]
t["disaster_count"] = t["fema_distinct_disasters"]
t["growth_per_1000"] = t["mig_per_1000"]

FACTORS = ["rent_burden_pct", "finance_jobs_per_10k", "finance_pay", "unemployment_pct", "disaster_count", "growth_per_1000"]
say("- finance_pay = qcew_fin_pay; unemployment_pct = Unemployment_rate_2023; disaster_count = fema_distinct_disasters; "
    "growth_per_1000 = mig_per_1000 (copied as they are).")

# --- cleaning step (owner's decision, 2026-11-24): disaster_count blank where the county code is not used in FEMA's records.
# FEMA's records use the codes in force when each disaster was declared (see scripts/fema_old_codes_check.py: rows
# since 2015 use 02261 and 46113, none use the 12 codes below). fema_distinct_disasters stays as copied from the lab.
FEMA_CODE_CHANGED = {
    **{f"091{n}0": "Connecticut planning region (replaced the 8 old counties)" for n in range(1, 10)},
    "02063": "Chugach Census Area (split from Valdez-Cordova 02261 in 2019)",
    "02066": "Copper River Census Area (split from Valdez-Cordova 02261 in 2019)",
    "46102": "Oglala Lakota County (was Shannon County 46113 until 2015)",
}
assert len(FEMA_CODE_CHANGED) == 12 and set(FEMA_CODE_CHANGED) <= set(t["GEOID"])
before_total = int(pd.to_numeric(t["disaster_count"]).sum())
hit = t["GEOID"].isin(FEMA_CODE_CHANGED)
was = t.loc[hit, "disaster_count"].tolist()
t.loc[hit, "disaster_count"] = ""
after_total = int(pd.to_numeric(t["disaster_count"].where(t["disaster_count"] != "")).sum())
BUILD_LOG = [
    f"- Build step 1, `disaster_count` (new column, from `fema_distinct_disasters`, which stays as copied from the lab) set to blank "
    f"for {int(hit.sum())} counties whose county codes FEMA's records do not use: the 9 Connecticut planning regions (09110 to 09190), "
    f"Chugach Census Area (02063) and Copper River Census Area (02066), both split from Valdez-Cordova (02261) in 2019, and "
    f"Oglala Lakota County (46102), which was Shannon County (46113) until 2015; rows affected: {int(hit.sum())} "
    f"(all had read {sorted(set(was))}); no row removed; rows {len(t):,}, columns {t.shape[1]}; sum of disaster_count before {before_total:,}, after {after_total:,}.",
]
say("### Cleaning steps on the factor columns")
say(BUILD_LOG[0])
# Build step 2 (handoff 02): Oglala Lakota County (46102) is Shannon County (46113) renamed in 2015, same land, so FEMA's
# rows under 46113 belong to it. The Alaska and Connecticut counties stay blank: their old counties split, so a count cannot be divided.
fema = read_text(LAB / "fema_disaster_declarations_2026-11-03.csv")
fema["GEOID"] = fema["fipsStateCode"] + fema["fipsCountyCode"]
fema = fema[(fema["fipsCountyCode"] != "000") & (fema["declarationDate"].str[:10] >= "2015-01-01")]
assert fema[fema["GEOID"] == "46102"].empty, "FEMA already has rows under 46102; the rename rule would double count"
shannon = fema[fema["GEOID"] == "46113"]["disasterNumber"].nunique()
i46102 = t.index[t["GEOID"] == "46102"][0]
assert t.at[i46102, "disaster_count"] == "" and t.at[i46102, "fema_distinct_disasters"] == "0"
t.at[i46102, "disaster_count"] = str(shannon)
total_2 = int(pd.to_numeric(t["disaster_count"].where(t["disaster_count"] != "")).sum())
BUILD_LOG.append(
    f"- Build step 2, `disaster_count` set to {shannon} for Oglala Lakota County (46102), the number of distinct disasters FEMA lists under "
    f"Shannon County (46113) from 2015 on (46113 is the old code of the same county, renamed in 2015; FEMA has no rows under 46102); "
    f"rows affected: 1; the 9 Connecticut planning regions, Chugach (02063) and Copper River (02066) stay blank (their old counties split, "
    f"so a count cannot be divided); no row removed; rows {len(t):,}, columns {t.shape[1]}; sum of disaster_count before {after_total:,}, after {total_2:,}.")
say(BUILD_LOG[1])

# Build step 3 (handoff 04): metro_pop_2024 = the sum of POPESTIMATE2024 over every county with the same cbsa_title
# (metro or micro area), computed per row from this table. Blank for a county in no area. Blank too when any county of
# the area has no population estimate (Puerto Rico), because a partial sum would understate the area; a blank is never 0.
pop = pd.to_numeric(t["POPESTIMATE2024"].where(t["POPESTIMATE2024"] != ""), errors="coerce")
in_area = t["cbsa_title"] != ""
area_sum = pop.groupby(t["cbsa_title"].where(in_area)).transform("sum")
area_missing = pop.isna().groupby(t["cbsa_title"].where(in_area)).transform("any").fillna(False).astype(bool)
t["metro_pop_2024"] = ""
ok = in_area & ~area_missing
t.loc[ok, "metro_pop_2024"] = area_sum[ok].round().astype(int).astype(str)
n_area_counties, n_area_titles = int(in_area.sum()), int(t.loc[in_area, "cbsa_title"].nunique())
n_incomplete = int((in_area & area_missing).sum())
BUILD_LOG.append(
    f"- Build step 3, `metro_pop_2024` added: for the {n_area_counties:,} counties in a metro or micro area ({n_area_titles:,} areas), the sum of "
    f"`POPESTIMATE2024` over every county with the same `cbsa_title`; blank for the {int((~in_area).sum()):,} counties in no area and for the "
    f"{n_incomplete:,} counties of areas where a county has no population estimate (all Puerto Rico); rows affected: {int(ok.sum()):,} with a value; "
    f"no row removed; rows {len(t):,}, columns {t.shape[1]}; sum of metro_pop_2024 {int(pd.to_numeric(t['metro_pop_2024'].where(t['metro_pop_2024'] != ''), errors='coerce').sum()):,}.")
say(BUILD_LOG[2])

# Build step 4: place_band from metro_pop_2024: 1 big city (1,000,000 or more), 2 mid-size (250,000 to 999,999),
# 3 small city or town (under 250,000), 4 countryside (no metro or micro area). Blank where the area total is blank.
mp = pd.to_numeric(t["metro_pop_2024"].where(t["metro_pop_2024"] != ""), errors="coerce")
band = pd.Series("", index=t.index, dtype=object)
band[~in_area] = "4"
band[mp >= 1_000_000] = "1"
band[(mp >= 250_000) & (mp < 1_000_000)] = "2"
band[mp < 250_000] = "3"
t["place_band"] = band
bc = t["place_band"].value_counts().to_dict()
BUILD_LOG.append(
    f"- Build step 4, `place_band` added from `metro_pop_2024`: 1 = big city (1,000,000 or more) {bc.get('1', 0):,} counties; 2 = mid-size (250,000 to 999,999) "
    f"{bc.get('2', 0):,}; 3 = small city or town (under 250,000) {bc.get('3', 0):,}; 4 = countryside (in no metro or micro area) {bc.get('4', 0):,}; "
    f"blank {bc.get('', 0):,} (Puerto Rico counties whose area has no population estimate); rows affected: {int((t['place_band'] != '').sum()):,}; "
    f"no row removed; rows {len(t):,}, columns {t.shape[1]}.")
say(BUILD_LOG[3])
bt = t[t["GEOID"] == BENTON].iloc[0]
say(f"- Place size, counties that received a value: metro_pop_2024 {int((t['metro_pop_2024'] != '').sum()):,}; place_band {int((t['place_band'] != '').sum()):,}. "
    f"Benton County, Arkansas (05007): cbsa_title {bt['cbsa_title']}; metro_pop_2024 = {bt['metro_pop_2024']}; place_band = {bt['place_band']}.")
say(f"- Counties with a value in disaster_count after both steps: {int((t['disaster_count'] != '').sum()):,}; fema_distinct_disasters still {int((t['fema_distinct_disasters'] != '').sum()):,}.")
say("- Counties with a value, factor columns (after the step above): " + "; ".join(f"{c} {int((t[c] != '').sum()):,}" for c in FACTORS) + ".")
say()

assert len(t) == 3222 and t["GEOID"].is_unique and (t["GEOID"].str.len() == 5).all()
assert list(t["GEOID"]) == list(spine["GEOID"]), "row order or rows changed"
out_path = OUT_DIR / "capstone_counties.csv"
t.to_csv(out_path, index=False, lineterminator="\n")
digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
say(f"Wrote {out_path}: {len(t):,} rows, {t.shape[1]} columns, SHA-256 {digest}.")

if DEFAULT_RUN:
    pd.DataFrame(join_rows).to_csv(CAPSTONE / "output" / "join_report_capstone.csv", index=False)
    (CAPSTONE / "output" / "join_report_capstone.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    from pull_util import write_log_section
    write_log_section("build", BUILD_LOG)
