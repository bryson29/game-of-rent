"""Shared state and cached data for the site (the part of the app that needs Streamlit).

Everything the visitor chose lives in st.session_state:
  screen         "welcome", "questions" or "results"
  music_on       False until the visitor clicks Begin (or the skip button); the music never starts by itself
  quiz           the question-flow state (quiz.py), plus quiz_history for the Back button
  weights        the ONE weights object: factor key -> whole number 0 to 10. The questions write it, the
                 dropdowns on the results screen edit it, and every tab reads it.
  quiz_weights   the weights the answers gave (to tell "from your answers" from "custom weights")
  home_geoid     None or a 5-character county code;  place_pref  0 (none) or a band 1 to 4
  skipped        True after "Skip the questions": the weights are the equal starting weights, not answers
  top_n, filter_states, within_miles   "Show top" and "Show only" (one set of controls), used by the map, the table and the charts
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import pandas as pd
import streamlit as st

import charts
import factors as F
import fit_score as fs
import quiz as Q

HERE = Path(__file__).resolve().parent                 # the folder of app.py; no path from anyone's laptop
DATA_DIR = HERE / "data_clean"
ASSETS_DIR = HERE / "assets"
BENTON = "05007"
PULASKI = "05119"
NO_LIMIT_MILES = 5000
DEFAULT_WEIGHTS = {k: (5 if k in F.DATA_KEYS else 0) for k in F.ALL_KEYS}


def init_state() -> None:
    """Set the defaults once per visitor session. Safe to call on every run."""
    ss = st.session_state
    ss.setdefault("screen", "welcome")
    ss.setdefault("music_on", False)
    ss.setdefault("panel_open", False)        # the weights panel starts open only after "Skip the questions"
    ss.setdefault("skipped", False)
    ss.setdefault("seed", random.SystemRandom().randrange(1, 10**9))
    ss.setdefault("weights", dict(DEFAULT_WEIGHTS))
    ss.setdefault("quiz_weights", dict(DEFAULT_WEIGHTS))
    ss.setdefault("home_geoid", None)
    ss.setdefault("place_pref", 0)
    ss.setdefault("controls_version", 0)
    ss.setdefault("compare_a", BENTON)
    ss.setdefault("compare_b", PULASKI)
    ss.setdefault("top_n", 10)
    ss.setdefault("filter_states", [])
    ss.setdefault("within_miles", NO_LIMIT_MILES)
    ss.setdefault("top_n_box", ss["top_n"])
    ss.setdefault("filter_states_box", list(ss["filter_states"]))
    ss.setdefault("within_miles_box", ss["within_miles"])


def go(screen: str) -> None:
    st.session_state["screen"] = screen


def reset_filters() -> None:
    """Show top 10, every state, no distance limit: the kept values and the widgets that show them. Without this a filter stays on, unseen,
    after "Start over" (Streamlit forgets the widgets while the results screen is hidden, but not the values they set)."""
    ss = st.session_state
    for name, value in (("top_n", 10), ("filter_states", []), ("within_miles", NO_LIMIT_MILES)):
        ss[name] = value
        ss[f"{name}_box"] = list(value) if isinstance(value, list) else value


def begin_quiz() -> None:
    ss = st.session_state
    ss["quiz"] = Q.new_state(ss["seed"])
    ss["quiz_history"] = []
    ss["music_on"] = True
    go("questions")


def skip_quiz() -> None:
    """'Skip the questions and set the weights myself': straight to the results with every data factor at 5 and nothing else in use."""
    ss = st.session_state
    for k in ("quiz", "quiz_history"):
        ss.pop(k, None)
    ss["weights"], ss["quiz_weights"] = dict(DEFAULT_WEIGHTS), dict(DEFAULT_WEIGHTS)
    ss["home_geoid"], ss["place_pref"] = None, 0
    ss["controls_version"] += 1
    ss["music_on"] = True
    ss["panel_open"] = True
    ss["skipped"] = True
    reset_filters()
    go("results")


def start_over() -> None:
    """Back to the welcome screen with every answer cleared."""
    ss = st.session_state
    for k in ("quiz", "quiz_history"):
        ss.pop(k, None)
    ss["weights"], ss["quiz_weights"] = dict(DEFAULT_WEIGHTS), dict(DEFAULT_WEIGHTS)
    ss["home_geoid"], ss["place_pref"] = None, 0
    ss["seed"] = random.SystemRandom().randrange(1, 10**9)
    ss["controls_version"] += 1
    ss["skipped"] = False
    reset_filters()
    go("welcome")


def finish_quiz() -> None:
    """The last question was answered: the ranked factors become rank weights (fit_score.weights_from_order)."""
    ss = st.session_state
    quiz = ss["quiz"]
    w = Q.weights_from_state(quiz)
    ss["weights"], ss["quiz_weights"] = dict(w), dict(w)
    ss["home_geoid"] = quiz["home_geoid"]
    ss["place_pref"] = int(quiz["place_pref"] or 0)
    ss["controls_version"] += 1
    ss["panel_open"] = False
    ss["skipped"] = False
    reset_filters()
    go("results")


@st.cache_data(show_spinner=False)
def load_counties() -> pd.DataFrame:
    return fs.load_counties(DATA_DIR / "capstone_counties.csv")


@st.cache_data(show_spinner=False)
def load_rent_history() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "rent_history.csv", dtype={"GEOID": str, "month": str})


@st.cache_data(show_spinner=False)
def _read_questions(changed: int) -> dict:
    return json.loads((ASSETS_DIR / "questions.json").read_text(encoding="utf-8"))


def load_questions() -> dict:
    """The question texts, read again whenever the file changes: Streamlit Cloud can update the code of a running app, and an older copy
    held in the cache would then be missing texts the new code asks for."""
    return _read_questions((ASSETS_DIR / "questions.json").stat().st_mtime_ns)


@st.cache_resource(show_spinner=False)
def geojson_features() -> dict:
    """GEOID -> a light GeoJSON feature of assets/counties_2025.geojson, made once and shared (not copied on every run): only the id and the
    shape, so the map sends as little as possible to the browser (the properties are dropped; Plotly matches counties by the feature id)."""
    gj = json.loads((ASSETS_DIR / "counties_2025.geojson").read_text(encoding="utf-8"))
    return {f["id"]: charts.LightFeature({"type": "Feature", "id": f["id"], "geometry": f["geometry"]}) for f in gj["features"]}


def effective_weights() -> dict:
    """The weights the fit score uses: the dropdowns, with distance off when there is no home county and place size off
    when no place size was chosen."""
    w = dict(st.session_state["weights"])
    if not st.session_state["home_geoid"]:
        w[F.DISTANCE_KEY] = 0
    if st.session_state["place_pref"] not in (1, 2, 3, 4):
        w[F.PLACE_KEY] = 0
    return {k: w.get(k, 0) for k in F.ALL_KEYS}


def any_weight(weights: dict) -> bool:
    return any(v > 0 for v in weights.values())


def is_custom() -> bool:
    return dict(st.session_state["weights"]) != dict(st.session_state["quiz_weights"])


@st.cache_data(show_spinner=False)
def _rank(weights_items: tuple, home_geoid, place_pref) -> fs.Ranking:
    return fs.rank_counties(dict(weights_items), home_geoid=home_geoid, counties=load_counties(),
                            place_band=place_pref if place_pref in (1, 2, 3, 4) else None)


def ranking():
    """The ranking for the current answers (None if every weight is 0). Always computed by fit_score.rank_counties."""
    w = effective_weights()
    if not any_weight(w):
        return None
    return _rank(tuple(sorted(w.items())), st.session_state["home_geoid"], st.session_state["place_pref"])


@st.cache_data(show_spinner=False)
def factor_scores_all() -> dict:
    return charts.factor_scores_all(load_counties())


def label_options(counties: pd.DataFrame) -> dict:
    """'County, ST' -> GEOID, sorted by label. Labels are unique (checked in scripts/check_app.py)."""
    lab = counties["NAME"] + ", " + counties["USPS"]
    return dict(sorted(zip(lab, counties["GEOID"]), key=lambda t: t[0]))


def visible_ids(counties: pd.DataFrame) -> set:
    """GEOIDs that pass the current 'Show only' filters (all counties, ranked or not)."""
    ss = st.session_state
    probe = pd.DataFrame({"GEOID": counties["GEOID"], "state": counties["USPS"]})
    miles = ss["within_miles"] if (ss["home_geoid"] and ss["within_miles"] < NO_LIMIT_MILES) else None
    return set(fs.filter_table(probe, counties, states=ss["filter_states"], home_geoid=ss["home_geoid"], within_miles=miles)["GEOID"])


def shown_table(table: pd.DataFrame, counties: pd.DataFrame) -> pd.DataFrame:
    """The ranked table after the 'Show only' filters. Hides rows only: scores and ranks stay national."""
    ss = st.session_state
    miles = ss["within_miles"] if (ss["home_geoid"] and ss["within_miles"] < NO_LIMIT_MILES) else None
    return fs.filter_table(table, counties, states=ss["filter_states"], home_geoid=ss["home_geoid"], within_miles=miles)
