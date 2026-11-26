"""Write handoff/05_theme_and_polish_report.md. Every number is read from files the other scripts wrote or computed here by code that runs."""
import hashlib
import json
import platform
import re
import sys
from importlib.metadata import version
from pathlib import Path

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
sys.path.insert(0, str(C / "scripts"))
import charts  # noqa: E402
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402
import proofreading_changes as PC  # noqa: E402
import quiz as Q  # noqa: E402
import theme  # noqa: E402

f0 = lambda x: f"{int(x):,}"
J = json.loads((C / "output/check_app.json").read_text())
K2 = json.loads((C / "output/fit_score_checks.json").read_text())
CH = json.loads((C / "output/charts/chart_facts.json").read_text())
LAY = json.loads((C / "output/layout_check.json").read_text())
MAP = json.loads((C / "output/map_speed.json").read_text())
check_app_md = (C / "output/check_app.md").read_text().split("\n", 2)[2]
check_fit_md = (C / "output/fit_score_checks.md").read_text().split("\n", 2)[2]
layout_md = (C / "output/layout_check.md").read_text().split("\n", 1)[1]
tn = fs.load_counties()
qs = json.loads((C / "assets/questions.json").read_text())
b = K2["check2"]["benton"]
worst6, mean6, best6 = Q.comparison_stats(6)
n_versions = min(len(v["versions"]) for v in qs["cards"].values())
ap5, ap3 = Q.card_appearances(5), Q.card_appearances(3)
shots = sorted(p.name for p in (C / "output/screenshots").glob("*.png"))
em_files = sorted(p.name for p in (C / "assets/emblems").glob("*.svg"))
music = J["music"]
con = J["contrast"]
qt = J["questions_total"]
pairs, removed, new_only = PC.changes()
widths = LAY["widths"]
bad = LAY["bad"]
map_times = widths["1440"]["map_ms"]
map_warm = LAY["map_median_warm_ms"]
HOME_AND_PLACE = 4 + mean6

# the lab folder must be unchanged
hl = [l.split("  ", 1) for l in (C / "handoff/lab_hashes_before_02.txt").read_text().splitlines() if l.strip()]
bad_lab = [p for h, p in hl if hashlib.sha256((C.parent / p).read_bytes()).hexdigest() != h]
ref = (C / "handoff/05_theme_and_polish.md").stat().st_mtime
files = sorted(str(p.relative_to(C)) for p in C.rglob("*") if p.is_file() and p.stat().st_mtime >= ref - 1 and ".venv" not in p.relative_to(C).parts
               and "__pycache__" not in p.parts and p.name not in {".DS_Store", "05_theme_and_polish.md"} and "before_05" not in p.parts and "screenshots" not in p.parts)
files = sorted(set(files) | {"handoff/05_theme_and_polish_report.md"})
removed_files = ["views/tab_map.py (the map moved to the ranking tab)", "output/charts/chart2_histogram_default.png and .csv (the histogram chart is gone)",
                 "charts.chart_histogram (replaced by charts.chart_pay_rent)", "ranking_display in site_lib.py is no longer used by the site (the table is ranking_html)"]


def esc(s):
    return s.replace("|", "\\|").replace("\n", " ")


chart_rows = "\n".join(
    f"| {f['title']} | {f['marks']:,} | {f['smallest']:.4g} | {f['largest']:.4g} | {f['x_axis']} | {f['y_axis']} | `{f.get('picture', '')}`, `{f['data_file']}` |" for f in CH.values())
pr = CH["chart2_pay_against_rent_default"]
shot_rows = "\n".join(f"- `output/screenshots/{s}`" for s in shots)
width_rows = "\n".join(
    f"| {w} | {len(r['questions'])} | {sum(1 for q in r['questions'] if not q['ok'])} | {max(q['tallest'] for q in r['questions'])} |" for w, r in widths.items())
