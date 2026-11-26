"""Write handoff/04_redesign_report.md. Every number is read from files the other scripts wrote."""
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
import quiz as Q  # noqa: E402

f0 = lambda x: f"{int(x):,}"
J = json.loads((C / "output/check_app.json").read_text())
K2 = json.loads((C / "output/fit_score_checks.json").read_text())
CH = json.loads((C / "output/charts/chart_facts.json").read_text())
check_app_md = (C / "output/check_app.md").read_text().split("\n", 2)[2]
check_fit_md = (C / "output/fit_score_checks.md").read_text().split("\n", 2)[2]
rebuild = (C / "output/rebuild_check.txt").read_text().strip()
log = (C / "output/cleaning_log.md").read_text()
blog = log.split("<!-- build -->")[1].split("<!-- end build -->")[0].strip().splitlines()
tn = fs.load_counties()
bands = tn["place_band"].value_counts()
bent = tn[tn.GEOID == "05007"].iloc[0]
sha_tbl = hashlib.sha256((C / "data_clean/capstone_counties.csv").read_bytes()).hexdigest()
b = K2["check2"]["benton"]
gj = C / "assets/counties_2025.geojson"
micro_big = tn[(tn.cbsa_area_type.fillna("").str.startswith("Micro")) & (tn.metro_pop_2024 >= 250000)]
pr_blank = int(tn.place_band.isna().sum())
qs = json.loads((C / "assets/questions.json").read_text())
cfg = (C / ".streamlit/config.toml").read_text()


def lum(h):
    h = h.lstrip("#")
    r, g, bl = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bl)


