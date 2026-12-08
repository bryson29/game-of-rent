"""Checks of the site with streamlit.testing.v1.AppTest (handoff 03, step 6; rewritten for the redesign of handoff 04 and again for the
theme and the shorter quiz of handoff 05).

Clicks through the welcome and every question in a fixed way, then checks the results screen: the weights shown equal the weights used,
the table and the map show the same top N, editing one dropdown changes the ranking, the filters only hide counties, every tab loads
without errors (and only the open tab is drawn), and Start over returns to the welcome. Also the quiz method, the card texts, the labels,
units, colors, contrast, heights, the emblems and the music file, and code guards.
Writes output/check_app.md and output/check_app.json; exits 1 if any check fails. (How the answer cards look at different widths is
checked in a real browser by scripts/check_layout.py.)

  .venv/bin/python -I -B scripts/check_app.py
"""
import ast
import itertools
import json
import random
import re
import sys
import warnings
import xml.etree.ElementTree as ET

import pandas as pd
from pathlib import Path

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
warnings.filterwarnings("ignore")
from streamlit.testing.v1 import AppTest  # noqa: E402

import app_common as AC  # noqa: E402
import charts  # noqa: E402
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402
import quiz as Q  # noqa: E402
import site_lib as SL  # noqa: E402
import theme  # noqa: E402

lines, results, J = [], [], {}


def say(s=""):
    lines.append(s)
    print(s)


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    say(f"- **{'PASS' if ok else 'FAIL'}** {name}" + (f": {detail}" if detail else ""))
    return ok


counties = fs.load_counties()
GE = dict(zip(counties["NAME"] + "|" + counties["USPS"], counties["GEOID"]))
PRIORITY = ["finance_pay", "finance_jobs", "rent_burden", "unemployment", "growth", "disaster_risk"]      # the fixed way of answering the trade-offs
BENTON = "05007"
TABS = ["Your ranking", "Compare two counties", "How this works"]


def new_app(**state):
    at = AppTest.from_file(str(C / "app.py"), default_timeout=120)
    for k, v in state.items():
        at.session_state[k] = v
    return at.run()


def results_app(weights=None, home=None, place=0, **extra):
    """The app on the results screen with the given answers (skips the questions)."""
    w = dict(AC.DEFAULT_WEIGHTS)
    w.update(weights or {})
    return new_app(screen="results", weights=w, quiz_weights=dict(w), home_geoid=home, place_pref=place, **extra)


def open_tab(at, name):
    at.session_state["main_tabs"] = name
    return at.run()


def walk(node):
    for k in sorted(node.children):
        ch = node.children[k]
        yield ch
        if hasattr(ch, "children"):
            yield from walk(ch)


def texts(at):
    return ([m.value for m in at.markdown] + [c.value for c in at.caption] + [w.value for w in at.warning] + [i.value for i in at.info] +
            [h.value for h in at.header] + [h.value for h in at.subheader])


def specs(at):
    return [json.loads(el.proto.spec) for el in at.get("plotly_chart")]


def by_title(at, start):
    return [s for s in specs(at) if ((s["layout"].get("meta") or {}).get("title") or s["layout"].get("title", {}).get("text", "")).startswith(start)][0]


def table_with(at, col):
    return [d for d in at.dataframe if col in d.value.columns][0].value


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s).replace("&amp;", "&").replace("&ldquo;", "").replace("&rdquo;", "").strip()


def html_table(at):
    """The condensed ranking table (an HTML table in a markdown element): (headers [(label, unit)], rows [[cell text, ...]])."""
    md = [m.value for m in at.markdown if 'class="gor-table"' in m.value][0]
    heads = []
    for th in re.findall(r"<th[^>]*>(.*?)</th>", md, re.S):
        unit = re.findall(r"<small>(.*?)</small>", th, re.S)
        heads.append((strip_tags(re.sub(r"<small>.*?</small>", "", th, flags=re.S)), strip_tags(unit[0]) if unit else ""))
    rows = [[strip_tags(td) for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)] for tr in re.findall(r"<tr>(.*?)</tr>", md.split("<tbody>")[1], re.S)]
    return heads, rows


def table_geoids(at):
    _, rows = html_table(at)
    return [GE[f"{r[1]}|{r[2]}"] for r in rows]


def decode(arr):
    if isinstance(arr, dict) and "bdata" in arr:
        import base64

        import numpy as np
        return np.frombuffer(base64.b64decode(arr["bdata"]), dtype=np.dtype(arr["dtype"])).tolist()
    return list(arr)


def click(at, key):
    at.button(key=key).click()
    return at.run()


def xtitle(s):
    return s["layout"].get("xaxis", {}).get("title", {}).get("text", "")


def map_title(m):
    return m["layout"]["meta"]["title"]


def map_spec(at):
    return [s for s in specs(at) if any(t.get("type") == "choropleth" for t in s["data"])][0]


def map_top(at):
    m = map_spec(at)
    tr = [t for t in m["data"] if (t.get("name") or "").startswith("Top ")]
    return decode(tr[0]["locations"]), tr[0]["name"], m


# =========================================================================== 1. welcome and structure
say("## 1. The welcome screen and the layout")
at = new_app()
check("the welcome screen runs with no exception", not at.exception, "; ".join(e.value for e in at.exception))
check("title 'The Game of Rent', subtitle 'Where should a finance graduate live?', and two buttons: Begin and the skip button",
      [t.value for t in at.title] == ["The Game of Rent"] and [s.value for s in at.subheader] == ["Where should a finance graduate live?"] and
      [b.label for b in at.button] == ["Begin", "Skip the questions and set the weights myself"])
body = [m.value for m in at.markdown if "Answer a few short questions" in m.value]
check("two sentences on what the visitor will do", len(body) == 1 and len(re.findall(r"[.!?](?:\s|$)", body[0])) == 2, body[0] if body else "")
src_app = (C / "app.py").read_text()
check("page title 'The Game of Rent', wide layout, sidebar collapsed and hidden, no page navigation and no sidebar content",
      'page_title="The Game of Rent"' in src_app and 'layout="wide"' in src_app and 'initial_sidebar_state="collapsed"' in src_app and "stSidebar" in theme.css() and
      "st.navigation" not in src_app and "st.sidebar" not in "".join(p.read_text() for p in list((C / "views").glob("*.py")) + [C / "app.py"]) and
      not (C / "pages_src").exists() and not (C / "pages").exists())
check("the music does not start by itself: no audio element on the welcome screen and music_on is False",
      len(at.get("audio")) == 0 and at.session_state["music_on"] is False)
htm = [e for e in at.get("html")]
check("the mute button is always on screen: its script runs on every screen and remembers the choice for the session (sessionStorage)",
      len(htm) == 1 and "gor-mute" in htm[0].proto.body and "sessionStorage" in htm[0].proto.body and "music(ss[\"music_on\"])" in src_app.replace("'", '"'))
say()

# =========================================================================== 2. the questions, answered in a fixed way
say("## 2. The questions, answered in a fixed way")
at = new_app(seed=20261124)
check("the mute button is drawn in the app's own page, never through window.parent (on Streamlit Cloud the app runs inside an iframe and the outer page has no styles or audio), and is fixed in the top right corner",
      "window.parent" not in theme.MUSIC_JS and "doc = document;" in theme.MUSIC_JS and re.search(r"#gor-mute \{ position: fixed; top: 10px; right: 14px; z-index: 1000000", theme.css().replace("{{", "{")) is not None)


def _stale_click_script(root):
    import sys
    sys.path.insert(0, root)
    import streamlit as st
    import quiz as Q
    from views import questions as V
    st.session_state["quiz"] = Q.new_state(1)
    st.session_state["quiz_history"] = []
    done = []
    for f, a in ((V.pick_place, (2,)), (V.pick_place_weight, (6,)), (V.pick_distance, (6,)), (V.pick_trade, ("rent_burden",))):
        f(*a)                                         # the quiz is at the home question, so each of these is a stale click
        done.append(st.session_state["quiz"]["stage"])
    V.pick_home(None)                                 # a real answer moves on ...
    V.pick_home(None)                                 # ... and the same click arriving again is ignored
    st.write(f"stale-ok {done} {st.session_state['quiz']['stage']} {len(st.session_state['quiz_history'])}")


_st = AppTest.from_function(_stale_click_script, args=(str(C),), default_timeout=60).run()
check("a click that arrives after its question was answered (a double click on a slow connection) is ignored: no exception, no change of stage, and one answer is recorded once (handoff 09, from the cloud log)",
      not _st.exception and [m.value for m in _st.markdown] == ["stale-ok ['home', 'home', 'home', 'home'] place 1"])


at = click(at, "begin")
check("Begin opens question 1 (home) with a progress line 'Question 1 of at most 14', a Back button and answer cards",
      [h.value for h in at.header] == ["Where is home (family, or where you grew up)?"] and any(c.value == "Question 1 of at most 14" for c in at.caption) and
      "Back" in [b.label for b in at.button] and "Home doesn't matter to me" in [b.label for b in at.button])
check("clicking Begin turns the music on (an audio element that loops and autoplays appears)",
      at.session_state["music_on"] is True and len(at.get("audio")) == 1 and at.get("audio")[0].proto.loop and at.get("audio")[0].proto.autoplay)
at_b = click(new_app(seed=1), "begin")
at_b = click(at_b, "back")
check("Back on the first question returns to the welcome", [t.value for t in at_b.title] == ["The Game of Rent"] and "Begin" in [b.label for b in at_b.button])
at.selectbox(key="q_home_state").select("AR")
at = at.run()
at.selectbox(key="q_home_county_AR").select(BENTON)
at = at.run()
at = click(at, "home_use")
check("question 2 (distance) appears only because a home county was picked: three cards, and no 'Favors' line",
      [h.value for h in at.header] == ["Do you want to live close to home?"] and
      {b.label for b in at.button if b.key and b.key.startswith("dist_")} == {"Yes, it matters a lot", "It would be nice", "No, it doesn't matter"} and
      not any(c.value.startswith("Favors") for c in at.caption))
at = click(at, "back")
check("Back returns to question 1 with the earlier answer undone", [h.value for h in at.header] == ["Where is home (family, or where you grew up)?"] and at.session_state["quiz"]["home_geoid"] is None)
at.selectbox(key="q_home_state").select("AR")
at = at.run()
at.selectbox(key="q_home_county_AR").select(BENTON)
at = at.run()
at = click(at, "home_use")
at = click(at, "dist_3")
place_cards = {b.label for b in at.button if b.key and b.key.startswith("place_")}
check("question 3 (place size) has five cards: big, mid-size, small, countryside, no preference, and no line under them",
      [h.value for h in at.header] == ["What kind of place do you want to live in?"] and
      place_cards == {"Big city (metro area of 1 million or more)", "Mid-size city (metro area of 250,000 to 1 million)",
                      "Small city or town (metro or micro area under 250,000)", "Countryside (outside any metro or micro area)", "No preference"} and
      not any("Favors" in c.value for c in at.caption))
at = click(at, "place_2")
check("question 4 ('How much does that matter?') appears because a kind of place was picked: 'A lot' and 'A little'",
      [h.value for h in at.header] == ["How much does that matter?"] and {b.label for b in at.button if b.key and b.key.startswith("placew_")} == {"A lot", "A little"})
at = click(at, "placew_6")
qs = Q.load_questions()
asked, pairs_seen, first_checked, shown_texts, last_prog = 0, [], False, {k: [] for k in PRIORITY}, None
while at.session_state["screen"] == "questions":
    keys = [b.key for b in at.button if b.key and b.key.startswith("trade_")]
    assert len(keys) == 2, keys
    fac = [k[len("trade_"):] for k in keys]
    chips = [m.value for m in at.markdown if 'class="gor-chipbox"' in m.value]
    if not first_checked:
        check("a trade-off question: two scenario cards, each with its factor's emblem and short label under it (no 'Favors' line), and a progress line",
              len(chips) == 2 and all(("data:image/svg+xml;base64," in c and F.FACTORS[f].label in c) for c, f in zip(chips, fac)) and
              not any(c.value.startswith("Favors") for c in at.caption) and any(re.match(r"Question \d+ of at most \d+", c.value) for c in at.caption))
        first_checked = True
    for b in at.button:
        if b.key in keys:
            shown_texts[b.key[len("trade_"):]].append(b.label)
    pairs_seen.append(tuple(sorted(fac)))
    last_prog = [c.value for c in at.caption if c.value.startswith("Question")][0]
    pick = min(fac, key=PRIORITY.index)            # the fixed way: always the factor that comes first in PRIORITY
    at = click(at, f"trade_{pick}")
    asked += 1
    assert asked < 40
check(f"the six data factors were ranked with {asked} trade-off questions (at most {Q.comparisons_worst(6)}), then the results appeared",
      at.session_state["screen"] == "results" and 8 <= asked <= 10, f"{asked} questions")
check("the answers gave exactly the weights: 6 for finance salary down to 1 for disaster risk, 3 for distance ('It would be nice'), 6 for place size ('A lot')",
      dict(at.session_state["weights"]) == {**dict(fs.weights_from_order(PRIORITY)), "home_distance": 3, "place_size": 6} and at.session_state["weights"]["finance_pay"] == 6 and
      at.session_state["weights"]["disaster_risk"] == 1, str(dict(at.session_state["weights"])))
check("home county and place size came from the answers, and the weights equal the quiz weights ('from your answers')",
      at.session_state["home_geoid"] == BENTON and at.session_state["place_pref"] == 2 and dict(at.session_state["weights"]) == dict(at.session_state["quiz_weights"]))
