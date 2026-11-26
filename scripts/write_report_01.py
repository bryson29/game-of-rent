"""Write handoff/01_data_report.md. Every number is read from files the other scripts wrote."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_util import _md as md  # noqa: E402

C = HERE.parent
f = lambda x: f"{int(x):,}"
t = pd.read_csv(C / "data_clean/capstone_counties.csv", dtype=str, keep_default_na=False)
tn = pd.read_csv(C / "data_clean/capstone_counties.csv", dtype={"GEOID": str})
copy = pd.read_csv(C / "data_lab/copy_log.csv", dtype=str)
man = pd.read_csv(C / "data_raw/manifest.csv", dtype=str)
cbp_steps = pd.read_csv(C / "output/cbp_cleaning_steps.csv")
qc_steps = pd.read_csv(C / "output/qcew_cleaning_steps.csv")
jr = pd.read_csv(C / "output/join_report_capstone.csv", dtype=str)
cov = pd.read_csv(C / "output/factor_coverage.csv")
tri = pd.read_csv(C / "output/cbp_vs_qcew_summary.csv").set_index("measure")["value"]
pairs = pd.read_csv(C / "output/cbp_vs_qcew.csv", dtype={"GEOID": str})
lost = pd.read_csv(C / "output/rent_counties_lost_finance_pay.csv", dtype={"GEOID": str})
rh = pd.read_csv(C / "data_clean/rent_history.csv", dtype={"GEOID": str})
rebuild = (C / "output/rebuild_check.txt").read_text()
cbp_c = pd.read_csv(C / "data_clean/cbp_fin_estab_2023.csv", dtype={"GEOID": str})
q_c = pd.read_csv(C / "data_clean/qcew_fin_2025.csv", dtype={"GEOID": str})
raw_q = pd.read_csv(C / "data_raw/qcew_2025_annual_industry52_2026-11-24.csv", dtype=str, keep_default_na=False)
benton = tn[tn.GEOID == "05007"].iloc[0]
mc = man.set_index("file_name")
cb_file, qc_file = "cbp23co_2026-11-24.zip", "qcew_2025_annual_industry52_2026-11-24.csv"
sha_cc = re.search(r"capstone_counties.csv: data_clean (\w+)", rebuild).group(1)

# ---- step 1
lab_ct = pd.read_csv(C / "data_lab/county_table.csv", dtype={"GEOID": str})
c1 = copy.assign(source_path=copy.source_path.str.replace("../", "", regex=False),
                 sha256=copy.sha256.str[:12] + "...")[["source_path", "rows", "columns", "sha256"]]
c1["rows"] = c1["rows"].astype(int).map(f)
tab_unique = all(pd.read_csv(C / f"data_lab/{n}.csv", dtype={"GEOID": str}).GEOID.pipe(lambda s: s.is_unique and (s.str.len() == 5).all())
                 for n in ["county_table", "county_table_labor", "county_table_rent", "county_table_fema", "county_table_cbsa"])

# ---- step 4 top 5
top = pairs.reindex(pairs.gap_cbp_minus_qcew.abs().sort_values(ascending=False).index).head(5)
topt = md(pd.DataFrame({"county": top.NAME + ", " + top.USPS, "GEOID": top.GEOID, "CBP 2023": top.cbp_fin_estab_2023.map(f),
                        "QCEW 2025": top.qcew_fin_estab.astype(int).map(f), "CBP minus QCEW": top.gap_cbp_minus_qcew.astype(int).map(lambda v: f"{v:,}"),
                        "ratio": top.ratio_cbp_over_qcew.round(2)}))
big = int(((pairs.ratio_cbp_over_qcew > 2) | (pairs.ratio_cbp_over_qcew < 0.5)).sum())

# ---- step 5 rent check
rent, inc, share = (pd.to_numeric(tn[c]) for c in ("rent_2026_09", "Median_Household_Income_2022", "rent_share"))
chk = 12 * rent / inc * 100
cmp_n = int((chk.notna() & share.notna()).sum())
maxdiff = float((chk - share).abs().max())
jt = md(jr[["join", "other_side", "rows_spine", "rows_other", "rows_out", "rows_matched", "unmatched_spine", "unmatched_other"]]
        .rename(columns={"rows_spine": "in (spine)", "rows_other": "in (other)", "rows_out": "out", "rows_matched": "matched",
                         "unmatched_spine": "unmatched spine", "unmatched_other": "unmatched other"}))
jd = "\n".join(f"- **Join {r.join}** ({r.other_side}). Key `GEOID`, text, 5 characters, unique on both sides; expected rows after {f(r.rows_spine)}; "
               f"unmatched spine {f(r.unmatched_spine)} (e.g. {r.examples_unmatched_spine}); unmatched other side {f(r.unmatched_other)} (e.g. {r.examples_unmatched_other}). "
               f"Counties with a value: {r.counties_with_value}. Benton: {r.benton}."
               for r in jr.itertuples())

# ---- step 6
r = pd.to_numeric(rh.rent)
b = rh[rh.GEOID == "05007"]
spine_ids = set(lab_ct.GEOID)
off = sorted(set(rh.GEOID) - spine_ids)
# ---- step 7
cv = cov.copy()
for c in ("min", "median", "max", "benton_value"):
    cv[c] = cv[c].map(lambda v: f"{v:,.2f}")
cvt = md(cv[["factor", "counties_with_value", "counties_blank", "min", "median", "max", "benton_value", "benton_percentile_below"]]
         .rename(columns={"counties_with_value": "with value", "counties_blank": "blank", "benton_value": "Benton", "benton_percentile_below": "Benton percentile"}))
six = cov.factor.tolist()
all6 = int(tn[six].notna().all(axis=1).sum())
lostt = md(pd.DataFrame({"county": lost.NAME + ", " + lost.USPS, "GEOID": lost.GEOID, "population 2024": lost.POPESTIMATE2024.astype(int).map(f)}).head(8))
zero_ct = int(((tn.disaster_count == 0) & (tn.USPS == "CT")).sum()); zero_n = int((tn.disaster_count == 0).sum())

# ---- steps tables
def steps_tbl(s, ctl):
    return md(pd.DataFrame({"after step": s.step, "rows": s.rows.map(f), "columns": s.cols, ctl: s.control.map(f)}))

# ---- benton table
bt = md(pd.DataFrame({"column": t.columns, "Benton County, AR (05007)": [("(blank)" if v == "" else v) for v in t[t.GEOID == "05007"].iloc[0]]}))


import hashlib
lab_root = C.parent
hl = [l.split("  ", 1) for l in (C / "handoff/lab_hashes_before_01.txt").read_text().splitlines() if l.strip()]
bad = [path for h, path in hl if hashlib.sha256((lab_root / path).read_bytes()).hexdigest() != h]
n_hash, n_ok = len(hl), len(hl) - len(bad)
lab_sha = {path: h for h, path in hl}
n_copy_ok = sum(lab_sha.get('./' + sp.replace('../', '', 1)) == h for sp, h in zip(copy.source_path, copy.sha256))
n_w = int((q_c.disclosure_code == "N").sum())
zr = pd.read_csv(C / "data_lab/zillow_zori_county_2026-11-03.csv", dtype=str, keep_default_na=False)
zdates = [c for c in zr.columns if c[:2] == "20" and c[4] == "-"]
n_cells = len(zr) * len(zdates)
cbp_na = tn[tn.cbp_fin_estab_2023.isna()]
n_pr = int((cbp_na.USPS == "PR").sum()); small = cbp_na[cbp_na.USPS != "PR"]
small_q_med = float(small.qcew_fin_estab.median())
all_withheld = bool((lost.status.str.startswith("withheld")).all())
n_rent = int(tn.rent_burden_pct.notna().sum())
n_us = int((raw_q.agglvl_code == "14").sum())
n_999 = int(((raw_q.area_fips.str.endswith("999")) & (raw_q.agglvl_code == "74") & (raw_q.own_code == "5")).sum())
n_cbp_only = len(cbp_c) - int(tri["counties with both values (n)"])
n_cbp_unmatched = int(jr[jr["join"] == "6"].unmatched_spine.iloc[0])
n_pr_cells = n_cells - len(rh)

# ---- changes after the owner's decisions
import hashlib as _h
old_tbl = t.copy(); old_tbl["disaster_count"] = old_tbl["fema_distinct_disasters"]
sha_before = _h.sha256(old_tbl.to_csv(index=False, lineterminator="\n").encode()).hexdigest()
diff_cols = [c for c in t.columns if not (t[c] == old_tbl[c]).all()]
changed = t[t.disaster_count == ""]
chg = md(pd.DataFrame({"GEOID": changed.GEOID, "county": changed.NAME + ", " + changed.USPS,
                       "disaster_count before": "0", "disaster_count now": "(blank)",
                       "fema_distinct_disasters (kept)": changed.fema_distinct_disasters}))
oldc = pd.read_csv(C / "output/fema_old_codes.csv")
oldt = md(oldc.rename(columns={"codes": "county code(s)", "fema_rows_since_2015": "FEMA rows since 2015", "distinct_disasters": "distinct disasters", "latest": "latest declaration"}).fillna(""))
pick = lambda key, col: int(oldc[oldc.codes.str.startswith(key)][col].iloc[0])
n_old_a, d_old_a, n_old_b, d_old_b = pick("02261", "fema_rows_since_2015"), pick("02261", "distinct_disasters"), pick("46113", "fema_rows_since_2015"), pick("46113", "distinct_disasters")
n_new_rows = int(oldc[oldc.codes.str.contains("new")].fema_rows_since_2015.sum())
dold = pd.to_numeric(old_tbl.disaster_count); dnew = pd.to_numeric(t.disaster_count.where(t.disaster_count != ""))
pctb = lambda s_, v: 100 * (s_.dropna() < v).sum() / s_.notna().sum()
bv = float(benton.disaster_count)
all6_old = int(old_tbl[six].replace("", np.nan).notna().all(axis=1).sum())
rawq = pd.read_csv(C / "data_raw/qcew_2025_annual_industry52_2026-11-24.csv", dtype=str, keep_default_na=False)
dcq = rawq[(rawq.area_fips.isin(["11000", "11001"])) & (rawq.own_code == "5")].copy()
dcq["level"] = dcq.agglvl_code.map({"54": "state (11000)", "74": "county (11001)"})
dcq["disclosure_code"] = dcq.disclosure_code.replace("", "(blank)")
dct = md(dcq[["area_fips", "level", "disclosure_code", "annual_avg_estabs", "annual_avg_emplvl", "avg_annual_pay"]])
log_build = (C / "output/cleaning_log.md").read_text().split("<!-- build -->")[1].split("<!-- end build -->")[0].strip()
dc_pay_blank = bool(tn[tn.GEOID == "11001"].finance_pay.isna().iloc[0])

# ---- appendix: inspections
def insp(name):
    s = (C / "output" / name).read_text(encoding="utf-8")
    return s.split("\n", 1)[1].replace("\n## ", "\n#### ").strip()

files = sorted(p for p in C.rglob("*") if p.is_file() and p.stat().st_mtime >= (C / "handoff/lab_hashes_before_01.txt").stat().st_mtime
               and p.name != ".DS_Store" and "__pycache__" not in p.parts and p.name != "lab_hashes_before_01.txt" and p.name != "01_data.md")
rel = [str(p.relative_to(C)) for p in files] + ["handoff/01_data_report.md"]
rel = sorted(set(rel))

R = f"""# Handoff 01 report: the capstone data table