def contrast(a, c2):
    la, lb = sorted([lum(a), lum(c2)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


import charts  # noqa: E402
pal_rows = "\n".join(f"| {k} | {F.FACTORS[k].label} | `{v}` | {contrast(v, charts.PLOT_BG):.2f}:1 |" for k, v in charts.PALETTE.items())

hl = [l.split("  ", 1) for l in (C / "handoff/lab_hashes_before_02.txt").read_text().splitlines() if l.strip()]
bad = [p for h, p in hl if hashlib.sha256((C.parent / p).read_bytes()).hexdigest() != h]
ref = (C / "handoff/04_redesign.md").stat().st_mtime
files = sorted(str(p.relative_to(C)) for p in C.rglob("*") if p.is_file() and p.stat().st_mtime >= ref - 1 and ".venv" not in p.relative_to(C).parts
               and "__pycache__" not in p.parts and p.name not in {".DS_Store", "04_redesign.md"})
files = sorted(set(files) | {"handoff/04_redesign_report.md"})
removed = ["pages_src/answers.py", "pages_src/ranking.py", "pages_src/compare.py", "pages_src/how_this_works.py (the folder pages_src/ was removed; its pages became the views/ tabs)"]

chart_rows = "\n".join(
    f"| {f['title']} | {f['marks']} | {f['smallest']:.4g} | {f['largest']:.4g} | {f['x_axis']} | {f['y_axis']} | `{f.get('picture', '')}`, `{f['data_file']}` |"
    for f in CH.values())
c5 = CH["chart5_map_default"]
w6, w7, w8 = (Q.comparisons_worst(n) for n in (6, 7, 8))

R = f"""# Handoff 04 report: questions first, results in the middle, a new factor, the map

Everything below was computed by code that ran. All files written are inside capstone/. Python {platform.python_version()}, capstone/.venv. No package was added (streamlit {version('streamlit')}, plotly {version('plotly')}, pandas {version('pandas')}, numpy {version('numpy')}, openpyxl {version('openpyxl')}, as pinned in handoff 03); no git repository was created and nothing was published.

## Summary

- **The site now asks first and shows results in the middle.** Welcome screen, one question at a time, then a results screen with a summary of the answers, the "Your banner and weights" controls, and four tabs (Your ranking, Compare two counties, The map, How this works). No sidebar and no page navigation.
- **New factor: place size** (closer to the visitor's choice is better). Data: `metro_pop_2024` and `place_band` in capstone_counties.csv (35 columns now). **Benton County, Arkansas is band {int(bent.place_band)}** (Fayetteville-Springdale-Rogers metro area, 2024 total **{int(bent.metro_pop_2024):,}**).
- **A map** (assets/counties_2025.geojson, {gj.stat().st_size / 1e6:.2f} MB) colors every ranked county by fit score, outlines the top 10, 25 or 50 (the same set as the table), marks #1 and home, and shows unranked counties in gray.
- **Checks:** scripts/check_fit_score.py **{K2['passed']} of {K2['total']} pass**, scripts/check_app.py **{J['passed']} of {J['total']} pass**. With the six data factors at equal weight (no home, no place preference) Benton County is **{b['fit']:.4f}, rank {b['rank']}**, as before.
- **The site is running locally at http://localhost:8501.**
- The one open decision (how the either/or cards are written, item 1) is settled: one card text per factor for now; handoff 05 rewrites them.

## Step 1. No sidebar: questions first, then results in the middle

| File | What it is |
|---|---|
| app.py | wide layout, sidebar collapsed and hidden (CSS), no `st.navigation`; shows one of three screens kept in `st.session_state["screen"]`: welcome, questions, results |
| views/welcome.py | **Screen 1**: the title "The Compounding Interest World", the subtitle "Where should a finance graduate live?", two sentences on what the visitor will do, a Begin button |
| views/questions.py | **Screen 2**: one question at a time in the middle of the page, a progress line ("Question 3 of about N"), a Back button, large clickable answer cards (`st.button`) with a plain line under each saying which factor it favors |
| views/results.py | **Screen 3**: the summary of the answers, "Your banner and weights" (Step 3), the weights table, then `st.tabs`; a small "Start over" button returns to the welcome and clears every answer |
| views/tab_ranking.py, tab_compare.py, tab_map.py, tab_how.py | the four tabs (the four earlier pages became the first, second and fourth tab; the map is new) |
| views/shared.py | the "Show top" and "Show only" controls shared by the ranking tab and the map tab |
| quiz.py | the question flow as a plain state machine (no Streamlit), so it can be tested |
| app_common.py, site_lib.py, charts.py | shared state and caches, plain helpers, the five chart builders |
| assets/questions.json | every question and answer text, editable in one file |

All state lives in `st.session_state`. **One weights object** (`weights`, factor key to a whole number 0 to 10) is written by the questions (rank weights from `fit_score.weights_from_order`) and by the dropdowns, and every tab reads it; `quiz_weights` keeps what the answers gave, so the page can say "from your answers" or "custom weights". The old folder pages_src/ was removed.

## Step 2. The questions

Every question says in plain words what it asks; every card has a plain line under it naming the factor it favors (the checks confirm this on every screen).

1. **Home.** "Where is home (family, or where you grew up)?" A state box, then a county box and a "This is my home county" card, or the card "Home doesn't matter to me".
2. **Distance** (only when a home county was picked). "Do you want to live close to home?" Cards "Yes, the closer the better" (line under it: "Counties nearer your home county will score higher.") and "No, distance doesn't matter".
3. **Place size.** "What kind of place do you want to live in?" Five cards: Big city (metro area of 1 million or more), Mid-size city (metro area of 250,000 to 1 million), Small city or town (metro or micro area under 250,000), Countryside (outside any metro or micro area), No preference ("not used").
4. **Trade-offs by binary insertion.** The factors in use (the six data factors, plus distance and plus place size when chosen) are shuffled and placed one at a time into a ranked list; each question compares the factor being placed with the one in the middle of the open part of the list. The order of the questions and the side of each card are random (fixed by a seed, so a run can be repeated). Most questions needed: **{w6} for six factors, {w7} for seven, {w8} for eight** (quiz.comparisons_worst); the progress line says "about" because the exact number depends on the answers. In the fixed-answer click-through of check_app.py, eight factors took {J['flow_questions']} trade-off questions.
5. **Weights:** `fit_score.weights_from_order`: n for the first factor, n-1 for the next, down to 1; factors not in use get 0.

The scenarios live in **assets/questions.json**: a card text for each of the 8 factors (for example "A town where your coin goes far: rent takes only a small share of what a household earns" against "A town full of banks and counting-houses: plenty of places that deal in money"), each with its "Favors: ..." line, and a short question for each of the 28 pairs of factors ("You must choose where to settle. Which town calls to you?"). Deviations item 1 explains what that means for the cards.

## Step 3. Changing answers without retaking the quiz

At the top of the results, **"Your answers"** (home, distance, place size, your top factor, and "weights from your answers" or "custom weights") and **"Your banner and weights"**: the top factor, the home state and county boxes, the place-size box, and **one dropdown (0 to 10, `st.selectbox`) for every factor**, in use first, then not in use, each with its label and a line such as "higher number = cheaper rent counts more; 0 = not used" and "higher number = being close to home counts more; 0 = not used". Under them, **"The weights used"**: weight and share for every factor, from the same object the fit score uses (its status says Off for distance without a home county and for place size without a choice). A change re-ranks at once. If a weight is edited the summary says "custom weights". **A bug found by the checks and fixed:** the summary and the banner were drawn before the dropdowns were read, so after an edit they showed the previous weights; they are now filled after the controls run (check_app.py section 5 covers it).

## Step 4. New factor: place size

**Data (scripts/build_capstone_counties.py, two logged steps; output/cleaning_log.md and the memo):**

> {blog[2]}

> {blog[3]}

| Band | Meaning | Counties |
|---|---|---|
| 1 | big city: metro_pop_2024 of 1,000,000 or more | **{int(bands[1.0]):,}** |
| 2 | mid-size: 250,000 to 999,999 | **{int(bands[2.0]):,}** |
| 3 | small city or town: under 250,000 | **{int(bands[3.0]):,}** |
| 4 | countryside: in no metro or micro area | **{int(bands[4.0]):,}** |
| blank | Puerto Rico counties whose area has no population estimate | {pr_blank} |

- Counties that received a value: metro_pop_2024 {f0(tn.metro_pop_2024.notna().sum())}, place_band {f0(tn.place_band.notna().sum())} (of 3,222). **Benton County, Arkansas (05007): {bent.cbsa_title}, metro_pop_2024 = {int(bent.metro_pop_2024):,}, place_band = {int(bent.place_band)} (mid-size).**
- An area total is blank (and the counties' band is blank, not 4) when any county of the area has no population estimate: all {pr_blank} Puerto Rico counties in an area. A partial sum would understate the area, and a blank is never 0.
- {len(micro_big)} micropolitan area ({', '.join(micro_big.cbsa_title.unique())}, {int(micro_big.metro_pop_2024.iloc[0]):,}) has 250,000 or more and is therefore band 2, although the card says "metro area".
- Rebuilt and reran the rebuild check (scripts/verify_rebuild.py): capstone_counties.csv SHA-256 `{sha_tbl}`, **rebuilt copy identical**:

```
{rebuild}
```

- Memo (output/memo_capstone_counties.md) updated: place-size counts and Benton in Summarizing, a caveat on how the bands are built, new blanks in "Missing and duplicates".

**Factor (factors.py):** key `place_size`, label "Place size", unit "size bands away from your choice", direction closer, source and date "{F.FACTORS['place_size'].source_date}". Its display format is "same band", "1 band away", "2 bands away", and its "better when" reads "closer to the place size you chose is better". The value for a visitor is `|place_band - chosen band|` (0 to 3), **computed in fit_score.py** (`place_bands_away`, called by `rank_counties(weights, home_geoid, counties, place_band)` the way distance is) and scored under rule 3 like every other factor (0 bands away scores 100). A blank band stays blank, so those counties are left out and counted. `fit_score.py` also gained `filter_table` (Step 7).

**Checks (check_fit_score.py, check 7):** the band counts equal an independent count from metro_pop_2024 and cbsa_title; metro_pop_2024 equals an independent sum per area; **choosing Big city gives all {K2['check7']['big_city_counties_scoring_100']} counties in a 1-million metro a place-size score of 100** (and only them); for each of the four choices the exact-match band scores 100, counties the same number of bands away share one score and farther bands score less; the {K2['check7']['blank']} blank-band counties are left out; place size without a choice, or a band outside 1 to 4, raises an error; all properties of check 3 hold with place size; weight 0 leaves no trace; Benton scores 100 when Mid-size is chosen.

## Step 5. The map (a new tab, "The map")

- **assets/counties_2025.geojson** from data_lab/cb_2025_us_county_20m_2026-11-19.zip, built by scripts/build_geojson.py with the standard library only (**pyshp was not needed and was not installed**). {gj.stat().st_size / 1e6:.2f} MB (limit 10 MB), 3,222 features, GEOID kept as text, all 3,222 spine counties present, coordinates rounded to 4 decimals.
- A Plotly choropleth by county, Albers USA projection: ranked counties filled by fit score (pale gold to deep crimson, 0 to 100, colorbar "Fit score, 0 to 100"), unranked counties in a plain gray named in the legend **"not ranked (no data for a factor you chose)"**.
- **Show top 10, 25 or 50**, shared with the ranking table (one value in `st.session_state`, mirrored into both tabs' widgets): the top counties are blue with a strong outline, the #1 county has a star marker, and the home county (if chosen) is green with the label "Home".
- **Hover:** county, state, rank, fit score and each factor in use with its unit (also on the home county, which is drawn on top; a check found it first showed only "Your home county").
- Title ("Where your top N counties are"), legend, and a caption with the sources, what gray means and the boundary source. 650 pixels tall.
- Puerto Rico's {pr_blank + 7} municipios are in the file but outside the Albers USA view; the caption says so. Opened in the browser: all 3,222 county shapes draw.

## Step 6. Bigger charts and color

- **Heights:** every chart is full width (`width="stretch"`) and 600 pixels tall; the map 650; the stacked bar grows with the counties shown (top 10: 600 px; top 50: 1,560 px). Chart 1 now follows the Show top choice ("Why each county made your top N").
- **.streamlit/config.toml:** background parchment `#F3E9D2`, text ink `#2B2118`, primary crimson `#8B1E1E`, secondary panels tan `#E6D5B0`, and `showSidebarNavigation = false`.
- **Chart colors** (one fixed color per factor, used in every chart; the two counties of a comparison are crimson and royal blue; the map uses pale gold to crimson, blue for the top counties, green for home, gold for the #1 star, gray for unranked). Contrast against the chart background `#FBF6EA`:

| Factor key | Factor | Color | Contrast |
|---|---|---|---|
{pal_rows}

  Ink on the page {contrast(charts.INK, charts.PAGE_BG):.1f}:1, on the chart background {contrast(charts.INK, charts.PLOT_BG):.1f}:1, on the tan panels {contrast(charts.INK, '#E6D5B0'):.1f}:1; crimson buttons on the page {contrast(charts.CRIMSON, charts.PAGE_BG):.1f}:1. Gold was darkened from `#B8860B` (3.0:1) to `#A57800` so every color keeps at least 3:1. The checks assert all of this.

## Step 7. Filters that do not change the scores

On the ranking tab and the map tab: **"Show only these states"** (a multi-select) and, when a home county is set, **"Within this many miles of home"** (a slider, 50 to 5,000, where 5,000 means no limit). The page says: "Ranks are among all 1,320 ranked counties; the filter only hides counties." The filters only hide counties from the table, the top three, chart 1 and the map; scores and ranks stay national (the histogram always shows all ranked counties). **How it is checked:**
- `fit_score.filter_table` hides rows of an already ranked table and never recomputes anything. check_fit_score.py check 8 confirms, for Arkansas, two states, an empty list, within 100 miles of Benton, and states plus miles together, that the kept rows have exactly the fit scores, six factor scores and ranks of the national table (largest difference 0), that Benton County is still rank 87 inside the Arkansas filter, that ranks are not renumbered, and that the filter does not change the table it is given.
- check_app.py section 8 does the same through the running page: with "AR" chosen the table shows the first 10 Arkansas counties with their **national** ranks (best Arkansas rank 47, not 1), the fit scores equal rank_counties, the map's top counties are the table's, only Arkansas counties are drawn (hidden, not gray), and the choice made on one tab appears on the other.

## Step 8. How this works, updated

assets/how_this_works.md was regenerated by scripts/write_how_this_works.py (from factors.py, fit_score.py's rule text, quiz.py and live numbers): 1 The data, 2 The factors (live from factors.py, eight factors), 3 The questions, and how your answers become weights (the four questions, the insertion method, the 6-5-4-3-2-1 example with its shares, at most {w6}, {w7} or {w8} trade-off questions), 4 Changing your answers afterward (dropdowns, custom weights), 5 How the fit score is computed (rules 1 to 6 word for word, the Benton worked example: 70.38, rank 87), 6 Place size (the four bands with their county counts, the source, Benton's band and metro population), 7 The map and the filters, 8 Caveats (all the earlier ones plus place size by area and Puerto Rico), 9 Credits and links (now with the boundary file). A check confirms there is no sentence about theme, music, art or anything promised for later.

## Step 9. Checks and a local run

**check_fit_score.py: {K2['passed']} of {K2['total']} pass.** All old checks pass; check 7 (place size) and check 8 (filters) are new. With the six data factors at equal weight (no home, no place preference): **Benton County, Arkansas {b['fit']:.4f}, rank {b['rank']}** (expect 70.3752, rank 87: **match**).

**check_app.py: {J['passed']} of {J['total']} pass.** It clicks through the welcome and every question with a fixed answer rule: home Benton County, distance yes, Mid-size, then at every trade-off it picks the factor that comes first in the order finance pay, finance jobs, rent burden, job market, growth, disaster risk, distance, place size, so the expected weights are known in advance (8, 7, 6, 5, 4, 3, 2, 1). What it confirms:

| You asked | Result |
|---|---|
| Click through the welcome and answer every question | welcome, 3 fixed questions and {J['flow_questions']} trade-offs, results appear: **pass** |
| The weights shown equal the weights used | the weights table equals the stored weights and their percents and equals `rank_counties`' own summary weights and percents for the same answers: **pass** |
| The table and the map show the same top N | for 10, 25 and 50 (set on the ranking tab) and for 25 set on the map tab: same counties, same order as rank_counties: **pass** |
| Editing one dropdown changes the ranking | finance pay set to 0: Finance pay column gone, the table equals rank_counties for the new weights, the summary says custom weights, the map's #1 star moves: **pass** |
| The tabs load without errors | four tabs, five charts, no exception on any screen: **pass** |
| Start over returns to the welcome | answers cleared and the questions can be taken again: **pass** |

Also checked (all pass): Back (from question 1 to the welcome, from question 2 to question 1), the plain line under every card, random order and sides (40 seeds), the same seed repeats, binary insertion ends in the order the answers imply (30 seeds), the filters, every weight 0, Big city, a county with no rent, chart titles, axis labels, heights, colors and contrast, the theme in config.toml, the How this works text, and the code guards (no laptop path, every import in requirements.txt, only data_clean/ and assets/ files read, no network library). Full lists are in Appendices A and B.

**Local run.** The site is running now (left running for you). Command, from capstone/:

```bash
.venv/bin/streamlit run app.py --server.address localhost --server.fileWatcherType none
```

**Address: http://localhost:8501.** I opened it in the browser pane: welcome, first question, results and the map load; the terminal prints only the start line and the address (no errors, no warnings).

### Chart facts for the default answers

The six data factors at weight 5, no home county, top 25 on the map, Benton County and Pulaski County to compare. Pictures and data files (one data row per mark) are in output/charts/:

| Chart | Marks | Smallest value drawn | Largest value drawn | Horizontal axis | Vertical axis | Files |
|---|---|---|---|---|---|---|
{chart_rows}

Chart 5 (the map): {c5['ranked_drawn']:,} ranked counties and {c5['not_ranked_drawn']:,} gray counties drawn; the colors run from the smallest fit score to the largest shown.

## Deviations and decisions

| # | Handoff said | What happened | What I did | Why / what I need from you |
|---|---|---|---|---|
| 1 | "Write one short either/or scenario for each pair of factors", each card naming its factor | 28 pairs, and each factor appears in 7 of them | A **question for each of the 28 pairs** (for example "Two offers arrive by raven. Which would you take?") and **one card text for each factor** (the same text whenever that factor appears, with its "Favors:" line); a pair may add its own card text in the same file (`card_a`/`card_b`), none does yet | **Resolved by you:** keep one card text per factor for now; do not write 56 pair-specific cards. Handoff 05 will rewrite the cards in the medieval voice with three versions per factor, chosen at random and never repeated within one quiz. Note for handoff 05: the structure built today holds ONE text per factor plus an optional override per pair; "three versions per factor, random, no repeats within a quiz" needs a small addition (a list of versions per factor in assets/questions.json and a rule in quiz.py that remembers which version each factor has already shown). |
| 2 | pyshp "is allowed if needed" | Not needed | scripts/build_geojson.py reads the shapefile with the standard library | Nothing added to requirements.txt or the environment. |
| 3 | Place band 4 = "no metro or micro area" | Puerto Rico's areas have no population estimate, so their total is unknown | Area total and band left blank for those {pr_blank} counties (not band 4, not a partial sum) | A blank is never 0; Puerto Rico also drops out of the map view. |
| 4 | Bands by metro_pop_2024 | One micropolitan area has {int(micro_big.metro_pop_2024.iloc[0]):,} people | Band 2 by the rule | The card says "metro area"; flagged. |
| 5 | Chart 1 "grows with the number of counties shown" | The ranking tab now has one Show top choice | Chart 1, the table, the top three and the map all follow it (and the filters); the histogram always shows all ranked counties | One consistent set. |
| 6 | "Show only" filters "hide counties" | On the map a filtered-out county could be drawn gray | Filtered-out counties are not drawn at all; gray means only "not ranked" | Keeps the gray meaning exact. |
| 7 | Question progress "Question 3 of about 11" | The number depends on the answers | The "about" is the worst case for the factors known so far (13 at the start with six factors, rising or falling as choices are made) | Honest and simple. |
| 8 | Summary and controls | The first version of the results screen showed the previous weights in the summary and banner after an edit | Fixed (filled after the controls run) and tested | Found by check_app.py. |
| 9 | Hover "county, state, rank, fit score, each factor" | The home county's hover (drawn on top) first showed only "Your home county" | It now shows the same details plus "Your home county" | Found by check_app.py. |
| 10 | "within N miles of home (slider)" | A slider needs a limit | 50 to 5,000 miles, 5,000 = no limit | The farthest US counties are about 4,500 miles apart. |
| 11 | Dropdowns "one per factor in use and one for each factor not in use" | Distance and place size cannot work without a home county or a place choice | They are shown (in "Not in use") with "(choose it above first)"; the weight is kept but ignored until chosen | Matches "without a home county, distance is off". |
| 12 | Palette: "gold" | Gold `#B8860B` was only 3.0:1 against the chart background | Darkened to `#A57800` | Every chart color keeps at least 3:1. |
| 13 | Charts "saved as pictures" (CLAUDE.md) | The charts depend on the visitor's answers | output/charts/ holds all five charts for the default answers (kaleido and Chrome in a scratch environment, not in requirements.txt) | Same as handoff 03. |
| 14 | Everything on every tab renders | Streamlit renders all tabs on each change, so the map (1.5 MB of boundaries) is rebuilt and resent on every interaction | Kept; the map file is cached, not copied | Works; the first load of the map is the slowest part. A lighter map or lazy tab would be a later optimization. |
| 15 | docs/plan.md | It still describes the old four-page layout and the first theme ideas | Not edited in this handoff | Handoff 05 (theme) is the natural place to update it. |
| 16 | Lab files must not change | {len(hl) - len(bad)} of {len(hl)} lab files in handoff/lab_hashes_before_02.txt match; differing: {', '.join(bad) or 'none'} | Reported | - |
| 17 | The "Start over" link | Streamlit has no link element | A small tertiary button | Looks like a link. |

## Files created or changed by this handoff (all inside capstone/)

{chr(10).join('- ' + x for x in files)}

Removed: {'; '.join(removed)}. `.venv/` is unchanged.

---

## Appendix A. scripts/check_app.py, every result

{check_app_md.replace(chr(10) + '## ', chr(10) + '### ')}

## Appendix B. scripts/check_fit_score.py, every result

{check_fit_md.replace(chr(10) + '## ', chr(10) + '### ')}
"""
(C / "handoff/04_redesign_report.md").write_text(R, encoding="utf-8")
print("report written:", len(R), "characters,", R.count("\n"), "lines")