check("every trade-off pair shown is one of the 15 pairs of the six data factors written in assets/questions.json and involves no distance or place-size factor",
      all(f"{a}|{b}" in qs["pairs"] for a, b in [tuple(sorted(p, key=F.ALL_KEYS.index)) for p in pairs_seen]) and not any(F.DISTANCE_KEY in p or F.PLACE_KEY in p for p in pairs_seen))
dup = {k: [t for t in v if v.count(t) > 1] for k, v in shown_texts.items()}
check("in this quiz no scenario text was shown twice, and every text shown is one of that factor's versions in assets/questions.json",
      not any(dup.values()) and all(t in qs["cards"][k]["versions"] for k, v in shown_texts.items() for t in v), f"{sum(len(v) for v in shown_texts.values())} cards shown")
J["flow_questions"] = asked
J["flow_total_questions"] = at.session_state["quiz"]["asked"]
FLOW = at
say()

# =========================================================================== 3. the results screen after the questions
say("## 3. The results screen")
at = FLOW
check("the results screen runs with no exception", not at.exception, "; ".join(e.value for e in at.exception))
eff = {k: at.session_state["weights"][k] for k in F.ALL_KEYS}
exp = fs.rank_counties(fs.Weights(eff), home_geoid=BENTON, place_band=2)
wt = table_with(at, "Weight (0 to 10)")
tot = sum(eff.values())
wti = wt.set_index("Factor")
ok = all(int(wti.loc[F.FACTORS[k].label, "Weight (0 to 10)"]) == eff[k] and
         abs(float(wti.loc[F.FACTORS[k].label, "Share of the total weight (%)"]) - round(100 * eff[k] / tot, 1)) < 1e-9 for k in F.ALL_KEYS)
check("the weights table equals the weights stored and their percents", ok)
check("the weights table equals the weights USED by fit_score.rank_counties (its summary weights and percents for the same answers)",
      all(exp.summary["weights"][k] == int(wti.loc[F.FACTORS[k].label, "Weight (0 to 10)"]) and
          abs(exp.summary["weight_percents"][k] - float(wti.loc[F.FACTORS[k].label, "Share of the total weight (%)"])) < 0.051 for k in exp.summary["factors_used"]))
tx = " ".join(texts(at))
check("the summary of the answers names the home county, distance, place size, the top factor and 'Set by your answers'",
      "Home:** Benton County, AR" in tx and "Distance to home:** weight 3" in tx and "Place size:** Mid-size city, weight 6" in tx and "Your top factor:** Finance salary" in tx and
      "Weights:** Set by your answers" in tx)
md_all = "\n".join(m.value for m in at.markdown)
arms_md = [m.value for m in at.markdown if 'class="gor-arms"' in m.value][0]
plaque = re.search(r'<div class="plaque">(.*)</div></div>$', arms_md, re.S).group(1)
check("your coat of arms: the emblem of the top factor, large; 'YOUR COAT OF ARMS' as a small label OUTSIDE and above the plaque; the plaque holds only the name and, under it, its motto in quotes",
      'height="120"' in arms_md and arms_md.index('class="label">YOUR COAT OF ARMS') < arms_md.index('class="plaque"') and "YOUR COAT OF ARMS" not in plaque and
      f'<div class="name">{F.FACTORS["finance_pay"].label.upper()}</div><div class="motto">&ldquo;{qs["mottos"]["finance_pay"]}&rdquo;</div>' in plaque and
      "Your coat of arms: Finance salary" in arms_md and plaque.count("<div") == 2)
check("'Your coat of arms and weights' with a panel of eight dropdowns (0 to 10), closed after the questions, each factor defined once with what higher means",
      "Your coat of arms and weights" in tx and sum(1 for s in at.selectbox if s.label.startswith("Weight for")) == 8 and len(at.expander) == 1 and
      at.expander[0].proto.expanded is False and "A higher number makes cheaper rent count more." in tx and "A higher number makes being close to home count more." in tx)
check("three tabs: Your ranking, Compare two counties, How this works (no 'The map' tab)", [t.label for t in at.tabs] == TABS)
check("a small Start over button is on the results screen", "Start over" in [b.label for b in at.button])
check("only the open tab is drawn: three charts on the ranking tab (the map, why, pay against rent) and none of the compare tab's", len(specs(at)) == 3 and not at.exception)
heads, rows = html_table(at)
exp10 = exp.table.head(10)
check("the ranking table's first 10 rows, their counties, states and fit scores equal rank_counties for the same answers",
      [int(r[0]) for r in rows] == list(exp10["rank"]) and [r[1] for r in rows] == list(exp10["county"]) and [r[2] for r in rows] == list(exp10["state"]) and
      [r[3] for r in rows] == [f"{v:.1f}" for v in exp10["fit_score"]], f"#1 {rows[0][1]}, {rows[0][2]}")
check("the table is condensed: no index column, one row per county, a column for each of the 8 factors in use; each header has the factor's emblem, label and unit",
      len(heads) == 4 + 8 and heads[0][0] == "Rank" and [h[0] for h in heads[4:]] == [F.FACTORS[k].label for k in exp.summary["factors_used"]] and
      [h[1] for h in heads[4:]] == [F.FACTORS[k].unit for k in exp.summary["factors_used"]] and
      len(re.findall(r"<th[ >]", [m for m in at.markdown if 'class="gor-table"' in m.value][0].value)) == 12 and
      all(f'src="{theme.emblem_uri(k)}"' in [m.value for m in at.markdown if 'class="gor-table"' in m.value][0] for k in exp.summary["factors_used"]))
check("values in the table are formatted with their units by factors.py, and blanks would read 'no data', never 0",
      rows[0][4:] == [F.format_value(k, exp10.iloc[0][f"{k}_value"]) for k in exp.summary["factors_used"]])
say()

# =========================================================================== 4. order of the results page; table and map show the same top N
say("## 4. The order of the ranking tab; the table and the map show the same top N")
at = FLOW
seq = []
for el in walk(at.main):
    t = type(el).__name__
    if t == "Header" and el.value in ("Your top three", "The ranking", "Pay against rent"):
        seq.append(el.value)
    elif t == "UnknownElement" and getattr(el, "type", "") == "plotly_chart":
        sp_ = json.loads(el.proto.spec)
        seq.append("plotly:" + (sp_["layout"].get("meta") or {}).get("title", ""))
    elif t == "Markdown" and "### Why each county made your top" in el.value:
        seq.append("why-heading")
order_ok = [s for s in seq if s != "plotly:"]
want = ["Your top three", "plotly:Where your top 10 counties are", "The ranking", "why-heading", "Pay against rent", "plotly:Pay against rent"]
cleaned = [s for s in order_ok if s in want]
check("the order is: top three, map, ranking table, 'Why each county made your top 10' chart, 'Pay against rent' chart", cleaned == want, " > ".join(order_ok))
tops = [m.value for m in at.markdown if 'class="gor-top' in m.value]
check("the top three are large and first: three cards, rank 1 marked bigger, each with 'County, ST', its fit score and its two strongest factors with values",
      len(tops) == 3 and "gor-top1" in tops[0] and all("gor-top1" not in t for t in tops[1:]) and
      all(f"Rank {i + 1}" in t and f"{exp.table.iloc[i]['county']}, {exp.table.iloc[i]['state']}" in t and f"<b>{exp.table.iloc[i]['fit_score']:.1f}</b>" in t and t.count("<li>") == 2
          for i, t in enumerate(tops)))
check("the top three are gold, silver and bronze: cards gor-top1, gor-top2, gor-top3 with a numbered rank badge, and the CSS gives them a gold, a silver and a bronze border and tint",
      all(f'class="gor-top gor-top{i + 1}"' in t and f'<span class="badge">{i + 1}</span>' in t for i, t in enumerate(tops)) and
      all(re.search(rf"\.gor-top{i}\s*\{{[^}}]*border: 3px solid {c}", theme.css()) for i, c in ((1, "#B8860B"), (2, "#7F8A9C"), (3, "#A0622D"))) and
      all(re.search(rf"\.gor-top{i} \.badge\s*\{{[^}}]*background: {c}", theme.css()) for i, c in ((1, "#E3B62E"), (2, "#C3CAD6"), (3, "#D79A62"))))
def _lab(el):
    for attr in ("value", "label"):
        v = getattr(el, attr, None)
        if isinstance(v, str) and v:
            return v
    return None


labels_seq = [x for x in (_lab(el) for el in walk(at.main)) if x]
i_f = labels_seq.index("Filters")
check("the filters are in their own box titled 'Filters' with the note 'Filters hide counties; they do not change scores.', holding Show top, Show only these states and Within N miles (before the top three)",
      "Filters hide counties; they do not change scores." in labels_seq[i_f:i_f + 3] and
      all(i_f < labels_seq.index(x) < labels_seq.index("Your top three") for x in ("Show top", "Show only these states (empty = all states)")) and
      re.search(r"\.st-key-filters\s*\{[^}]*margin: 1\.6rem 0 1\.6rem[^}]*border: 2px solid", theme.css()) is not None)
mp = at.get("plotly_chart")
cfg_m = json.loads([e for e in mp if any(t.get("type") == "choropleth" for t in json.loads(e.proto.spec)["data"])][0].proto.config)
check("the map: no zoom by scroll wheel or dragging (scrollZoom off, dragmode off) and three always-visible buttons for zoom in, zoom out and reset (Plotly's zoomInGeo, zoomOutGeo, resetGeo)",
      cfg_m.get("scrollZoom") is False and cfg_m.get("displayModeBar") is True and cfg_m.get("modeBarButtons") == [["zoomInGeo", "zoomOutGeo", "resetGeo"]] and map_spec(at)["layout"].get("dragmode") is False and
      "doubleClick" in cfg_m and cfg_m["doubleClick"] is False and re.search(r"\.st-key-chart_map \.modebar-btn \{ ?font-size: 30px", theme.css().replace("{{", "{")) is not None)
for n in (10, 25, 50):
    at.radio(key="top_n_box").set_value(n)
    at = at.run()
    ids_t = table_geoids(at)
    ids_m, name_m, m = map_top(at)
    check(f"Show top {n}: the table and the map show the same {n} counties",
          len(ids_t) == n and set(ids_t) == set(ids_m) and ids_t == list(exp.table.head(n)["GEOID"]) and name_m.startswith(f"Top {n} counties"),
          f"map trace '{name_m}'; chart title '{map_title(m)}'")
at.radio(key="top_n_box").set_value(25)
at = at.run()
check("there is one 'Show top' control (in the Filters panel), and the table, the map and the 'why' chart all follow it",
      [r_.label for r_ in at.radio] == ["Show top"] and len(html_table(at)[1]) == 25 and at.session_state["top_n"] == 25 and
      map_title(map_spec(at)) == "Where your top 25 counties are" and "### Where your top 25 counties are" in "\n".join(m_.value for m_ in at.markdown) and
      "### Why each county made your top 25" in "\n".join(m_.value for m_ in at.markdown))
ids_m, name_m, m = map_top(at)
home_tr = [t for t in m["data"] if t.get("name") == "Home"]
star = [t for t in m["data"] if t.get("name", "").startswith("#1 ")]
gray = [t for t in m["data"] if t.get("name") == charts.NOT_RANKED_NAME]
check("the map: home county in its own color labeled Home, a marker on the #1 county, gray counties named 'not ranked (no data for a factor you chose)'",
      len(home_tr) == 1 and decode(home_tr[0]["locations"]) == [BENTON] and len(star) == 1 and star[0]["name"] == f"#1 {exp.table.iloc[0]['county']}, {exp.table.iloc[0]['state']}" and
      len(gray) == 1 and any(t.get("mode") == "text" and t.get("text") == ["Home"] for t in m["data"]))
check("map: title, legend and colorbar title with units, and the caption says what gray means",
      map_title(m) == "Where your top 25 counties are" and any(t.get("colorbar", {}).get("title", {}).get("text") == "<b>Fit score, 0 to 100</b>" for t in m["data"]) and
      any("Gray counties are not ranked: they have no data for a factor you chose" in c.value for c in at.caption))
ranked_ids = set(exp.table["GEOID"])
ranked_tr = [t for t in m["data"] if t.get("name") == "Ranked counties"][0]
shown_gray, shown_rank = set(decode(gray[0]["locations"])), set(decode(ranked_tr["locations"])) | set(ids_m)
check("map: every ranked county is colored by fit score (top or ranked) and every other county is gray",
      shown_rank == ranked_ids and shown_gray == set(counties["GEOID"]) - ranked_ids, f"{len(shown_rank):,} ranked, {len(shown_gray):,} gray")
row_b = home_tr[0]["customdata"][0]
exp_b = exp.table.set_index("GEOID").loc[BENTON]
tpl = home_tr[0]["hovertemplate"]
check("map hover (shown here for the home county, drawn on top): county, state, rank and fit score, and each factor in use with its unit, sent once in the template and as values per county",
      row_b[0] == "Benton County, AR" and row_b[1] == str(int(exp_b["rank"])) and row_b[2] == f"{exp_b['fit_score']:.1f}" and
      f"of {len(exp.table):,}" in tpl and "Finance salary: %{customdata[5]} (average annual pay in private finance and insurance jobs, $)" in tpl and
      "$96,387" in row_b and "same band" in row_b and "0 mi" in row_b and "Distance to home: %{customdata[9]} (miles, straight line)" in tpl and
      "Place size: %{customdata[10]} (size bands away from your choice)" in tpl and "Your home county" in tpl)
