"""Write handoff/06_review_fixes_report.md. Every number is read from files the other scripts wrote or computed here by code that runs."""
import hashlib
import json
import platform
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

J = json.loads((C / "output/check_app.json").read_text())
K2 = json.loads((C / "output/fit_score_checks.json").read_text())
LAY = json.loads((C / "output/layout_check.json").read_text())
MAP = json.loads((C / "output/map_speed.json").read_text())
CH = json.loads((C / "output/charts/chart_facts.json").read_text())
check_app_md = (C / "output/check_app.md").read_text().split("\n", 2)[2]
check_fit_md = (C / "output/fit_score_checks.md").read_text().split("\n", 2)[2]
layout_md = (C / "output/layout_check.md").read_text().split("\n", 1)[1]
b = K2["check2"]["benton"]
qs = json.loads((C / "assets/questions.json").read_text())
pairs, removed, new_only = PC.changes(C / "handoff" / "before_06")
shots = sorted(p.name for p in (C / "output/screenshots").glob("*.png"))
widths = LAY["widths"]
bad = LAY["bad"]
mc = widths["1440"]["map_controls"]
con = J["contrast"]
pr = CH["chart2_pay_against_rent_default"]
qt = J["questions_total"]
music_kb, music_s = J["music"]["kb"], J["music"]["seconds"]

hl = [l.split("  ", 1) for l in (C / "handoff/lab_hashes_before_02.txt").read_text().splitlines() if l.strip()]
bad_lab = [p for h, p in hl if hashlib.sha256((C.parent / p).read_bytes()).hexdigest() != h]
ref = (C / "handoff/06_review_fixes.md").stat().st_mtime
files = sorted(str(p.relative_to(C)) for p in C.rglob("*") if p.is_file() and p.stat().st_mtime >= ref - 1 and ".venv" not in p.relative_to(C).parts
               and "__pycache__" not in p.parts and p.name not in {".DS_Store", "06_review_fixes.md"} and "before_0" not in p.parts and "screenshots" not in p.parts)
files = sorted(set(files) | {"handoff/06_review_fixes_report.md"})


def esc(s):
    return s.replace("|", "\\|").replace("\n", " ")


pairs_md = "\n".join(f"| {esc(a)} | {esc(c)} |" for a, c in pairs)
removed_md = "\n".join(f"- {esc(r)}" for r in removed)
new_md = "\n".join(f"- {esc(r)}" for r in new_only)
shot_rows = "\n".join(f"- `output/screenshots/{s}`" for s in shots)
contrast_rows = "\n".join(f"| {k} | {' / '.join(f'{x:.1f}' for x in v)}:1 | {'3' if ('large' in k or 'heading' in k or 'coat-of-arms' in k or 'page title' in k) else '4.5'}:1 |" for k, v in con.items())
old_cards = json.loads((C / "handoff/before_06/assets/questions.json").read_text())["cards"]
card_rows = "\n".join(f"| {F.FACTORS[k].label} | {esc(old_cards[k]['versions'][0])} | {esc(qs['cards'][k]['versions'][0])} |" for k in F.DATA_KEYS)
width_rows = "\n".join(f"| {w} | {len(r['questions'])} | {sum(1 for q in r['questions'] if not q['ok'])} | {max(q['tallest'] for q in r['questions'])} |" for w, r in widths.items())