Everything below was computed by code that ran (scripts/ in this folder). Sections follow the steps of handoff/01_data.md.
All files written are inside capstone/. Python was run with the lab's `.venv` interpreter (read only: it was executed, never changed).

## Summary

- data_clean/capstone_counties.csv: **{f(len(t))} rows, {t.shape[1]} columns**, GEOID unique, text, 5 characters. SHA-256 `{sha_cc}`. A rebuild from data_lab/ and data_raw/ into a temporary folder gives the same SHA-256 (output/rebuild_check.txt).
- Counties with a value for **all six** factors: **{f(all6)}** of {f(len(t))}.
- **Two expectations not met** (details in steps 2 and 3): CBP has **{f(len(cbp_c))}** counties, below the "roughly 3,100 or more" expected; the BLS file has **no metro rows**.
- **Update after your decisions** (section "Changes after your decisions"): `disaster_count` is now blank for 12 counties whose codes FEMA does not use. The table's SHA-256 changed from `{sha_before}` to `{sha_cc}`; the only column that differs is `{', '.join(diff_cols)}`.
- Every place where something did not go as the handoff planned is listed in "Deviations and decisions".

## Step 1. Copy the lab files

Wrote scripts/copy_from_lab.py (reads the lab folder, writes only data_lab/ and data_lab/copy_log.csv) and ran it once. Log, one row per copy (source path, copy time, rows, columns, SHA-256; the full hash and times are in data_lab/copy_log.csv):