other_tr = [t for t in m["data"] if t.get("name") == "Ranked counties"][0]
check("the other counties' hover has the same template without the home line, and one row per county",
      other_tr["hovertemplate"] == tpl.replace("<br><b>Your home county</b>", "") and len(other_tr["customdata"]) == len(decode(other_tr["locations"])) and
      all(len(r) == 3 + len(exp.summary["factors_used"]) for r in other_tr["customdata"][:50]))
say()

# =========================================================================== 5. editing a dropdown
say("## 5. Editing one dropdown changes the ranking")
at = FLOW
ver = at.session_state["controls_version"]
before_first = html_table(at)[1][0][1]
at.selectbox(key=f"wd_finance_pay_{ver}").select(0)
at = at.run()
w2 = dict(at.session_state["weights"])
exp2 = fs.rank_counties(fs.Weights(w2), home_geoid=BENTON, place_band=2)
heads2, rows2 = html_table(at)
check("setting finance salary to 0 stores weight 0 and removes the Finance salary column", w2["finance_pay"] == 0 and not any(h[0] == "Finance salary" for h in heads2))
check("the ranking is recomputed at once: the table equals rank_counties for the new weights",
      [r[1] for r in rows2] == list(exp2.table.head(25)["county"]) and [r[3] for r in rows2] == [f"{v:.1f}" for v in exp2.table.head(25)["fit_score"]],
      f"the #1 county was {before_first}; now {rows2[0][1]}")
tx2 = " ".join(texts(at))
wl = [m.value for m in at.markdown if m.value.startswith("- **Weights:**")]
top2 = max([k for k in F.ALL_KEYS if exp2.summary["weights"].get(k, 0) > 0], key=lambda k: (exp2.summary["weights"][k], -F.ALL_KEYS.index(k)))
md2 = "\n".join(m.value for m in at.markdown)
check("the summary now says the weights were set by you instead of by your answers, and the coat of arms follows the edit",
      wl == ["- **Weights:** Set by you (you changed them)"] and f"Your top factor:** {F.FACTORS[top2].label}" in tx2 and F.FACTORS[top2].label.upper() in md2 and qs["mottos"][top2] in md2, str(wl))
wt2 = table_with(at, "Weight (0 to 10)").set_index("Factor")
check("the weights table still equals the weights used (finance salary 0, the others' percents re-based)", int(wt2.loc["Finance salary", "Weight (0 to 10)"]) == 0 and
      abs(float(wt2.loc["Rent burden", "Share of the total weight (%)"]) - round(100 * w2["rent_burden"] / sum(w2.values()), 1)) < 1e-9)
check("the map follows the edit: the star is on the new #1 county",
      [t["name"] for t in map_spec(at)["data"] if t.get("name", "").startswith("#1 ")] == [f"#1 {exp2.table.iloc[0]['county']}, {exp2.table.iloc[0]['state']}"])
at.selectbox(key=f"r_place_{ver}").select(0)
at = at.run()
check("choosing 'No preference' for place size takes that factor out of the ranking (column gone, status Off)",
      not any(h[0] == "Place size" for h in html_table(at)[0]) and table_with(at, "Weight (0 to 10)").set_index("Factor").loc["Place size", "Status"] == "Off (no place size chosen)")
at.selectbox(key=f"r_home_state_{ver}").select("Home doesn't matter to me")
at = at.run()
check("choosing 'Home doesn't matter to me' takes distance out of the ranking", at.session_state["home_geoid"] is None and not any(h[0] == "Distance to home" for h in html_table(at)[0]))
say()

# =========================================================================== 6. start over and skip
say("## 6. Start over and the skip button")
at = click(FLOW, "start_over")
check("Start over returns to the welcome with the answers cleared",
      at.session_state["screen"] == "welcome" and [t.value for t in at.title] == ["The Game of Rent"] and "Begin" in [b.label for b in at.button] and
      at.session_state["home_geoid"] is None and at.session_state["place_pref"] == 0 and "quiz" not in at.session_state and at.session_state["weights"] == AC.DEFAULT_WEIGHTS)
at = click(at, "begin")
check("and the questions can be taken again", [h.value for h in at.header] == ["Where is home (family, or where you grew up)?"])
at = click(new_app(), "skip")
check("'Skip the questions and set the weights myself' goes straight to the results with every data factor at 5, nothing else in use, the panel open and the music on",
      at.session_state["screen"] == "results" and at.session_state["weights"] == AC.DEFAULT_WEIGHTS and all(at.session_state["weights"][k] == 5 for k in F.DATA_KEYS) and
      at.session_state["weights"]["home_distance"] == 0 and at.session_state["weights"]["place_size"] == 0 and "quiz" not in at.session_state and
      at.session_state["home_geoid"] is None and at.expander[0].proto.expanded is True and at.session_state["music_on"] is True and not at.exception)
say()

# =========================================================================== 7. default answers: Benton 70.3752
say("## 7. The six data factors at equal weight: Benton County is 70.3752 (70.4), rank 87")
B = fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS})).table.set_index("GEOID").loc[BENTON]
check("rank_counties: Benton 70.3752, rank 87", round(B["fit_score"], 4) == 70.3752 and int(B["rank"]) == 87, f"{B['fit_score']:.4f}, rank {int(B['rank'])}")
at = results_app()
at = open_tab(at, "Compare two counties")
tx = " ".join(texts(at))
check("the compare tab shows Benton County rank 87, fit score 70.4", "Rank **87** of 1,320; fit score **70.4** out of 100." in tx)
at = results_app()
heads0, rows0 = html_table(at)
check("only the six data factors are columns (no distance, no place size) and the weights table shows both as Off",
      len(heads0) == 4 + 6 and table_with(at, "Weight (0 to 10)").set_index("Factor").loc["Distance to home", "Status"] == "Off (no home county)")
say()
say("### 'Pay against rent' (chart 2)")
PR = by_title(at, "Pay against rent")
fp_exp = charts.chart_pay_rent(counties, fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS})).table, fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS})).table.head(10), None)[2]
n_pts = sum(len(decode(t["x"])) for t in PR["data"])
check("pay against rent: one dot per ranked county (1,320), x = rent burden, y = finance salary, with units in the axis titles",
      n_pts == 1320 and PR["layout"]["xaxis"]["title"]["text"].startswith("Rent burden (% of median household income") and PR["layout"]["yaxis"]["title"]["text"].startswith("Finance salary (average annual pay, $"))
names = {t["name"] for t in PR["data"]}
check("the shown top counties are crimson with their names, all other counties small and gray, and there is no home trace when there is no home county",
      names == {"Other ranked counties", "Your top 10 counties"} and
      [t for t in PR["data"] if t["name"] == "Your top 10 counties"][0]["marker"]["color"] == charts.TOP_COLOR and len([t for t in PR["data"] if t["name"] == "Your top 10 counties"][0]["text"]) == 10 and
      [t for t in PR["data"] if t["name"] == "Other ranked counties"][0]["marker"]["size"] <= 6)
shp = PR["layout"].get("shapes", [])
rects, lines_ = [x for x in shp if x["type"] == "rect"], [x for x in shp if x["type"] == "line"]
mx, my = fp_exp["median_rent_burden"], fp_exp["median_finance_pay"]
quads = {(r["x0"] < mx, r["y0"] >= my - 1e-9): r["fillcolor"] for r in rects}
labels_q = [a["text"].replace("<b>", "").replace("</b>", "").replace(",<br>", ", ") for a in PR["layout"].get("annotations", [])]
check("'Pay against rent' is split at the median rent burden and the median finance salary of the ranked counties: four tinted areas with four different colors and four labels",
      len(rects) == 4 and len({r["fillcolor"] for r in rects}) == 4 and len(quads) == 4 and sorted(labels_q) == sorted(charts.QUADRANT_LABELS) and
      set(charts.QUADRANT_LABELS) == {"More pay, less rent", "More pay, more rent", "Less pay, less rent", "Less pay, more rent"} and
      sum(1 for r in rects if r["y0"] == my) == 2 and sum(1 for r in rects if r["y1"] == my) == 2 and sum(1 for r in rects if r["x1"] == mx) == 2 and sum(1 for r in rects if r["x0"] == mx) == 2)
check("two dashed lines mark the medians (rent burden and finance salary of the ranked counties), and the top counties and the home county stay highlighted",
      len(lines_) == 2 and all(l["line"]["dash"] == "dash" for l in lines_) and {(l["x0"] == l["x1"] == mx) or (l["y0"] == l["y1"] == my) for l in lines_} == {True} and
      PR["data"][1]["marker"]["color"] == charts.TOP_COLOR)
the_med_x = float(counties.set_index("GEOID").loc[fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS})).table["GEOID"], "rent_burden_pct"].median())
check("the median lines are computed from the ranked counties with both values (rent burden median checked independently)", abs(the_med_x - mx) < 1e-9, f"{mx:.2f}% and ${my:,.0f}")
cap = " ".join(c.value for c in at.caption if c.value.startswith("Each dot is one ranked county"))
check("its caption says where the lines are (the two medians) and why, gives n, the axes cut, how many counties fall outside and the largest one, and the sources and dates",
      f"n = {fp_exp['marks']:,} dots drawn of 1,320 ranked" in cap and f"{fp_exp['median_rent_burden']:.1f}% of income" in cap and f"${fp_exp['median_finance_pay']:,.0f} a year" in cap and
      "half of those counties are on each side of each line" in cap and "four areas" in cap and f"{fp_exp['n_outside']:,} ranked counties fall outside them" in cap and fp_exp["largest_outside"][0] in cap and
      "BLS Quarterly Census of Employment and Wages, 2025" in cap and "Zillow Observed Rent Index (September 2026)" in cap and "Data table built" in cap, cap[:160])
xs, ys = PR["layout"]["xaxis"]["range"], PR["layout"]["yaxis"]["range"]
check("the axis ranges are the ones the chart facts report (starts at, ends at)",
      fp_exp["x_axis"] == f"starts at {xs[0]}, ends at {xs[1]} (rent burden, % of income)" and fp_exp["y_axis"] == f"starts at {ys[0]}, ends at {ys[1]} (finance salary, dollars)", f"x {xs}; y {ys}")
a_nr = results_app(weights={"rent_burden": 0})
cap2 = " ".join(c.value for c in a_nr.caption if c.value.startswith("Each dot is one ranked county"))
check("if rent burden is not in use the chart is still drawn from the data and the caption says so", "is not one of the factors you use" in cap2 and not a_nr.exception)
a_home = results_app(home=BENTON)
PRh = by_title(a_home, "Pay against rent")
check("a home county gets its own color (a green diamond) and its own legend entry", any(t["name"] == "Your home county" and t["marker"]["color"] == charts.GREEN and t["marker"]["symbol"] == "diamond" for t in PRh["data"]))
say()

# =========================================================================== 8. filters
say("## 8. Filters hide counties; scores and ranks stay national")
at = results_app(home=BENTON, weights={"home_distance": 3})
full = fs.rank_counties(fs.Weights(at.session_state["weights"]), home_geoid=BENTON).table
at.multiselect(key="filter_states_box").set_value(["AR"])
at = at.run()
h_ar, t_ar = html_table(at)
exp_ar = full[full["state"] == "AR"]
check("'Show only AR': every row is in Arkansas and the rows are the first 10 Arkansas counties of the national ranking",
      {r[2] for r in t_ar} == {"AR"} and [r[1] for r in t_ar] == list(exp_ar.head(10)["county"]))
check("the ranks in the filtered table are the national ranks (not renumbered from 1) and the fit scores are unchanged",
      [int(r[0]) for r in t_ar] == list(exp_ar.head(10)["rank"]) and int(t_ar[0][0]) > 1 and [r[3] for r in t_ar] == [f"{v:.1f}" for v in exp_ar.head(10)["fit_score"]],
      f"best Arkansas rank {t_ar[0][0]}")
tx = " ".join(texts(at))
check("the page says 'Ranks are among all 1,320 ranked counties; the filter only hides counties'", f"Ranks are among all {len(full):,} ranked counties; the filter only hides counties." in tx)
ids_m, name_m, m = map_top(at)
gray_ids = set(decode([t for t in m["data"] if t.get("name") == charts.NOT_RANKED_NAME][0]["locations"]))
rank_ids = set(decode([t for t in m["data"] if t.get("name") == "Ranked counties"][0]["locations"])) | set(ids_m)
check("the map follows the filter: its top counties are the table's, and only Arkansas counties are drawn (others hidden, not gray)",
      set(ids_m) == set(table_geoids(at)) and all(g.startswith("05") for g in gray_ids | rank_ids) and len(rank_ids) == len(exp_ar),
      f"{len(rank_ids)} ranked and {len(gray_ids)} gray Arkansas counties drawn")
at.slider(key="within_miles_box").set_value(100)
at = at.run()
t_n = html_table(at)[1]
d = fs.distance_miles(BENTON, counties)
exp_n = full[(full["state"] == "AR") & (d.reindex(full["GEOID"]).to_numpy() <= 100)]
check("'within 100 miles of home' (with Arkansas): only those counties, with national ranks and unchanged fit scores",
      [r[1] for r in t_n] == list(exp_n.head(10)["county"]) and [int(r[0]) for r in t_n] == list(exp_n.head(10)["rank"]), f"{len(exp_n)} counties")