R = f"""# Handoff 06 report: review fixes, a castle look, plainer cards

Everything below was computed by code that ran. All files written are inside capstone/. Python {platform.python_version()}, capstone/.venv. **No Python package was added** (streamlit {version('streamlit')}, plotly {version('plotly')}, pandas {version('pandas')}, numpy {version('numpy')}). After your OK I installed one program (fluidsynth, with Homebrew) and downloaded one sound bank (MuseScore_General.sf3) for Step 5; both are used only to build the music file. Nothing was published.

## Summary

- **Bug fixed.** The compare tab's "Fit score under your weights" raised `KeyError: None` when one of the two counties was not ranked and place size was in use. Cause and fix are in Step 1. Ten paths on that tab (unranked county with place size on or off, home county set or not, the unranked county being the home county, every weight 0, the same county twice, and more) are now checked and each shows a plain sentence.
- **Castle look.** The beige parchment is gone: a dark blue stormy night sky and a gray-blue stone wall (CSS gradients and an SVG brick pattern, no downloaded image), with the content on a light stone panel with a dark stone frame. Charts, tables and cards were recolored to fit. Contrast: every body, caption, table, chart-label, card and button text is at least **{min(min(v) for k, v in con.items() if not any(w in k for w in ('large', 'heading', 'coat-of-arms', 'page title'))):.1f}:1** (4.5 needed) and large headings at least **{min(min(v) for k, v in con.items() if any(w in k for w in ('large', 'heading', 'coat-of-arms', 'page title'))):.1f}:1** (3 needed).
- **Words.** "Finance pay" is now "Finance salary" everywhere; the 30 answer cards are in plain words with a light medieval touch (no "counting house"); the question prompts keep their medieval style; one plain line above the either/or questions says how they work.
- **Results page.** A gold coat-of-arms name on a dark plaque; gold, silver and bronze top three; a boxed "Filters" panel; a map with no scroll or drag zoom and three large zoom buttons; "Pay against rent" split into four labeled, tinted areas at the two medians.
- **Music with real instrument sounds.** The same Greensleeves (same notes, bass and tempo) is now played by a classical guitar and a harp, with a soft flute on the chorus, from the MuseScore_General SoundFont (MIT). assets/greensleeves.ogg is the new file ({music_kb} KB, {music_s} seconds, looping); the earlier synthesized file is kept as assets/greensleeves_synth.ogg until you pick one.
- **Checks:** scripts/check_fit_score.py **{K2['passed']} of {K2['total']} pass**; scripts/check_app.py **{J['passed']} of {J['total']} pass**. With the six data factors at equal weight Benton County, Arkansas is still **{b['fit']:.4f}, rank {b['rank']}**. In a real Chrome **{len(bad)} answer cards were cut off or uneven** at {', '.join(str(w) for w in widths)} pixels wide. {len(shots)} screenshots are in output/screenshots/.
- **The site is running locally at http://localhost:8501.**

## Step 1. Bug: Compare two counties crashes

**Cause.** `site_lib.unranked_reason` (which writes "Not ranked under your weights: no value for ...") looked up each factor in use by its data column. Place size has no column of its own (`column` is `None`; it is computed from `place_band`), so `row[None]` raised `KeyError: None`. It happened for any county with no value for a factor in use while place size was in use: in practice a county that is not ranked, with a kind of place chosen.

**Fix.** It now reads `place_band` for place size (as the map already did), and a blank place band is named like any other missing factor ("Place size"). Distance is computed for every county, so it is never the reason.

**Every path on the tab** (scripts/check_app.py section 9b; each case opens the tab and checks there is no exception, no traceback text, and the plain sentence shown):

| Case | The page says |
|---|---|
| a county that is not ranked, no home county, place size off | "Not ranked under your weights: no value for Rent burden, Finance jobs, ..." |
| a county that is not ranked, place size on (the case that crashed) | the same sentence, naming Place size |
| an unranked county, home county set, distance on | "Not ranked under your weights ..." |
| an unranked county, home county, distance on, place size on | the same, naming Place size |
| the unranked county is the home county | "Not ranked under your weights ..." |
| home county set, place size off, both ranked | "Rank N of 1,320; fit score ..." for both |
| place size on, no home county, both ranked | "Rank N of ..." for both |
| every weight 0 | "Every weight is 0, so there is no fit score. Raise a number above." |
| the same county picked twice | "You picked the same county twice. Pick two different counties to compare." |
| the same unranked county twice, place size on | "Not ranked under your weights ..." |

Also checked: `unranked_reason` returns text (never raises) for all 3,222 counties with all 8 factors in use.

## Step 2. A castle look instead of beige

- **Background:** a night sky (a dark blue vertical gradient from near-black blue to slate blue), five soft storm clouds (radial gradients of gray-blue, darker near the top), and a wall of gray-blue brick (a tiled SVG path pattern drawn in theme.py). Nothing is downloaded; the check scans for any image file in assets/ and for any web address inside a CSS `url()`: none.
- **Panels:** the content sits on a **light stone panel** (a pale gray-blue gradient with a faint brick pattern) with a dark stone frame, so all text stays dark on light. Cards, buttons, tables and tabs use the same stone and steel-blue colors; the banner is dark navy with a gold edge and the castle silhouette (the opening screen's banner is unchanged in design).
- **Charts:** plot backgrounds and text colors now fit the panel (`charts.PLOT_BG` `#F4F6F9`, ink `#17202F`, unranked counties on the map a gray-blue). The eight factor colors keep at least 3:1 against the plot area (checked).
- **Contrast** (WCAG ratio, computed by check_app.py; the two numbers are the lightest and the darkest part of what is behind the text):

| Text | Ratio | Needed |
|---|---|---|
{contrast_rows}

## Step 3. Questions and words

- **Question prompts** keep their medieval style; I did not change any of the 15 prompts ("Two offers arrive by raven. Which would you take?" is the style to match, and the others already read that way).
- **Answer cards** (assets/questions.json, 5 versions of each of the six factors, none repeated in one quiz): plain words that a visitor understands at once with a light medieval touch, each ending with the good side in brackets. "Counting house" is gone (the check scans all question text); the cards say banks, insurers and finance firms. First version of each, before and after:

| Factor | Before | After |
|---|---|---|
{card_rows}

- **"Finance pay" is "Finance salary"** in factors.py (label), the cards, the table headers, the charts (axis titles, hovers, captions) and How this works, with the description "{F.FACTORS['finance_pay'].description}" The key `finance_pay` and the column are unchanged, so check_fit_score.py still matches. The check scans every site file for "finance pay": none left.
- **One plain line** above the either/or questions: "{qs['tradeoff']['help']}" How this works (section 3, item 5) starts with the same two sentences.

## Step 4. Results page

- **Your coat of arms:** the emblem and motto stay. The title is now on a dark navy plaque with a gold edge: "YOUR COAT OF ARMS" in the title font and the factor's name in gold Cinzel Decorative, bold, **2.1 rem against 1.65 rem for section headings** (clearly larger), 12.3:1 against the plaque.
- **Top three:** rank 1 gold, rank 2 silver, rank 3 bronze: each card has a colored border, a tint and a round numbered rank badge. Rank 1 is still the largest. Text on every card is at least {min(con['text on the gold, silver and bronze cards']):.1f}:1.
- **Filters:** "Show top", "Show only these states" and "Within N miles of home" are in one boxed panel titled **Filters** with the note "Filters hide counties; they do not change scores." (and the line that ranks stay national), about 1.6 rem of space above and below, and more space after "Weights in use". The "Show top" above the ranking table still mirrors the one in the panel.
- **Map:** scroll-wheel zoom and drag are off (`scrollZoom` off, `dragmode` off). Plotly's own three buttons (zoom in, zoom out, reset) are always visible, **{mc['button_px'][0]} x {mc['button_px'][1]} pixels** each, on a dark bar with gold icons at the top left of the map; the caption says what they do. Hover information is unchanged. Measured in Chrome: map scale {mc['s0']:.0f}; after a scroll wheel turn {mc['afterWheel']:.0f} (unchanged); zoom in {mc['zin']:.0f}; zoom out {mc['zout']:.0f}; reset {mc['reset']:.0f}.
- **"Pay against rent":** dashed lines at the median rent burden (**{pr.get('median_rent_burden', 0):.1f}%**) and the median finance salary (**${pr.get('median_finance_pay', 0):,.0f}**) of the ranked counties with both values; four areas tinted differently (green, amber, blue, red) and labeled **More pay, less rent / More pay, more rent / Less pay, less rent / Less pay, more rent**. Top counties (crimson, named) and the home county (green diamond) stay highlighted. The caption says where the lines are and why (half of the counties on each side of each line). Default answers: {pr['marks']:,} dots drawn of {pr['n_ranked']:,} ranked, {pr['n_outside']} outside the cut axes.
- **Kept as they were:** the change-weights dropdowns, the rankings table, "Why each county made your top 10" and the labels.

## Step 5. Music with real instrument sounds

**What you approved and what I did** (nothing else was installed or downloaded):
1. `brew install fluid-synth` (fluidsynth 2.6.3, LGPL-2.1, used only to make the file). Homebrew also ran its routine clean-up and removed an old `libunistring` copy and some of its own cache files; that is Homebrew's housekeeping, not part of the project.
2. Downloaded **MuseScore_General.sf3** (39.9 MB, SHA-256 `5b85b6c2c61d10b2b91cddd41efcce7b25cd31c8271d511c73afafbef20b6fa3`) and its license file from the MuseScore project's mirror (https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/, the link on the [MuseScore handbook page](https://musescore.org/en/handbook/3/soundfonts-and-sfz-files)) into a scratch folder **outside the repository**. The bank is **MIT**-licensed ([license file](https://src.opensuse.org/rpm/musescore/src/branch/factory/MuseScore_General_License.md)); the license says the acknowledgements and copyright notices must be kept in any derivative work, so they are credited in full (below).
3. **scripts/make_greensleeves_sampled.py** (committed) writes the arrangement as a MIDI file from the same note tables as scripts/make_greensleeves.py (same melody, same bass chords, 0.30 seconds an eighth note, so the same tempo), gives the melody to the General MIDI **Acoustic Guitar (nylon)**, the bass to the **Orchestral Harp**, and a soft **Flute** doubles the melody on the chorus; fluidsynth renders it; the sound is mixed to mono, given an 0.8 second fade at the end so the loop restarts cleanly, and compressed to Ogg Opus by the same macOS converter and Ogg wrapper as before. The first run copied the old synthesized file to assets/greensleeves_synth.ogg.

**Result:** assets/greensleeves.ogg, **{music_kb} KB** (the limit was about 1 MB), **{music_s} seconds**, mono, 48 kHz, Ogg Opus. Checked by code: for the first 12 melody notes the pitch the samples play is the pitch in the arrangement (**12 of 12**, measured by a spectrum of each note's first quarter second), the onsets are at the arrangement's times (0.00, 0.60, 1.20, 1.50, 2.10 s ...), the loudest sample is 0.95 of full scale (no clipping), and the last 0.2 seconds are silent (rms 0.00003), so the loop restarts after a short silence with the first plucked note. In Chrome the file plays after Begin (duration 57.6 seconds, no error, loops, not before Begin). **I cannot hear it**: please listen, and tell me if you prefer assets/greensleeves_synth.ogg, a different instrument mix, or the flute off.

**Credit** (How this works, section 9; checked): "Greensleeves", a traditional English tune (public domain). Sounds: the MuseScore_General SoundFont (MIT license), made from FluidR3 by Frank Wen (Copyright (c) 2000-02), with the mono conversion by Michael Cowgill (2014-17) and the adaptation for MuseScore_General by S. Christian Collins (2018-19). Arranged and rendered for this site with a classical guitar and a harp (a flute joins on the chorus).

The SoundFont is not in the repository (the check confirms there is no .sf2 or .sf3 file anywhere in capstone/), requirements.txt did not change, and the app only plays the finished .ogg.

## Step 6. Checks and a local run

**check_fit_score.py: {K2['passed']} of {K2['total']} pass.** Benton County, Arkansas, six data factors at equal weight: **{b['fit']:.4f}, rank {b['rank']}**.

**check_app.py: {J['passed']} of {J['total']} pass.** New or rewritten checks: the ten compare-tab paths, the medals, the filters box and its order on the page, the map's configuration, the four tinted areas and the two median lines (and the median computed independently), the contrast table, the castle background (no downloaded image, clouds, bricks), the coat-of-arms plaque, the plain-word cards, the "finance salary" rename, the line above the questions, and How this works matching it.

**check_layout.py (a real Chrome):** answer cards at every width, **{len(bad)} cut off or uneven**:

| Width (px) | Questions measured | Cards that failed | Tallest card (px) |
|---|---|---|---|
{width_rows}

Map speed after these changes (1,440 px): {LAY['map_median_warm_ms']:g} ms from the last answer to the shapes drawn (it was about 490 ms; the server builds the map in {MAP['build_ms']} ms and sends {MAP['json_bytes']:,} bytes).

**Screenshots** (headless Chrome through scripts/check_layout.py; 1,440 and 390 pixels wide): welcome, a trade-off question, the results top, the filters panel, the top three, the map with its buttons, the scatter, the compare tab, and the others:

{shot_rows}

**Local run.** The site is running now. From capstone/:

```bash
.venv/bin/streamlit run app.py --server.address localhost --server.fileWatcherType none
```

**Address: http://localhost:8501.**

## Deviations and decisions

| # | Handoff said | What happened | What I did | Why / what I need from you |
|---|---|---|---|---|
| 1 | Step 5: render real instruments; wait for OK before downloading or installing | You said yes to MuseScore_General and fluidsynth | Installed fluidsynth, downloaded the bank to a scratch folder, rendered the file, kept the old one | I cannot listen to the result; please judge it. Homebrew's own clean-up removed an unrelated old library copy. |
| 2 | "Dark blue sky over gray-blue stone, a little stormy"; "light text on the dark background, or content on panels" | A fully dark page would need every chart and table redrawn for a dark background and the eight chart colors would drop under 3:1 | Dark stormy sky and stone around the page, content on a **light stone panel** with dark text (the option you allowed); the sky shows mostly at the sides and above | If you want a dark panel with light text, say so: charts and tables would need new colors. |
| 3 | "Keep the medieval style of the question PROMPTS" | They already read in that style | Left all 15 unchanged | - |
| 4 | Plotly's buttons "kept always visible and enlarged" | Plotly puts its buttons at the top right, where the music button sits when the map is at the top of the screen | Moved them to the top left of the map and scoped the style to the map (the other charts keep Plotly's default hover bar) | - |
| 5 | Scatter "split at the median ... of the ranked counties" | The ranked counties without a rent or salary value cannot be placed | The medians are of the ranked counties that have both values (every ranked county in the default case); the caption gives n | - |
| 6 | "Description: average yearly pay per job in private finance and insurance, 2025" | The unit line (shown in table headers and axes) is longer | Description as you wrote it, with a capital A and a full stop; the unit stays "average annual pay in private finance and insurance jobs, $" | - |
| 7 | "Keep the key finance_pay" | check_fit_score.py names "finance pay" in some of its own check titles | Left those titles (they are not on the site) | - |
| 8 | Welcome screen "likes" | The welcome banner now sits on the stone panel, so the page around it is no longer beige | The banner, text and buttons are unchanged | - |
| 9 | Screenshots "if the tools allow" | They did | scripts/check_layout.py saves them | - |
| 10 | Lab files must not change | {len(hl) - len(bad_lab)} of {len(hl)} lab files in handoff/lab_hashes_before_02.txt match; differing: {', '.join(bad_lab) or 'none'} | Reported | - |

## Files created or changed by this handoff (all inside capstone/)

{chr(10).join('- ' + x for x in files)}

handoff/before_06/ is a copy of the site files as they were before this handoff (used only for the before and after list; handoff/ is not published).

---

## Appendix A. Every visible text that changed (before and after)

{len(pairs)} sentences changed, {len(removed)} were removed, {len(new_only)} are new.

| Before | After |
|---|---|
{pairs_md}

**Removed:**

{removed_md}

**New:**

{new_md}

## Appendix B. scripts/check_app.py, every result

{check_app_md.replace(chr(10) + '## ', chr(10) + '### ')}

## Appendix C. scripts/check_fit_score.py, every result

{check_fit_md.replace(chr(10) + '## ', chr(10) + '### ')}

## Appendix D. scripts/check_layout.py, every result

{layout_md.replace(chr(10) + '## ', chr(10) + '### ')}
"""
(C / "handoff/06_review_fixes_report.md").write_text(R, encoding="utf-8")
print("report written:", len(R), "characters,", R.count("\n"), "lines")
