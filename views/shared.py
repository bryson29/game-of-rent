"""Controls shared by the map and the ranking table: "Show top" and the "Show only" filters.

The same value is kept in st.session_state ("top_n", "filter_states", "within_miles") and mirrored into the widget that
shows it (one above the map with the filters, one above the table with "Show top"), so changing it in one place changes the
other and the table and the map always show the same set. The filters only HIDE counties; scores and ranks stay national
(fit_score.filter_table).
"""
import streamlit as st

import app_common as AC

PREFIXES = ("rank", "map")


def _sync(canon):
    def cb(src):
        ss = st.session_state
        ss[canon] = ss[src]
        for p in PREFIXES:
            ss[f"{canon}_{p}"] = ss[canon]
    return cb


def show_controls(prefix, counties, filters=True):
    """Draw 'Show top' (10, 25, 50) and, if filters is True, the 'Show only' filters. Returns nothing; read st.session_state."""
    ss = st.session_state
    cols = st.columns([2, 3, 3])
    cols[0].radio("Show top", [10, 25, 50], horizontal=True, key=f"top_n_{prefix}", on_change=_sync("top_n"), args=(f"top_n_{prefix}",))
    if not filters:
        return
    states = sorted(counties["USPS"].unique())
    cols[1].multiselect("Show only these states (empty = all states)", states, key=f"filter_states_{prefix}",
                        on_change=_sync("filter_states"), args=(f"filter_states_{prefix}",))
    if ss["home_geoid"]:
        cols[2].slider("Within this many miles of home (5,000 = no limit)", 50, AC.NO_LIMIT_MILES, step=50, key=f"within_miles_{prefix}",
                       on_change=_sync("within_miles"), args=(f"within_miles_{prefix}",))
    else:
        cols[2].caption("Choose a home county above to filter by distance from home.")


def filter_note(n_ranked, n_shown):
    ss = st.session_state
    active = bool(ss["filter_states"]) or (ss["home_geoid"] and ss["within_miles"] < AC.NO_LIMIT_MILES)
    if active:
        st.info(f"Ranks are among all {n_ranked:,} ranked counties; the filter only hides counties. Showing {n_shown:,} of them.")
    else:
        st.caption(f"Ranks are among all {n_ranked:,} ranked counties. The Show only filters hide counties but never change scores or ranks.")