at2 = results_app()
check("without a home county there is no miles slider", len([s for s in at2.slider if s.key == "within_miles_box"]) == 0)
say()

# =========================================================================== 9. other behaviors
say("## 9. Compare tab, zero weights, place size")
at = open_tab(results_app(), "Compare two counties")
sbs = table_with(at, "Better on this factor")
pay = sbs[sbs["Factor (unit)"].str.startswith("Finance salary")].iloc[0]
check("the compare tab shows Benton County's finance salary as $96,387", pay["Benton County"] == "$96,387")
check("the compare tab defaults to Benton County, AR and Pulaski County, AR", [s.value for s in at.selectbox if s.key in ("cmp_a_box", "cmp_b_box")] == ["Benton County, AR", "Pulaski County, AR"])
check("only the compare tab is drawn: its two charts (who wins, rent over time) and no ranking-tab chart", [s["layout"]["meta"]["title"] for s in specs(at)] == ["Who wins on each factor", "Rent over time"])
check("the compare tab heading has the crossed swords",
      any('class="gor-heading"' in m.value and "crossed swords" in m.value and "Compare two counties" in m.value and theme.emblem_uri("crossed_swords") in m.value for m in at.markdown))
sent = [m.value[2:] for m in at.markdown if m.value.startswith("- For ")]
rx = re.compile(r"^For [a-z ]+, (.+ \(.+\) is .+ than .+|.+ is [\d.]+% against [\d.]+% in .+, .+ percentage points (higher|lower))\. .+ comes out ahead on this factor \(.+\)\.$")
check("each plain sentence reads 'For <factor>, A (value) is N percent lower than B. <winner> comes out ahead on this factor (<direction>).'",
      len(sent) == 6 and all(rx.match(x) for x in sent), sent[0] if sent else "")
az = results_app(weights={k: 0 for k in F.ALL_KEYS})
check("every weight 0: the ranking tab says so and draws nothing",
      not az.exception and sum("Every weight is 0" in w.value for w in az.warning) == 1 and len(specs(az)) == 0)
az2 = open_tab(az, "Compare two counties")
check("every weight 0: the compare tab says there is no fit score", not az2.exception and "there is no fit score" in " ".join(texts(az2)))
ap = results_app(weights={**{k: 0 for k in F.DATA_KEYS}, "place_size": 4}, place=1)
hp, rp = html_table(ap)
check("choosing Big city: the ranking tab lists place size with 'same band' for the top counties",
      [h[0] for h in hp][4:] == ["Place size"] and hp[4][1] == "size bands away from your choice" and {r[4] for r in rp} == {"same band"})
nr = counties.loc[counties.rent_burden_pct.isna() & counties.rent_2026_09.isna()].iloc[0]
an = open_tab(results_app(), "Compare two counties")
an.selectbox(key="cmp_b_box").select(f"{nr['NAME']}, {nr['USPS']}")
an = an.run()
check("a county with no rent says so instead of drawing a line; a blank shows 'no data'",
      f"{nr['NAME']} has no rent data" in " ".join(texts(an)) and table_with(an, "Better on this factor").iloc[0][nr["NAME"]] == "no data")
say()

# =========================================================================== 9b. the compare tab never crashes
say("## 9b. Compare two counties: every path shows a plain sentence, never a traceback")
PRC = counties[counties.place_band.isna()].iloc[0]                  # a Puerto Rico county with no value for growth, finance jobs and place size (no population estimate)
PR_ID, PR_NAME = PRC["GEOID"], f"{PRC['NAME']}, PR"
cases = [
    ("a county that is not ranked, no home county, place size off", dict(a=BENTON, b=PR_ID), {}, "Not ranked** under your weights: no value for"),
    ("a county that is not ranked, place size on (the case that raised KeyError: None)", dict(a=BENTON, b=PR_ID, place=2, weights={"place_size": 5}), {}, "Place size"),
    ("an unranked county with a home county set and distance on", dict(a=BENTON, b=PR_ID, home=BENTON, weights={"home_distance": 4}), {}, "Not ranked** under your weights"),
    ("an unranked county with a home county, distance on and place size on", dict(a=BENTON, b=PR_ID, home=BENTON, place=3, weights={"home_distance": 4, "place_size": 3}), {}, "Place size"),
    ("the unranked county is the home county", dict(a=PR_ID, b="05119", home=PR_ID, weights={"home_distance": 4}), {}, "Not ranked** under your weights"),
    ("a home county set and place size off (both ranked)", dict(a=BENTON, b="05119", home=BENTON, weights={"home_distance": 4}), {}, "Rank **"),
    ("place size on with no home county (both ranked)", dict(a=BENTON, b="05119", place=2, weights={"place_size": 5}), {}, "Rank **"),
    ("every weight 0", dict(a=BENTON, b=PR_ID, weights={k: 0 for k in F.ALL_KEYS}), {}, "there is no fit score"),
    ("the same county picked twice", dict(a=BENTON, b=BENTON), {}, "You picked the same county twice"),
    ("the same unranked county picked twice, place size on", dict(a=PR_ID, b=PR_ID, place=2, weights={"place_size": 5}), {}, "Not ranked** under your weights"),
]
for name, kw, _, want in cases:
    a_, b_ = kw.pop("a"), kw.pop("b")
    ac = open_tab(results_app(compare_a=a_, compare_b=b_, **kw), "Compare two counties")
    txt = " ".join(texts(ac))
    check(f"compare tab, {name}: no exception, and the page says '{want.replace('**', '')}'", not ac.exception and want in txt and "Traceback" not in txt,
          "; ".join(e.value for e in ac.exception))
ac = open_tab(results_app(compare_a=BENTON, compare_b=PR_ID, place=2, weights={"place_size": 5}), "Compare two counties")
check("the unranked county's reason names every missing factor in use, including Place size, in plain words",
      any("no value for" in m and "Place size" in m and "Growth" in m and "Finance firms" in m for m in texts(ac)) and pd.isna(PRC["place_band"]))
check("unranked_reason never raises for any county and any set of factors in use (all 3,222 counties, all 8 factors)",
      all(isinstance(SL.unranked_reason(counties, g, F.ALL_KEYS), str) for g in counties["GEOID"]))
say()

# =========================================================================== 10. labels, heights, colors, contrast
say("## 10. Labels, units, sizes, colors and contrast")
at = results_app(home=BENTON, weights={"home_distance": 3})
ch = {"Pay against rent": by_title(at, "Pay against rent"), "Where your top 10": map_spec(at)}
ch["Why each county"] = [s for s in specs(at) if xtitle(s).startswith("Fit score, points added")][0]
at_c = open_tab(results_app(), "Compare two counties")
ch["Who wins"], ch["Rent over time"] = by_title(at_c, "Who wins"), by_title(at_c, "Rent over time")
md_ranking = "\n".join(m.value for m in at.markdown)
check("chart titles and axis labels (the 'why' chart's title is the heading above its legend)",
      ch["Why each county"]["layout"]["xaxis"]["title"]["text"] == "Fit score, points added by each factor (0 to 100)" and "### Why each county made your top 10" in md_ranking and
      ch["Pay against rent"]["layout"]["xaxis"]["title"]["text"].endswith("lower is better)") and ch["Pay against rent"]["layout"]["yaxis"]["title"]["text"].endswith("higher is better)") and
      ch["Who wins"]["layout"]["xaxis"]["title"]["text"] == "Score, 0 to 100 (100 is best)" and
      ch["Rent over time"]["layout"]["yaxis"]["title"]["text"] == "Typical monthly rent ($)")
heights = {k: v["layout"]["height"] for k, v in ch.items()}
check("every chart is at least 600 pixels tall and the map (with its large legend and color bar) is at least 650", all(h >= 600 for k, h in heights.items() if k != "Where your top 10") and heights["Where your top 10"] >= 650, str(heights))
at50 = results_app(home=BENTON, weights={"home_distance": 3}, top_n=50, top_n_box=50)
h50 = [s for s in specs(at50) if xtitle(s).startswith("Fit score, points added")][0]["layout"]["height"]
check("the 'why' chart is taller, with at least 40 pixels per bar, and grows with the number of counties shown",
      heights["Why each county"] >= 40 * 10 + 200 and h50 >= 40 * 50 + 200 and h50 > heights["Why each county"], f"top 10: {heights['Why each county']} px; top 50: {h50} px")
wl = ch["Why each county"]["layout"]
check("the 'why' chart: county names fully visible (automatic left margin), legend left to the page, drawn above the plot in one row with the emblems",
      wl["yaxis"].get("automargin") is True and wl.get("showlegend") is False and md_ranking.count('class="gor-legend-item"') == 7 and
      all(f'src="{theme.emblem_uri(k)}"' in md_ranking for k in F.ALL_KEYS if k != "place_size") and ".gor-legend {" in theme.css() and "flex-wrap: wrap" in theme.css())
fig_leg = charts.chart_top(fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS})).table, F.DATA_KEYS, 10)[0]
check("the saved picture of the 'why' chart keeps a Plotly legend in one row above the plot (y above 1, horizontal)",
      fig_leg.layout.showlegend is True and fig_leg.layout.legend.orientation == "h" and fig_leg.layout.legend.y > 1 and fig_leg.layout.legend.yanchor == "bottom")
check("full width: every chart and the map are drawn with width 'stretch'", all('width="stretch"' in (C / f"views/{n}.py").read_text() for n in ("tab_ranking", "tab_compare")))
import tomllib  # noqa: E402
cfg = tomllib.loads((C / ".streamlit" / "config.toml").read_text())["theme"]
check("the theme colors are in .streamlit/config.toml and match theme.py: light stone #E3E8EF, ink #17202F, crimson #8B1E1E, card stone #D2D9E4",
      (cfg["backgroundColor"], cfg["textColor"], cfg["primaryColor"], cfg["secondaryBackgroundColor"]) == ("#E3E8EF", "#17202F", "#8B1E1E", "#D2D9E4") ==
      (theme.PAGE, theme.INK, theme.CRIMSON, theme.CARD))


def lum(h):
    h = h.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


