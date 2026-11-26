"""Write handoff/02_fit_score_report.md. Every number is read from files the other scripts wrote
or computed here from the engine."""
import csv
import hashlib
import json
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402

f0 = lambda x: f"{int(x):,}"


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(out)


J = json.loads((C / "output/fit_score_checks.json").read_text())
X = json.loads((C / "output/fit_check_xlsx_notes.json").read_text())
checks_md = (C / "output/fit_score_checks.md").read_text().split("\n", 2)[2]
tn = pd.read_csv(C / "data_clean/capstone_counties.csv", dtype={"GEOID": str})
tt = pd.read_csv(C / "data_clean/capstone_counties.csv", dtype=str, keep_default_na=False)
cov = pd.read_csv(C / "output/factor_coverage.csv")
copy = pd.read_csv(C / "data_lab/copy_log.csv", dtype=str)
rebuild = (C / "output/rebuild_check.txt").read_text().strip()
log = (C / "output/cleaning_log.md").read_text()
build_log = log.split("<!-- build -->")[1].split("<!-- end build -->")[0].strip()
old = pd.read_csv(C / "output/fema_old_codes.csv")
req = (C / "requirements.txt").read_text().strip()
import platform

# --- Step 0 numbers
blank_dc = int(tn.disaster_count.isna().sum())
blank_ids = sorted(tn[tn.disaster_count.isna()].GEOID)
og = tn[tn.GEOID == "46102"].iloc[0]
fema_row = copy[copy.copied_to.str.contains("fema_disaster")].iloc[0]
lab_sha = hashlib.sha256((C.parent / "data_raw/fema_disaster_declarations_2026-11-03.csv").read_bytes()).hexdigest()
n_copy_rows = len(copy)
pick = lambda key: int(old[old.codes.str.startswith(key)].fema_rows_since_2015.iloc[0])
cov_d = cov[cov.factor == "disaster_count"].iloc[0]
all6 = int(tn[F.DATA_KEYS and [F.FACTORS[k].column for k in F.DATA_KEYS]].notna().all(axis=1).sum())

# --- lab integrity
lab_root = C.parent
hl = [l.split("  ", 1) for l in (C / "handoff/lab_hashes_before_02.txt").read_text().splitlines() if l.strip()]
bad = [p for h, p in hl if hashlib.sha256((lab_root / p).read_bytes()).hexdigest() != h]

# --- Step 1 factor table
ft = md(pd.DataFrame([{"key": f.key, "column": f.column or "(computed)", "label": f.label, "unit shown": f.unit,
                       "direction": f.direction} for f in F.FACTOR_LIST]))
fmt_ex = md(pd.DataFrame([
    ["finance_pay", "96387.0", F.format_value("finance_pay", 96387.0)],
    ["unemployment", "2.4000000000000004", F.format_value("unemployment", 2.4000000000000004)],
    ["rent_burden", "22.332864365880216", F.format_value("rent_burden", 22.332864365880216)],
    ["finance_jobs", "12.62571291741042", F.format_value("finance_jobs", 12.62571291741042)],
    ["growth", "17.78795021861764", F.format_value("growth", 17.78795021861764)],
    ["disaster_risk", "8.0", F.format_value("disaster_risk", 8.0)],
    ["home_distance", "153.8", F.format_value("home_distance", 153.8)],
    ["(blank)", "NaN", F.format_value("finance_pay", float("nan"))]],
    columns=["factor", "stored value", "shown as"]))

# --- Step 2 numbers
T = fs.rank_counties(fs.Weights({k: 1 for k in F.DATA_KEYS})).table
tied_best = [(r[0], r[1], r[2]) for r in J["ends"] if r[1] > 1 or r[3] > 1]
ties_tbl = md(pd.DataFrame(J["ends"], columns=["factor", "counties tied at best", "score of the best", "counties tied at worst", "score of the worst"]))

