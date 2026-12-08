running at 1440 px wide ...
running at 1280 px wide ...
running at 1024 px wide ...
running at 768 px wide ...
running at 390 px wide ...
# layout_check.py results

## Answer cards at every width (a real Chrome, 900 px high)

A card passes when none of its text is cut off (no overflow, no ellipsis, every text box inside the card), the cards of one row have the same height, and the page has no sideways scroll.

| Width (px) | Questions measured | Cards that failed | Tallest card (px) | Sideways scroll on welcome / results / compare / how |
|---|---|---|---|---|
| 1440 | 13 | 0 | 117 | False / False / False / False |
| 1280 | 13 | 0 | 117 | False / False / False / False |
| 1024 | 14 | 0 | 117 | False / False / False / False |
| 768 | 14 | 0 | 171 | False / False / False / False |
| 390 | 14 | 0 | 117 | False / False / False / False |

Question types measured at each width: home, distance, place size, place size matters, and every trade-off question of the run.

**Cards cut off or uneven: 0.**

## The map's buttons (1,440 px wide)

Scale before 1246; after a scroll wheel turn 1246 (unchanged: True); zoom in 2492; zoom out 1246; reset 1246. Buttons: ['Zoom in', 'Zoom out', 'Reset'], each 46 x 22 pixels, always visible: True.

## No text overlaps another element; the map's frame (results screen)

| Width (px) | Text boxes examined | Overlaps on the page | Overlaps among the map's text | Overlaps among the scatter's labels and key | Buttons inside the frame, in the corner | Title fully visible, above the frame | Gap between the #1 card and the map title (px) |
|---|---|---|---|---|---|---|---|
| 1440 | 315 | 0 | 0 | 0 | True | True | 36 |
| 1280 | 315 | 0 | 0 | 0 | True | True | 36 |
| 1024 | 315 | 0 | 0 | 0 | True | True | 36 |
| 768 | 311 | 0 | 0 | 0 | True | True | 36 |
| 390 | 305 | 0 | 0 | 0 | True | True | 36 |

## Handoff 09 checks

| Width (px) | Typing AR / Arkansas finds Arkansas (AR) | Home button disabled look | Show top controls | Rank numbers and overlaps at top 10, 25, 50 | Compare chart text overlaps | Plaque after Skip |
|---|---|---|---|---|---|---|
| 1440 | True | dashed, not-allowed | 1 | 10: 10 numbers, 0 overlaps, 25: 10 numbers, 0 overlaps, 50: 10 numbers, 0 overlaps | 0 | BALANCED |
| 1280 | True | dashed, not-allowed | 1 | 10: 10 numbers, 0 overlaps, 25: 10 numbers, 0 overlaps, 50: 10 numbers, 0 overlaps | 0 | BALANCED |
| 1024 | True | dashed, not-allowed | 1 | 10: 10 numbers, 0 overlaps, 25: 10 numbers, 0 overlaps, 50: 10 numbers, 0 overlaps | 0 | BALANCED |
| 768 | True | dashed, not-allowed | 1 | 10: 10 numbers, 0 overlaps, 25: 10 numbers, 0 overlaps, 50: 10 numbers, 0 overlaps | 0 | BALANCED |
| 390 | True | dashed, not-allowed | 1 | 10: 10 numbers, 0 overlaps, 25: 10 numbers, 0 overlaps, 50: 10 numbers, 0 overlaps | 0 | BALANCED |

## Fonts (loaded by the browser from Google Fonts)

Cinzel True, Cinzel Decorative True, EB Garamond False.

## Map speed (1,440 px wide)

Time from clicking the last answer to the county shapes drawn on the map, five runs in a row: [620, 569, 580, 570, 555] ms; median 570 ms (the first run is cold).

## The mute button is on screen the whole time (every width)

| Width (px) | Welcome screen | Results screen (scrolled down to the map) |
|---|---|---|
| 1440 | [1257, 10, 169, 37], fixed, on top: True | [1322, 10, 104, 37], fixed, on top: True |
| 1280 | [1097, 10, 169, 37], fixed, on top: True | [1162, 10, 104, 37], fixed, on top: True |
| 1024 | [841, 10, 169, 37], fixed, on top: True | [906, 10, 104, 37], fixed, on top: True |
| 768 | [585, 10, 169, 37], fixed, on top: True | [650, 10, 104, 37], fixed, on top: True |
| 390 | [246, 6, 138, 30], fixed, on top: True | [301, 6, 83, 30], fixed, on top: True |

The box is [x, y, width, height] in pixels. The button is `position: fixed` in the app's own page, so it stays in the top right corner while the page scrolls.

## Music (1,440 px wide)

- Before Begin: audio element present = False; button reads 'Music: after Begin'.
- After a real click on Begin: {'paused': False, 'loop': True, 'duration': 57.6065, 'error': None, 'label': 'Music: on'}.
- After pressing the mute button: {'paused': True, 'stored': '1', 'label': 'Music: off'}.
- Two questions later (the page has rerun): {'paused': True, 'label': 'Music: off'}.
- After pressing it again: {'paused': False, 'stored': '0', 'label': 'Music: on'}.