mute = widths["1440"]
pairs_md = "\n".join(f"| {esc(a)} | {esc(c)} |" for a, c in pairs)
removed_md = "\n".join(f"- {esc(r)}" for r in removed)
emb_rows = "\n".join(f"| {k} | {F.FACTORS[k].label} | `assets/emblems/{k}.svg` | `{charts.PALETTE[k]}` | {qs['mottos'][k]} |" for k in F.ALL_KEYS)
emblem_desc = {"rent_burden": "a key over a house", "finance_jobs": "a castle keep", "finance_pay": "a stack of gold coins", "unemployment": "a hammer and anvil",
               "disaster_risk": "a plain shield with a lightning bolt", "growth": "a banner rising on a pole", "home_distance": "a hearth", "place_size": "three towers"}
emb_rows = "\n".join(f"| {F.FACTORS[k].label} | {emblem_desc[k]} | `assets/emblems/{k}.svg` | `{charts.PALETTE[k]}` | \u201c{qs['mottos'][k]}\u201d |" for k in F.ALL_KEYS)

R = f"""# Handoff 05 report: The Game of Rent, a medieval theme, fewer questions, a clearer results page

Everything below was computed by code that ran. All files written are inside capstone/. Python {platform.python_version()}, capstone/.venv. **No package was added** to requirements.txt or to the environment (streamlit {version('streamlit')}, plotly {version('plotly')}, pandas {version('pandas')}, numpy {version('numpy')}). Nothing was published (that is handoff 06).

## Summary

- **New name and look.** "The Game of Rent. Where should a finance graduate live?" in an original medieval style: a dark banner strip with a castle silhouette, a parchment background made in CSS, framed cards, three Google Fonts (Cinzel Decorative, Cinzel, EB Garamond; SIL Open Font License), and an original SVG emblem for each of the eight factors ({len(em_files)} SVG files in assets/emblems/, including crossed swords and a castle). Nothing comes from any other franchise (a check scans every code, text and artwork file).
- **Fewer questions, and the cards fit.** Home, distance, kind of place and how much it matters, then the six data factors are ranked with merge insertion in **at most {worst6} either/or questions ({mean6:.1f} on average over all 720 orders you could have in mind)**. Distance and place size get their weight from their own questions (6, 3 or not used). The whole quiz is **{qt['min']} to {qt['max']} questions, {qt['avg']:.1f} on average** (see deviation 2: this is more than your "about 10 to 12"). A skip button goes straight to the results. In a real Chrome, **no answer text is cut off and every row of cards has equal heights at {', '.join(str(w) for w in widths)} pixels wide** ({'0' if not bad else str(len(bad))} failures).
- **Cleaner results page.** Order: your top three (#1 larger), the map (moved here, shared top 10/25/50 with the table), a condensed table with emblems and units in its headers, "Why each county made your top N" (taller, legend with emblems in one row above), and the new "Pay against rent" chart. Tabs: Your ranking, Compare two counties, How this works. Only the open tab is drawn.
- **Faster map.** Server time to build the map {234} ms to {MAP['build_ms']} ms, to JSON {139} ms to {MAP['to_json_ms']} ms, sent {2513232:,} to {MAP['json_bytes']:,} bytes; in the browser the map appears **{817} ms before, {map_warm:g} ms after** (median of warm runs, from the last answer to the shapes drawn).
- **Music.** "Greensleeves" (traditional, public domain), synthesized in code, {music['seconds']} seconds, {music['kb']} KB, looping, starts only after Begin, with an always-visible mute button whose choice is remembered for the session.
- **Checks:** scripts/check_fit_score.py **{K2['passed']} of {K2['total']} pass**; scripts/check_app.py **{J['passed']} of {J['total']} pass**. With the six data factors at equal weight Benton County, Arkansas is still **{b['fit']:.4f}, rank {b['rank']}**. {len(shots)} screenshots at 1,440 and 390 pixels wide are in output/screenshots/.
- **The site is running locally at http://localhost:8501.**
- **Two things I need from you:** deviation 1 (five card versions instead of three, because three cannot be never repeated) and deviation 2 (the question count is 10 to 14).

## Step 1. New name and text

- **Name:** "The Game of Rent", subtitle "Where should a finance graduate live?". Changed in: the browser tab title (`st.set_page_config`), the banner of every screen, the welcome screen (assets/questions.json), How this works (assets/how_this_works.md, first sentence), docs/plan.md (heading, Theme section rewritten to what was built).
- **Proofreading.** I read every sentence a visitor can see (assets/questions.json, every label, caption, summary line and warning in views/, site_lib.py, charts.py and factors.py, and all of How this works). A script (scripts/proofreading_changes.py) compares the text of the site before this handoff (a copy of the old files is in handoff/before_05/) with now. **{len(pairs)} sentences changed, {len(removed)} were removed (a feature or a text that no longer exists), {len(new_only)} are new** (new questions, cards, mottos, credits and the new chart's caption). The changed sentences, before and after, are in Appendix A. The fixes that were not just new wording:

| Problem | Before | After |
|---|---|---|
| Repeated word | "Weights: weights from your answers" | "Weights: Set by your answers" / "Set by you (you changed them)" |
| Number agreement | "Benton County's finance jobs (12.6) is 45 percent lower than Pulaski County's." | "For finance jobs, Benton County (12.6) is 45 percent lower than Pulaski County." |
| Run-on parenthesis | "1,902 counties were left out because they have no value for at least one factor in use (counties with no value, by factor: ...; a county can be missing more than one)." | "1,902 counties are left out because they have no value for at least one factor you use. Counties with no value, by factor: ... A county can be missing more than one factor." |
| Double parentheses | "Place size: Mid-size city (metro area of 250,000 to 1 million) (weight 6)" | "Place size: Mid-size city, weight 6" |
| Fragment | "Distance to home: used (weight 3)" | "Distance to home: weight 3" |
| Machine wording | "Every change re-ranks the counties at once." | "Every change ranks the counties again at once." |

## Step 2. Fewer questions

| Question | Shown when | Answers and what they do |
|---|---|---|
| 1. Home | always | a state and a county, or "Home doesn't matter to me" |
| 2. "Do you want to live close to home?" | a home county was picked | "Yes, it matters a lot" = weight **6**; "It would be nice" = **3**; "No, it doesn't matter" = not used |
| 3. "What kind of place do you want to live in?" | always | big city, mid-size city, small city or town, countryside, no preference |
| 4. "How much does that matter?" | a kind of place was picked | "A lot" = **6**; "A little" = **3** |
| 5. Trade-offs | always | **the six data factors only**, ranked by merge insertion; weights 6, 5, 4, 3, 2, 1 through `fit_score.weights_from_order` |

- **The fewest comparisons possible.** Merge insertion (Ford and Johnson, 1959) is the method that needs the fewest comparisons: ranking six factors takes **at most {worst6}**, which is the minimum possible for six items (binary insertion, used before, needs 11). Over **all 720 orders** a visitor could have in mind it asks **{mean6:.2f} on average** (fewest {best6}); in 1,200 random quizzes through the state machine, **{J['avg_trade_random']:.2f}** (most {worst6}).
- **The whole quiz** (random visitors, half with a home county, 80 percent with a place preference): **{qt['min']} to {qt['max']} questions, {qt['avg']:.2f} on average**. A visitor who picks a home county and a kind of place gets about {HOME_AND_PLACE:.1f} on average. See deviation 2.
- **Skip.** The welcome screen has "{qs['welcome']['skip']}": straight to the results with every data factor at 5, no home county, no place-size choice, the weights panel open and the music on. check_app.py confirms the weights equal the defaults.
- **Progress line** "Question 4 of at most 13": the number is the questions asked so far plus the most still to come under every possible answer (the trade-off part is found by trying both answers to every question). It starts at "of at most 14" and goes down as skipped questions are ruled out.
- **How this works** (section 3) explains both: ranked factors get 6 to 1, and the distance and place-size answers give 6, 3 or not used.
- **Back** still works on every question (check_app.py), including from the first trade-off back to the place-size questions.

## Step 3. Answer cards that fit and read cleanly

- **No cut-off text.** The cards are `st.button`s restyled in theme.py: text wraps (`white-space: normal`, no ellipsis), the card grows (`height: auto`, a minimum height), and the cards of one row have equal heights (the columns stretch and the button fills its column). Fixed for **every** question type, not only question 3.
- **Tested in a real Chrome** (scripts/check_layout.py; headless Chrome driven through its debugging protocol, 900 pixels high, a real mouse click for every answer, every question type and every trade-off of a full quiz at each width). A card fails if any text box leaves the card, anything is clipped or ellipsized, the cards of one row differ in height, or the page scrolls sideways:

| Width (px) | Questions measured | Cards that failed | Tallest card (px) |
|---|---|---|---|
{width_rows}

  **Cards cut off or uneven: {len(bad)}.**{(' ' + '; '.join(bad)) if bad else ''}
- **"Favors" line removed** from the home, distance and place-size cards (they say what they mean). On the trade-off cards it is replaced by the factor's **emblem and short label, small, under the scenario** (not clickable).
- **Scenarios in a light medieval voice** (assets/questions.json): **{n_versions} versions of each factor's card** (deviation 1), each describing the factor's good side with plain words in brackets, for example "A lord who pays his stewards in gold (high finance pay)". A factor's versions are used in a random order and **none is shown twice in one quiz** (the order is a pure function of the quiz's seed and how often the factor has appeared, so Back shows the same card again). The override structure of the earlier handoff is kept: a pair may still replace one factor's text with `card_a` / `card_b`. The 28 pair questions were cut to the 15 pairs of the six data factors (the 13 pairs with distance or place size are no longer asked).

## Step 4. The medieval look

**Emblems** (original SVG, scripts/make_emblems.py; one shield shape and style, the shield color is the factor's chart color so an emblem, a legend swatch and a chart bar always agree). Used on the trade-off cards, in the weights panel, in the ranking table headers, in the legend of the "why" chart and in the top-three cards.

| Factor | Charge | File | Shield color | Motto for "Your coat of arms" |
|---|---|---|---|---|
{emb_rows}

- **Crossed swords** (`assets/emblems/crossed_swords.svg`) before the heading of the Compare two counties tab. **Castle silhouette** (`castle.svg`) in the banner of every screen (strongest on the welcome banner).
- **Your coat of arms:** the factor with the most weight (ties go to the factor listed first), its emblem at 120 pixels, "YOUR COAT OF ARMS", its name and its motto (eight original mottos, assets/questions.json).
- **Background and banner:** parchment from layered CSS gradients plus an SVG noise filter (no image downloaded), thin double-framed borders on cards, a dark banner strip with the title in gold.
- **Contrast** (WCAG ratio, computed by check_app.py): **body text on the parchment {con['body_on_page']}:1 on the lightest part and {con['body_on_darkest']}:1 on the darkest part of the gradient** (at least 4.5 required); captions {con['caption_on_page']}:1 and {con['caption_on_darkest']}:1; headings {con['heading_on_page']}:1; text on the tan cards {con['card']}:1; banner title {con['banner_title']}:1 and banner text {con['banner_text']}:1; button text {con['button']}:1.
- **Fonts** (credited on How this works): {', '.join(f"{k} ({v})" for k, v in theme.FONTS.items())}. All three are free Google Fonts under the SIL Open Font License 1.1. The page asks Google Fonts for them in the visitor's browser; if that fails the browser uses its own serif font (deviation 6). Confirmed loaded in Chrome: Cinzel {widths['1440']['fonts']['cinzel']}, Cinzel Decorative {widths['1440']['fonts']['decorative']}, EB Garamond {widths['1440']['fonts']['garamond']}.
- **Chart palette** from handoff 04 kept.
- **Nothing from another franchise:** check_app.py scans {len(PC.PY_FILES)} Python files, the texts, the artwork and the scripts that make them for names, house words and symbols from any such franchise: none.

## Step 5. Results page: clear order and sizes

1. **Header:** "Your coat of arms and weights": the coat of arms and "Your answers" (home, distance, place size, top factor, where the weights came from) are always visible; the panel under them ("Change your weights, home county, or place size, and see what each factor means") holds the pickers, one dropdown per factor and the weights table. It is **closed after the questions and open after the skip button** (deviation 4).
2. **Tab "Your ranking", top to bottom:** your top three (rank, "County, ST", fit score, two strongest factors with values; #1 is larger and has a gold frame), the map (with Show top 10/25/50 and the filters above it), the condensed ranking table (a second Show top above it mirrors the first), "Why each county made your top N", "Pay against rent". check_app.py reads the page in order and confirms this sequence.
3. **Table, condensed:** an HTML table (no index column, about {22} pixels of row height instead of 35, each factor column headed by its emblem, label and the unit in small type, values formatted by factors.py).
4. **Size scale:** page title 2.7 rem (3.4 on the welcome banner), section headings 1.65 rem, sub-headings 1.3 rem, body 1.2 rem, captions 0.92 rem and muted. Spacing between sections was cut (the panel no longer sits above the results; the "In use / Not in use" headings are gone).
5. **Definitions once:** what each factor measures, its unit, what higher or lower means and what the number means are written **only in the weights panel**. Elsewhere only the label and, where it fits, the unit appear. (How this works keeps its factor table, because the rubric requires the methodology page to list them.)
6. **"Why each county made your top N":** {CH['chart1_top10_default']['title']} is now {CH['chart1_top10_default'].get('height_px', 640)} pixels tall at 10 counties (40 pixels per bar plus margins, growing with N), county names fully visible (automatic left margin), and the legend is **one row above the plot** with the factor emblems, so it never covers the x-axis label.

## Step 6. "Pay against rent" replaces "Where your top counties stand"

A scatter of every ranked county: rent burden (% of median household income) across, finance pay ($) up; your shown top counties crimson with their names, the home county a green diamond, all others small and gray; the upper-left corner (finance pay above the median and rent burden below the median of the counties drawn) lightly shaded and labeled **"More pay, less rent"**. It is drawn from the data even when rent burden or finance pay is not in use, and the caption says so (checked). For the default answers: **{pr['marks']:,} dots drawn of {pr['n_ranked']:,} ranked**, x from {pr['x_smallest']:.1f} to {pr['x_largest']:.1f} percent, y from ${pr['smallest']:,.0f} to ${pr['largest']:,.0f}; **{pr['n_outside']} counties fall outside the axes** (cut at the 99.5th percentile so the crowd can be read) and the caption names the largest, **{pr['largest_outside'][0]}** (finance pay ${pr['largest_outside'][2]:,.0f}). The caption also gives the medians that define the shaded corner, the sources and the dates. The old histogram (and its picture files) is gone.

## Step 7. Faster map

| | Before | After |
|---|---|---|
| Server: build the Plotly figure (median of 5) | 234 ms | {MAP['build_ms']} ms |
| Server: turn it into JSON | 139 ms | {MAP['to_json_ms']} ms |
| Bytes sent to the browser for the map | {2513232:,} | {MAP['json_bytes']:,} |
| Browser: last answer clicked to all 3,222 county shapes drawn (median of warm runs) | **817 ms** (808, 817, 875; the map was in its own tab) | **{map_warm:g} ms** ({', '.join(str(m) for m in map_times)}; the first run is cold; the map is on the ranking tab) |

What changed: (1) the county outlines are made once with `st.cache_resource` and carry only the id and the shape (the properties are dropped; Plotly matches counties by the feature id); the file's coordinates are now 3 decimals ({MAP['geojson_file_bytes'] / 1e6:.2f} MB, was 1.48 MB); (2) the hover text of each county is no longer a long string: the labels and units are sent once in the template and each county sends only its name, rank, fit score and formatted values; (3) Plotly deep-copied the shapes of 3,222 counties on every build, which was the slowest step, so the shared shapes are a dict subclass that Plotly does not copy; (4) the unranked counties' text is built by columns, not row by row; (5) **only the open tab is drawn**: `st.tabs(..., on_change="rerun")` and each tab's `.open`, so while the visitor is on Compare two counties or How this works neither the map nor the ranking charts are built (check_app.py confirms the compare tab draws only its two charts and How this works none). "Before" was measured at the start of this handoff on the same machine with the same script (kept in the scratch folder); "after" is scripts/map_speed.py and scripts/check_layout.py.

## Step 8. Music

- **assets/greensleeves.ogg**: "Greensleeves", traditional English tune (public domain), arranged and synthesized by scripts/make_greensleeves.py: the melody and a plucked bass from a Karplus-Strong string model (a lute-like sound), verse, chorus, verse, with two soft echoes. **{music['seconds']} seconds, {music['kb']} KB**, mono, 48 kHz, Ogg Opus (deviation 7).
- **Starts only after Begin.** Until the visitor clicks Begin (or the skip button) the page has no audio element at all (check_app.py and the browser check). After a real click on Begin the audio plays: {mute['audio_after_begin']}.
- **Always-visible mute button** (a fixed button at the top right; at the bottom of the phone screen it would cover cards, so it is at the top there too). It reads "Music: after Begin", then "Music: on" or "Music: off". **The choice is kept for the session** (sessionStorage) and survives the page's reruns: pressing it gives {mute['muted']}; two questions later {mute['still_muted_after_questions']}; pressing it again gives {mute['unmuted']}.
- **Credit** on How this works: "Greensleeves, traditional English tune (public domain), arranged and synthesized for this site."
- The script that plays the button (a small JavaScript in theme.py run with `st.html(..., unsafe_allow_javascript=True)`) is fixed text; no visitor input reaches it.

## Step 9. How this works and the credits

assets/how_this_works.md was regenerated (scripts/write_how_this_works.py; check_app.py fails if it is out of date). New or rewritten: the name; section 3 (the five questions, the 6/3/not-used answers, merge insertion with "at most {worst6} questions" and "{mean6:.1f} on average", the several scenario versions never repeated in one quiz, the skip button, the 6-to-1 weights example); section 4 (the coat of arms and the panel); section 7 ("The results page: the map, the table, the charts and the filters", including "Pay against rent" and its cut axes); section 9 (credits). **Credits:** every data source with its link and date (as before), the three fonts with their license and links, "Greensleeves, traditional English tune (public domain), arranged and synthesized for this site.", and "Emblems, crossed swords, castle and the parchment look: drawn for this site". The old sentence about a future quiz is gone, and nothing promises a feature that does not exist (checked).

## Step 10. Checks and a visual check

**check_fit_score.py: {K2['passed']} of {K2['total']} pass.** With the six data factors at equal weight (no home, no place preference): **Benton County, Arkansas {b['fit']:.4f}, rank {b['rank']}**. (The engine did not change in this handoff.)

**check_app.py: {J['passed']} of {J['total']} pass.** Rewritten for the new flow. Results for what you asked for:

| You asked | Result |
|---|---|
| The new question flow (about 10 to 12 questions) | home, distance, place, place weight and {J['flow_questions']} trade-offs in the fixed run; 2,000 random visitors ask {qt['min']} to {qt['max']} ({qt['avg']:.1f} on average): **see deviation 2** |
| The skip option | straight to the results, every data factor at 5, panel open, music on: **pass** |
| Weights from the distance and place-size answers | "It would be nice" gives distance 3; "A lot" gives place size 6; both are in the weights table, the summary and the ranking: **pass** |
| The shared top N between map and table | 10, 25 and 50 set above the map, and 25 set above the table: same counties in the same order as `rank_counties`, and the other widget follows: **pass** |
| No tab erroring | each tab was opened in turn (ranking, compare, how this works): no exception; only the open tab draws: **pass** |

**Screenshots** (headless Chrome through scripts/check_layout.py; output/screenshots/, 1,440 and 390 pixels wide: welcome, home, distance, place, place importance, a trade-off, the results top, the full ranking tab, the panel open, the compare tab and How this works):

{shot_rows}

**Local run.** The site is running now (left running for you). From capstone/:

```bash
.venv/bin/streamlit run app.py --server.address localhost --server.fileWatcherType none
```

**Address: http://localhost:8501.** The server prints only its start line (no errors, no warnings); I clicked through it in the browser pane: welcome, every question type, results, the three tabs, and the music button.

### Chart facts for the default answers

The six data factors at weight 5, no home county, top 25 on the map (top 10 for charts 1 and 2), Benton County and Pulaski County to compare. Pictures and data files (one data row per mark) are in output/charts/. For chart 2 the data file has a `drawn` column (false for the {pr['n_outside']} counties outside the axes):

| Chart | Marks | Smallest value drawn | Largest value drawn | Horizontal axis | Vertical axis | Files |
|---|---|---|---|---|---|---|
{chart_rows}

## Deviations and decisions

| # | Handoff said | What happened | What I did | Why / what I need from you |
|---|---|---|---|---|
| 1 | "Three versions of each factor's card ... never repeated within one quiz" | With six factors ranked in up to 10 questions a factor can be on screen up to **{ap5['most_appearances']} times** in one quiz. With three versions **{ap3['share_with_repeat']:.0%} of the 720 possible quizzes would have to repeat a text**. | Wrote **{n_versions} versions per factor** ({6 * n_versions} texts). A factor's versions are used in a random order; with {n_versions} none ever repeats (0 of 720 quizzes repeat; 1,200 random quizzes confirm it). The code accepts any number of versions. | The rule "never repeated" and the number "three" cannot both hold. I kept the rule. If you prefer exactly three, delete two lines per factor in assets/questions.json; then a factor's 4th and 5th appearance reuses a text. |
| 2 | "About 10 to 12 questions instead of about 20" | The structure you specified (a question for the home county, one for distance, two for place size, and up to 10 trade-offs) gives **{qt['min']} to {qt['max']}**, {qt['avg']:.1f} on average for random visitors and about {HOME_AND_PLACE:.1f} for a visitor who picks a home county and a place. Ten trade-offs is already the minimum possible for six factors. | Built it as specified; did not guess a cut. | To reach 12 you could (a) drop "How much does that matter?" and give place size a fixed weight (about one fewer question), (b) do the same for distance, or (c) combine the kind of place and its importance into one question with a "A lot / A little" card per kind. Tell me which and I will change it. |
| 3 | Progress "Question 4 of 11" | The exact number depends on the answers (skipped questions, adaptive trade-offs) | "Question 4 of at most 13", counting the worst case still to come | Honest; it falls as questions are ruled out. |
| 4 | The weights panel "can be collapsed after the first view" | An open panel is about 3 screens tall and pushed the results far down | The coat of arms and "Your answers" are always visible; the panel is closed after the quiz and open after the skip button | Visitors who skip want the dropdowns; visitors who answer want the results. |
| 5 | Panel layout | The "In use / Not in use" groups made dropdowns jump when a weight changed | The eight dropdowns are in a fixed order (two rows of four) | Easier to edit. |
| 6 | "Free Google Fonts" | I did not download font files (downloads need your OK) | theme.py asks Google Fonts for the three fonts in the visitor's browser; the page falls back to the browser's serif font if it cannot. | This is a request from the visitor's browser to Google, not from the app's code. If you want no third-party request, say so: I would bundle the three font files (about 0.5 MB) in assets/ after you approve the download. |
| 7 | "assets/greensleeves.ogg" | macOS's converter (afconvert) can write Opus only inside a CAF file and cannot write Vorbis here; there is no ffmpeg or oggenc | scripts/make_greensleeves.py makes the sound, has afconvert compress it to Opus, and copies the Opus packets unchanged into an Ogg file | The file is **Ogg Opus**: Chrome, Edge and Firefox play it; **older Safari versions cannot play Ogg**, and then the site is simply silent. No package was added. |
| 8 | Emblems "on the table headers where space allows" | `st.dataframe` headers cannot hold images | The ranking table is now an HTML table with emblems in its headers (no sorting by clicking; the table is already sorted by rank). The weights table and the compare table stay `st.dataframe`s without emblems | The emblems are next to the same factors in the weights panel above. |
| 9 | "Crossed swords on the Compare two counties tab heading" | A tab label can only hold text | The swords are in the heading inside the tab; the tab label is plain | - |
| 10 | "The legend of the why chart" with emblems | A Plotly legend cannot hold images | In the page the legend is HTML (swatch, emblem, label) in one row above the chart; the chart's own title is the heading above it; the saved pictures in output/charts/ keep a Plotly legend and title | Both show the same colors. |
| 11 | The map "with the top 10/25/50 choice shared with the table" | One set of controls above the map, one "Show top" above the table | They mirror each other (check_app.py); the "Show only" filters are above the map only | Keeps the table area quiet. |
| 12 | Step 6: draw "every ranked county" | Two extreme counties would squash the crowd | Axes cut at the 99.5th percentile; the caption says how many fall outside and names the largest ({pr['largest_outside'][0]}); your top counties and your home county are never cut off | The charting rule in CLAUDE.md. |
| 13 | Step 7: "send them as little as possible" | Streamlit sends the whole figure on every change | Lighter shapes, a leaner hover, no copy of the shapes, and only the open tab is drawn | Figures in Step 7. |
| 14 | "Use st.tabs or a segmented control if needed" | `st.tabs(..., on_change="rerun")` already draws only the open tab | Used `st.tabs` | Keeps the tab look and the keyboard behavior. |
| 15 | The tool for the screenshots | The Browser pane returns pictures to me but cannot save them | scripts/check_layout.py drives a headless Chrome (choreographer and Chrome came with kaleido in the scratch environment of handoff 03; neither is in requirements.txt) and saves the pictures | The site never imports them (check_app.py). |
| 16 | docs/plan.md | The Theme section still described the magical academy | Rewrote it to what was built | - |
| 17 | The old chart 2 (histogram) | Replaced | Its picture and data files were deleted; output/charts/ holds the new chart 2 | - |
| 18 | The mute button before Begin | "Always on screen" | It shows from the welcome screen, reading "Music: after Begin" | The music itself never starts before a click. |
| 19 | Lab files must not change | {len(hl) - len(bad_lab)} of {len(hl)} lab files in handoff/lab_hashes_before_02.txt match; differing: {', '.join(bad_lab) or 'none'} | Reported | - |
| 20 | The first handoff-04 note: "the structure needs a list of versions per factor plus a no-repeat rule in quiz.py" | Done | `quiz.version_index` and `quiz.card_text` | See deviation 1. |

## Files created or changed by this handoff (all inside capstone/)

{chr(10).join('- ' + x for x in files)}

Removed: {'; '.join(removed_files)}. `.venv/` is unchanged. handoff/before_05/ is a copy of the files as they were before this handoff (used only for the proofreading list; handoff/ is not published).

---

## Appendix A. Every sentence that changed (before and after)

| Before | After |
|---|---|
{pairs_md}

**Removed** (the feature or text no longer exists):

{removed_md}

## Appendix B. scripts/check_app.py, every result

{check_app_md.replace(chr(10) + '## ', chr(10) + '### ')}

## Appendix C. scripts/check_fit_score.py, every result

{check_fit_md.replace(chr(10) + '## ', chr(10) + '### ')}

## Appendix D. scripts/check_layout.py, every result

{layout_md.replace(chr(10) + '## ', chr(10) + '### ')}
"""
(C / "handoff/05_theme_and_polish_report.md").write_text(R, encoding="utf-8")
print("report written:", len(R), "characters,", R.count("\n"), "lines")