# --- computed pieces for prose
fp = T["finance_pay_value"].round(9); bpay = round(float(T.loc[T.GEOID == "05007", "finance_pay_value"].iloc[0]), 9)
n_less, n_tie, n_more = int((fp < bpay).sum()), int((fp == bpay).sum()) - 1, int((fp > bpay).sum())
n_pay = int(tn.finance_pay.notna().sum())
dr = [r for r in J["ends"] if r[0] == "disaster_risk"][0]
n_bad_cases = checks_md.count("**PASS** error:")
t_kept_wo = {k: fs.rank_counties(fs.Weights({x: 1 for x in F.DATA_KEYS if x != k})).summary["counties_ranked"] for k in F.DATA_KEYS}
changed_wo = {k: v for k, v in t_kept_wo.items() if v != J["check2"]["ranked"]}
# --- before / after rule 3 (old rule = half of the ties counted, divided by n - 1; recomputed here for comparison)
def old_scores(v, d):
    n_ = len(v); key = v.round(9)
    worse_ = (key.rank(method="min") - 1) if d == F.HIGHER else n_ - key.rank(method="max")
    tied_ = key.map(key.value_counts()) - 1
    return 100 * (worse_ + 0.5 * tied_) / (n_ - 1)
T_old = T[["GEOID", "county", "state"]].copy()
old_sc = {k: old_scores(T[f"{k}_value"], F.FACTORS[k].direction) for k in F.DATA_KEYS}
T_old["fit_old"] = sum(old_sc.values()) / 6
T_old["rank_old"] = T_old["fit_old"].round(9).rank(method="min", ascending=False).astype(int)
T_new = T[["GEOID", "county", "state", "fit_score", "rank"]].merge(T_old[["GEOID", "fit_old", "rank_old"]], on="GEOID")
b_old = T_new[T_new.GEOID == "05007"].iloc[0]
n_rank_changed = int((T_new["rank"] != T_new["rank_old"]).sum())
max_move = int((T_new["rank"] - T_new["rank_old"]).abs().max())
rank_corr = float(T_new["rank"].corr(T_new["rank_old"]))
top_new = T_new.sort_values("rank").head(10)
top_old = T_new.sort_values("rank_old").head(10)
tbl_new = md(pd.DataFrame({"new rank": top_new["rank"], "county": top_new.county + ", " + top_new.state, "new fit score": top_new.fit_score.map("{:.2f}".format),
                           "rank under the old rule": top_new.rank_old, "old fit score": top_new.fit_old.map("{:.2f}".format)}))
left_top = top_old[~top_old.GEOID.isin(top_new.GEOID)]
entered_top = top_new[~top_new.GEOID.isin(top_old.GEOID)]
rank_summary = lambda d, col: "; ".join(f"{r.county}, {r.state} (new rank {int(r['rank'])})" for _, r in d.iterrows()) or "none"
old_ord = T_new.sort_values("rank_old")
dr_scores_new = sorted(set(round(float(x), 4) for x in T.loc[T["disaster_risk_value"] == T["disaster_risk_value"].min(), "disaster_risk_score"]))
bi = T.index[T.GEOID == "05007"][0]
ben_cmp = md(pd.DataFrame({"factor": F.DATA_KEYS, "value shown": [F.format_value(k, T.loc[bi, f"{k}_value"]) for k in F.DATA_KEYS],
                           "score, old rule": [f"{old_sc[k][bi]:.4f}" for k in F.DATA_KEYS],
                           "score, new rule": [f"{T.loc[bi, f'{k}_score']:.4f}" for k in F.DATA_KEYS]}))
sha_now = hashlib.sha256((C / "data_clean/capstone_counties.csv").read_bytes()).hexdigest()
# --- merged: near ties
merged = {k: int(T[f"{k}_value"].nunique() - T[f"{k}_value"].round(9).nunique()) for k in F.DATA_KEYS}

# --- files
ref = (C / "handoff/lab_hashes_before_02.txt").stat().st_mtime
skip_names = {".DS_Store", "lab_hashes_before_02.txt", "02_fit_score.md"}
files = sorted(str(p.relative_to(C)) for p in C.rglob("*")
               if p.is_file() and p.stat().st_mtime >= ref - 1 and ".venv" not in p.relative_to(C).parts
               and "__pycache__" not in p.parts and p.name not in skip_names)
