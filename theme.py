"""The castle look of the site: fonts, a night sky over stone, banner, answer cards, emblems and the music button.

Everything here is original to this site or open: the emblems are SVG files drawn for this site (scripts/make_emblems.py), the
sky, clouds and stone are made of CSS gradients and an SVG brick pattern drawn here (no image is downloaded), and the fonts are three free Google
Fonts under the SIL Open Font License (Cinzel Decorative, Cinzel, EB Garamond). The fonts load in the visitor's browser; if
they cannot load, the page falls back to the browser's own serif font. There is no Streamlit in the helper functions, so
they can be tested; `inject` and `music` at the bottom are the only functions that draw.
"""
from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
EMBLEM_DIR = HERE / "assets" / "emblems"
MUSIC_PATH = HERE / "assets" / "greensleeves.ogg"

# colors (the page, the ink and the muted caption color are checked for contrast in scripts/check_app.py)
INK = "#17202F"
MUTED = "#38455A"
PAGE = "#E3E8EF"               # the light stone of the content panel
PAGE_DARK = "#CBD3DF"          # the darkest part of the panel's gradient
CARD = "#D2D9E4"
STEEL = "#4B5B78"              # borders
CRIMSON = "#8B1E1E"
HEADING = "#5E1616"
BANNER = "#101A33"
SKY_TOP = "#070C1E"
SOLID = "#EAEEF4"              # the solid page inside the stone frame: no brick line is ever behind text
WHITE = "#FFFFFF"
GOLD_LIGHT = "#F1D98A"
FONT_CSS_URL = ("https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700&family=Cinzel:wght@500;600;700"
                "&family=EB+Garamond:ital,wght@0,400;0,500;0,700;1,400&display=swap")
FONTS = {"Cinzel Decorative": "the title", "Cinzel": "headings, tabs and buttons", "EB Garamond": "body text"}


@lru_cache(maxsize=None)
def emblem_uri(name: str) -> str:
    """The SVG file assets/emblems/<name>.svg as a data URI (small, so it can sit in a page without a file server)."""
    raw = (EMBLEM_DIR / f"{name}.svg").read_bytes()
    return "data:image/svg+xml;base64," + base64.b64encode(raw).decode("ascii")


def emblem(name: str, height: int = 40, alt: str = "") -> str:
    """An <img> tag for one emblem. Shields are 4 wide to 5 high; other art is shown at its own shape."""
    shield = name not in ("crossed_swords", "castle")
    width = round(height * 0.8) if shield else height
    return (f'<img class="gor-emblem" src="{emblem_uri(name)}" height="{height}" width="{width}" alt="{html.escape(alt, quote=True)}" '
            f'style="vertical-align:middle">')


def swords_heading(text: str, level: int = 2) -> str:
    """A heading with the crossed swords in front of it."""
    return f'<h{level} class="gor-heading">{emblem("crossed_swords", 44, "crossed swords")} {html.escape(text)}</h{level}>'


def factor_chip(key: str, label: str, height: int = 26) -> str:
    """Emblem and label side by side, small (the line under a trade-off card)."""
    return f'<span class="gor-chip">{emblem(key, height, "")}<span>{html.escape(label)}</span></span>'


def legend_html(items: list) -> str:
    """The legend of the 'why' chart: one entry per factor in use, in one row above the plot.
    items: list of (factor key, label, color). The shield of each emblem is the factor's chart color, so it is also the swatch."""
    parts = [f'<span class="gor-legend-item" title="{html.escape(color)}">{emblem(key, 26, "")}<span>{html.escape(label)}</span></span>' for key, label, color in items]
    return '<div class="gor-legend" role="list" aria-label="Chart legend">' + "".join(parts) + "</div>"


@lru_cache(maxsize=None)
def _castle_bg() -> str:
    return emblem_uri("castle")


def _brick(stroke: str, opacity: float, w: int = 120, h: int = 60) -> str:
    """A tile of brick lines as an SVG data URI (a thin line pattern in one color; made here, no image file)."""
    half = w / 2
    d = (f"M0 .75H{w}M0 {h / 2 + .75}H{w}M{w / 4} .75V{h / 2}M{3 * w / 4} .75V{h / 2}M0 {h / 2}V{h}M{half} {h / 2}V{h}M{w} {h / 2}V{h}")
    return (f"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}'><path d='{d}' fill='none' stroke='%23{stroke}' "
            f"stroke-opacity='{opacity}' stroke-width='1.5'/></svg>")


