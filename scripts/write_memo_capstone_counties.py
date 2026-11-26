"""Write output/memo_capstone_counties.md. Every number is read from the files the other scripts wrote."""
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_util import _md as md  # noqa: E402

C = HERE.parent
t = pd.read_csv(C / "data_clean/capstone_counties.csv", dtype={"GEOID": str})
man = pd.read_csv(C / "data_raw/manifest.csv", dtype=str)
cov = pd.read_csv(C / "output/factor_coverage.csv")
jr = pd.read_csv(C / "output/join_report_capstone.csv", dtype=str)
tri = pd.read_csv(C / "output/cbp_vs_qcew_summary.csv").set_index("measure")["value"]
lost = pd.read_csv(C / "output/rent_counties_lost_finance_pay.csv", dtype={"GEOID": str})
log = (C / "output/cleaning_log.md").read_text(encoding="utf-8")
rh = pd.read_csv(C / "data_clean/rent_history.csv", dtype={"GEOID": str})
old = pd.read_csv(C / "output/fema_old_codes.csv").set_index("codes")["fema_rows_since_2015"]
raw_q = pd.read_csv(C / "data_raw/qcew_2025_annual_industry52_2026-11-24.csv", dtype=str, keep_default_na=False)
dc = raw_q[(raw_q.area_fips.isin(["11000", "11001"])) & (raw_q.own_code == "5")].set_index("area_fips")
n = len(t)
f = lambda x: f"{int(x):,}"

new_man = man[man.file_name.str.startswith(("cbp23co", "qcew_"))]
src = md(new_man.assign(size_bytes=new_man.size_bytes.astype(int).map(f), row_count=new_man.row_count.astype(int).map(f))
         [["file_name", "url", "time_of_pull", "size_bytes", "row_count"]])
lab_cols = t.columns.tolist()
blank = t.isna().sum()
blank_tbl = md(pd.DataFrame({"column": [c for c in lab_cols if blank[c] > 0],
                             "blank": [f(blank[c]) for c in lab_cols if blank[c] > 0],
                             "share": [f"{100 * blank[c] / n:.1f}%" for c in lab_cols if blank[c] > 0]}))
dups = int(t.duplicated().sum()); dupk = int(t.GEOID.duplicated().sum())
jt = md(jr[["join", "other_side", "kind", "rows_spine", "rows_other", "rows_out", "rows_matched", "unmatched_spine", "unmatched_other"]]
        .rename(columns={"rows_spine": "rows in (spine)", "rows_other": "rows in (other)", "rows_out": "rows out",
                         "rows_matched": "matched", "unmatched_spine": "unmatched spine", "unmatched_other": "unmatched other"}))
ex = "\n".join(f"- Join {r.join} ({r.other_side}): spine examples {r.examples_unmatched_spine}; other-side examples {r.examples_unmatched_other}."
               for r in jr.itertuples())
cv = cov.copy()
for c in ("min", "median", "max", "benton_value"):
    cv[c] = cv[c].map(lambda v: f"{v:,.2f}")
cvt = md(cv[["factor", "direction", "counties_with_value", "counties_blank", "min", "median", "max", "benton_value", "benton_percentile_below"]]
         .rename(columns={"counties_with_value": "n (with value)", "counties_blank": "left out (blank)", "benton_value": "Benton",
                          "benton_percentile_below": "Benton percentile"}))
six = cov.factor.tolist()
all6 = int(t[six].notna().all(axis=1).sum())
rent_n = int(t.rent_burden_pct.notna().sum())
zero_n = int((t.disaster_count == 0).sum()); blank_dc = int(t.disaster_count.isna().sum())
oglala = int(t.loc[t.GEOID == "46102", "disaster_count"].iloc[0]); old_a = int(old.filter(like="02261").iloc[0]); old_b = int(old.filter(like="46113").iloc[0])
new_rows = int(old.filter(like="(new)").sum())
dc_ok = (dc.loc["11000", "disclosure_code"] == "N") and (dc.loc["11001", "disclosure_code"] == "N") and (dc.loc["11001", "avg_annual_pay"] == "0")
bands = tn_bands = t.place_band.value_counts()
bb = lambda k: int(bands.get(k, 0))
micro_big = int(((t.cbsa_area_type.fillna('').str.startswith('Micro')) & (t.metro_pop_2024 >= 250000)).sum())
bent = t[t.GEOID == '05007'].iloc[0]
topl = "; ".join(f"{r.NAME}, {r.USPS} ({int(r.POPESTIMATE2024):,})" for r in lost.head(5).itertuples())