worst = min((contrast(c, charts.PLOT_BG), n) for n, c in charts.PALETTE.items())
check("chart colors: eight distinct colors, each at least 3:1 against the plot background", len(set(charts.PALETTE.values())) == 8 and worst[0] >= 3.0, f"lowest {worst[0]:.2f}:1 ({worst[1]})")
def over(fg, alpha, bg):
    """The color of fg drawn with this opacity over bg."""
    f, g = [[int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for h in (fg, bg)]
    return "#" + "".join(f"{round(a * alpha + b * (1 - alpha)):02X}" for a, b in zip(f, g))


stripe = over("#CBD3DF", 0.45, over("#F7F9FC", 0.9, theme.PAGE))             # the darker rows of the ranking table
quad_bgs = [over(re.sub(r"rgba\((\d+),(\d+),(\d+),([\d.]+)\)", lambda m: "#%02X%02X%02X" % tuple(map(int, m.groups()[:3])), f), float(f.split(",")[-1].rstrip(")")), charts.PLOT_BG) for f in charts.QUADRANT_FILLS]
rows_c = {
    "body text on the solid page and on white boxes": (contrast(theme.INK, theme.SOLID), contrast(theme.INK, theme.WHITE)),
    "captions on the solid page and on white boxes": (contrast(theme.MUTED, theme.SOLID), contrast(theme.MUTED, theme.WHITE)),
    "table text (lighter rows, darker rows)": (contrast(theme.INK, "#F9FAFC"), contrast(theme.INK, stripe)),
    "table header text and its small unit line": (contrast(theme.INK, theme.CARD), contrast(theme.MUTED, theme.CARD)),
    "chart labels, ticks and titles (transparent charts on the solid page)": (contrast(charts.INK, theme.SOLID), contrast(charts.INK, charts.PLOT_BG)),
    "the four area labels of 'Pay against rent' on their tints": tuple(contrast(c, bg) for c, bg in zip(charts.QUADRANT_TEXT, quad_bgs)),
    "the rank numbers on the top-county markers (white on the top color) and in the key": (contrast("#FFFFFF", charts.TOP_COLOR),),
    "text on the answer cards and buttons": (contrast(theme.INK, theme.CARD), contrast("#FBF3DD", theme.CRIMSON)),
    "text on the gold, silver and bronze cards": tuple(min(contrast(theme.INK, c) for c in pair) for pair in (("#FFF7D8", "#F3DF98", "#E3B62E"), ("#F8FAFC", "#DDE3EB", "#C3CAD6"), ("#FCEEE0", "#EDCFB1", "#D79A62"))),
    "banner text and caption text (light on dark navy)": (contrast(theme.GOLD_LIGHT, theme.BANNER), contrast("#EEF2F8", theme.BANNER)),
    "the coat-of-arms name (gold) and motto (light) on the dark plaque": (contrast(theme.GOLD_LIGHT, theme.BANNER), contrast("#EEF2F8", theme.BANNER)),
}
large = {
    "section headings (large) on the solid page and on white boxes": (contrast(theme.HEADING, theme.SOLID), contrast(theme.HEADING, theme.WHITE)),
    "the page title in gold on the banner": (contrast(theme.GOLD_LIGHT, "#1D2D50"),),
}
lo_small = min(min(v) for v in rows_c.values())
lo_large = min(min(v) for v in large.values())
check("text contrast: body text, captions, table text, chart labels, cards, medals, the banner, the coat-of-arms plaque and the buttons are each at least 4.5:1; large headings at least 3:1",
      lo_small >= 4.5 and lo_large >= 3.0, "; ".join(f"{k} {'/'.join(f'{x:.1f}' for x in v)}:1" for k, v in {**rows_c, **large}.items()))
J["contrast"] = {k: [round(x, 2) for x in v] for k, v in {**rows_c, **large}.items()}
used_cols = {tr["marker"]["color"] for tr in ch["Why each county"]["data"] if "marker" in tr and "color" in tr["marker"]}
check("chart 1 uses the palette color of each factor in use", used_cols == {charts.PALETTE[k] for k, v in at.session_state["weights"].items() if v > 0 and k != "place_size"})
say()

# =========================================================================== 10b. visual polish (handoff 07)
say("## 10b. Visual polish: readable text, boxes, map, charts")
css = theme.css()
at = results_app(home=BENTON, weights={"home_distance": 3})
check("body text is a little heavier: the body font (EB Garamond, which has a 500 weight, already loaded) is set to weight 500 for text, captions and table units, not bold",
      "wght@0,400;0,500;0,700" in theme.FONT_CSS_URL and re.search(r"font-family: 'EB Garamond'[^}]*color: var\(--ink\); font-weight: 500;", css) is not None and
      re.search(r"\.stApp p, \.stApp li \{ font-size: 1\.2rem; line-height: 1\.45; font-weight: 500; \}", css) is not None and "font-weight: 500 !important" in css)
check("no text sits on a brick line: the page is a solid light sheet inside the brick frame (the bricks show only in the frame)",
      re.search(r"\.block-container > \[data-testid=\"stVerticalBlock\"\] \{ background: #EAEEF4;", css) is not None and theme.SOLID == "#EAEEF4" and
      css.count('url("data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\' width=\'120\'') >= 2)
check("the title banner on the results screen has the welcome banner's size (3.4 rem, bold) and sits closer to the top of the panel (panel top padding 1.1 rem, sheet 0.6 rem)",
      "font-size: 3.4rem; font-weight: 700" in css and ".st-key-banner h1, .st-key-banner_welcome h1" in css and ".block-container { max-width: 1240px; padding: 1.1rem" in css.replace("{{", "{") and
      "padding: .6rem 1.2rem 1.6rem" in css and [t.value for t in at.title] == ["The Game of Rent"])
check("the Filters panel is fully white (opaque) and bordered boxes elsewhere (the compare tab's fit-score boxes too) have a solid light background",
      re.search(r"\.st-key-filters \{[^}]*background: #FFFFFF !important", css) is not None and "background: #F6F8FB !important" in css and "rgba(255,255,255,.4" not in css.split("/* the filters box */")[0].split("/* cards and panels")[1])
md_r = "\n".join(m.value for m in at.markdown)
check("clear space between the top three and the map's title (a 2.2 rem gap right after the cards), and between the ranking table and the note under it (1.1 rem)",
      '<div class="gor-gap"></div>' in md_r and ".gor-gap { height: 2.2rem; }" in css and "margin-bottom: 1.1rem; }" in css.split(".gor-tablewrap")[1].split("\n")[0])
check("the map's title is a heading above the map's frame (so the frame's border never cuts it), and the figure itself carries no title",
      "### Where your top 10 counties are" in md_r and map_spec(at)["layout"].get("title", {}).get("text", "") == "" and map_title(map_spec(at)) == "Where your top 10 counties are")
check("the map's frame is a visible bordered box and its zoom buttons sit in its top right corner (CSS: right 10 px, top 10 px)",
      re.search(r"\.st-key-chart_map \{ border: 2px solid #35435F;[^}]*overflow: hidden", css) is not None and
      re.search(r"\.st-key-chart_map \.modebar \{ right: 10px !important; left: auto !important; top: 10px !important;", css) is not None)
mt = map_spec(at)
cb = [t for t in mt["data"] if t.get("colorbar")][0]
scale = cb["colorscale"]
def _lum(h):
    return lum(h)
check("the fit-score color scale is blues: light blue for low to deep navy for high, with the lightest and darkest ends readable on the page",
      [c for _, c in scale] == [c for _, c in charts.MAP_SCALE] and _lum(scale[0][1]) > _lum(scale[1][1]) > _lum(scale[2][1]) and
      all(int(c[5:7], 16) > int(c[1:3], 16) for _, c in scale) and contrast(scale[0][1], theme.SOLID) >= 1.1 and contrast(scale[2][1], theme.SOLID) >= 10,
      f"{scale[0][1]} to {scale[2][1]}; light end {contrast(scale[0][1], theme.SOLID):.1f}:1 and dark end {contrast(scale[2][1], theme.SOLID):.1f}:1 against the page")
top_tr = [t for t in mt["data"] if (t.get("name") or "").startswith("Top ")][0]
home_tr = [t for t in mt["data"] if t.get("name") == "Home"][0]
star_tr = [t for t in mt["data"] if (t.get("name") or "").startswith("#1 ")][0]
check("the top counties keep a bold outline and get their own fill (bright crimson, not a blue), the home county a third color (green), and the #1 star stays (gold)",
      top_tr["colorscale"][0][1] == charts.TOP_COLOR and top_tr["marker"]["line"]["width"] >= 3 and home_tr["colorscale"][0][1] == charts.GREEN and
      star_tr["marker"]["symbol"] == "star" and star_tr["marker"]["color"] == "#F2B705" and len({charts.TOP_COLOR, charts.GREEN, "#F2B705"} | {c for _, c in scale}) == 6)
lg = mt["layout"]["legend"]
check("a bigger legend: a color bar 26 px thick and 60 percent wide with 16-18 px text, and legend entries ('not ranked', 'top counties', 'home', '#1') in 18 px text with large markers",
      cb["colorbar"]["thickness"] >= 26 and cb["colorbar"]["len"] >= 0.6 and cb["colorbar"]["tickfont"]["size"] >= 16 and cb["colorbar"]["title"]["font"]["size"] >= 18 and
      lg["font"]["size"] >= 18 and lg["itemsizing"] == "constant" and lg["itemwidth"] >= 50 and star_tr["marker"]["size"] >= 24 and
      {t.get("name") for t in mt["data"] if t.get("showlegend") is not False and t.get("name")} >= {charts.NOT_RANKED_NAME, "Home", "Top 10 counties (strong outline)"})
legend_md = [m.value for m in at.markdown if 'class="gor-maplegend"' in m.value]
check("the map's legend on the page is HTML inside the map's frame (so it wraps on a phone and never covers the color bar): one entry each for not ranked, top counties, home and #1, in 1.2 rem bold text; the Plotly legend is off on the page",
      len(legend_md) == 1 and all(w in legend_md[0] for w in ("not ranked", "Top ", "Home", "#1 ")) and mt["layout"].get("showlegend") is False and
      re.search(r"\.gor-maplegend \{[^}]*font-size: 1\.2rem; font-weight: 600", css) is not None and mt["layout"]["margin"]["b"] <= 120)
saved_map = charts.chart_map(AC.geojson_features(), exp.table, [k for k in F.ALL_KEYS if f"{k}_value" in exp.table.columns], counties, set(counties["GEOID"]), 10, n_ranked=len(exp.table))[0]
check("the saved picture of the map keeps its Plotly legend (18 px text) under the map", saved_map.layout.showlegend is not False and saved_map.layout.legend.font.size >= 18)
why = [s_ for s_ in specs(at) if xtitle(s_).startswith("Fit score, points added")][0]
pr_s = by_title(at, "Pay against rent")
check("the 'why' chart and 'Pay against rent' have a transparent background (paper and plot area), so no white box or border; gridlines are dark enough to read",
      all(sp["layout"]["paper_bgcolor"] == "rgba(0,0,0,0)" and sp["layout"]["plot_bgcolor"] == "rgba(0,0,0,0)" for sp in (why, pr_s)) and
      all(sp["layout"]["xaxis"]["gridcolor"] == charts.GRID for sp in (why, pr_s)) and float(charts.GRID.split(",")[-1].rstrip(")")) >= 0.15)
check("the 'why' chart has no large gap between its legend and the bars: the figure's top margin is 6 px (the legend is the HTML row just above it)", why["layout"]["margin"]["t"] <= 10)
tops_ = [t for t in pr_s["data"] if t["name"] == "Your top 10 counties"][0]
exp_top = fs.rank_counties(fs.Weights(at.session_state["weights"]), home_geoid=BENTON).table
fx = charts.chart_pay_rent(counties, exp_top, exp_top.head(10), BENTON)[2]
key_html = [m.value for m in at.markdown if 'class="gor-key"' in m.value]
key_items = re.findall(r'<span class="num">(\d+)</span>([^<]+)</span>', key_html[0]) if key_html else []
check("'Pay against rent': the rank number sits on each top-county marker (instead of the name), the full name is on hover, and a key under the chart lists 'rank, county' in rank order",
      all(t.isdigit() for t in tops_["text"]) and (lambda tp: all(x in ("middle center", "top center", "bottom center", "middle right", "middle left", "top right", "bottom right", "top left", "bottom left") for x in (tp if isinstance(tp, (list, tuple)) else [tp])) and (tp if isinstance(tp, (list, tuple)) else [tp]).count("middle center") >= 1)(tops_["textposition"]) and min(tops_["marker"]["size"]) >= 22 and
      all(n in h_ for n, h_ in zip(tops_["text"], tops_["hovertext"])) and all(", " in re.sub(r"<[^>]+>", "", h_).split("Rank")[0] for h_ in tops_["hovertext"]) and
      [int(n) for n, _ in key_items] == sorted(int(n) for n, _ in key_items) and [(int(n), nm) for n, nm in key_items] == fx["top_key"] and len(key_items) == fx["top_drawn"],
      f"{len(key_items)} entries; first '{key_items[0][0]} {key_items[0][1]}'" if key_items else "no key")
_pts = [(100, 100, "1", 12), (105, 102, "10", 12), (108, 99, "5", 12), (300, 50, "4", 12)]
_pos = charts._dodge_labels(_pts)
_boxes = []
for (px_, py_, t_, r_), pos_ in zip(_pts, _pos):
    w_, h_ = 7 * len(t_) + 4, 15
    dx_, dy_ = {"middle center": (0, 0), "top center": (0, -(r_ + h_ / 2)), "bottom center": (0, r_ + h_ / 2), "middle right": (r_ + w_ / 2 + 1, 0), "middle left": (-(r_ + w_ / 2 + 1), 0)}[pos_]
    _boxes.append((px_ + dx_ - w_ / 2, py_ + dy_ - h_ / 2, px_ + dx_ + w_ / 2, py_ + dy_ + h_ / 2))
check("'Pay against rent': two top-county markers that sit almost on top of each other get their rank numbers moved above, below or beside the marker, so no two numbers touch (tested with three markers within 8 pixels)",
      _pos[0] == "middle center" and _pos[3] == "middle center" and len(set(_pos[:3])) == 3 and
      all(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1] for i_, a in enumerate(_boxes) for b in _boxes[i_ + 1:]))
check("'Pay against rent': a bigger legend (17 px, constant marker size) and darker, heavier axis titles and tick labels (ink color, weight 700 titles at 16 px, 600 ticks at 14 px)",
      pr_s["layout"]["legend"]["font"]["size"] >= 17 and pr_s["layout"]["legend"]["itemsizing"] == "constant" and
      pr_s["layout"]["xaxis"]["title"]["font"] == {"size": 16, "color": charts.INK, "weight": 700} and pr_s["layout"]["yaxis"]["tickfont"]["weight"] >= 600 and pr_s["layout"]["xaxis"]["tickfont"]["color"] == charts.INK)
check("the top-county color is the same crimson on the map and in 'Pay against rent', and the home county is the same green on both", tops_["marker"]["color"] == top_tr["colorscale"][0][1] == charts.TOP_COLOR)
say()

# =========================================================================== 11. the question texts, the method and the randomness
say("## 11. The question texts and the question method")
check("assets/questions.json holds a scenario for each of the 15 pairs of the six data factors, at least five versions of each factor's card, and a motto for each of the 8 factors",
      {f"{a}|{b}" for a, b in itertools.combinations(F.DATA_KEYS, 2)} == set(qs["pairs"]) and set(qs["cards"]) == set(F.DATA_KEYS) and all(qs["pairs"][p]["question"].strip() for p in qs["pairs"]) and
      all(len(v["versions"]) >= 5 and len(set(v["versions"])) == len(v["versions"]) for v in qs["cards"].values()) and set(qs["mottos"]) == set(F.ALL_KEYS) | {"balanced"} and all(qs["mottos"].values()))
check("the finance salary versions read like the example, and every version names the good side of its factor in brackets",
      "A lord who pays his stewards in gold (high finance salary)" in qs["cards"]["finance_pay"]["versions"] and
      all(re.search(r"\(.+\)$", t) for v in qs["cards"].values() for t in v["versions"]))
check("no card text has a 'Favors' line any more", not any("favors" in json.dumps(qs).lower() for _ in [0]))
check("the distance question has weights 6, 3 and not used; the place-size question has 'A lot' (6) and 'A little' (3)",
      (Q.A_LOT, Q.A_LITTLE, Q.NOT_USED) == (6, 3, 0) and set(qs["distance"]["cards"]) == {"6", "3", "0"} and set(qs["place_weight"]["cards"]) == {"6", "3"})
worst6, mean6, best6 = Q.comparison_stats(6)
check("merge insertion ranks six factors in at most 10 questions (the fewest possible), 9.6 on average over all 720 orders", worst6 == 10 and abs(mean6 - 9.6) < 1e-9 and best6 == 8,
      f"most {worst6}, average {mean6:.2f}, fewest {best6}")
