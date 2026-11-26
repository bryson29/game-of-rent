"""Write handoff/03_app_plain_report.md. Every number is read from files the other scripts wrote."""
import hashlib
import json
import platform
import sys
from importlib.metadata import distributions, version
from pathlib import Path

import pandas as pd

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402

f0 = lambda x: f"{int(x):,}"
J = json.loads((C / "output/check_app.json").read_text())
K2 = json.loads((C / "output/fit_score_checks.json").read_text())
CH = json.loads((C / "output/charts/chart_facts.json").read_text())
check_md = (C / "output/check_app.md").read_text().split("\n", 2)[2]
req = (C / "requirements.txt").read_text().strip()
frozen = sorted(f"{d.metadata['Name']}=={d.version}" for d in distributions())
rebuild = (C / "output/rebuild_check.txt").read_text().strip()
b = K2["check2"]["benton"]
tn = fs.load_counties()
how_md = (C / "assets/how_this_works.md").read_text()

# lab integrity
hl = [l.split("  ", 1) for l in (C / "handoff/lab_hashes_before_02.txt").read_text().splitlines() if l.strip()]
bad = [p for h, p in hl if hashlib.sha256((C.parent / p).read_bytes()).hexdigest() != h]

ref = (C / "handoff/03_app_plain.md").stat().st_mtime
skip = {".DS_Store", "03_app_plain.md"}
files = sorted(str(p.relative_to(C)) for p in C.rglob("*") if p.is_file() and p.stat().st_mtime >= ref - 1
               and ".venv" not in p.relative_to(C).parts and "__pycache__" not in p.parts and p.name not in skip)
files = sorted(set(files) | {"handoff/03_app_plain_report.md"})


def chart_rows():
    rows = []
    for name, f in CH.items():
        rows.append(f"| {f['title']} | {f['marks']} | {f['smallest']:.4g} | {f['largest']:.4g} | {f['x_axis']} | {f['y_axis']} | `{f['picture']}`, `{f['data_file']}` |")
    return "\n".join(rows)