def css() -> str:
    night_brick = _brick("6B7A99", 0.22)
    stone_brick = _brick("5B6B88", 0.16)
    return f"""
@import url('{FONT_CSS_URL}');
:root {{ --ink:{INK}; --muted:{MUTED}; --card:{CARD}; --crimson:{CRIMSON}; --steel:{STEEL}; }}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMarkdownContainer"], .stMarkdown, label, input, textarea, select {{
  font-family: 'EB Garamond', Georgia, 'Times New Roman', serif; color: var(--ink); font-weight: 500; }}
/* the castle at night: a dark blue sky with stormy clouds (radial gradients) over a wall of gray-blue stone (a brick pattern) */
.stApp {{
  background:
    radial-gradient(ellipse 55% 16% at 18% 6%, rgba(92,104,130,.55), transparent 72%),
    radial-gradient(ellipse 48% 13% at 78% 4%, rgba(70,82,108,.65), transparent 72%),
    radial-gradient(ellipse 40% 10% at 48% 20%, rgba(54,66,92,.55), transparent 72%),
    radial-gradient(ellipse 60% 9% at 8% 34%, rgba(100,112,138,.25), transparent 72%),
    radial-gradient(ellipse 50% 9% at 92% 46%, rgba(100,112,138,.22), transparent 72%),
    url("{night_brick}"),
    linear-gradient(180deg, {SKY_TOP} 0%, #101B38 30%, #1B2A4B 65%, #2A3A5A 100%) fixed;
  background-color: {SKY_TOP}; }}
[data-testid="stHeader"] {{ background: transparent; height: 0; min-height: 0; pointer-events: none; }}
/* a thin strip of night sky at the top is kept for the music button: the page scrolls below it, so the button never covers any content */
[data-testid="stAppViewContainer"] {{ top: 52px !important; height: calc(100% - 52px) !important; }}
[data-testid="stAppViewContainer"] > div, [data-testid="stMain"] {{ height: 100% !important; max-height: 100% !important; }}
[data-testid="stToolbar"], [data-testid="stDecoration"] {{ visibility: hidden; height: 0; }}
/* the content sits on a panel of light stone with a dark stone frame */
.block-container {{ max-width: 1240px; padding: 1.1rem 1.1rem 1.4rem; margin: 1.2rem auto 2rem;
  background: url("{stone_brick}"), linear-gradient(180deg, #D9DFE9 0%, {PAGE_DARK} 100%);
  border: 3px solid #35435F; outline: 2px solid #8796B2; outline-offset: 3px; border-radius: 10px; box-shadow: 0 12px 40px rgba(0,0,0,.65); }}
/* the page itself is a solid light sheet inside the brick frame, so no text ever sits on a brick line */
.block-container > [data-testid="stVerticalBlock"] {{ background: {SOLID}; border: 1px solid #8796B2; border-radius: 6px; padding: .6rem 1.2rem 1.6rem; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"], [data-testid="stSidebarNav"] {{ display: none !important; }}

/* size scale: page title, section headings, sub-headings, body text, captions */
.stApp p, .stApp li {{ font-size: 1.2rem; line-height: 1.45; font-weight: 500; }}
.stApp h1 {{ font-family: 'Cinzel Decorative', 'Cinzel', Georgia, serif; font-size: 2.7rem; line-height: 1.15; letter-spacing: .02em; margin: 0; padding: 0; }}
.stApp h2, .stApp .gor-heading {{ font-family: 'Cinzel', Georgia, serif; font-size: 1.65rem; font-weight: 700; color: {HEADING}; margin: .4rem 0 .3rem; padding: .2rem 0; }}
.stApp h3 {{ font-family: 'Cinzel', Georgia, serif; font-size: 1.3rem; font-weight: 700; color: {HEADING}; }}
.stApp h4 {{ font-family: 'Cinzel', Georgia, serif; font-size: 1.1rem; font-weight: 700; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, .stApp small {{ font-size: .92rem !important; line-height: 1.35; color: var(--muted) !important; font-weight: 500 !important; }}
[data-testid="stVerticalBlock"] {{ gap: .7rem; }}
hr {{ margin: .6rem 0; }}

/* the dark banner strip with the title */
.st-key-banner, .st-key-banner_welcome {{
  background: linear-gradient(180deg, #1D2D50 0%, {BANNER} 100%);
  border-bottom: 5px double #C9A24B; border-radius: 0 0 10px 10px; padding: 1rem 1.6rem .9rem; margin-bottom: .6rem;
  box-shadow: 0 3px 10px rgba(6,10,24,.5); position: relative; overflow: hidden; }}
.st-key-banner::after, .st-key-banner_welcome::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 100%; opacity: .26; pointer-events: none;
  background: url("{_castle_bg()}") right bottom / auto 100% no-repeat; }}
.st-key-banner > *, .st-key-banner_welcome > * {{ position: relative; z-index: 1; }}
.st-key-banner h1, .st-key-banner h1 *, .st-key-banner_welcome h1, .st-key-banner_welcome h1 * {{ color: {GOLD_LIGHT} !important; text-shadow: 0 2px 0 #000; }}
.st-key-banner p, .st-key-banner h2, .st-key-banner h3, .st-key-banner_welcome p, .st-key-banner_welcome h3, .st-key-banner [data-testid="stCaptionContainer"] p {{ color: #EEF2F8 !important; }}
.st-key-banner h3, .st-key-banner_welcome h3 {{ font-family: 'EB Garamond', Georgia, serif; font-weight: 500; font-size: 1.35rem; margin: 0; padding: 0; }}
.st-key-banner button, .st-key-banner_welcome button {{ color: {GOLD_LIGHT}; border-color: #C9A24B; }}
.st-key-banner {{ padding: 1.5rem 1.8rem 1.4rem; }}
.st-key-banner_welcome {{ padding: 2.4rem 1.8rem 2.2rem; }}
.st-key-banner h1, .st-key-banner_welcome h1 {{ font-size: 3.4rem; font-weight: 700; }}

/* cards and panels: a thin double frame of stone */
[data-testid="stVerticalBlockBorderWrapper"], .st-key-panel {{
  border: 1px solid var(--steel) !important; border-radius: 6px !important; background: #F6F8FB !important; box-shadow: inset 0 0 0 3px #FFFFFF, inset 0 0 0 4px rgba(75,91,120,.35); }}

/* the filters box */
.st-key-filters {{ margin: 1.6rem 0 1.6rem; padding: .4rem .9rem .9rem; background: {WHITE} !important; border: 2px solid #35435F !important; }}
.st-key-filters h3 {{ margin: .2rem 0 0; }}
.st-key-filters [data-testid="stSlider"] > label {{ margin-bottom: .7rem; }}
.st-key-filters [data-testid="stSlider"] {{ padding-bottom: 1.1rem; }}

/* buttons */
.stApp button {{ font-family: 'Cinzel', Georgia, serif; font-weight: 700; }}
.stApp button[kind="primary"] {{ background: var(--crimson); border-color: #4A1010; color: #FBF3DD; }}
.stApp button[kind="primary"] p, .stApp button[kind="primary"] div {{ color: #FBF3DD !important; }}
.stApp button[kind="primary"]:hover {{ background: #6B1515; }}
.stApp button[kind="secondary"] {{ background: {CARD}; border: 1px solid var(--steel); color: var(--ink); }}
.stApp button[kind="secondary"]:hover {{ background: #E9EEF5; border-color: var(--crimson); color: var(--crimson); }}

/* answer cards: the text wraps and the card grows; the cards of one row have the same height */
.st-key-answer_cards [data-testid="stHorizontalBlock"] {{ align-items: stretch; }}
.st-key-answer_cards [data-testid="stColumn"] {{ display: flex; flex-direction: column; }}
.st-key-answer_cards [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {{ flex: 1; display: flex; flex-direction: column; gap: .35rem; }}
.st-key-answer_cards [data-testid="stColumn"] [data-testid="stElementContainer"]:has(> .stButton) {{ flex: 1; display: flex; }}
.st-key-answer_cards .stButton {{ flex: 1; display: flex; width: 100%; }}
.st-key-answer_cards .stButton > button {{
  flex: 1; height: auto; min-height: 5.2rem; width: 100%; padding: 1rem 1.1rem; white-space: normal; overflow: visible; text-align: center;
  border: 2px solid #26365A; border-radius: 8px; background: {CARD}; box-shadow: inset 0 0 0 3px #EEF2F8, 0 2px 4px rgba(6,10,24,.3); }}
.st-key-answer_cards .stButton > button:hover {{ background: #F4F7FB; border-color: {CRIMSON}; }}
.st-key-answer_cards .stButton > button:disabled, .st-key-answer_cards .stButton > button:disabled:hover {{
  background: #ECEEF1; border: 2px dashed #8A929F; box-shadow: none; cursor: not-allowed; }}
.st-key-answer_cards .stButton > button:disabled p, .st-key-answer_cards .stButton > button:disabled div {{ color: #6C7480 !important; }}
.st-key-answer_cards .stButton > button p, .st-key-answer_cards .stButton > button div {{
  font-family: 'EB Garamond', Georgia, serif; font-weight: 500; font-size: 1.3rem; line-height: 1.3; white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; word-break: normal; overflow-wrap: anywhere; }}
.gor-chip {{ display: inline-flex; align-items: center; gap: .55rem; font-family: 'Cinzel', Georgia, serif; font-size: 1rem; color: var(--muted); }}
.gor-chipbox {{ text-align: center; }}

/* tabs */
.stApp [data-baseweb="tab-list"] {{ gap: .3rem; border-bottom: 2px solid var(--steel); }}
.stApp [data-baseweb="tab"] {{ font-family: 'Cinzel', Georgia, serif; font-weight: 700; font-size: 1.05rem; color: var(--ink); padding: .5rem 1rem; }}
.stApp [data-baseweb="tab"][aria-selected="true"] {{ color: var(--crimson); }}
.stApp [data-baseweb="tab-highlight"] {{ background-color: var(--crimson); height: 4px; }}

/* the top three counties: gold, silver and bronze */
.gor-top {{ border: 2px solid var(--steel); border-radius: 8px; padding: .8rem 1rem; background: #FFFFFF; height: 100%; box-sizing: border-box; }}
.gor-gap {{ height: 2.2rem; }}
.gor-top .rank {{ display: flex; align-items: center; gap: .55rem; font-family: 'Cinzel', serif; font-weight: 700; color: {INK}; font-size: 1.15rem; }}
.gor-top .badge {{ display: inline-flex; align-items: center; justify-content: center; width: 2rem; height: 2rem; border-radius: 50%; font-size: 1.1rem; color: {INK}; border: 2px solid {INK}; }}
.gor-top .name {{ font-family: 'Cinzel', serif; font-weight: 700; font-size: 1.25rem; line-height: 1.2; margin: .3rem 0 .1rem; }}
.gor-top .score {{ font-size: 1.1rem; }}
.gor-top .why {{ font-size: .92rem; color: var(--muted); margin-top: .3rem; }}
.gor-top .score b {{ font-size: 1.5rem; }}
.gor-top ul {{ list-style: none; margin: .4rem 0 0; padding: 0; }}
.gor-top li {{ display: flex; align-items: center; gap: .5rem; font-size: 1rem; margin: .2rem 0; line-height: 1.2; }}
.gor-top1 {{ background: linear-gradient(180deg, #FFF7D8, #F3DF98); border: 3px solid #B8860B; box-shadow: 0 3px 8px rgba(6,10,24,.3); }}
.gor-top1 .badge {{ background: #E3B62E; width: 2.6rem; height: 2.6rem; font-size: 1.5rem; }}
.gor-top2 {{ background: linear-gradient(180deg, #F8FAFC, #DDE3EB); border: 3px solid #7F8A9C; }}
.gor-top2 .badge {{ background: #C3CAD6; }}
.gor-top3 {{ background: linear-gradient(180deg, #FCEEE0, #EDCFB1); border: 3px solid #A0622D; }}
.gor-top3 .badge {{ background: #D79A62; }}
.gor-top1 .rank {{ font-size: 1.5rem; }}
.gor-top1 .name {{ font-size: 1.75rem; }}
.gor-top1 .score {{ font-size: 1.25rem; }}
.gor-top1 .score b {{ font-size: 2.3rem; }}
.gor-top1 li {{ font-size: 1.15rem; }}

/* the ranking table, condensed */
.gor-tablewrap {{ overflow-x: auto; border: 1px solid var(--steel); border-radius: 6px; background: #F9FAFC; margin-bottom: 1.1rem; }}
table.gor-table {{ border-collapse: collapse; width: 100%; font-size: .98rem; line-height: 1.15; }}
table.gor-table th {{ font-family: 'Cinzel', serif; font-size: .8rem; text-align: left; background: {CARD}; padding: .35rem .5rem; border-bottom: 2px solid var(--steel); vertical-align: bottom; }}
table.gor-table th img {{ vertical-align: middle; margin-right: .3rem; }}
table.gor-table th small {{ display: block; font-family: 'EB Garamond', serif; font-weight: 500; font-size: .72rem; color: var(--muted); }}
table.gor-table td {{ padding: .22rem .5rem; border-bottom: 1px solid rgba(75,91,120,.3); white-space: nowrap; }}
table.gor-table td.num, table.gor-table th.num {{ text-align: right; }}
table.gor-table tr:nth-child(even) td {{ background: rgba(203,211,223,.45); }}

/* the legend of the 'why' chart */
.gor-legend {{ display: flex; flex-wrap: wrap; gap: .4rem 1rem; align-items: center; margin: .2rem 0 .3rem; }}
.gor-legend-item {{ display: inline-flex; align-items: center; gap: .35rem; font-size: .95rem; }}

/* the coat of arms: a small label above a dark plaque that holds the name (gold) and its motto */
.gor-arms {{ text-align: center; margin-bottom: .8rem; }}
.gor-arms .label {{ font-family: 'Cinzel', serif; font-weight: 700; color: var(--muted); font-size: .85rem; letter-spacing: .1em; margin: .35rem 0 .3rem; }}
.gor-arms .plaque {{ display: inline-block; padding: .5rem 1.1rem .6rem; background: {BANNER}; border: 2px solid #C9A24B; border-radius: 6px; box-shadow: 0 2px 6px rgba(6,10,24,.4); }}
.gor-arms .plaque .name {{ font-family: 'Cinzel', serif; font-weight: 600; color: {GOLD_LIGHT}; font-size: 1.9rem; line-height: 1.15; }}
.gor-arms .plaque .motto {{ font-style: italic; font-weight: 500; font-size: 1.15rem; color: #EEF2F8; margin-top: .3rem; }}
.gor-factor {{ display: flex; gap: .6rem; align-items: flex-start; }}
.gor-factor .meta {{ line-height: 1.2; }}
.gor-factor .meta b {{ font-family: 'Cinzel', serif; font-size: 1rem; }}

/* the map sits in a frame; its zoom buttons are Plotly's own, always visible and large, in the top right corner inside the frame */
.st-key-chart_map {{ border: 2px solid #35435F; border-radius: 8px; background: {WHITE}; overflow: hidden; padding: 0; }}
.st-key-chart_map .modebar {{ right: 10px !important; left: auto !important; top: 10px !important; background: {BANNER} !important; border: 2px solid #C9A24B; border-radius: 8px; padding: 2px 4px; opacity: 1 !important; }}
.st-key-chart_map .modebar-group {{ padding: 0 2px !important; }}
.st-key-chart_map .modebar-btn {{ font-size: 30px !important; padding: 4px 8px !important; }}
.st-key-chart_map .modebar-btn svg path {{ fill: {GOLD_LIGHT} !important; }}
.st-key-chart_map .modebar-btn:hover svg path {{ fill: #FFFFFF !important; }}
.gor-maplegend {{ display: flex; flex-wrap: wrap; gap: .45rem 1.6rem; padding: .2rem 1rem 1rem; font-size: 1.2rem; font-weight: 600; color: {INK}; }}
.gor-maplegend .item {{ display: inline-flex; align-items: center; gap: .55rem; }}
.gor-maplegend .sw {{ display: inline-block; width: 1.3rem; height: 1.3rem; border-radius: 3px; flex: none; }}
.gor-maplegend .sw.gray {{ background: #AEB7C4; }}
.gor-maplegend .sw.top {{ background: #D62839; border: 2.5px solid {INK}; }}
.gor-maplegend .sw.home {{ background: #2E6B34; border: 2px solid {INK}; }}
.gor-maplegend .sw.star {{ background: #F2B705; width: 1.5rem; height: 1.5rem; border-radius: 0; clip-path: polygon(50% 0%, 61% 35%, 98% 35%, 68% 57%, 79% 91%, 50% 70%, 21% 91%, 32% 57%, 2% 35%, 39% 35%); }}
.gor-key {{ display: flex; flex-wrap: wrap; gap: .3rem 1.2rem; margin: .1rem 0 .4rem; font-size: 1rem; }}
.gor-key span.item {{ display: inline-flex; align-items: center; gap: .4rem; }}
.gor-key .num {{ display: inline-flex; align-items: center; justify-content: center; min-width: 1.5rem; height: 1.5rem; padding: 0 .2rem; border-radius: 50%; background: #D62839; color: #FFFFFF; font-weight: 700; font-size: .85rem; font-family: 'Cinzel', serif; }}

/* the mute button and the hidden audio */
.st-key-music {{ position: absolute !important; width: 0; height: 0; overflow: hidden; opacity: 0; pointer-events: none; }}
#gor-mute {{ position: fixed; top: 10px; right: 14px; z-index: 1000000; font-family: 'Cinzel', Georgia, serif; font-weight: 700; font-size: .85rem; cursor: pointer;
  background: {BANNER}; color: {GOLD_LIGHT}; border: 2px solid #C9A24B; border-radius: 999px; padding: .35rem .9rem; box-shadow: 0 2px 6px rgba(0,0,0,.5); }}
#gor-mute:hover {{ background: #2B3F6B; }}

@media (max-width: 640px) {{
  .stApp h1 {{ font-size: 1.9rem; }}
  .st-key-banner h1, .st-key-banner_welcome h1 {{ font-size: 2.2rem; }}
  .stApp h2, .stApp .gor-heading {{ font-size: 1.35rem; }}
  .block-container {{ padding: .6rem .5rem .8rem; margin: .6rem .4rem 1rem; }}
  .block-container > [data-testid="stVerticalBlock"] {{ padding: .5rem .7rem 1.2rem; }}
  .st-key-answer_cards .stButton > button p {{ font-size: 1.15rem; }}
  .gor-top1 .name {{ font-size: 1.45rem; }}
  .gor-arms .plaque .name {{ font-size: 1.6rem; }}
  #gor-mute {{ top: 6px; right: 6px; font-size: .72rem; padding: .25rem .6rem; }}
  [data-testid="stAppViewContainer"] {{ top: 42px !important; height: calc(100% - 42px) !important; }}
}}
"""