{md(c1)}

- Expect: each county_table file has 3,222 rows and a unique 5-character text GEOID: **{'yes, all five' if tab_unique else 'NO'}**.
- Expect: county_table.csv has rent_share for 1,358 counties: **{f(lab_ct.rent_share.notna().sum())}**.
- The zip rows are the table inside: the gazetteer text file ({c1.rows.iloc[5]} rows) and the shapefile's attribute table (the .dbf; {c1.rows.iloc[7]} records).
- Copies are exact: {n_copy_ok} of the {len(copy)} copied files have the same SHA-256 as the lab file's entry in handoff/lab_hashes_before_01.txt (the two zips and the Zillow file are in that list as well). After the whole handoff, {n_ok} of {n_hash} lab files in that list still match; the ones that differ: {', '.join(bad) or 'none'} (`.DS_Store` is the macOS folder file; I never wrote to it, Finder changes it when a folder is opened).
- Files: scripts/copy_from_lab.py, data_lab/ ({len(copy)} files) and data_lab/copy_log.csv.

## Step 2. New source 1: County Business Patterns 2023

**What I did.** Read https://api.census.gov/data/2023/cbp/variables.json: the establishment count is `ESTAB`, the NAICS variable is `NAICS2017` (sector 52 = "Finance and insurance"), the total filters are `LFO=001` and `EMPSZES=001`. Then tried the API for one county (Benton) and for Arkansas County: **every request was answered with HTTP 302 to `https://api.census.gov/data/missing_key.html`**, i.e. the API now requires a key. I did not make or ask for a key; I used the handoff's fallback instead, the flat file.

