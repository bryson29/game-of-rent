"""Screen 2, the questions: one at a time, in the middle of the page, with a progress line, a Back button and large answer cards.

The cards wrap their text and grow; the cards of one row have the same height (theme.py). A trade-off card shows the factor's
emblem and short label under the scenario so the visitor sees which factor each side is.
"""
import streamlit as st

import app_common as AC
import factors as F
import quiz as Q
import site_lib as SL
import theme


# ------------------------------------------------------------------ callbacks (they change the quiz state, then the page reruns)
def _record():
    ss = st.session_state
    ss["quiz_history"].append(Q.snapshot(ss["quiz"]))


def back():
    ss = st.session_state
    if ss["quiz_history"]:
        ss["quiz"] = ss["quiz_history"].pop()
    else:
        AC.go("welcome")


def _stale(stage):
    """True when a click arrives for a question the visitor has already answered. That happens when a button is pressed twice before the page
    has redrawn (a slow connection makes it likely): the second click must do nothing, not raise an error."""
    return st.session_state["quiz"]["stage"] != stage


def pick_home(geoid):
    if _stale(Q.HOME):
        return
    _record()
    Q.answer_home(st.session_state["quiz"], geoid)


def pick_distance(weight):
    if _stale(Q.DISTANCE):
        return
    _record()
    Q.answer_distance(st.session_state["quiz"], weight)


def pick_place(pref):
    if _stale(Q.PLACE):
        return
    _record()
    Q.answer_place(st.session_state["quiz"], pref)
    _maybe_finish()


def pick_place_weight(weight):
    if _stale(Q.PLACE_WEIGHT):
        return
    _record()
    Q.answer_place_weight(st.session_state["quiz"], weight)
    _maybe_finish()


def pick_trade(factor):
    quiz = st.session_state["quiz"]
    if _stale(Q.TRADE) or factor not in (Q.current_pair(quiz)["left"], Q.current_pair(quiz)["right"]):
        return                                       # a stale click: the pair on the screen has already been answered
    _record()
    Q.answer_trade(quiz, factor)
    _maybe_finish()


def _maybe_finish():
    if Q.done(st.session_state["quiz"]):
        AC.finish_quiz()


def card(col, label, key, on_click, args, chip_key=None):
    """A large clickable answer card; under it, if chip_key is given, the emblem and short label of the factor it stands for."""
    with col:
        st.button(label, key=key, on_click=on_click, args=args, width="stretch")
        if chip_key:
            st.markdown(f'<div class="gor-chipbox">{theme.factor_chip(chip_key, F.FACTORS[chip_key].label, 40)}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ the screen
def render():
    ss = st.session_state
    quiz = ss["quiz"]
    qs = AC.load_questions()
    counties = AC.load_counties()
    n, total = Q.progress(quiz)
    with st.container(key="banner"):
        st.title(qs["welcome"]["title"])
    _, mid, _ = st.columns([1, 8, 1])
    with mid:
        top = st.columns([4, 1])
        top[0].caption(f"Question {n} of at most {total}")
        top[1].button("Back", key="back", on_click=back, width="stretch")
        st.progress(min(1.0, (n - 1) / total))
        stage = quiz["stage"]

        if stage == Q.HOME:
            t = qs["home"]
            st.header(t["question"])
            st.write(t["help"])
            states = SL.states_by_name(counties["USPS"])
            state = st.selectbox("Home state", ["(choose a state)"] + states, key="q_home_state",
                                 format_func=lambda c: c if c == "(choose a state)" else SL.state_label(c))
            geoid = None
            if state != "(choose a state)":
                sub = counties[counties.USPS == state].sort_values("NAME")
                names = dict(zip(sub["GEOID"], sub["NAME"]))
                opts = ["(choose a county)"] + list(sub["GEOID"])
                pick = st.selectbox("Home county", opts, format_func=lambda g: g if g == "(choose a county)" else names[g], key=f"q_home_county_{state}")
                geoid = None if pick == "(choose a county)" else pick
            with st.container(key="answer_cards"):
                cols = st.columns(2)
                with cols[0]:
                    st.button(t["use_button"], key="home_use", disabled=geoid is None, on_click=pick_home, args=(geoid,), width="stretch")
                card(cols[1], t["none_card"], "home_none", pick_home, (None,))

        elif stage == Q.DISTANCE:
            t = qs["distance"]
            h = counties.loc[counties.GEOID == quiz["home_geoid"]].iloc[0]
            st.header(t["question"])
            st.write(f"Home: {h['NAME']}, {h['USPS']}.")
            with st.container(key="answer_cards"):
                cols = st.columns(3)
                for col, w in zip(cols, (Q.A_LOT, Q.A_LITTLE, Q.NOT_USED)):
                    card(col, t["cards"][str(w)], f"dist_{w}", pick_distance, (w,))

        elif stage == Q.PLACE:
            t = qs["place"]
            st.header(t["question"])
            with st.container(key="answer_cards"):
                row1, row2 = st.columns(3), st.columns(3)
                for slot, key in zip(row1 + row2, ["1", "2", "3", "4", "0"]):
                    card(slot, t["cards"][key], f"place_{key}", pick_place, (int(key),))

        elif stage == Q.PLACE_WEIGHT:
            t = qs["place_weight"]
            st.header(t["question"])
            st.write(f"Your choice: {F.PLACE_BANDS[quiz['place_pref']]}.")
            with st.container(key="answer_cards"):
                cols = st.columns(2)
                for col, w in zip(cols, (Q.A_LOT, Q.A_LITTLE)):
                    card(col, t["cards"][str(w)], f"placew_{w}", pick_place_weight, (w,))

        elif stage == Q.TRADE:
            pair = Q.current_pair(quiz)
            st.header(qs["pairs"][pair["pair_key"]]["question"])
            st.write(qs["tradeoff"]["help"])
            with st.container(key="answer_cards"):
                cols = st.columns(2)
                for col, key in zip(cols, (pair["left"], pair["right"])):
                    card(col, Q.card_text(qs, quiz, key, pair), f"trade_{key}", pick_trade, (key,), chip_key=key)
