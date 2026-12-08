"""The one set of "Show top" and "Show only" controls, in the Filters panel of the ranking tab.

The values are kept in st.session_state ("top_n", "filter_states", "within_miles"), which outlives the widgets (Streamlit forgets a widget's
value while its tab is not drawn), and the map, the table and the charts all read them, so they always show the same set. The filters only
HIDE counties; scores and ranks stay national (fit_score.filter_table).
"""
import streamlit as st

import app_common as AC
import site_lib as SL


def _keep(canon):
    st.session_state[canon] = st.session_state[f"{canon}_box"]


def show_controls(counties):
    """Draw 'Show top' (10, 25, 50) and the 'Show only' filters. Returns nothing; read st.session_state."""
    ss = st.session_state
    cols = st.columns([2, 3, 3])
    cols[0].radio("Show top", [10, 25, 50], horizontal=True, key="top_n_box", on_change=_keep, args=("top_n",))
    states = SL.states_by_name(counties["USPS"])
    cols[1].multiselect("Show only these states (empty = all states)", states, format_func=SL.state_label, key="filter_states_box",
                        on_change=_keep, args=("filter_states",))
    if ss["home_geoid"]:
        cols[2].slider("Within this many miles of home (5,000 = no limit)", 50, AC.NO_LIMIT_MILES, step=50, key="within_miles_box",
                       on_change=_keep, args=("within_miles",))
    else:
        cols[2].caption("Choose a home county above to filter by distance from home.")


def filter_note(n_ranked, n_shown):
    ss = st.session_state
    active = bool(ss["filter_states"]) or (ss["home_geoid"] and ss["within_miles"] < AC.NO_LIMIT_MILES)
    if active:
        st.info(f"Ranks are among all {n_ranked:,} ranked counties; the filter only hides counties. Showing {n_shown:,} of them.")
    else:
        st.caption(f"Ranks are among all {n_ranked:,} ranked counties. The Show only filters hide counties but never change scores or ranks.")