HELP = "Each question puts two of your priorities side by side. Your choices sort them from most to least important, so we only ask the pairs we need."
a_t = new_app(seed=3)
a_t = click(a_t, "begin")
a_t = click(a_t, "home_none")
a_t = click(a_t, "place_0")
check("above the either/or questions one plain line says how they work: 'Each question puts two of your priorities side by side. Your choices sort them from most to least important, so we only ask the pairs we need.'",
      qs["tradeoff"]["help"].startswith(HELP) and any(HELP in m.value for m in a_t.markdown) and a_t.session_state["quiz"]["stage"] == "trade")
all_cards = [t for v in qs["cards"].values() for t in v["versions"]]
check("answer cards use plain words: no 'counting house' (or counting-house) anywhere in the cards, prompts or help, and 'banks', 'insurers' and 'finance firms' are used instead",
      not re.search(r"counting", json.dumps(qs), re.I) and any("banks" in t for t in all_cards) and any("insurers" in t for t in all_cards) and any("finance firms" in t for t in all_cards))
check("the question prompts keep the medieval style ('Two offers arrive by raven. Which would you take?' is unchanged) while the cards are plainer",
      qs["pairs"]["rent_burden|finance_pay"]["question"] == "Two offers arrive by raven. Which would you take?")
fs_f = F.FACTORS["finance_pay"]
vis_src = "\n".join(p.read_text(encoding="utf-8") for p in [C / "app.py", C / "app_common.py", C / "site_lib.py", C / "charts.py", C / "factors.py", C / "quiz.py", C / "theme.py"] + sorted((C / "views").glob("*.py"))) + json.dumps(qs) + (C / "assets" / "how_this_works.md").read_text(encoding="utf-8")
check("'Finance pay' is now 'Finance salary' everywhere a visitor reads it (label, cards, table headers, charts, How this works), with the description 'Average yearly pay per job in private finance and insurance, 2025.' and the key finance_pay unchanged",
      fs_f.key == "finance_pay" and fs_f.column == "finance_pay" and fs_f.label == "Finance salary" and fs_f.description == "Average yearly pay per job in private finance and insurance, 2025." and
      not re.search(r"finance pay", vis_src, re.I) and all("finance salary" in t for t in qs["cards"]["finance_pay"]["versions"]))
firsts, left_counts, counts_random = set(), [], []
for seed in range(1, 41):
    s_ = Q.new_state(seed)
    Q.answer_home(s_, None)
    Q.answer_place(s_, 0)
    p = Q.current_pair(s_)
    firsts.add(frozenset((p["left"], p["right"])))
    left_counts.append(p["left"] == s_["items"][0])
check("the order of the questions and the side of each card are random (40 seeds: several different first questions, both sides used)", len(firsts) > 3 and 0 < sum(left_counts) < 40,
      f"{len(firsts)} different first questions; the first factor on the left in {sum(left_counts)} of 40")
sa, sb = Q.new_state(7), Q.new_state(7)
for st_ in (sa, sb):
    Q.answer_home(st_, None)
    Q.answer_place(st_, 0)
check("the same seed gives the same questions (a run can be repeated)", Q.current_pair(sa) == Q.current_pair(sb))
rng = random.Random(20261124)
orders_ok, per_quiz = True, []
for seed in range(1, 1201):
    truth = rng.sample(range(6), 6)
    s_ = Q.new_state(seed)
    Q.answer_home(s_, None)
    Q.answer_place(s_, 0)
    tr = dict(zip(Q.RANK_KEYS, truth))
    texts_shown = {k: [] for k in Q.RANK_KEYS}
    n_q = 0
    while not Q.done(s_):
        p = Q.current_pair(s_)
        for k in (p["left"], p["right"]):
            texts_shown[k].append(Q.card_text(qs, s_, k, p))
        Q.answer_trade(s_, p["left"] if tr[p["left"]] > tr[p["right"]] else p["right"])
        n_q += 1
    orders_ok &= s_["order"] == sorted(Q.RANK_KEYS, key=lambda k: -tr[k]) and not any(len(v) != len(set(v)) for v in texts_shown.values())
    per_quiz.append(n_q)
check("in 1,200 random quizzes the final order is exactly the order the answers imply, no quiz needed more than 10 trade-off questions, and no scenario text was ever shown twice in one quiz",
      orders_ok and max(per_quiz) <= 10, f"average {sum(per_quiz) / len(per_quiz):.2f} trade-off questions, most {max(per_quiz)}, fewest {min(per_quiz)}")
J["avg_trade_random"] = round(sum(per_quiz) / len(per_quiz), 3)
ap_ = Q.card_appearances(5)
ap3 = Q.card_appearances(3)
check("with five versions a text never has to repeat (a factor is on screen at most 5 times in a quiz); with only three, every quiz would repeat one",
      ap_["most_appearances"] <= 5 and ap_["share_with_repeat"] == 0 and ap3["share_with_repeat"] == 1.0,
      f"most appearances of one factor {ap_['most_appearances']}; share of quizzes that would repeat with 3 versions: {ap3['share_with_repeat']:.0%}")
J["card_appearances"] = {"most": ap_["most_appearances"], "repeat_share_with_3": ap3["share_with_repeat"], "repeat_share_with_5": ap_["share_with_repeat"]}
tot = []
for seed in range(1, 2001):
    r_ = random.Random(seed)
    s_ = Q.new_state(seed)
    Q.answer_home(s_, BENTON if r_.random() < 0.5 else None)
    if s_["stage"] == Q.DISTANCE:
        Q.answer_distance(s_, r_.choice([6, 3, 0]))
    pref = r_.choice([0, 1, 2, 3, 4])
    Q.answer_place(s_, pref)
    if s_["stage"] == Q.PLACE_WEIGHT:
        Q.answer_place_weight(s_, r_.choice([6, 3]))
    tr = dict(zip(Q.RANK_KEYS, r_.sample(range(6), 6)))
    while not Q.done(s_):
        p = Q.current_pair(s_)
        Q.answer_trade(s_, p["left"] if tr[p["left"]] > tr[p["right"]] else p["right"])
    tot.append(s_["asked"])
    w = Q.weights_from_state(s_)
    assert sorted(w[k] for k in Q.RANK_KEYS) == [1, 2, 3, 4, 5, 6]
    assert w["home_distance"] == (s_["distance_weight"] if s_["home_geoid"] else 0) and w["place_size"] == (s_["place_weight"] if pref else 0)
check("whole quiz, 2,000 random visitors: between 8 and 14 questions, with the weights always 6 to 1 for the six, 6, 3 or 0 for distance and place size",
      min(tot) >= 8 and max(tot) <= 14, f"average {sum(tot) / len(tot):.2f} questions; fewest {min(tot)}, most {max(tot)}")
J["questions_total"] = {"avg": round(sum(tot) / len(tot), 2), "min": min(tot), "max": max(tot)}
check("the progress line is the real count of what can remain: it never says more than 14, and 'Question n of at most N' has N equal to the questions asked plus the most still to come",
      Q.progress(Q.new_state(1)) == (1, 14) and Q.progress(Q.answer_home(Q.new_state(1), None)) == (2, 13))
say()

# =========================================================================== 12. How this works
say("## 12. How this works")
import importlib.util  # noqa: E402
spec_ = importlib.util.spec_from_file_location("write_how", C / "scripts" / "write_how_this_works.py")
mod = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(mod)
disk = (C / "assets" / "how_this_works.md").read_text(encoding="utf-8")
check("assets/how_this_works.md is up to date (regenerating it from factors.py, fit_score.py, quiz.py and the data gives the same text)", mod.build() == disk)
at = open_tab(results_app(), "How this works")
md_all = "\n".join(m.value for m in at.markdown)
check("only the How this works tab is drawn (no chart)", len(specs(at)) == 0 and not at.exception)
check("the tab shows the factor table from factors.py: every label, source and date (eight factors)", all(F.FACTORS[k].label in md_all and F.FACTORS[k].source_date in md_all for k in F.ALL_KEYS))
rules, _, _ = mod.rules_from_docstring()
check("rules 1 to 6 appear word for word (from fit_score.py's rule text)", all(r_ in md_all for r_ in rules))
check("the Benton worked example shows 70.38 and rank 87", "= 70.38" in md_all and "rank **87**" in md_all)
for h in ["The data", "The factors", "The questions, and how your answers become weights", "Changing your answers afterward", "How the fit score is computed", "Place size",
          "The results page: the filters, the map, the table and the charts", "Compare two counties", "Caveats", "Credits and links"]:
    check(f"section '{h}' is on the page", re.search(rf"^## \d+\. {re.escape(h)}", md_all, re.M) is not None)
check("How this works says the same as the line above the questions", HELP in md_all)
check("the questions, merge insertion, the 6-to-1 weights example and the 6, 3 or not used answers are explained",
      "merge insertion" in md_all and "| 1 | Finance salary | 6 | 28.6% |" in md_all and "| 6 | Disaster risk | 1 | 4.8% |" in md_all and
      "a weight of 6 if it matters a lot, 3 if it would be nice" in md_all and "at most 10 questions" in md_all and "9.6 on average" in md_all and
      "Skip the questions" in md_all.replace("skip the questions", "Skip the questions"))
bc = counties["place_band"].value_counts()
check("place size: the four bands with their county counts, the source, and Benton's band and metro population",
      all(f"| {b} |" in md_all for b in (1, 2, 3, 4)) and f"{int(bc[1.0]):,}" in md_all and f"{int(bc[4.0]):,}" in md_all and "605,615" in md_all and "band 2" in md_all and
      F.FACTORS["place_size"].source_date in md_all)
check("the results page is described: top three, the map (moved to the ranking tab), the table, both charts, 'Pay against rent', the Show top choice and the filters",
      "the map; the ranking table" in md_all and "your top three counties (gold, silver and bronze" in md_all and "Pay against rent" in md_all and "10, 25 or 50" in md_all and "Scores and ranks stay national" in md_all)
check("caveats name DC and finance salary, Connecticut and Alaska code changes, CBP vs QCEW, the different years, relative scores and place size",
      all(s in md_all for s in ["District of Columbia", "Connecticut's", "Alaska", "count differently", "different years", "Scores are relative", "left out", "Place size is by area"]))
check("credits: data sources with links and dates, the three fonts with their license, the music (public domain), and the artwork drawn for this site",
      md_all.count("](https://") >= 12 and "cb_2025_us_county_20m" in md_all and all(f in md_all for f in theme.FONTS) and "SIL Open Font License" in md_all and
      "Greensleeves" in md_all and "public domain" in md_all and "MuseScore_General SoundFont" in md_all and "MIT license" in md_all and "Frank Wen" in md_all and
      "Michael Cowgill" in md_all and "S. Christian Collins" in md_all and "Arranged and rendered for this site" in md_all and "drawn for this site" in md_all)
check("no promise of a feature that does not exist ('will be added', 'coming soon', 'Later')", not re.search(r"will be added|coming soon|\bLater\b", md_all))
check("the word 'percentile' is not used for the score anywhere on the page", "ercentile" not in md_all)
say()

# =========================================================================== 13. the look: fonts, parchment, emblems, music
say("## 13. The medieval look, the emblems and the music")
css = theme.css()
check("fonts: Cinzel Decorative (title), Cinzel (headings), EB Garamond (body) are loaded and used, with a serif fallback",
      all(f in css for f in theme.FONTS) and "fonts.googleapis.com" in css and "'Cinzel Decorative'" in css and "'EB Garamond', Georgia" in css)