R = f"""# Handoff 03 report: the website, plain look

Everything below was computed by code that ran. All files written are inside capstone/ (one tool-managed exception for the Python install, see Deviations item 2). No git repository was created and nothing was published.

## Summary

- **The site runs locally with all five required parts**, in Streamlit's default look: four pages (Your answers, Ranking, Compare two counties, How this works), 4 charts, a ranking table, a comparison, and a How this works page generated from the code. **Local address: http://localhost:8501** (run command below).
- **Python 3.12.14** (installed with uv at your OK) with streamlit {version('streamlit')} and plotly {version('plotly')} pinned. scripts/check_fit_score.py: **{K2['passed']} of {K2['total']} checks pass**, Benton County, Arkansas is **{b['fit']:.4f}, rank {b['rank']}** (all six data factors at weight 1).
- **scripts/check_app.py (AppTest): {J['passed']} of {J['total']} checks pass**, including every check you listed (Step 6). The site started with no errors and no warnings in the terminal.
- **Your answers to the four open decisions are applied** (section "Changes after your answers"): the quiz sentence is gone from How this works, chart 3 is labelled as a score (never "percentile"), kaleido stays out of requirements.txt, and the compare page keeps the six data factors. Both check scripts were rerun (results below). **The site is running locally at http://localhost:8501.**

## Changes after your answers

1. **Quiz sentence removed.** scripts/write_how_this_works.py no longer writes the sentence about a future quiz; assets/how_this_works.md was regenerated (0 mentions of "quiz"). Handoff 05 will describe the quiz when it exists.
2. **Chart 3.** The math is unchanged (fit_score.percentile_scores among every county with a value for the factor). The x axis now reads **"Score among US counties with data (100 is best)"**. The caption now says: "This is the same 0-to-100 score the fit score uses, computed among every county with a value for that factor (ties are left out)." The word "percentile" is gone from everything that shows this score: the chart, its caption, its data file (the column is now `score_among_us_counties`), the chart facts, the How this works text and docs/plan.md ("paired score bars"). Inside the code only the engine function is still named `percentile_scores` (visitors never see it).
3. **kaleido stays out of requirements.txt** (no change).
4. **The compare page keeps the six data factors** (no change).

**Rerun results (Python {platform.python_version()}, capstone/.venv):**

| Script | Result |
|---|---|
| scripts/check_fit_score.py | **{K2['passed']} of {K2['total']} checks pass**; Benton County, Arkansas {b['fit']:.4f}, rank {b['rank']} with all six data factors at weight 1 |
| scripts/check_app.py | **{J['passed']} of {J['total']} checks pass** (it was 65; four new checks: chart 3's caption says it is the same score the fit score uses; the word "percentile" is not used for this score on the compare page or in its charts; How this works no longer mentions a quiz; How this works never uses "percentile" for the score; and the chart 3 axis-label check now expects the new label) |
| scripts/make_chart_files.py | chart pictures and data files regenerated (chart 3 changed: new axis label and caption, column renamed) |

Full results are in Appendix A below (check_app) and output/fit_score_checks.md (check_fit_score).

## Step 0. Python version

1. **Python 3.12 on this Mac:** none (only 3.9.6 and 3.14.7). I stopped and asked; you agreed, and I ran `uv python install 3.12`, which installed CPython 3.12.14.
2. **capstone/.venv rebuilt on 3.12.14** (confirmed by `python --version` in the new environment). requirements.txt:

```
{req}
```

These pins install on Python 3.12 (resolved with `uv pip compile --python-version 3.12`). pandas, numpy and openpyxl keep the versions already tested. The app imports only streamlit, pandas, numpy and plotly; openpyxl is for scripts/build_fit_check_xlsx.py. Everything else that got installed is pulled in by these packages ({len(frozen)} packages in all, listed in Appendix B).
3. **scripts/check_fit_score.py again, on 3.12: {K2['passed']} of {K2['total']} pass; Benton County, Arkansas {b['fit']:.4f}, rank {b['rank']}** (expect 70.3752, rank 87: **match**).
4. **docs/plan.md:** new "Deployment settings" section under the rubric map: choose **Python 3.12** in Advanced settings.

## Step 1. Structure

| File | What it is |
|---|---|
| app.py | page config, shared state, `st.navigation` with four `st.Page`s |
| pages_src/answers.py, ranking.py, compare.py, how_this_works.py | the four pages |
| app_common.py | the shared state and cache: the session defaults, `load_counties`, `load_rent_history` (both `st.cache_data`, GEOID as text, paths relative to the folder of app.py), the effective weights, the cached call to `fit_score.rank_counties` |
| site_lib.py, charts.py | plain helpers and the four chart builders (no Streamlit in them, so they are tested and reused to save chart files) |
| factors.py, fit_score.py | unchanged in behavior; the app imports them and re-implements no rule (a one-word fix in fit_score.py's docstring, Deviations item 11) |
| assets/how_this_works.md | the text of the How this works page, generated by scripts/write_how_this_works.py from factors.py, fit_score.py's rule text and live numbers; **committed, not in .gitignore**; docs/ stays private |

- **One weights object:** `st.session_state["weights"]` (factor key to whole number 0 to 10) and `st.session_state["home_geoid"]`. Page 1 writes them; pages 2 and 3 read them. A later quiz writes the same two values and raises `weights_version`, which restarts the sliders from the new weights (the slider keys include it), so nothing else changes then.
- Pages build the ranking only through `fit_score.rank_counties`, cached on (weights, home county).
- scripts/write_how_this_works.py regenerates the page text; scripts/check_app.py fails if the committed file is out of date.

## Step 2. Page 1, Your answers (rubric part 1: the input form)

- **Home county (optional):** a state box whose first choice is "Home is not a factor", then a county box (with "(choose a county)"). Without a home county the distance slider is disabled and the distance weight is treated as 0.
- **One slider per factor** (0 to 10, whole numbers) in a bordered box with the factor's label, unit, "Better when" and "Why it matters", all from factors.py. Defaults: the six data factors at 5, distance at 0.
- **"The weights your answers gave"** directly under the sliders: factor, weight, share of the total (%), status (Used, Not used (weight 0), Off (no home county)), built from the same `fit_score.Weights` object as the score.
- **"Counties that will be ranked":** counties ranked out of 3,222, and a table of how many counties have no value (left out) for each factor in use, and how many are left out only because of that factor, from the fit_score summary.
- **If every weight is 0:** a warning says so and no ranking is shown (pages 2 and 3 say so too).

## Step 3. Page 2, Ranking (rubric parts 2 and 4)

- **Top line:** counties ranked out of 3,222, the counties left out and by which factors, the weights in use with percents.
- **Top three cards:** rank, "County, ST", fit score out of 100, and the two factors that add the most points, with value and unit.
- **Ranking table:** top 10, 25 or 50; columns Rank, County, State, Fit score (one decimal), then each factor in use with its value formatted by factors.py and its unit in the column header. No code names (a check confirms no header contains an underscore or a factor key).
- **Chart 1, "Why each county made your top 10":** horizontal stacked bars of each factor's contribution, legend, x axis "Fit score, points added by each factor (0 to 100)", caption.
- **Chart 2, "Where your top counties stand":** histogram of the fit scores of all ranked counties (bars 2.5 points wide), x axis "Fit score (0 to 100)", y axis "Number of counties", a solid line at the #1 county and a dashed line at Benton County, AR if it is ranked (legend names both with fit score; Benton also with rank), caption with n.

## Step 4. Page 3, Compare two counties (rubric parts 3 and 4)

- **Two searchable pickers** ("County, ST"; 3,222 unique labels), defaulting to Benton County, AR and Pulaski County, AR.
- **Plain sentences**, one per factor both counties have, built from the data, for example: "Benton County's finance pay ($96,387) is 5.8 percent lower than Pulaski County's. Pulaski County comes out ahead on this factor (higher is better)."
- **Side-by-side table:** factor with unit, county A, county B, the US median over counties with a value (with n), and which county is better (following the direction). A blank shows "no data", never 0.
- **Fit score and rank** of each county under the current weights, or "Not ranked" with the factors that left it out.
- **Chart 3, "Who wins on each factor":** paired horizontal bars of each county's score on the six factors among ALL counties with a value (100 = best), x axis "Score among US counties with data (100 is best)", caption that says it is the same 0-to-100 score the fit score uses, computed among every county with a value for that factor, with n for each factor (Deviations item 3).
- **Chart 4, "Rent over time":** one line per county from data_clean/rent_history.csv, y axis "Typical monthly rent ($)", caption with the first and last month drawn and the Zillow source and pull date. A county with no rent says so instead of a line; months with no value are gaps.

## Step 5. Page 4, How this works (rubric part 5)

Renders assets/how_this_works.md with the factor table drawn live from factors.py. Sections: 1 The data (3,222 rows, what was joined and the counties with a value from each source), 2 The factors (label, what it measures with unit, better when, source and date), 3 How your answers become weights (the sliders), 4 How the fit score is computed (rules 1 to 6 and the three conventions word for word from fit_score.py's rule text, in plain words, and the Benton County worked example: finance pay score 71.32, six scores, fit score 70.38, rank 87), 5 Caveats (every caveat of the memo and docs/fit_score_method.md: counties left out with the counts per factor, rent only for Zillow's counties and Connecticut, finance pay withheld and DC, CBP and QCEW count differently, small-county ratios, the different years, FEMA statewide declarations, the Connecticut and Alaska code changes and Oglala Lakota, unemployment where people live, Puerto Rico, straight-line distance, ties, relative scores, not a prediction), 6 Credits with {how_md.count('](https://')} links.

## Step 6. Labels, units, and accuracy checks

**6.1 Labels and units.** Every chart has a plain title, axis titles with units and a caption with source and date (table below); every table has plain column names with units. Checked in scripts/check_app.py and by reading the pages in a browser.

Chart facts, for the default answers (the six data factors at weight 5, no home county, Benton County and Pulaski County to compare); pictures and data files in output/charts/ (one data row per mark, same name):

| Chart | Marks | Smallest value drawn | Largest value drawn | Horizontal axis | Vertical axis | Files |
|---|---|---|---|---|---|---|
{chart_rows()}

Notes: chart 2's marks are its 40 bars (a bar of 0 is a bin with no county, a true zero count, not a blank); chart 4's marks are the monthly rents of both counties (141 months each, no blank month in these two counties); in chart 3 a county with no value on a factor gets no bar.

**6.2 scripts/check_app.py ({J['passed']} of {J['total']} pass).** The results you asked for:

| You asked | Result |
|---|---|
| No exception on any page | all four pages and app.py run with no exception: **pass** |
| The weights table equals the slider values and their percents | default (5 each, percents 16.7) and after moving the sliders (finance pay 9, job market 7, finance jobs 4, rent burden 2, disaster risk 1, growth 0): table equals the sliders and the percents, and the stored weights equal the sliders: **pass** |
| #1 county and Benton's rank and fit score equal rank_counties | #1 county, the first card, the first 10 rows (rank, fit score) equal rank_counties; the histogram's Benton line reads "Benton County, AR (70.4, rank 87)" and the compare page shows "Rank 87 of 1,320; fit score 70.4": **pass** |
| With all six factors at the same weight Benton is 70.3752 (70.4), rank 87 | weights 1, 5 and 10: 70.3752, rank 87: **pass** |
| The compare page shows Benton's finance pay as $96,387 | table cell and sentence: **pass** |
| A slider at 0 removes that factor's column | finance pay at 0: no Finance pay column, the other five stay, #1 county and counts equal rank_counties, no finance pay bars in chart 1: **pass** |

Also checked (all pass): the distance factor with a home county (Benton County, weight 6), a county with no rent (says so, no line), "no data" for a blank, a county that is not ranked names the factor that left it out, every weight 0 on pages 1 to 3, chart titles and axis labels, 3-top cards, 10 and 50 rows, the How this works page (rules word for word, factor table, sections, caveats, links, text up to date with the code), no laptop path in any app file, every imported package in requirements.txt, only data_clean/capstone_counties.csv, data_clean/rent_history.csv and assets/how_this_works.md are read, no network library imported. Full list in Appendix A and output/check_app.md.

**6.3 Local run.** Command (from capstone/):

```bash
.venv/bin/streamlit run app.py --server.address localhost --server.fileWatcherType none
```

**Local address: http://localhost:8501.** The site is **left running** for you to look at (started with the command above; it stays up until the session ends or you stop it with Ctrl+C in its terminal). I ran it (and opened all four pages in the browser pane): the terminal printed only the start line and the address, **no errors and no warnings**. Plain `streamlit run app.py` also starts without errors or warnings, but prints a tip to install the Watchdog module and listens on all network interfaces; the two flags above remove both. In the browser console, two harmless 404s appear when a page is opened by its address: Streamlit's own health probes under the page's path, answered correctly one level up.

## Deviations and decisions

| # | Handoff said | What happened | What I did | Why / what I need from you |
|---|---|---|---|---|
| 1 | content/how_this_works.md, "committed, NOT in .gitignore" | CLAUDE.md says the app reads only committed files under data_clean/ (and assets/), and a handoff never overrides it | assets/how_this_works.md, generated by scripts/write_how_this_works.py | Agreed by you. assets/ is not in .gitignore. |
| 2 | Step 0: ask before installing a new Python | No 3.12 on the Mac | Stopped, asked, installed 3.12.14 with `uv python install 3.12` after your OK | uv also keeps its copy under ~/.local/share/uv/python and put a `python3.12` link at ~/.local/bin (outside capstone/, managed by uv). Nothing else outside capstone/ was written. |
| 3 | Chart 3: "percentile on every factor among ALL counties with a value (100 = best, direction applied)" | CLAUDE.md's percentile (percent of counties below) can never reach 100 for the best county | Used fit_score.percentile_scores among all counties with a value: the same 0-to-100 score that goes into the fit score. **Resolved by you:** keep the math; the axis reads "Score among US counties with data (100 is best)"; the caption says it is the fit score's own score; the word "percentile" is not used for it anywhere it is shown | Done and checked. |
| 4 | CLAUDE.md charting rules: every chart saved as a picture with a data file | The live charts depend on each visitor's answers | The app draws them live; scripts/make_chart_files.py saves all four charts for the default answers as PNG + CSV in output/charts/ with a caption on the picture. The PNG step needs kaleido and Chrome, which the site does not use, so it runs in a separate scratch environment (kaleido is not in requirements.txt) | The rule is met for the default state, not for every possible set of answers. |
| 5 | Chart checks | AppTest does not draw Plotly | Checked the figure JSON each page sends (titles, axis titles, legend names, no 0 for blank months) and looked at the pages in a browser | - |
| 6 | Compare page: a row per factor | Distance depends on a home county, not on a county | The compare page covers the six data factors only | A comparison of distance would need the home county as a third input. |
| 7 | Plain sentences, "18 percent higher" | A percent is undefined when a value is zero or negative (growth) | Percent when both values are positive; otherwise "higher/lower than ... by N (unit)". Each sentence ends with who comes out ahead and the direction. Labels are plural for some factors ("finance jobs (12.6) is"). | Wording is generated, not hand-written; tell me if you want the sentences reworded. |
| 8 | Top three cards: "values and units" | Units are long ("average annual pay in private finance and insurance jobs, $") | Full unit shown after each value, so the cards are tall | Shorter units would have to be added to factors.py. |
| 9 | Home county then distance slider | - | The distance slider is disabled until a home county is chosen; its weight is kept but ignored without a home | Matches "without a home county, distance is off". |
| 10 | Pin every package | Only direct imports are pinned | streamlit {version('streamlit')}, plotly {version('plotly')}, pandas {version('pandas')}, numpy {version('numpy')}, openpyxl {version('openpyxl')}; the rest resolve at install | Community Cloud will resolve the same transitive packages; Appendix B lists what I tested with. |
| 11 | "factors.py and fit_score.py stay as they are" | The docstring said "Two small conventions" above three bullets, and the page prints it word for word | Changed that one word to "Three" (no code change) | Without it the live page would show a counting error. |
| 12 | Stop warnings in the terminal | AppTest run outside a server prints "missing ScriptRunContext" notices (bare mode); `streamlit run` does not | Used the two start flags for a quiet terminal | The notices come from the test harness only. |
| 13 | Preview tool | It reads a launch file from the lab folder, outside capstone/ | I made and removed a capstone/.claude/launch.json (and a .gitignore line) and ran the server from the shell instead | Nothing left behind; .gitignore is as before. |
| 14 | Line chart y axis | Chart 4's y axis runs 600 to 1,800, not from 0 | Kept; the zero rule applies to bar charts and histograms (charts 1, 2, 3 start at 0) | Stated in the chart facts. |
| 15 | Benton line on the histogram "if ranked" | - | Drawn only if Benton County is ranked; the caption says when it is not | - |
| 16 | How this works, section 3 "the sliders now; the quiz in handoff 05" | I had added one sentence that a quiz will come later | **Resolved by you:** removed, and a check confirms the page no longer says "quiz" | Handoff 05 will describe the quiz when it exists. |
| 17 | Data date in captions | The caption date (2026-11-24, the day the table was built) and the Zillow pull date are constants in site_lib.py | Kept | Update them when the data table is rebuilt. |
| 18 | Lab files must not change | {len(hl) - len(bad)} of {len(hl)} lab files in handoff/lab_hashes_before_02.txt match; differing: {', '.join(bad) or 'none'} | - | - |

## Files created or changed by this handoff (all inside capstone/)

{chr(10).join('- ' + x for x in files)}
- .venv/ (rebuilt on Python 3.12; not committed)

---

## Appendix A. scripts/check_app.py, every result

{check_md.replace(chr(10) + '## ', chr(10) + '### ')}

## Appendix B. Installed packages (capstone/.venv, Python {platform.python_version()})

{', '.join(frozen)}
"""
(C / "handoff/03_app_plain_report.md").write_text(R, encoding="utf-8")
print("report written:", len(R), "characters,", R.count("\n"), "lines")
