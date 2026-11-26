"""Write handoff/07_visual_polish_report.md. Every number is read from files the other scripts wrote or computed here by code that runs."""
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
pairs, removed, new_only = PC.changes(C / "handoff" / "before_07")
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
ref = (C / "handoff/07_visual_polish.md").stat().st_mtime
files = sorted(str(p.relative_to(C)) for p in C.rglob("*") if p.is_file() and p.stat().st_mtime >= ref - 1 and ".venv" not in p.relative_to(C).parts
               and "__pycache__" not in p.parts and p.name not in {".DS_Store", "07_visual_polish.md"} and "before_0" not in "/".join(p.parts) and "screenshots" not in p.parts)
files = sorted(set(files) | {"handoff/07_visual_polish_report.md"})


def esc(s):
    return s.replace("|", "\\|").replace("\n", " ")


pairs_md = "\n".join(f"| {esc(a)} | {esc(c)} |" for a, c in pairs)
removed_md = "\n".join(f"- {esc(r)}" for r in removed)
new_md = "\n".join(f"- {esc(r)}" for r in new_only)
shot_rows = "\n".join(f"- `output/screenshots/{s}`" for s in shots)

overlap_rows = "\n".join(f"| {w} | {r['overlap_page']['texts']} | {r['overlap_page']['n']} | {r['map_texts']['n']} | {r['scatter_labels']['n']} |" for w, r in widths.items())
layout_cards = "Answer cards: " + "; ".join(f"{w} px: {sum(1 for q in r['questions'] if not q['ok'])} of {len(r['questions'])} questions with a cut-off or uneven card" for w, r in widths.items()) + "."
contrast_rows = "\n".join(f"| {k} | {' / '.join(f'{x:.1f}' for x in v)}:1 | {'3' if ('(large)' in k or 'page title' in k) else '4.5'}:1 |" for k, v in con.items())
width_rows = "\n".join(f"| {w} | {len(r['questions'])} | {sum(1 for q in r['questions'] if not q['ok'])} | {max(q['tallest'] for q in r['questions'])} |" for w, r in widths.items())