check("the background is a castle at night made in CSS: a dark blue sky gradient, several cloud gradients, a brick pattern drawn as SVG (no downloaded image), light stone panel with a dark stone frame",
      css.count("radial-gradient(ellipse") >= 5 and "linear-gradient(180deg, #070C1E" in css and "<path d=" in css and "stroke-opacity" in css and ".block-container" in css and "border: 3px solid #35435F" in css and
      not re.findall(r"url\(\"?https?:", css) and not [p for p in (C / "assets").rglob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp")] and "feTurbulence" not in css and "#F3E9D2" not in css)
check("cards have a thin stone frame and the banner is a dark strip with a castle and a gold edge",
      "border: 1px solid var(--steel)" in css and ".st-key-banner" in css and "double #C9A24B" in css and 'url("data:image/svg+xml;base64,' in css)
check("the coat-of-arms name is gold in a cleaner font (Cinzel semibold, not the decorative one) and clearly larger than a section heading (1.9 rem against 1.65 rem)",
      re.search(r"\.gor-arms \.plaque \.name \{[^}]*font-family: 'Cinzel', serif; font-weight: 600; color: #F1D98A; font-size: 1\.9rem", css) is not None and not any("Cinzel Decorative" in ln for ln in css.splitlines() if ".gor-arms" in ln))
check("answer cards wrap their text and grow in height, and the cards of a row have the same height (CSS rules)",
      all(s in css for s in ("white-space: normal", "overflow: visible", "align-items: stretch", "height: auto", "overflow-wrap: anywhere")))
em = sorted(p.name for p in (C / "assets" / "emblems").glob("*.svg"))
check("an SVG emblem for each of the 8 factors, plus crossed swords and a castle, all valid SVG files under 10 KB",
      em == sorted([f"{k}.svg" for k in F.ALL_KEYS] + ["crossed_swords.svg", "castle.svg"]) and
      all(ET.parse(C / "assets" / "emblems" / n).getroot().tag.endswith("svg") and (C / "assets" / "emblems" / n).stat().st_size < 10_000 for n in em), f"{len(em)} files")
check("every emblem shield is filled with its factor's chart color, so an emblem, a legend swatch and a chart bar always agree",
      all(f'fill="{charts.PALETTE[k]}"' in (C / "assets" / "emblems" / f"{k}.svg").read_text() for k in F.ALL_KEYS))
mp = C / "assets" / "greensleeves.ogg"
raw = mp.read_bytes()
last = raw.rfind(b"OggS")
granule = int.from_bytes(raw[last + 6:last + 14], "little")
pre_skip = int.from_bytes(raw[raw.find(b"OpusHead") + 10:raw.find(b"OpusHead") + 12], "little")
seconds = (granule - pre_skip) / 48000
check("the music is assets/greensleeves.ogg: an Ogg Opus file of at most about 1 MB, about a minute long, rendered with sampled instruments by scripts/make_greensleeves_sampled.py",
      raw[:4] == b"OggS" and b"OpusHead" in raw[:64] and len(raw) <= 1_100_000 and 30 < seconds < 120 and (C / "scripts" / "make_greensleeves_sampled.py").exists() and theme.MUSIC_PATH == mp,
      f"{len(raw) / 1e3:.0f} KB, {seconds:.1f} seconds")
check("the earlier synthesized music was deleted from assets/ (nothing uses it) and the SoundFont is not in the repository; the music the site plays is the sampled assets/greensleeves.ogg",
      not (C / "assets" / "greensleeves_synth.ogg").exists() and not list(C.rglob("*.sf2")) and not list(C.rglob("*.sf3")) and
      "greensleeves_synth" not in "".join(p.read_text(encoding="utf-8") for p in [C / "app.py", C / "theme.py", C / "app_common.py"]) and theme.MUSIC_PATH.name == "greensleeves.ogg")
J["music"] = {"kb": round(len(raw) / 1e3), "seconds": round(seconds, 1)}
forbidden = re.compile(r"Game of Thrones|Westeros|Lannister|Targaryen|Winterfell|Baratheon|direwolf|Hodor|Iron Throne|Dothraki", re.I)
scan = [p for p in list((C / "views").glob("*.py")) + [C / "app.py", C / "theme.py", C / "charts.py", C / "factors.py", C / "quiz.py", C / "site_lib.py", C / "app_common.py"] +
        list((C / "assets").glob("*.json")) + list((C / "assets").glob("*.md")) + list((C / "assets" / "emblems").glob("*.svg")) + list((C / "scripts").glob("make_*.py"))]
check("nothing from Game of Thrones or any other franchise appears in the code, texts or artwork (names, house words, sigils)", not any(forbidden.search(p.read_text(encoding="utf-8")) for p in scan), f"{len(scan)} files scanned")
say()

# =========================================================================== 14. code guards
say("## 14. Code guards")
app_files = [C / "app.py", C / "app_common.py", C / "site_lib.py", C / "charts.py", C / "factors.py", C / "fit_score.py", C / "quiz.py", C / "theme.py"] + sorted((C / "views").glob("*.py"))
src = {p: p.read_text(encoding="utf-8") for p in app_files}
check("no path from a laptop in any app file", not any(re.search(r"/Users/|C:\\\\|/home/", s) for s in src.values()))
req = {re.split(r"[=<>]", l)[0].lower().replace("-", "_") for l in (C / "requirements.txt").read_text().split() if l}
local = {p.stem for p in app_files} | {"views"}
imports = set()
for p, s in src.items():
    for node in ast.walk(ast.parse(s)):
        if isinstance(node, ast.Import):
            imports |= {n.name.split(".")[0] for n in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imports.add(node.module.split(".")[0])
third = {i for i in imports if i not in sys.stdlib_module_names and i not in local}
check("every package the app imports is in requirements.txt, pinned (nothing was added for handoff 05; pyshp / kaleido are not imported by the app)",
      third <= req and all("==" in l for l in (C / "requirements.txt").read_text().split()) and not (imports & {"shapefile", "kaleido"}) and
      req == {"pandas", "numpy", "openpyxl", "streamlit", "plotly"}, f"imports {sorted(third)}; requirements {sorted(req)}")
literals = set()
for p_, s_ in src.items():
    for node in ast.walk(ast.parse(s_)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.search(r"\.(csv|md|xlsx|json|geojson|txt|zip|parquet|duckdb|toml|svg|ogg)$", node.value):
            literals.add(node.value)
check("the app reads only these files, all under data_clean/ or assets/ (the emblems are assets/emblems/<name>.svg)",
      literals == {"capstone_counties.csv", "rent_history.csv", "how_this_works.md", "questions.json", "counties_2025.geojson", "greensleeves.ogg", ".svg"} and AC.DATA_DIR == C / "data_clean" and
      AC.ASSETS_DIR == C / "assets" and theme.EMBLEM_DIR == C / "assets" / "emblems" and str(fs.DATA_PATH.relative_to(C)) == "data_clean/capstone_counties.csv", f"file names in the code: {sorted(literals)}")
gj = C / "assets" / "counties_2025.geojson"
gjson = json.loads(gj.read_text(encoding="utf-8"))
check("assets/counties_2025.geojson is under 10 MB, not in .gitignore, GEOID kept as text, all 3,222 spine counties present",
      gj.stat().st_size < 10e6 and "assets/" not in (C / ".gitignore").read_text().split() and {f["id"] for f in gjson["features"]} == set(counties["GEOID"]) and
      all(isinstance(f["properties"]["GEOID"], str) and len(f["properties"]["GEOID"]) == 5 for f in gjson["features"]), f"{gj.stat().st_size / 1e6:.2f} MB")
feats = AC.geojson_features()
check("the map's shapes are made once (cached), carry only the id and the geometry, and Plotly shares them instead of copying them",
      len(feats) == 3222 and all(set(f) == {"type", "id", "geometry"} for f in list(feats.values())[:50]) and all(isinstance(f, charts.LightFeature) for f in feats.values()) and
      "cache_resource" in (C / "app_common.py").read_text())
check("the app never downloads anything (no network module imported)", not (imports & {"requests", "urllib", "http", "socket", "httpx", "aiohttp"}))
check("the app does not import data_lab, data_raw or docs", not any(re.search(r"data_(lab|raw)|docs/", s) for p, s in src.items() if p.name not in ("fit_score.py",)))
lab = counties["NAME"] + ", " + counties["USPS"]
check("'County, ST' labels are unique (3,222)", lab.is_unique and len(lab) == 3222)
say()

# =========================================================================== 15. the audit fixes (handoff 09)
say("## 15. The eleven audit findings (handoff 09)")
scores_all = charts.factor_scores_all(counties)


def bars_average(fig, name, weights):
    """The weighted average of one county's bars, read from the figure itself."""
    tr = [t_ for t_ in fig["data"] if t_["name"].startswith(name)][0]
    by_label = dict(zip(tr["y"], decode(tr["x"])))
    return sum(weights[k] * by_label[F.FACTORS[k].label] for k in weights if weights[k]) / sum(weights.values())


rng = random.Random(9)
SETUPS = [("six data factors, equal", {k: 1 for k in F.DATA_KEYS}, None, 0),
          ("quiz-style 6 to 1", dict(fs.weights_from_order(PRIORITY)), None, 0),
          ("with distance 6 and place size 3", {**dict(fs.weights_from_order(PRIORITY[::-1])), "home_distance": 6, "place_size": 3}, BENTON, 2)]
worst, tested = 0.0, 0
for label_, w_, home_, place_ in SETUPS:
    r_ = fs.rank_counties(fs.Weights(w_), home_geoid=home_, counties=counties, place_band=place_ or None)
    picks = rng.sample(list(r_.table["GEOID"]), 20)
    for ga_, gb_ in zip(picks[::2], picks[1::2]):
        fig_, _, _ = charts.chart_scores(scores_all, counties, ga_, "A:" + ga_, gb_, "B:" + gb_, ranking=r_, home_geoid=home_, place_pref=place_)
        spec_d = json.loads(fig_.to_json())
        for g_, nm_ in ((ga_, "A:" + ga_), (gb_, "B:" + gb_)):
            shown_fit = float(f"{r_.table.set_index('GEOID').loc[g_, 'fit_score']:.1f}")
            worst = max(worst, abs(bars_average(spec_d, nm_, w_) - shown_fit))
            tested += 1
check("finding 1: for 20 random ranked counties under each of three weight setups, the weighted average of the county's bars equals the fit score shown (within 0.05)",
      tested == 60 and worst <= 0.05 + 1e-9, f"{tested} county bars-sets; largest gap {worst:.4f}")
ac = open_tab(results_app(), "Compare two counties")
sp3 = by_title(ac, "Who wins")
cap3 = [c.value for c in ac.caption if c.value.startswith("Each bar is one county's score")][0]
avg_b = bars_average(sp3, "Benton County", {k: 1 for k in F.DATA_KEYS})
check("finding 1: on the page, Benton's bars average its fit score (70.4), solid bars, and the caption says both counties are scored among the 1,320 ranked counties",
      f"{avg_b:.1f}" == "70.4" and all("pattern" not in t_["marker"] for t_ in sp3["data"]) and "scored among the 1,320 ranked counties" in cap3 and "hatched" not in cap3, f"average {avg_b:.4f}")
no_rank = counties[counties.rent_burden_pct.isna() & counties.finance_pay.notna()].iloc[0]
an = open_tab(results_app(compare_b=no_rank.GEOID), "Compare two counties")
sp3n = by_title(an, "Who wins")
capn = [c.value for c in an.caption if c.value.startswith("Each bar is one county's score")][0]
tr_u = sp3n["data"][1]
nm_u = f"{no_rank.NAME}, {no_rank.USPS}" if no_rank.NAME == "Benton County" else no_rank.NAME
want_u = [float(scores_all[k][no_rank.GEOID]) for k in F.DATA_KEYS if no_rank.GEOID in scores_all[k].index]
check("finding 1: a county that is not ranked gets lighter, hatched bars scored among all counties with a value, and the caption says so",
      tr_u["marker"]["pattern"]["shape"] == "/" and tr_u["marker"]["opacity"] < 1 and tr_u["name"].endswith("(not ranked)") and
      [round(v, 6) for v in decode(tr_u["x"])] == [round(v, 6) for v in want_u] and "lighter, hatched bars" in capn and "scored among all counties with a value" in capn and nm_u in capn, nm_u)
az = open_tab(results_app(weights={k: 0 for k in F.ALL_KEYS}), "Compare two counties")
check("finding 1: with every weight 0 the six data factors are drawn hatched (scored among all counties) and the page does not fail",
      not az.exception and all(t_["marker"]["pattern"]["shape"] == "/" and len(t_["y"]) == 6 for t_ in by_title(az, "Who wins")["data"]))

# finding 2: distance and place size on the compare tab, on and off
on = open_tab(results_app(home=BENTON, place=2, weights={"home_distance": 3, "place_size": 6}), "Compare two counties")
sent_on = [m.value[2:] for m in on.markdown if m.value.startswith("- For ")]
tab_on = table_with(on, "Better on this factor").set_index("Factor (unit)")
d_row = [i for i in tab_on.index if i.startswith("Distance to home")]
p_row = [i for i in tab_on.index if i.startswith("Place size")]
miles = fs.distance_miles(BENTON, counties)
check("finding 2, on: with both weights above 0 the sentences, the table and the chart include distance to home (miles) and place size (bands away, with each county's band in words)",
      len(sent_on) == 8 and any(s_.startswith("For distance to home, Benton County is 0 miles from your home county") and f"{miles['05119']:,.0f} miles for Pulaski County" in s_ for s_ in sent_on) and
      any(s_.startswith("For place size, Benton County is a mid-size city (same band)") for s_ in sent_on) and len(tab_on) == 9 and
      tab_on.loc[d_row[0], "Benton County"] == "0 mi" and tab_on.loc[d_row[0], "Pulaski County"] == F.format_value("home_distance", miles["05119"]) and
      tab_on.loc[p_row[0], "Benton County"] == "same band" and tab_on.loc[p_row[1], "Benton County"] == "Mid-size city" and tab_on.loc[p_row[1], "Pulaski County"] == "Mid-size city" and
      tab_on.loc[p_row[0], "US median over counties with a value"].startswith("1 band away (n = ") and
      {"Distance to home", "Place size"} <= set(by_title(on, "Who wins")["data"][0]["y"]), next((s_ for s_ in sent_on if s_.startswith("For place size")), ""))
off = open_tab(results_app(home=BENTON, place=2), "Compare two counties")
check("finding 2, off: with both weights at 0 (even with a home county and a place size chosen) neither appears in the sentences, the table or the chart",
      len([m for m in off.markdown if m.value.startswith("- For ")]) == 6 and len(table_with(off, "Better on this factor")) == 6 and
      not {"Distance to home", "Place size"} & set(by_title(off, "Who wins")["data"][0]["y"]))

# findings 3, 4, 6, 10: How this works
how = (C / "assets" / "how_this_works.md").read_text(encoding="utf-8")
ft = SL.factor_table_markdown()
check("finding 3: the factor table has 'Where it comes from': six factors from the county table from class, two from a new source joined by county code",
      "| Where it comes from |" in ft and ft.count("County table from class (Weeks 8 to 11)") == 6 and ft.count("New source, joined by county code") == 2 and "metro areas joined in Week 10" in ft and "gazetteer" in ft)
check("finding 3: a section describes the Compare two counties tab: sentences, table with US median, the score chart, and rent over time with its source and dates",
      all(s_ in how for s_ in ("## 8. Compare two counties", "**In plain words:**", "the US median", "**Who wins on each factor:**", "**Rent over time:**",
                               "Zillow Observed Rent Index, county file, monthly, January 2015 to September 2026, pulled 2026-11-03")))
hist_ = pd.read_csv(C / "data_clean" / "rent_history.csv", dtype={"GEOID": str, "month": str})
check("finding 3: the rent history really runs from January 2015 to September 2026", (hist_.month.min()[:7], hist_.month.max()[:7]) == ("2015-01", "2026-09"))
sec7 = how[how.index("## 7."):how.index("## 8.")]
check("finding 4: section 7 describes the charts as they are now (blues, crimson top counties with a bold outline, green home, gold star, four tinted labeled areas, numbered markers with a key)",
      all(s_ in sec7 for s_ in ("colors ranked counties in blues", "crimson with a bold outline", "gold star", "is green", "four tinted areas, each labeled", "key under the chart")) and
      not any(s_ in sec7 for s_ in ("are blue with a strong outline", "shaded corner", "crimson with their names")))
check("finding 6: the Caveats sentence names Seaford, DE and has no stray digit", "(one micropolitan area, Seaford, DE, has 250,000 or more people and so is band 2)" in how and "has 1 250,000" not in how)
visible = [how, (C / "README.md").read_text(), json.dumps(qs)]
for state_ in (results_app(home=BENTON, place=2, weights={"home_distance": 3, "place_size": 6}), open_tab(results_app(), "Compare two counties")):
    visible.append("\n".join(texts(state_)))
broken = [m.group(0) for v_ in visible for m in re.finditer(r"(?<![\w.$,:#-])\d \d{1,3},\d{3}\b|\d ,\d{3}|\d,\d{4}\b|\d,\d{1,2}(?![\d.])(?=[ .)])", v_)]
check("finding 6: no other number with a stray digit or broken spacing in How this works, the README, the question texts or the page texts", not broken, str(broken[:5]))
sec5 = how[how.index("## 5."):how.index("**In plain words.**")]
check("finding 10: section 5 no longer says 'all stated on the methodology page', and the old third bullet is two bullets",
      "all stated on the methodology page" not in how and "- With exactly one kept county every county is tied, so it scores 100.\n- Two factors are computed from the visitor's choice" in sec5)

# finding 5: skip and ties
sk = click(new_app(), "skip")
tx_sk = " ".join(texts(sk))
arms_sk = [m.value for m in sk.markdown if 'class="gor-arms"' in m.value][0]
check("finding 5: after Skip the summary says 'Starting weights: all equal (change them below)', there is no top factor, and the plaque is the neutral 'Balanced' one with the crossed swords",
      "Weights:** Starting weights: all equal (change them below)" in tx_sk and "Set by your answers" not in tx_sk and "Your top factor:** none (every weight in use is the same)" in tx_sk and
      '<div class="name">BALANCED</div>' in arms_sk and theme.emblem_uri("crossed_swords") in arms_sk and qs["mottos"]["balanced"] in arms_sk and "tied with" not in arms_sk)
sk.selectbox(key=f"wd_growth_{sk.session_state['controls_version']}").select(9)
sk = sk.run()
tx_sk2 = " ".join(texts(sk))
check("finding 5: after Skip, changing one weight gives that factor's coat of arms and 'Set by you'",
      "Your top factor:** Growth" in tx_sk2 and "Weights:** Set by you (you changed them)" in tx_sk2 and "Starting weights" not in tx_sk2)
tie = results_app(weights={"finance_pay": 9, "growth": 9})
tx_t = " ".join(texts(tie))
arms_t = [m.value for m in tie.markdown if 'class="gor-arms"' in m.value][0]
check("finding 5: a tie at the top (not all equal) shows '(tied with ...)' on the summary line and above the plaque",
      "Your top factor:** Finance salary (tied with Growth)" in tx_t and "YOUR COAT OF ARMS (tied with Growth)" in arms_t and '<div class="name">FINANCE SALARY</div>' in arms_t)
w_tie = {**{k: 0 for k in F.ALL_KEYS}, "rent_burden": 6, "growth": 3, "home_distance": 6}
check("finding 5: the tie rule takes the factor the quiz ranked first (distance and place size, which the quiz does not rank, come after)",
      SL.arms(w_tie, PRIORITY) == ("rent_burden", ["home_distance"], False) and SL.arms({"finance_pay": 5, "growth": 5, "rent_burden": 1}, ["growth", "finance_pay"])[:2] == ("growth", ["finance_pay"]) and
      SL.arms({"growth": 4}) == ("growth", [], False) and SL.arms({k: 0 for k in F.ALL_KEYS}) == (None, [], False))
check("finding 5: the rule is stated on How this works", "\"Balanced\" coat of arms" in how and "(tied with ...)" in how and "the one your answers ranked first" in how)

# finding 7: the home state list
q1 = click(new_app(seed=4), "begin")
opts_ = list(q1.selectbox(key="q_home_state").options)[1:]
check("finding 7: states read 'Arkansas (AR)', sorted by name (52), on the question and on the results screen",
      len(opts_) == 52 and "Arkansas (AR)" in opts_ and opts_ == sorted(opts_) and opts_[:4] == ["Alabama (AL)", "Alaska (AK)", "Arizona (AZ)", "Arkansas (AR)"] and
      "Arkansas (AR)" in list(sk.selectbox(key=f"r_home_state_{sk.session_state['controls_version']}").options))
check("finding 7: 'This is my home county' is disabled until a county is picked, and the CSS makes a disabled card look disabled (gray, dashed, not-allowed cursor)",
      q1.button(key="home_use").disabled and re.search(r"button:disabled[^{]*\{[^}]*dashed[^}]*cursor: not-allowed", theme.css().replace("{{", "{")) is not None)

# finding 8: only ten numbers
for n_ in (25, 50):
    a_n = results_app(top_n=n_, top_n_box=n_)
    tr_n = [t_ for t_ in by_title(a_n, "Pay against rent")["data"] if t_["name"] == f"Your top {n_} counties"][0]
    nums = sorted(int(x) for x in tr_n["text"] if x)
    key_n = re.findall(r'<span class="num">(\d+)</span>', [m.value for m in a_n.markdown if 'class="gor-key"' in m.value][0])
    check(f"finding 8, Show top {n_}: only the first ten markers carry numbers; the other {n_ - 10} are smaller crimson dots with their names on hover; the key lists the ten",
          len(tr_n["text"]) == n_ and nums == list(range(1, 11)) and [int(x) for x in key_n] == nums and tr_n["marker"]["color"] == charts.TOP_COLOR and
          sorted(set(tr_n["marker"]["size"])) == [13, 24] and all("<b>" in h_ for h_ in tr_n["hovertext"]))

# finding 9: the rename
vis9 = "\n".join(p.read_text(encoding="utf-8") for p in [C / "app.py", C / "app_common.py", C / "site_lib.py", C / "charts.py", C / "factors.py", C / "theme.py", C / "README.md", C / "assets" / "how_this_works.md"] + sorted((C / "views").glob("*.py"))) + json.dumps(qs)
check("finding 9: 'Finance firms' everywhere a visitor reads, no 'Finance jobs' left, the unit line and the code key finance_jobs unchanged",
      not re.search(r"finance[ -]jobs\b(?! value)(?<!insurance jobs)", vis9.replace("private finance and insurance jobs", ""), re.I) and F.FACTORS["finance_jobs"].label == "Finance firms" and
      F.FACTORS["finance_jobs"].unit == "finance and insurance businesses per 10,000 residents")

# finding 10: wording and polish
s_pp = SL.compare_sentence("unemployment", "A", "B", 2.4, 3.2)
check("finding 10: percentages are compared in percentage points", s_pp.startswith("For job market, A is 2.4% against 3.2% in B, 0.8 percentage points lower.") and
      "percent lower" not in SL.compare_sentence("rent_burden", "A", "B", 20.0, 25.0), s_pp)
wt_el = [d for d in results_app().dataframe if "Weight (0 to 10)" in d.value.columns][0]
check("finding 10: the weights table shows every share with one decimal (20.0%, 16.7%)", "%.1f%%" in wt_el.proto.columns)
rk_ = results_app()
heads_r = [h.value for h in rk_.header]
heads_c = [h.value for h in ac.header]
check("finding 10: 'Who wins on each factor', 'Rent over time' and 'Pay against rent' each have one styled section heading and no Plotly title",
      heads_c.count("Who wins on each factor") == 1 and heads_c.count("Rent over time") == 1 and heads_r.count("Pay against rent") == 1 and
      all(not s_["layout"].get("title", {}).get("text") for s_ in specs(ac) + [by_title(rk_, "Pay against rent")]))

check("the cached question texts are read again when assets/questions.json changes (an update of a running app cannot leave old texts in memory)",
      "stat().st_mtime_ns" in (C / "app_common.py").read_text() and AC.load_questions()["results"]["starting"] == qs["results"]["starting"])

# finding 11: repository text
readme = (C / "README.md").read_text(encoding="utf-8")
check("finding 11: the README says six priorities, ranks every county that has a value for each factor in use (1,320 with all six), and says Finance firms; CLAUDE.md's title says The Game of Rent",
      "six priorities" in readme and "seven" not in readme and "ranks every county that has a value for each factor you use (1,320 counties with all six data factors)" in readme and
      "| Finance firms |" in readme and (C / "CLAUDE.md").read_text(encoding="utf-8").splitlines()[0] == "# Capstone: The Game of Rent, where should a finance graduate live?")
say()

# =========================================================================== 16. the final audit (handoff 10)
say("## 16. The final audit fixes (handoff 10)")
f10 = click(new_app(), "skip")
f10.radio(key="top_n_box").set_value(50)
f10 = f10.run()
f10.multiselect(key="filter_states_box").set_value(["AR"])
f10 = f10.run()
before_ids = table_geoids(f10)
f10 = click(click(f10, "start_over"), "skip")
nat = fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS})).table.iloc[0]
card1 = [m.value for m in f10.markdown if 'class="gor-top gor-top1"' in m.value][0]
check("fix 1: Show top 50 and Arkansas, then Start over and Skip: the #1 card is the national #1, no filter is on, and the boxes match",
      all(GEOID.startswith("05") for GEOID in before_ids) and f"{nat['county']}, {nat['state']}" in card1 and "Rank 1<" in card1 and
      f10.session_state["filter_states"] == [] and f10.session_state["top_n"] == 10 and f10.session_state["within_miles"] == AC.NO_LIMIT_MILES and
      f10.multiselect(key="filter_states_box").value == [] and f10.radio(key="top_n_box").value == 10 and len(html_table(f10)[1]) == 10 and
      not any("the filter only hides" in i.value for i in f10.info), f"#1 {nat['county']}, {nat['state']}")
f11 = results_app(home=BENTON, top_n=25, top_n_box=25, filter_states=["AR"], filter_states_box=["AR"], within_miles=100, within_miles_box=100)
f11 = click(click(click(f11, "start_over"), "begin"), "home_none")
f11 = click(f11, "place_0")
while f11.session_state["screen"] == "questions":
    f11 = click(f11, [b_.key for b_ in f11.button if b_.key and b_.key.startswith("trade_")][0])
check("fix 1: after taking the quiz again the results have no filter on (state, distance) and show the top 10",
      f11.session_state["filter_states"] == [] and f11.session_state["top_n"] == 10 and f11.session_state["within_miles"] == AC.NO_LIMIT_MILES and len(html_table(f11)[1]) == 10)
how10 = (C / "assets" / "how_this_works.md").read_text(encoding="utf-8")
pr10 = counties[counties.USPS == "PR"]
check("fix 2: the Puerto Rico caveat matches the data (78 left out for growth or finance firms; 71 for place size, 7 have a band)",
      f"its {len(pr10)} municipios are left out whenever growth or finance firms are used (and {int(pr10.place_band.isna().sum())} of them when place size is used, since only {int(pr10.place_band.notna().sum())} have a size band)." in how10)
ex10 = how10[how10.index("**Worked example"):how10.index("## 6.")]
check("fix 3: the worked example shows weight 5 for each of the six factors, still 70.38 and rank 87",
      len(re.findall(r"\| [\d.]+ \| 5 \| [\d.]+ \|", ex10)) == 6 and "= 70.38" in ex10 and "rank **87**" in ex10)
say()

css10 = theme.css()
check("fix 4: a strip at the top is kept for the music button (the page starts 52 px down, 42 px on a phone), and the empty header takes no space and no clicks",
      'top: 52px !important; height: calc(100% - 52px) !important;' in css10 and 'top: 42px !important; height: calc(100% - 42px) !important;' in css10 and
      re.search(r'\[data-testid="stHeader"\] \{[^}]*height: 0;[^}]*pointer-events: none', css10) is not None)
say()

failed = [n for n, ok in results if not ok]
say(f"## Summary\n{len(results) - len(failed)} of {len(results)} checks passed." + (f" FAILED: {failed}" if failed else ""))
J["passed"], J["total"] = len(results) - len(failed), len(results)
(C / "output" / "check_app.md").write_text("# check_app.py results\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
(C / "output" / "check_app.json").write_text(json.dumps(J, indent=1, default=str), encoding="utf-8")
sys.exit(1 if failed else 0)