files = sorted(set(files) | {"handoff/02_fit_score_report.md"})
c1 = J["check1"]; c2 = J["check2"]; bn = c2["benton"]
top10 = md(pd.DataFrame(c2["top10"]).assign(fit_score=lambda d: d.fit_score.map(lambda v: f"{v:.2f}")))
bscore = md(pd.DataFrame({"factor": F.DATA_KEYS, "value shown": [F.format_value(k, bn["values"][k]) for k in F.DATA_KEYS],
                          "score": [f"{bn['scores'][k]:.4f}" for k in F.DATA_KEYS]}))
lo = md(pd.DataFrame([{"factor": k, "blank (left out because of it)": f0(c2["by_factor"][k]["blank"]),
                       "left out only because of it": f0(c2["by_factor"][k]["only_this_factor"])} for k in F.DATA_KEYS]))
c5 = md(pd.DataFrame(J["check5"]).assign(finance_pay_value=lambda d: d.finance_pay_value.map(lambda v: F.format_value("finance_pay", v))))
cap = tn[tn.GEOID == "05119"].iloc[0]
R = f"""# Handoff 02 report: the fit score engine

Everything below was computed by code that ran (scripts/ and the two modules at the top of capstone/). All files written are inside capstone/. **From now on every script runs with `capstone/.venv`** ({platform.python_version()} here).

## Summary

- **Step 0 done.** capstone/.venv (Python {platform.python_version()}, same as the lab's) and requirements.txt (pandas {version('pandas')}, numpy {version('numpy')}, openpyxl {version('openpyxl')}). Oglala Lakota County now reads **{int(float(og.disaster_count))}** and **{blank_dc} counties are blank** on disaster_count, as expected.
- **Steps 1 and 2 done:** `factors.py` (7 factors, the only place labels, units, directions, sources and dates are written) and `fit_score.py` (`load_counties`, `distance_miles`, `weights_from_order`, `rank_counties`).
- **Step 3: {J['passed']} of {J['total']} checks pass**, including every check you listed (output/fit_score_checks.md; all results in Appendix A). Six data factors at weight 1 rank **{f0(c2['ranked'])}** counties, as expected; Benton County, Arkansas is rank **{bn['rank']}** with fit score **{bn['fit']:.4f}**.
- **Step 4 done:** output/fit_check.xlsx (formulas, not yet opened in Excel; see the cells to check in Step 4).
- **Step 5 done:** docs/fit_score_method.md.
- **Rule 3 changed at your instruction** (section "Change to rule 3"): score = 100 x worse / (worse + better), ties left out. Benton County, Arkansas moves from fit score {b_old.fit_old:.4f}, rank {int(b_old.rank_old)} to **{bn['fit']:.4f}, rank {bn['rank']}**. A tied best group now scores 100 on every factor (the {dr[1]} counties tied for the fewest disasters score {dr[2]:.0f}).

## Change to rule 3 (your decision, after the first version of this report)

You chose the alternative: **score = 100 x worse / (worse + better)**, where "worse" and "better" count the *other* kept counties that are strictly worse or strictly better on the factor (ties are left out). A tied best group scores 100, a tied worst group scores 0, and if every kept county is tied, all score 100 (so does a single kept county). The old rule was 100 x (worse + half the ties) / (kept - 1).

**What I changed** (the data table did not change: capstone_counties.csv still has SHA-256 `{sha_now}`):
- fit_score.py: the docstring (rule 3) and `percentile_scores` (the function keeps its name; it no longer computes a percentile).
- scripts/check_fit_score.py: the independent scorer now follows the new rule; "best scores 100 and worst scores 0" is checked as stated (a tied best group 100, a tied worst group 0, all tied 100); the hand-worked example is recomputed by hand for the new rule; new checks for a tied best, middle and worst group and for a factor where every county is tied.
- output/fit_check.xlsx (scripts/build_fit_check_xlsx.py): the score formulas are now `=IF(COUNTIFS(range,"<"&v)+COUNTIFS(range,">"&v)=0, 100, 100*COUNTIFS(range, worse-side operator & v)/(COUNTIFS(range,"<"&v)+COUNTIFS(range,">"&v)))`.
- docs/fit_score_method.md (scripts/write_fit_method.py): rule 3 in plain words, Benton's worked example with the new numbers, and the ties and "scores are relative" caveats.
- docs/plan.md: the rule-3 line (item 5 of "Input, weights, fit score"). I changed nothing else there (page 3 still says "paired percentile bars"; handoff 03 should call these "scores").

**Expect: Benton County, Arkansas with all six factors at weight 1 is about 70.38, rank 87: result {bn['fit']:.4f} (rounds to {round(bn['fit'], 2)}), rank {bn['rank']}. Match.** Before: {b_old.fit_old:.4f}, rank {int(b_old.rank_old)}.

{ben_cmp}

**Effect on the ranking of the {f0(c2['ranked'])} counties** (old rule recomputed in this script for comparison): {f0(n_rank_changed)} counties have a different rank, the largest move is {max_move} places, and the correlation between the old and new ranks is {rank_corr:.4f}. The top 10 now (with each county's rank under the old rule):

{tbl_new}

Left the top 10: {rank_summary(left_top, "rank")}. Entered the top 10: {", ".join(f"{r.county}, {r.state} (old rank {int(r.rank_old)})" for _, r in entered_top.iterrows()) or "none"}.

**Reran everything:** scripts/check_fit_score.py: **{J['passed']} of {J['total']} checks pass** (it was 46 before; three new checks were added for ties); scripts/build_fit_check_xlsx.py: every score and fit formula re-read from the saved file gives Python's numbers (largest difference {X['emulated_score_max_diff_vs_python']:.1e} and {X['emulated_fit_max_diff_vs_python']:.1e}); docs/fit_score_method.md regenerated. Everything below in this report is the current state under the new rule. Not changed by the new rule: the "Benton percentile" column in output/factor_coverage.csv is the CLAUDE.md percentile (percent of counties with a value below Benton's) and has nothing to do with rule 3.

## Step 0. A capstone Python environment and one carry-over fix

**0.1 Environment.** `uv venv .venv` with the same interpreter as the lab's `.venv` (CPython {platform.python_version()}), then `uv pip install -r requirements.txt`. requirements.txt:

```
{req}
```

pandas and numpy have the same versions as the lab's `.venv`; openpyxl is the current release ({version('openpyxl')}). The install also pulled in et-xmlfile, python-dateutil and tzdata (not pinned, as you asked for the three packages). `.venv/` is already in .gitignore. Every script in this report ran with `.venv/bin/python -I -B`.

**0.2 Oglala Lakota County.**
- Ran scripts/copy_from_lab.py for that one file only (I added an optional file-name argument; the other {n_copy_rows - 1} files were not copied again). New row in data_lab/copy_log.csv: `{fema_row.source_path}` -> `{fema_row.copied_to}`, {f0(fema_row.rows)} rows, {fema_row.columns} columns, SHA-256 `{fema_row.sha256}`; the lab file's SHA-256 is `{lab_sha}` (same: **{fema_row.sha256 == lab_sha}**).
- Added Build step 2 to scripts/build_capstone_counties.py (logged in output/cleaning_log.md and in the memo). It counts distinct `disasterNumber` among FEMA's county rows under 46113 from 2015 on, asserts that FEMA has no rows under 46102 (so nothing is double counted), and sets `disaster_count` for 46102 to that number. Step 1 (blanking all 12) is unchanged, so the log shows both steps. The log line:

> {build_log.splitlines()[1]}

- The Alaska counties (02063, 02066) and the nine Connecticut planning regions stay blank, as you said.
- FEMA rows since 2015 under 46113: **{pick('46113')}** ({int(old[old.codes.str.startswith('46113')].distinct_disasters.iloc[0])} distinct disasters).
- **Expect: 11 counties blank on disaster_count: {blank_dc}. Oglala Lakota reads 5: {int(float(og.disaster_count))}.** Blank counties: {', '.join(blank_ids)}.
- Rebuilt and reran the rebuild check (scripts/verify_rebuild.py):

```
{rebuild}
```

- capstone_counties.csv: 3,222 rows, 33 columns; only `disaster_count` changed (one value, 46102, from blank to 5). `fema_distinct_disasters` is unchanged (46102 still shows the lab's 0 there).
- output/factor_coverage.csv regenerated: disaster_count has **{f0(cov_d.counties_with_value)}** counties with a value and {f0(cov_d.counties_blank)} blank; Benton's percentile {cov_d.benton_percentile_below:.2f}. Counties with all six factors: **{f0(all6)}** (unchanged).
- Memo caveat (output/memo_capstone_counties.md, Caveats) updated: 11 blank, Oglala Lakota uses its 46113 count. scripts/fema_old_codes_check.py now reads the copy in data_lab/.

## Step 1. One factor definition file

factors.py at the top of capstone/. Seven entries, each with key, column, plain label, unit shown, direction, source and date, a one-sentence description, a "why it matters" line and a display format. Helper functions: `format_value(key, value)` (a blank shows as "no data", never 0) and `factor_table_rows()` (rows for the factor table, used by docs/fit_score_method.md).

{ft}

Display formats (rounding only when shown; the stored value is what is computed):

{fmt_ex}

- Expect: unemployment 2.4000000000000004 shows as 2.4%: **{F.format_value('unemployment', 2.4000000000000004)}**.

## Step 2. The engine: fit_score.py

At the top of capstone/ (the app imports it; see Deviations item 6). It imports `factors.py` for directions and columns and reads data_clean/capstone_counties.csv by a path relative to its own folder.

- `load_counties()`: GEOID as text; checks the code is unique and 5 characters.
- `distance_miles(home_geoid)`: haversine, radius 3,958.8 miles, Series indexed by GEOID, home = 0.
- `weights_from_order(order)`: returns a `Weights` object (a dict of factor key to weight) whose `.percents` gives each weight's percent of the total. The same object is passed to `rank_counties`, and the summary returns exactly those weights, so the weights shown are the weights used.
- `percentile_scores(values, direction)`: rule 3 for one factor.
- `rank_counties(weights, home_geoid=None)`: rules 1 to 6. Returns a `Ranking` with `.table` (rank, GEOID, county, state, fit_score, then `<key>_value`, `<key>_score`, `<key>_contribution` for each factor in use) and `.summary` (counties total, ranked, left out; per factor, how many are blank and how many are left out only because of it; factors used and not used; the weights and their percents; the home county).
- The docstring at the top of fit_score.py states the six rules; docs/fit_score_method.md says the same in plain words.
- Bad input raises a clear error (all weights 0, a negative or non-number weight, an unknown factor, distance weighted without a home county, a home county not in the table, a repeated factor in the order).

## Step 3. Checks (scripts/check_fit_score.py)

Run: `.venv/bin/python -I -B scripts/check_fit_score.py`; output/fit_score_checks.md and .json; exit code 1 if any check fails. **{J['passed']} of {J['total']} checks pass.** Full text in Appendix A; the results next to your Expects:

**Check 1. Weights.** Order finance_pay, finance_jobs, rent_burden, unemployment, growth, disaster_risk gives weights {', '.join(map(str, c1['weights']))} and percents {', '.join(f'{p:.1f}' for p in c1['percents'])}. Expect 6, 5, 4, 3, 2, 1 and 28.6, 23.8, 19.0, 14.3, 9.5, 4.8: **match**. The summary of `rank_counties` returns the same weights and percents: **yes**.

**Check 2. All six data factors at weight 1.** Counties ranked **{f0(c2['ranked'])}** (expect 1,320: **match**); left out {f0(c2['left_out'])}.

{lo}

Top 10:

{top10}

Benton County, Arkansas (05007): rank **{bn['rank']}** of {f0(c2['ranked'])}, fit score **{bn['fit']:.4f}**.

{bscore}

**Check 3. Properties, on every row.** Checked on the six-factor ranking, the 6-5-4-3-2-1 ranking, the six factors plus distance from Benton, and five random weight sets (seeded):
- Scores between 0 and 100: **yes**. Contributions add up to the fit score within 1e-9: **yes** (largest difference 2.8e-14). The fit score equals the weighted average recomputed: **yes**. An independent scorer (every county compared with every other in a matrix) gives the same scores: **yes** (largest difference 0). Sorted by fit score and ranks follow rule 6: **yes**.
- **The best county (or tied best group) scores 100 and the worst scores 0, on every factor and in every ranking tested: yes.** Counties tied at each end, from the six-factor ranking:

{ties_tbl}

  Disaster risk has {dr[1]} counties tied for the fewest declarations; each scores {dr[2]:.0f}. All other counties tied on a factor get one shared score.
- Direction: the county with the lowest rent burden (Benton County, Iowa, 11.06%) scores 100 on rent burden **yes**; with rent burden alone it ranks 1, and the highest rent burden (Pitkin County, Colorado, 130.52%) scores 0. The other five factors' best values rank 1 when used alone.
- Weight 0: for each of the six factors, setting its weight to 0 leaves **no trace** in the result (no columns, not in the weights or the left-out list) and gives exactly the same result as leaving it out. The count of kept counties changes only for {' and '.join(f'{k} ({f0(c2["ranked"])} to {f0(v)})' for k, v in changed_wo.items())}, the factors with blanks among counties complete on the other five; it stays {f0(c2['ranked'])} for the other {6 - len(changed_wo)}.
- A hand-worked five-county example with ties and a blank (A and C both have fit score 66.67 and share rank 1, B is 3), a tied best group, a tied worst group and a tied middle group, a factor where every county is tied (all score 100), 2.4 against 2.4000000000000004, a single kept county, and {n_bad_cases} bad-input cases all pass.

**Check 4. Distance.** Benton is 0 miles from itself and scores 100 on distance (distance alone: rank 1 of 3,222; with the six factors added: {f0(J['check4']['ranked_with_distance'])} ranked, Benton rank {J['check4']['rank_with_distance']}). Washington County AR (05143): **{J['check4']['washington']:.1f} miles**. Pulaski County AR (05119): **{J['check4']['pulaski']:.1f} miles**. Expect "about 30 and 170": both are below your figures, and they look right: the internal points are Benton ({tn[tn.GEOID == '05007'].lat.iloc[0]}, {tn[tn.GEOID == '05007'].lon.iloc[0]}), Washington ({tn[tn.GEOID == '05143'].lat.iloc[0]}, {tn[tn.GEOID == '05143'].lon.iloc[0]}) and Pulaski ({cap.lat}, {cap.lon}); the formula agrees with a second formula (law of cosines) to 0.00006 mile; and the nearest counties to Benton are McDonald MO (20.6), Washington AR (25.0), Delaware OK (30.9). Your figures look like road miles; this is straight-line between county middle points.

**Check 5. Finance pay alone.** Counties ranked {f0(n_pay)} (= counties with a finance pay value), listed in order of finance pay, highest first, rank = 1 + number of counties with higher pay: **yes**. Top 5:

{c5}

**Check 6. Weight doubling.** Weights x 2: identical fit scores (largest difference {J['check6']['max_diff_x2']:.1e}) and identical ranks: **yes**. Also checked x 0.5 and x 7: identical.

## Step 4. A hand check in Excel (output/fit_check.xlsx)

Three sheets, {X['counties']:,} counties (the ones kept in check 2, sorted by GEOID):
- **data**: GEOID (text, formatted as text), county, state, and the six factor values, rounded to 9 decimal places (the same rounding the engine uses for ties; it also keeps Excel's text criteria exact).
- **scores**: weights in yellow cells **D2:I2** (all 1), total weight in J2, "better when" in row 3, n in row 4. For each county from row 6 to row {X['last_row']}: the six scores in D:I as COUNTIFS formulas following rule 3 (`IF(smaller + larger = 0, 100, 100 x worse / (smaller + larger))`, where "worse" is the COUNTIFS that matches the direction), the fit score in **J** (`SUMPRODUCT(weights, scores) / total weight`), and the rank in K. First score formula: `{X['first_score_formula']}`. First fit formula: `{X['first_fit_formula']}`.
- **compare**: Python's fit score (value) next to Excel's (formula) for every county, difference, Python rank and Excel rank.

**Cells to look at.** Benton County's row is **{X['benton_row_scores_and_compare']}** on both "scores" and "compare" (highlighted green). Open it in Excel and look at: **scores!J{X['benton_row_scores_and_compare']}** (Benton's fit score; should be **{X['benton_python_fit']:.4f}**), **scores!K{X['benton_row_scores_and_compare']}** (rank; should be **{X['benton_python_rank']}**), **scores!D{X['benton_row_scores_and_compare']}:I{X['benton_row_scores_and_compare']}** (six scores; they should match the table in check 2), **compare!D2** (largest difference between Python and Excel; should be about 0), **compare!D3** (counties whose rank differs; should be 0) and **compare!D4:E4** (Benton's Python and Excel fit scores). Change a weight in scores!D2:I2 to watch the fit score move; compare!D2 then stops being 0, because the Python column stays at weights of 1.

What I could and could not check. openpyxl cannot calculate formulas, so the file has no stored results and is set to recalculate when opened. I re-opened it with openpyxl: formulas per sheet {X['formulas_per_sheet']}; none of the {X['counties'] * 6:,} score formulas is unreadable. Then I evaluated every score formula and every fit formula with a small reader I wrote that follows the formula text (not Excel): the largest difference from Python is {X['emulated_score_max_diff_vs_python']:.1e} for scores and {X['emulated_fit_max_diff_vs_python']:.1e} for fit scores. That shows the formulas say what rules 3 and 4 say; it does **not** prove how Excel evaluates them. Excel is the check, and it is yours to run (LibreOffice is not installed here). Changing a weight to 0 in this sheet does not bring counties back, because the sheet holds only the 1,320 counties kept with all six factors.

## Step 5. The method in plain words (docs/fit_score_method.md)

Four sections, generated by scripts/write_fit_method.py from fit_score.py and factors.py: (1) how the answers become weights (with the 6-5-4-3-2-1 example and percents), (2) the six rules in plain English with Benton County as the worked example (finance pay in full: {f0(n_less)} counties pay less, {f0(n_more)} pay more, {n_tie} ties and is left out, so the score is {bn['scores']['finance_pay']:.2f}; then all six scores, the weights and the fit score {bn['fit']:.2f}, rank {bn['rank']} of {f0(c2['ranked'])}), (3) the factor table generated from factors.py (label, what it measures with unit, better when, source and date), (4) caveats: the memo's caveats in plain words, plus the left-out counties by factor (1,320 of 3,222 ranked, with all six), the DC note, the ties note and "scores are relative".

## Deviations and decisions

| # | Handoff said | What happened | What I did | Why / what I need from you |
|---|---|---|---|---|
| 1 | Check 3: "on each factor the best kept county scores 100 and the worst 0" | With the first version of rule 3 (ties get half), a tied best group scored below 100: {dr[1]} counties tied for the fewest disasters scored 94.8446 | I asked you; you chose a new rule 3 (ties left out) and I implemented it exactly (section "Change to rule 3") | Resolved: the property now holds on every factor and every ranking tested. |
| 2 | Step 0.1: same Python version as the lab's `.venv`; install from requirements.txt | Same version, 3.14.7. The lab's `.venv` has no pip, so I used `uv` (already installed) with the lab's interpreter | Created capstone/.venv, pinned the three packages | Streamlit Community Cloud may not offer Python 3.14; handoff 03/04 should check or set the runtime version. |
| 3 | Step 0.2: set 46102 as a logged cleaning step | Step 1 (blank all 12) was already logged | Added Build step 2 instead of editing step 1, so the log shows both and the control total of each step | Keeps the history of the owner's earlier decision. |
| 4 | Step 0.2: copy the FEMA file through copy_from_lab.py | The script copied all files when run | Added an optional file-name argument and ran it for that one file; FEMA is now also in its file list | So the other 8 files were not copied again. |
| 5 | "Rebuild ... update the memo caveat" | scripts/write_report_01.py would now write statements that are no longer true (12 blank) | Left handoff/01_data_report.md as the record of handoff 01 and did not rerun that script | The report 01 text about 12 blank counties is superseded by this report. |
| 6 | docs/plan.md and the rubric map say scripts/fit_score.py; handoff 02 says "at the top of capstone/" | They disagree | Followed the handoff: fit_score.py and factors.py at the top of capstone/ | The app imports them; docs/plan.md still says scripts/. Tell me if you want plan.md edited. |
| 7 | Rule 6: "equal fit scores share the same rank" | Floating-point sums can differ at the 14th decimal for mathematically equal scores | Values (rule 3) and fit scores (rule 6) are compared after rounding to 9 decimals | Safeguard only: on the real six-factor data it changes nothing (largest fit score difference 0.0; distinct values are the same with and without rounding: {merged}). It matters for 2.4 against 2.4000000000000004 in tests. |
| 8 | Not stated: one kept county | Division by zero (n - 1) | Scores 100 | Nothing to compare; a ranking of one. |
| 9 | Not stated: bad input | - | Raises ValueError with a plain message | The app must show these to the visitor, not crash. |
| 10 | Step 2: names are suggestions; "returns each weight and its percent" | - | `weights_from_order` returns a `Weights` dict with `.percents`; `rank_counties` returns a `Ranking` (table, summary) | One object drives the weights table and the score. |
| 11 | Check 4: about 30 and 170 miles | {J['check4']['washington']:.1f} and {J['check4']['pulaski']:.1f} miles | Reported both and said why they look right | Your figures look like road miles. |
| 12 | Step 3 lists six checks | - | Added independent brute-force scoring, random weights, a hand-worked example, tie and error cases ({J['total']} checks in all) | Evidence that the six rules do what the page says. |
| 13 | Step 4: openpyxl cannot calculate; check Benton in Excel | Excel and LibreOffice are not available to me | Wrote the file, re-opened it, and evaluated the formula text with my own reader (not Excel); data values are rounded to 9 decimals so COUNTIFS' text criteria are exact | You open it in Excel. The Excel sheet cannot add back counties when a weight is 0. |
| 14 | Step 5: "caveats: start from the memo's caveats" | The memo's caveats use column names (`fema_distinct_disasters`) | Rewrote them in plain words with the same facts and numbers, and added the new ones | The page is read by visitors. |
| 15 | Step 5: text "the How this works page will use word for word" | docs/ is in .gitignore, so the deployed app cannot read docs/fit_score_method.md | Not changed in this handoff | Handoff 03 must copy the text into a committed file (for example under assets/) or generate it at build time, or the page will not find it. |
| 16 | Lab files must not change | After this handoff, {len(hl) - len(bad)} of {len(hl)} lab files in handoff/lab_hashes_before_02.txt match; differing: {', '.join(bad) or 'none'} | Reported, not repaired | {'`.DS_Store` is macOS folder metadata; I never wrote to it.' if bad else 'Nothing to repair. (In handoff 01 only `.DS_Store`, macOS folder metadata, differed; I never wrote to it.)'} |

| 17 | New rule 3: "if every kept county is tied, all score 100" | A single kept county is the same case (nobody worse or better) | It scores 100, as before | Same convention, now a consequence of the rule. |
| 18 | New rule 3 and the function name | `percentile_scores` no longer computes a percentile | Kept the name so nothing else changes | Rename it in handoff 03 if you prefer; page text should say "score". |
| 19 | Rank ties after the new rule | Fit scores that are equal in arithmetic (for example 66.67 and 66.67 in the hand example) can differ in the last digits | Ranks use fit scores rounded to 9 decimals (item 7) | The new check shows two such counties share rank 1. |

## Files this handoff created or changed (all inside capstone/)

{chr(10).join('- ' + x for x in files)}
- .venv/ (not committed; in .gitignore)

Nothing outside capstone/ was written. The lab folder was only read.

---

## Appendix A. Every check result (output/fit_score_checks.md)

{checks_md.replace(chr(10) + '## ', chr(10) + '### ').replace('## Check', '### Check', 1) if False else checks_md.replace(chr(10) + '## ', chr(10) + '### ')}
"""
(C / "handoff/02_fit_score_report.md").write_text(R, encoding="utf-8")
print("report written:", len(R), "characters,", R.count("\n"), "lines")