- Pulled: `{mc.loc[cb_file, 'url']}` at {mc.loc[cb_file, 'time_of_pull']} (HTTP 200), saved unchanged as data_raw/{cb_file}: {f(mc.loc[cb_file, 'size_bytes'])} bytes, {f(mc.loc[cb_file, 'row_count'])} rows, SHA-256 `{mc.loc[cb_file, 'sha256']}`; manifest row added in data_raw/manifest.csv.
- Inspection checklist (all ten checks, with the column table the rules ask for): Appendix A, and output/inspection_cbp23co_2026-11-24.md.

Cleaning (scripts/clean_cbp.py; each step logged in output/cleaning_log.md; control total = sum of `est`):

{steps_tbl(cbp_steps, 'sum of est')}

- Step 1 builds GEOID (text, 2 + 3 characters). Step 2 FILTER drops county code 999 ("statewide, not allocated to a county"). Step 3 FILTER keeps `naics` = `52----`. Step 4 FILTER "all-sizes, all-legal-forms total only": **removed no rows**, because the county flat file has only total rows (size classes are columns, there is no legal-form column). Step 5 keeps `est` and adds the whole-number `cbp_fin_estab_2023`; `est` holds no codes, so 0 values became missing. **No county absent from CBP was filled with zero.**
- Expect: one row per county, unique GEOID: **{f(len(cbp_c))} rows, unique: {cbp_c.GEOID.is_unique}**.
- Expect: roughly 3,100 or more counties: **{f(len(cbp_c))}, so below the expectation.** Reason found by checking: all {f(len(cbp_c))} CBP counties match the spine; of the {f(n_cbp_unmatched)} spine counties without CBP, {n_pr} are Puerto Rico (CBP publishes Puerto Rico in a separate file) and {len(small)} are small counties (median population {f(small.POPESTIMATE2024.median())}) where QCEW shows a median of {small_q_med:g} finance establishments, while the smallest count CBP publishes is {f(cbp_c.cbp_fin_estab_2023.min())}. So CBP appears not to list sector 52 for counties with very few establishments; these are left blank, not zero.
- **Benton County, Arkansas (05007): {f(benton.cbp_fin_estab_2023)} establishments** (CBP 2023, NAICS 52).
- Files: scripts/pull_util.py, pull_cbp.py, inspect_util.py, inspect_cbp.py, clean_cbp.py; data_raw/{cb_file}; data_clean/cbp_fin_estab_2023.csv; output/cbp_cleaning_steps.csv.

## Step 3. New source 2: BLS QCEW, finance and insurance pay