memo = f"""# Data memo: capstone_counties.csv

Every number below was computed by code that ran (scripts/ in this folder); nothing is from memory.

## Source and pull date

Table: data_clean/capstone_counties.csv, built by scripts/build_capstone_counties.py from the lab county table and four of its companion files (copied into data_lab/ by scripts/copy_from_lab.py, logged in data_lab/copy_log.csv), the 2025 Census gazetteer, and two new downloads pulled on 2026-11-24 (data_raw/manifest.csv):

{src}

The Census API for County Business Patterns answered with a redirect to a "missing key" page, so the flat file named as the fallback in the handoff was used.

## Rows and unit of observation

{f(n)} rows and {t.shape[1]} columns. One row is one county or county equivalent of the 2025 Census gazetteer (Alaska boroughs and census areas, Connecticut planning regions and Puerto Rico municipios included). GEOID is a 5-character text key, unique ({dupk} duplicates), with leading zeros kept ({int(t.GEOID.str.startswith('0').sum()):,} codes start with 0). Rent history (data_clean/rent_history.csv) has {f(len(rh))} rows, one per county and month with a rent, for {f(rh.GEOID.nunique())} Zillow counties.

## Period

The factors cover different years: median household income 2022; unemployment 2023; County Business Patterns establishments 2023; population and migration 2024; QCEW finance pay 2025 annual average; Zillow rent September 2026; FEMA declarations 2015 to October 2026. Rent history runs from {rh.month.min()} to {rh.month.max()}.

## Missing and duplicates

Exact duplicate rows: {dups}. Duplicate GEOID: {dupk}. Blank cells by column (columns with at least one blank; a blank is never a zero):

{blank_tbl}

`disaster_count` is blank for {blank_dc} counties whose codes FEMA's records do not use (see Cleaning). Why the other blanks (from the checks in this handoff, not proof of CBP's rule): Puerto Rico's 78 municipios have no population estimate or migration; rent exists only for Zillow's counties; CBP does not list some very small counties (its smallest published count is {f(t.cbp_fin_estab_2023.min())}) and leaves out Puerto Rico; QCEW withholds pay where disclosure_code is N.

## Cleaning

Raw files were never changed. Each rule is one step in output/cleaning_log.md (copied here); cleaning steps removed no row, filter steps are marked FILTER with rows before and after. The control total on the CBP steps is the sum of `est`, on the QCEW steps the sum of `annual_avg_estabs`.

{log.split('-->', 1)[1].split('<!-- end cbp -->')[0].strip().replace('<!-- cbp', '').strip()}

{log.split('<!-- qcew -->')[1].split('<!-- end qcew -->')[0].strip()}

{log.split('<!-- build -->')[1].split('<!-- end build -->')[0].strip()}

By the owner's decisions, these changes are made in the capstone build only; the lab file county_table_fema.csv is untouched and `fema_distinct_disasters` keeps the lab's values. FEMA's records since 2015 (read from the lab's raw FEMA file, output/fema_old_codes.csv): {old_a} rows use the old code 02261 (Valdez-Cordova) and {old_b} rows use the old code 46113 (Shannon County); {new_rows} rows use any of the 12 new codes. Apart from this step, the joins and factor columns added no cleaning: lab values are copied as text exactly as the lab file holds them.

## Combining

Spine: data_lab/county_table.csv ({f(n)} rows). Every join is a LEFT join on GEOID (text on both sides, unique on both sides, one to one); the expected and the actual row count after every join was {f(n)}. Full reports in output/join_report_capstone.md.

{jt}

Unmatched rows, up to three examples each:

{ex}

## Summarizing

Unit of observation: one county. Percentile = percent of counties with a value whose value is below Benton County, Arkansas (05007); n is the number of counties with a value, and the blank counties are left out.

{cvt}

Counties with a value for all six factors: {f(all6)} of {f(n)}. Of the {f(rent_n)} counties with rent, {f(len(lost))} are lost because finance pay is blank; the largest by population are {topl}.

Cross-check of the two new sources on the {f(tri['counties with both values (n)'])} counties in both files (CBP 2023 establishments against QCEW 2025 private establishments): Pearson correlation {tri['pearson correlation (counts)']:.3f}, median ratio {tri['median ratio CBP 2023 / QCEW 2025']:.3f}; Benton County CBP {f(tri['Benton CBP 2023'])} and QCEW {f(tri['Benton QCEW 2025'])}. Place size (added in handoff 04): `metro_pop_2024` is the sum of the 2024 population over every county in the same metro or micro area; `place_band` is 1 (big city, 1,000,000 or more) for {f(bb(1.0))} counties, 2 (mid-size, 250,000 to 999,999) for {f(bb(2.0))}, 3 (small city or town, under 250,000) for {f(bb(3.0))}, 4 (countryside, in no metro or micro area) for {f(bb(4.0))}, and blank for {int(t.place_band.isna().sum())}. Benton County, Arkansas is in the {bent.cbsa_title} metro area, 2024 total {f(bent.metro_pop_2024)}, band {int(bent.place_band)}. Tables: output/factor_coverage.csv, output/cbp_vs_qcew.csv, output/cbp_vs_qcew_summary.csv, output/rent_counties_lost_finance_pay.csv.

## Visualizing

No chart was drawn in this handoff. data_clean/rent_history.csv is the table the later rent-over-time chart will be drawn from ({f(len(rh))} rows; blank months left out, {f(rh.GEOID.nunique())} counties).

## Caveats

- Rent exists only for Zillow's counties: {f(rent_n)} of {f(n)} counties. Zillow still lists Connecticut's eight old counties, which are not in the 2025 spine (planning regions), so Connecticut has no rent.
- QCEW withholds pay in small counties (disclosure_code N): {f(n - int(t.finance_pay.notna().sum()))} counties have no finance pay (withheld or absent from QCEW). Withheld is missing, not zero.
- CBP and QCEW count establishments differently (CBP excludes some employers; QCEW counts establishments covered by unemployment insurance) and for different years (2023 and 2025). A county absent from CBP is blank, not zero: {f(t.cbp_fin_estab_2023.isna().sum())} counties have no CBP value, among them all of Puerto Rico (CBP publishes Puerto Rico in a separate file).
- The factors cover different years (2022 to 2026): see Period.
- FEMA counts county-named declarations only, so statewide declarations are not counted. FEMA's records use the county codes in force when each disaster was declared. {blank_dc} counties whose codes changed (the 9 Connecticut planning regions, Chugach 02063, Copper River 02066) have a blank `disaster_count`, not a 0: their old counties split, so the {old_a} FEMA rows since 2015 under the old code 02261 (Valdez-Cordova) and the old Connecticut county codes cannot be divided among the new counties. Oglala Lakota County (46102) is the exception: it is Shannon County (46113) renamed in 2015 with the same land, so its `disaster_count` is the {oglala} distinct disasters FEMA lists under 46113 since 2015 ({old_b} rows). The number of counties that read 0 is {f(zero_n)}; `fema_distinct_disasters` still shows the lab's 0 for those {blank_dc} counties and for 46102, and should not be used for them.
- Place size comes from the Census Bureau's July 2023 metropolitan and micropolitan area delineations and the 2024 population estimates. The bands use the area's total population whether the area is metro or micro ({micro_big} micropolitan area has 250,000 or more and is therefore band 2). Puerto Rico has no population estimate, so its {int(t.place_band.isna().sum())} counties in areas have a blank band, not a guess; its {bb(4.0) - int(((t.cbsa_title.isna()) & (t.USPS != 'PR')).sum())} counties outside any area are band 4.
- The District of Columbia (11001) is not ranked on finance pay: BLS withholds its private finance and insurance pay at both the county level (11001) and the state level (11000), disclosure_code N in both rows, so there is no figure to use at either level (checked in the raw file: {dc_ok}). It is left out of any ranking that uses finance pay, and the site must say so.
- Unemployment is where people live, not where jobs are.
- Finance establishments per 10,000 residents divides 2023 establishments by 2024 population; small counties give unstable ratios.
"""
(C / "output/memo_capstone_counties.md").write_text(memo, encoding="utf-8")
print("memo written,", len(memo), "characters")