# ------------------------------------------------------------------ music (browser side)
MUSIC_JS = """
(function () {
  var doc = document;      // the app's own page: on Streamlit Cloud the app runs inside an iframe, and its CSS and its audio element are in that page, not in the outer one
  var win = window;
  var KEY = 'gor_muted';
  var btn = doc.getElementById('gor-mute');
  if (!btn) {
    btn = doc.createElement('button');
    btn.id = 'gor-mute'; btn.type = 'button';
    doc.body.appendChild(btn);
  }
  function audio() { return doc.querySelector('.st-key-music audio'); }
  function muted() { try { return win.sessionStorage.getItem(KEY) === '1'; } catch (e) { return false; } }
  function paint() {
    var a = audio();
    var m = muted();
    btn.textContent = m ? 'Music: off' : (a ? 'Music: on' : 'Music: after Begin');
    btn.setAttribute('aria-pressed', m ? 'true' : 'false');
    btn.setAttribute('aria-label', m ? 'Turn the music on' : 'Turn the music off');
    if (a) { a.loop = true; if (m) { a.pause(); } else if (a.paused) { var p = a.play(); if (p && p.catch) { p.catch(function () {}); } } }
  }
  btn.onclick = function () { try { win.sessionStorage.setItem(KEY, muted() ? '0' : '1'); } catch (e) {} paint(); };
  paint();
  var tries = 0, t = setInterval(function () { paint(); if (++tries > 40) { clearInterval(t); } }, 250);   // the audio element can appear a moment after the click
  if (!win.__gorFirstClick) {
    win.__gorFirstClick = true;
    doc.addEventListener('click', function () { paint(); }, true);                                       // a browser that blocked autoplay starts it at the next click
  }
})();
"""


def inject() -> None:
    """Draw the CSS of the whole site. Call once per run, first."""
    import streamlit as st
    st.markdown(f"<style>{css()}</style>", unsafe_allow_html=True)


def music(on: bool) -> None:
    """The mute button (always on screen) and, once the visitor has clicked Begin, the looping music. It never starts by itself:
    `on` is False until the Begin button (or the skip button) has been clicked."""
    import streamlit as st
    if on:
        with st.container(key="music"):
            st.audio(str(MUSIC_PATH), format="audio/ogg", loop=True, autoplay=True)
    st.html(f"<script>{MUSIC_JS}</script>", unsafe_allow_javascript=True)