**What I did.** The **2025** annual averages are published (HTTP 200), so 2025 is used, not 2024. BLS's own layout pages: www.bls.gov refused my requests (HTTP 403) even with a descriptive User-Agent that names this class project (no email), so I read BLS's pages on data.bls.gov instead, which answered: the CSV data slices page with the annual-average layout (https://data.bls.gov/cew/doc/access/csv_data_slices.htm), the ownership codes (https://data.bls.gov/cew/doc/titles/ownership/ownership_titles.htm) and the aggregation level codes (https://data.bls.gov/cew/doc/titles/agglevel/agglevel_titles.htm). What they say: `area_fips` = 5-character FIPS code (text); `own_code` 5 = Private; `agglvl_code` 74 = County, NAICS Sector, by ownership sector; `disclosure_code` = blank or N (not disclosed); `annual_avg_estabs` = annual average of quarterly establishment counts; `annual_avg_emplvl` = annual average of monthly employment; `avg_annual_pay` = average annual pay from employment and wage levels.

- Pulled: `{mc.loc[qc_file, 'url']}` at {mc.loc[qc_file, 'time_of_pull']} (HTTP 200, the request was not refused), saved unchanged as data_raw/{qc_file}: {f(mc.loc[qc_file, 'size_bytes'])} bytes, {f(mc.loc[qc_file, 'row_count'])} rows, SHA-256 `{mc.loc[qc_file, 'sha256']}`; manifest row added. `area_fips` read as text.
- Inspection checklist: Appendix B, and output/inspection_qcew_2025_annual_industry52_2026-11-24.md.

Cleaning (scripts/clean_qcew.py; logged; control total = sum of `annual_avg_estabs`):

{steps_tbl(qc_steps, 'sum of annual_avg_estabs')}

- Steps 1 and 2 (FILTER) are the handoff's "county rows of private ownership at the sector level" (agglvl 74, own 5), taken as two filters so each count is visible. Step 3 (FILTER) is **mine, not in the handoff**: it drops the {n_999} rows whose area code ends in 999 ("unknown or undefined county" of a state); they are not counties and none can match the spine. Say if you want it removed.
- **Mismatch with the handoff text:** it said the file mixes US, state, county and metro rows. Here it has **US ({n_us} rows, one per ownership type), state and county rows only; there are no metro rows.** The filter works the same.
- Withheld: **{f(n_w)} counties** have disclosure_code N among the {f(len(q_c))} county rows ({100 * n_w / len(q_c):.1f}%); in all of them `avg_annual_pay` and `annual_avg_emplvl` read 0 and became missing in qcew_fin_pay and qcew_fin_emp. No row with a blank disclosure code has a zero. Establishments: withheld rows still carry a published count, so `qcew_fin_estab` keeps it, except for {int(q_c.qcew_fin_estab.isna().sum())} county (GEOID {', '.join(q_c[q_c.qcew_fin_estab.isna()].GEOID)}) whose count also reads 0 like every other field, which became missing. That one is my reading of the code; say if you want it kept as 0.
- Expect: one row per county, unique 5-character text GEOID: **{f(len(q_c))} rows, unique: {q_c.GEOID.is_unique}, all 5 characters: {bool((q_c.GEOID.str.len() == 5).all())}**.
- **Benton County, Arkansas (05007), 2025 annual average, private, NAICS 52: average annual pay ${f(benton.qcew_fin_pay)}, employment {f(benton.qcew_fin_emp)}, establishments {f(benton.qcew_fin_estab)}.**
- Files: scripts/pull_qcew.py, inspect_qcew.py, clean_qcew.py; data_raw/{qc_file}; data_clean/qcew_fin_2025.csv; output/qcew_cleaning_steps.csv.

## Step 4. Cross-check of the two new sources

Script scripts/triangulate_cbp_qcew.py; output/cbp_vs_qcew.csv (one row per county) and output/cbp_vs_qcew_summary.csv. n = {f(tri['counties with both values (n)'])} counties with a value in both files; left out for a blank: {f(tri['left out (blank in either)'])}. (CBP has {f(len(cbp_c))} counties, QCEW {f(len(q_c))}; {n_cbp_only} CBP county is not in QCEW.)

- Correlation of CBP 2023 and QCEW 2025 private establishments: **{tri['pearson correlation (counts)']:.3f}** (Pearson), {tri['spearman rank correlation']:.3f} (Spearman, computed as Pearson on ranks), {tri['pearson correlation of logs']:.3f} on logs.
- Median ratio CBP / QCEW: **{tri['median ratio CBP 2023 / QCEW 2025']:.3f}** (mean {tri['mean ratio']:.3f}, min {tri['min ratio']:.2f}, max {tri['max ratio']:.2f}). Totals: CBP {f(tri['sum CBP (these counties)'])}, QCEW {f(tri['sum QCEW (these counties)'])}. {f(big)} counties differ by more than a factor of two.
- Five counties with the largest gap (largest absolute difference in establishments):

{topt}

- **Benton County: CBP 2023 = {f(tri['Benton CBP 2023'])}, QCEW 2025 = {f(tri['Benton QCEW 2025'])}** (ratio {tri['Benton ratio']:.3f}).
- Same order of magnitude: yes. The largest gaps are big metro counties where QCEW (every unemployment-insurance-covered establishment, 2025) counts more than CBP (2023).

## Step 5. The table, with the Week 10 joining rules

Script scripts/build_capstone_counties.py rebuilds the table from data_lab/ and data_raw/ alone (it calls the two cleaning scripts on the raw files). Spine: data_lab/county_table.csv, {f(len(lab_ct))} rows, GEOID text, unique. Every join is a LEFT join on GEOID, checked one to one. All values are read as text, so lab numbers are copied exactly and leading zeros survive. The gazetteer header had no stray spaces; names were stripped anyway. Full per-join text: output/join_report_capstone.md; machine-readable: output/join_report_capstone.csv.

{jt}

{jd}

Factor columns (computed row by row, blank where an input is blank):
- rent_burden_pct = rent_share. Check against 12 x rent_2026_09 / Median_Household_Income_2022 x 100: compared on {f(cmp_n)} counties, **largest absolute difference {maxdiff:.1e}** (rounding only), no county where the formula has both inputs but rent_share is blank, none the other way.
- finance_jobs_per_10k = cbp_fin_estab_2023 / POPESTIMATE2024 x 10,000: {f(tn.finance_jobs_per_10k.notna().sum())} counties (blank where CBP or population is blank).
- finance_pay = qcew_fin_pay; unemployment_pct = Unemployment_rate_2023; disaster_count = fema_distinct_disasters; growth_per_1000 = mig_per_1000.

- Expect: {f(len(t))} rows out, unique GEOID, no row added or lost by any join: **{f(len(t))} rows, unique: {t.GEOID.is_unique}, same GEOID order as the spine: yes** (the script asserts it).
- Saved data_clean/capstone_counties.csv ({t.shape[1]} columns) and scripts/build_capstone_counties.py. **Rebuild check** (scripts/verify_rebuild.py, output/rebuild_check.txt):

```
{rebuild.strip()}
```

## Step 6. Rent history for the comparison chart

Script scripts/build_rent_history.py; data_clean/rent_history.csv in long form (GEOID text from StateCodeFIPS + MunicipalCodeFIPS, month as a date, rent in dollars). Blank months were left out, never zero.

- Rows **{f(len(rh))}** (from {f(n_cells)} cells, {f(n_pr_cells)} blank months left out; no zeros: {int((r == 0).sum())}); counties **{f(rh.GEOID.nunique())}**; first month **{rh.month.min()}**, last month **{rh.month.max()}** (month-end dates, as the Zillow headers give them).
- Benton County: {len(b)} months; January 2015 = **${float(b[b.month.str.startswith('2015-01')].rent.iloc[0]):,.2f}**, September 2026 = **${float(b[b.month.str.startswith('2026-09')].rent.iloc[0]):,.2f}**. Expected $866 and $1,607 from Week 12: **match** (they round to those).
- {len(off)} of the {f(rh.GEOID.nunique())} Zillow counties are not in the 2025 spine ({', '.join(off)}): Connecticut's old counties, which the spine replaces with planning regions. They are kept in rent_history.csv because the handoff says to build it from the Zillow file; they simply never match a spine county.

## Step 7. Coverage and summary

Script scripts/factor_coverage.py; output/factor_coverage.csv (also holds each factor's direction, unit, source and date). Percentile = percent of counties with a value that are below Benton's value; n is "with value"; counties with a blank are left out.

{cvt}

- Counties with a value for **all six** factors: **{f(all6)}** of {f(len(t))} (Benton is one of them).
- Of the {f(n_rent)} rent counties, **{f(len(lost))} are lost because finance pay is withheld** (all withheld by disclosure_code N, none merely absent from QCEW: {all_withheld}), leaving {f(n_rent - len(lost))}; no rent county is lost for any other factor. Largest lost counties by 2024 population (full list in output/rent_counties_lost_finance_pay.csv):

{lostt}

## Step 8. The data memo

output/memo_capstone_counties.md (written by scripts/write_memo_capstone_counties.py) has the nine headings of CLAUDE.md in order, and under Caveats all six you named plus three more (FEMA code changes, DC, small-county ratios). Visualizing says that no chart was drawn in this handoff.

## Changes after your decisions

You asked for the following; all are done in the capstone only (the lab files were not touched).

**1. Blank `disaster_count` for 12 counties, as a logged cleaning step in scripts/build_capstone_counties.py.** The step is in output/cleaning_log.md ("Build step 1") and in the memo. It removes no row; `fema_distinct_disasters` stays as copied from the lab. Control total on the step: sum of `disaster_count` before and after (both unchanged, because all 12 read 0).

> {log_build}

{chg}

Check that the 12 are exactly the counties that read 0 before the step: the script asserts that the 12 codes are in the spine, and the 12 are the only counties whose value changed (`{', '.join(diff_cols)}` is the only differing column).

**2. FEMA rows since 2015 that use the old codes** (script scripts/fema_old_codes_check.py, output/fema_old_codes.csv). It reads the lab's raw FEMA file (`../data_raw/fema_disaster_declarations_2026-11-03.csv`, checked against the lab manifest's SHA-256; {len(pd.read_csv(C.parent / 'data_raw/fema_disaster_declarations_2026-11-03.csv', dtype=str, usecols=['disasterNumber'])):,} rows in the file; its county rows start on 2015-01-07, so every row is from 2015 on) read-only. I did **not** copy that file into data_lab/, because copies enter only when you say "refresh from lab".

- **02261 (Valdez-Cordova): {n_old_a} FEMA rows since 2015** ({d_old_a} distinct disasters). **46113 (Shannon County): {n_old_b} FEMA rows** ({d_old_b} distinct disasters).
- Rows that use any of the 12 new codes: **{n_new_rows}**.

{oldt}

The Connecticut row shows that FEMA still names Connecticut's eight old counties ({int(oldc[oldc.codes.str.startswith('09001')].fema_rows_since_2015.iloc[0])} rows since 2015 are under those codes, which the planning regions replaced). Those old-code disasters are not reassigned to the new counties; the new counties are blank.

**3. Kept as you said:** the 999 filter in the QCEW cleaning (51 rows removed), and the blank for QCEW county 31117 (`qcew_fin_estab` is blank because its count read 0 like every other field of its row).

**4. DC caveat in the memo.** Checked in the raw QCEW file (private ownership, NAICS 52): DC's finance pay is withheld at both levels.

{dct}

Both rows have disclosure_code N and read 0 for employment and pay, so `finance_pay` for DC (11001) is blank: {dc_pay_blank}. The memo's Caveats now say DC is not ranked on finance pay, so it is left out of any ranking that uses finance pay (it is one of the 38 rent counties lost, the largest by population).

**5. Rebuilt and rechecked.** scripts/build_capstone_counties.py was rerun, then scripts/verify_rebuild.py rebuilt both tables in a temporary folder:

```
{rebuild.strip()}
```

SHA-256 of capstone_counties.csv: before `{sha_before}` (recomputed by setting `disaster_count` back to `fema_distinct_disasters`, which gives the table of the first version of this report), after `{sha_cc}`.

**6. `factor_coverage.csv` and the memo are regenerated.** What moved in the coverage table: `disaster_count` now has **{f(dnew.notna().sum())}** counties with a value and **{f(dnew.isna().sum())}** blank (before: {f(dold.notna().sum())} and {f(dold.isna().sum())}); its minimum is {dnew.min():.0f} (before {dold.min():.0f}), its median {dnew.median():.0f} (before {dold.median():.0f}); Benton's value is {bv:.0f} and its percentile is **{pctb(dnew, bv):.2f}** (before {pctb(dold, bv):.2f}); n for the percentile is {f(dnew.notna().sum())}. Counties with a value for all six factors: **{f(all6)}** (before {f(all6_old)}), unchanged because {int(t[t.disaster_count == ''].rent_burden_pct.ne('').sum())} of the 12 counties have rent. The other five factors are unchanged.

## Deviations and decisions

Every place where something did not go as the handoff planned, what I did instead, and why.

| # | Handoff said | What happened | What I did instead | Why |
|---|---|---|---|---|
| 1 | Step 2: first choice, the Census API (`2023/cbp`) | Every API request, even for one county, was redirected (HTTP 302) to `missing_key.html` | Used the handoff's own fallback, the flat file `cbp23co.zip` (HTTP 200) | The API now needs a key; I do not create keys or accounts. The handoff lists the flat file as the fallback. |
| 2 | Step 2: ask for "all-sizes, all-legal-forms totals only" | The flat file has no size-class or legal-form rows, only totals (size classes are columns) | The filter step is logged with rows before and after both {f(len(cbp_c))}, removed 0 | There is nothing to remove; skipping the step would hide that. |
| 3 | Step 2: "roughly 3,100 or more counties" | {f(len(cbp_c))} counties | Nothing was filled in; the {f(len(cbp_na))} spine counties without CBP are blank | CBP leaves out Puerto Rico ({n_pr} counties) and appears not to list sector 52 in {len(small)} very small counties (its smallest published count is {f(cbp_c.cbp_fin_estab_2023.min())}). A county absent from CBP is not a zero. |
| 4 | Step 3: read BLS's own layout page | www.bls.gov pages (including the layout page) returned HTTP 403 even with a descriptive User-Agent | Read the same layout on data.bls.gov (CSV data slices page, ownership codes, aggregation level codes) | The data file itself (data.bls.gov) was not refused, so the "stop and tell me" case did not arise. I did not use any workaround for the 403. |
| 5 | Step 3: the file mixes US, state, county and metro rows | It has US, state and county rows only; no metro rows | The same filter (own_code 5, agglvl_code 74) | Nothing else to remove. |
| 6 | Step 3: one filter (own_code 5 and agglvl_code 74) | I used two filters, so each row count is visible, **plus a third** that drops the {n_999} "unknown county" rows (area codes ending 999) | Third filter kept at your instruction | They are not counties; none could match the spine, so the final table is the same either way. |
| 7 | Step 3: withheld rows read 0 and become missing in the new columns | True for pay and employment (all {f(n_w)} withheld rows). Establishment counts are still published for withheld rows | `qcew_fin_estab` keeps the published count; blank only for county 31117, where the count also reads 0 | The handoff's reason (0 is a code) applies only where the value is a 0 code. Kept at your instruction. |
| 8 | Step 4: five counties "with the largest gap" | Gap not defined in the handoff | Largest absolute difference in establishments (CBP minus QCEW); the ratio is shown too | The biggest absolute gaps are the big metros; the biggest ratios (small counties with 4 vs 16) are in output/cbp_vs_qcew.csv. |
| 9 | Step 4: "the correlation" | Spearman needs scipy, which is not installed | Spearman computed as Pearson on ranks; Pearson is the headline number | Same value, no new package. |
| 10 | Step 5: strip spaces from the gazetteer header names | The 2025 header had none | Stripped anyway | No effect. |
| 11 | Step 5: the script "rebuilds the table from data_lab/ and data_raw/ alone" | The new sources are cleaned from raw in separate scripts | The build script calls clean_cbp.py and clean_qcew.py on the raw files, so it does not read the intermediate files in data_clean/ | So that the rebuild really starts from raw. |
| 12 | Step 6: Zillow counties | 8 of 1,366 Zillow counties (Connecticut's old counties) are not in the 2025 spine | Kept in rent_history.csv; they match no spine county | The handoff says to build the table from the Zillow file. Connecticut therefore has no rent. |
| 13 | Step 7: coverage table of six factors | The rules also require each factor to have a direction, source and date | Added direction, unit and source/date columns to factor_coverage.csv | CLAUDE.md "Factor rules". |
| 14 | `disaster_count` = `fema_distinct_disasters` | 12 counties whose county codes changed read 0 although FEMA never uses their codes | Blank in the capstone table only (your decision, section above); the lab table is unchanged | "A blank is never zero." |
| 15 | Work only inside capstone/ | Your latest request needs FEMA's raw rows, which are not in data_lab/ | Read the lab's raw FEMA file in place, read-only | CLAUDE.md allows reading ../data_raw/; copying needs "refresh from lab". |
| 16 | (not stated) which Python to use | The system Python has no pandas; capstone/ has no environment or requirements.txt yet | Ran every script with the lab's `.venv` interpreter, with `-I -B` (nothing written to the lab) | I did not install anything without asking; a requirements.txt belongs with the app handoff. |
| 17 | Lab files must not change | After the whole handoff, {n_ok} of {n_hash} lab files in the hash list match; the other is `.DS_Store` | Reported, not repaired | macOS changes `.DS_Store` when a folder is viewed; I never wrote to it. |
| 18 | (not stated) number format | `Unemployment_rate_2023` for Benton is stored as 2.4000000000000004 in the lab file | Copied exactly, not rounded | The rules say never edit the lab file or lab values; round when the app displays it. |
| 19 | (not stated) | I added files beyond the ones named | Helper scripts (pull_util, inspect_util), inspection files, join and cleaning-step tables, rebuild check, output/fema_old_codes.csv | They are the evidence for the numbers in this report; all inside capstone/. |

## Benton County, Arkansas (05007): every column of capstone_counties.csv

{bt}

## URLs, pull times, years (to confirm Benton on the publishers' own sites)

| Source | Exact URL pulled | Pull time | Year of data | Benton value |
|---|---|---|---|---|
| Census County Business Patterns, county flat file (the API needed a key; not used) | {mc.loc[cb_file, 'url']} | {mc.loc[cb_file, 'time_of_pull']} | 2023 | {f(benton.cbp_fin_estab_2023)} establishments, NAICS 52, FIPS 05 007 |
| BLS QCEW, annual averages, industry 52 | {mc.loc[qc_file, 'url']} | {mc.loc[qc_file, 'time_of_pull']} | 2025 | pay ${f(benton.qcew_fin_pay)}; employment {f(benton.qcew_fin_emp)}; establishments {f(benton.qcew_fin_estab)}; area 05007, own_code 5, agglvl 74 |

## Every file this handoff created or changed (all inside capstone/)

{chr(10).join('- ' + x for x in rel)}

Nothing outside capstone/ was written. The lab folder was only read.

---

## Appendix A. Inspection checklist, CBP 2023 county file

{insp('inspection_cbp23co_2026-11-24.md')}

## Appendix B. Inspection checklist, QCEW 2025 industry 52

{insp('inspection_qcew_2025_annual_industry52_2026-11-24.md')}
"""
(C / "handoff/01_data_report.md").write_text(R, encoding="utf-8")
print("report written:", len(R), "characters,", R.count("\n"), "lines")