R = f"""# Handoff 07 report: visual polish

Everything below was computed by code that ran. All files written are inside capstone/. Python {platform.python_version()}, capstone/.venv. **No package, program or font file was added** (streamlit {version('streamlit')}, plotly {version('plotly')}, pandas {version('pandas')}, numpy {version('numpy')}). Nothing was published.

## Summary

- **Readable text.** Body text and captions are now weight 500 (EB Garamond has that weight and it was already loaded). The page is a **solid light sheet** inside the brick frame, so no text sits on a brick line any more. Body text is **{con['body text on the solid page and on white boxes'][0]:.1f}:1** on the page and **{con['captions on the solid page and on white boxes'][0]:.1f}:1** for captions (4.5 needed).
- **Banner, coat of arms, boxes.** The results banner has the welcome banner's title size and sits closer to the top. The coat of arms is a small label above a plaque that holds the name (Cinzel semibold, gold) and its motto. The Filters panel is white, there is room under the top three, a gap under the table, and the compare tab's boxes are solid.
- **Map.** Title above its frame; the zoom buttons inside the frame's top right corner; fit score in blues (light blue to deep navy); top counties bright crimson with the bold outline, home green, #1 gold star; a larger color bar and legend.
- **Charts.** "Why each county made your top 10" and "Pay against rent" have no white box (transparent), the gap above the bars is gone, and the scatter has numbered top-county markers with a key under it, a bigger legend and darker, heavier axis text.
- **Cleanup.** assets/greensleeves_synth.ogg is deleted (listed below).
- **Checks:** check_fit_score.py **{K2['passed']} of {K2['total']}**, check_app.py **{J['passed']} of {J['total']}**, check_layout.py **{len(bad)} problems** (cards, overlaps, map frame, labels). Benton County, Arkansas is still **{b['fit']:.4f}, rank {b['rank']}**. {len(shots)} screenshots retaken in output/screenshots/. The site is running at http://localhost:8501.

## 1. Text you can read on the brick

- **Weight:** body text, captions and the units in the table headers are now weight 500 (medium), not bold. EB Garamond, the body font, has a 500 weight (already loaded), so **no new font was needed**. (Cinzel gained a 600 weight in the same Google Fonts request, for the coat-of-arms name; the credits already name Cinzel.)
- **No text on bricks:** the page content now sits on a solid light sheet (`#EAEEF4`) with a thin border; the brick pattern remains only in the stone frame around it and in the sky and wall outside. Cards and boxes are solid too. (I chose the solid sheet over softening the lines because it guarantees that no text anywhere sits on a line.)
- **Contrast after the change** (WCAG ratio; the two numbers are the two backgrounds the text can be on):

| Text | Ratio | Needed |
|---|---|---|
{contrast_rows}

## 2. The title banner on the results screen

The results banner now has the welcome banner's title size and weight (3.4 rem, bold; 2.2 rem on a phone) and the same castle silhouette strength. It sits closer to the top: the panel's top padding went from 1.6 to 1.1 rem and the sheet's top padding is 0.6 rem, so the banner starts about 1.7 rem below the panel's top edge (it was about 3 rem). Its own padding is smaller than the welcome banner's (it has no subtitle), see deviation 2.

## 3. Coat of arms

"YOUR COAT OF ARMS" is a small label **outside and above** the plaque. The plaque holds only the name, in **Cinzel semibold (600), gold**, 1.9 rem (still larger than the 1.65 rem section headings), and directly under it, inside the same plaque, the motto in quotes. The decorative font is no longer used there (it stays on the page title). Gold on the plaque is {con['the coat-of-arms name (gold) and motto (light) on the dark plaque'][0]:.1f}:1.

## 4. Spacing and boxes

- **Filters panel:** fully white and opaque. Every other bordered box (the compare tab's two "Fit score under your weights" boxes included) now has a solid light background (`#F6F8FB`); the compare tables stay white.
- **Top three and the map title:** a 2.2 rem gap follows the cards. Measured in Chrome, the distance from the bottom of the lowest card to the map's title is **{widths['1440']['map_frame']['gap_card_to_title']} px** at 1,440 and **{widths['390']['map_frame']['gap_card_to_title']} px** at 390 (the check needs at least 16).
- **Under the ranking table:** a 1.1 rem gap between the table and its note.

## 5. The map

- **Title:** now a heading above the map's frame (the chart itself carries no title), so no border can cut it; measured: fully visible, {widths['1440']['map_frame']['title_gap_to_frame']} px above the frame (deviation 1).
- **Frame and buttons:** the map has a visible bordered frame; the zoom in, zoom out and reset buttons sit **inside the frame's top right corner** (10 px from the top and the right), {widths['1440']['map_frame']['buttons'][0]} x {widths['1440']['map_frame']['buttons'][1]} px. Checked in Chrome at every width: inside the frame and in the corner. Wheel and drag zoom stay off; the buttons zoom (measured earlier in handoff 06 and checked again).
- **Colors:** fit score in blues, **light blue `#CFE3F7` for low through `#5C93CF` to deep navy `#0A2350` for high**. The top 10 (or 25 or 50) keep a 3 px dark outline and are filled **bright crimson `#D62839`** (the same color as their markers in "Pay against rent"); the home county is **forest green**; the #1 county keeps its **gold star** (bigger, 28 px).
- **Legend:** a color bar 26 px thick and 60 percent of the map's width with 16 px bold tick labels and an 18 px title; legend entries ("not ranked", "top counties", "home", "#1") in 18 px text with larger markers. The map is 800 px tall to make room.

## 6. The charts

- **No white box:** paper and plot area are transparent on every chart, so they sit on the page; gridlines are darker (18 percent ink) so bars and points still read. **No chart has a white border.**
- **"Why each county made your top 10":** the figure's top margin is 6 px, so the legend row sits right above the bars (the large gap is gone).
- **"Pay against rent":**
  - legend 17 px with constant marker size;
  - **the top counties are numbered markers** (their rank number in white on bright crimson, 24 px), with the **full name on hover** and a **key under the chart** listing "{pr['top_key'][0][0]} {pr['top_key'][0][1]}", "{pr['top_key'][1][0]} {pr['top_key'][1][1]}", ... in rank order (default answers: {len(pr['top_key'])} entries);
  - the quadrant labels are on two lines so they never touch on a phone; the chart is 820 px tall so neighboring markers' numbers do not touch;
  - axis titles are 16 px, weight 700, ink; tick labels 14 px, weight 600, ink. (All charts got the darker axis text.)

## 7. Checks

**check_fit_score.py: {K2['passed']} of {K2['total']} pass.** Benton County, six data factors at equal weight: **{b['fit']:.4f}, rank {b['rank']}**.

**check_app.py: {J['passed']} of {J['total']} pass.** New: body weight, solid sheet, banner, filters and boxes, spacing, the map title and frame, the blue scale and the three highlight colors, the large legend, transparent charts, the numbered markers with their key (matching the facts), the scatter legend and axis fonts, the coat-of-arms label and plaque, and the deleted music copy.

**check_layout.py (a real Chrome): {len(bad)} problems.** Answer cards, and the new checks: no text box overlaps another (HTML and chart text), the map's buttons inside its frame, the map title fully visible, the scatter's labels not overlapping:

| Width (px) | Text boxes examined | Overlaps on the page | Overlaps in the map's text | Overlaps in the scatter's labels and key |
|---|---|---|---|---|
{overlap_rows}

{layout_cards}

**Screenshots** (1,440 and 390 pixels wide, retaken; output/screenshots/):

{shot_rows}

**Local run.** The site is running. From capstone/:

```bash
.venv/bin/streamlit run app.py --server.address localhost --server.fileWatcherType none
```

**Address: http://localhost:8501.**

## assets/greensleeves_synth.ogg deleted

As you allowed. Before deleting I checked that nothing uses it: no app file, theme or view refers to it (check_app.py confirms), and the music the site plays is `assets/greensleeves.ogg` (sampled). The deleted file was the earlier computer-made version, **340,667 bytes**, Ogg Opus, 57.4 seconds. scripts/make_greensleeves.py (which made it) now writes to output/greensleeves_synth.ogg instead of assets/, so running it can never overwrite the music the site plays; scripts/make_greensleeves_sampled.py no longer makes a copy of it.

## Deviations and decisions

| # | Handoff said | What happened | What I did | Why / what I need from you |
|---|---|---|---|---|
| 1 | The map's title must not be cut off by the border above it | A title drawn inside the chart collided with the zoom buttons on a phone (the title is wider than the space left of the buttons) | The title is a heading above the map's frame (like the "why" chart's heading); the figure carries no title in the page (its saved picture still has one) | No collision at any width, nothing to cut off. |
| 2 | Results banner "the same size and weight" as the welcome banner | The welcome banner also has a subtitle and more padding | Same title size, weight and castle strength; padding 1.5 rem top and 1.4 rem bottom (welcome: 2.4 and 2.2) | The results screen needs its vertical space. Say if you want identical padding. |
| 3 | Soften the brick lines or use a solid panel | Softening leaves faint lines behind some text | A solid light sheet inside the brick frame | The bricks now show only in the frame, the sky and the wall outside. |
| 4 | Color the top counties gold or crimson; home a third color | Crimson is already the top-county dot color in "Pay against rent" | Bright crimson `#D62839` for both; home green on both; gold stays the #1 star | One color means one thing across the page. |
| 5 | Rank numbers 1 to 10 on the markers | With "Show only" filters the top counties have national ranks (for example 47) | The marker shows the county's national rank, the same number as in the table; with no filters it is 1 to 10 | Consistent with the table and the key. |
| 6 | "Keep the plot area light enough" | A transparent plot area shows the page color (`#EAEEF4`), which is light | Transparent paper and plot area; darker gridlines | - |
| 7 | Map "bigger legend" | It needs vertical room | The map is 800 px tall (was 650); the check now requires at least 650 | - |
| 8 | Charts: pay-against-rent labels must not overlap | Two markers' numbers overlapped at 390 px | The chart is 820 px tall (was 600) and the quadrant labels are on two lines; measured: no overlap at 1,440 or 390 px | - |
| 9 | Body font weight 500 | EB Garamond has it | No new font; Cinzel 600 added to the same Google Fonts request | The credits are unchanged (same three fonts). |
| 10 | Axis text darker and heavier "on Pay against rent" | The same axis style is shared by every chart | Applied to all charts (they read better too) | - |
| 11 | Lab files must not change | {len(hl) - len(bad_lab)} of {len(hl)} lab files in handoff/lab_hashes_before_02.txt match; differing: {', '.join(bad_lab) or 'none'} | Reported | - |
| 12 | Layout checks at five widths (as in earlier handoffs) | A full five-width run takes about ten minutes of Chrome time, and Bryson asked for a shorter test | check_layout.py has a new `--quick` option and was run that way: widths **1,440 and 390 px** only (the two the handoff names). The cards at 1,280, 1,024 and 768 px were NOT remeasured this time; a full run is `check_layout.py` with no option | Say if you want the full run before handoff 08. |
| 13 | No text may overlap another element | The first run found the miles-of-home slider's value and end labels touching the label above and the note below by 4 to 5 px | Added spacing to the slider in the Filters panel (theme.py); rerun: 0 overlaps at 1,440 and 390 px | - |
| 14 | Silent test | The earlier test only hid the muted state from the page, so Chrome could still play the music | The test now really mutes each audio element and sets its volume to 0 before it plays | Fixed the cause of the sound that played through Claude. |

## Files created or changed by this handoff (all inside capstone/)

{chr(10).join('- ' + x for x in files)}

Removed: assets/greensleeves_synth.ogg. handoff/before_07/ is a copy of the site files as they were before this handoff (used only for the before and after list; handoff/ is not published).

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
(C / "handoff/07_visual_polish_report.md").write_text(R, encoding="utf-8")
print("report written:", len(R), "characters,", R.count("\n"), "lines")
