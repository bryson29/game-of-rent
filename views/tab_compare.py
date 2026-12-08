"""Tab 2, Compare two counties: pickers, plain sentences, side-by-side table, fit scores, chart 3 (scores) and chart 4 (rent).
When the distance or place-size weight is above 0, those two factors are listed too."""
import streamlit as st

import app_common as AC
import charts
import factors as F
import site_lib as SL
import theme


def render():
    ss = st.session_state
    counties = AC.load_counties()
    history = AC.load_rent_history()
    options = AC.label_options(counties)                 # 'County, ST' -> GEOID
    labels = list(options)
    by_geoid = {g: l for l, g in options.items()}

    st.markdown(theme.swords_heading("Compare two counties"), unsafe_allow_html=True)
    st.caption("Pick any two counties. Type in a box to search, for example \"Benton\".")
    c1, c2 = st.columns(2)
    a_label = c1.selectbox("County A", labels, index=labels.index(by_geoid[ss["compare_a"]]), key="cmp_a_box")
    b_label = c2.selectbox("County B", labels, index=labels.index(by_geoid[ss["compare_b"]]), key="cmp_b_box")
    ga, gb = options[a_label], options[b_label]
    ss["compare_a"], ss["compare_b"] = ga, gb
    ra = counties.loc[counties.GEOID == ga].iloc[0]
    rb = counties.loc[counties.GEOID == gb].iloc[0]
    na, nb = ra["NAME"], rb["NAME"]
    if na == nb:                                          # same name in two states: add the state so the sentences are clear
        na, nb = a_label, b_label
    if ga == gb:
        st.info("You picked the same county twice. Pick two different counties to compare.")

    r = AC.ranking()
    used = r.summary["factors_used"] if r is not None else []     # distance and place size are listed only when their weight is above 0
    home, place = ss["home_geoid"], ss["place_pref"]
    st.header("In plain words")
    sent, missing = [], []
    for k in SL.compare_keys(used):
        v = SL.factor_values(counties, k, home, place)
        va, vb = v[ga], v[gb]
        if va != va or vb != vb:                                  # NaN != NaN: at least one county has no value
            missing.append(F.FACTORS[k].label)
        else:
            sent.append(SL.compare_sentence(k, na, nb, float(va), float(vb), ra[F.PLACE_COLUMN], rb[F.PLACE_COLUMN]))
    if sent:
        for t in sent:
            st.markdown(f"- {t}")
    else:
        st.write("These two counties have no factor in common with a value.")
    if missing:
        st.caption("No sentence for: " + ", ".join(missing) + " (at least one of the two counties has no value).")

    st.header("Side by side")
    st.dataframe(SL.side_by_side(counties, ga, gb, na, nb, used, home, place), hide_index=True, width="stretch", key="side_by_side")
    st.caption("\"no data\" means the county has no value; it is never shown as 0. The US median is the middle value over all counties "
               f"that have a value (n is in each cell). {SL.SOURCES_NOTE}")

    st.header("Fit score under your weights")
    if r is None:
        st.write("Every weight is 0, so there is no fit score. Raise a number above.")
    else:
        rk = r.table.set_index("GEOID")
        fc = st.columns(2)
        for col, gid, nm in ((fc[0], ga, na), (fc[1], gb, nb)):
            with col.container(border=True):
                st.markdown(f"**{nm}**")
                if gid in rk.index:
                    row = rk.loc[gid]
                    st.markdown(f"Rank **{int(row['rank'])}** of {r.summary['counties_ranked']:,}; fit score **{row['fit_score']:.1f}** out of 100.")
                else:
                    why = SL.unranked_reason(counties, gid, used)
                    st.markdown(f"**Not ranked** under your weights: no value for {why or 'a factor in use'}.")
        st.caption(f"Weights in use: {SL.weights_sentence(r.summary)}.")

    st.header("Who wins on each factor")
    fig3, d3, f3 = charts.chart_scores(AC.factor_scores_all(), counties, ga, na, gb, nb, ranking=r, home_geoid=home, place_pref=place, show_title=False)
    st.plotly_chart(fig3, width="stretch", key="chart_scores")
    st.caption(scores_caption(f3) + f" {SL.SOURCES_NOTE}")

    st.header("Rent over time")
    no_rent = [nm for gid, nm in ((ga, na), (gb, nb)) if history[history.GEOID == gid].empty]
    for nm in no_rent:
        st.info(f"{nm} has no rent data (Zillow does not cover every county), so no line is drawn for it.")
    fig4, d4, f4 = charts.chart_rent(history, [(ga, na), (gb, nb)], show_title=False)
    if f4["marks"]:
        st.plotly_chart(fig4, width="stretch", key="chart_rent")
        spans = "; ".join(f"{nm}: {a} to {b}" for nm, a, b in f4["drawn"])
        st.caption(f"Typical monthly rent in dollars, first and last month drawn: {spans}. A month with no value is a gap, not zero. "
                   f"Source: Zillow Observed Rent Index, county file, pulled {SL.ZILLOW_DATE}.")
    else:
        st.write("Neither county has rent data, so there is no rent chart.")


def scores_caption(facts: dict) -> str:
    """Says exactly which set of counties each county's bars are scored among."""
    n = facts["n_ranked"]
    by_factor = "; ".join(f"{k} {v:,}" for k, v in facts["n_by_factor"].items())
    parts = ["Each bar is one county's score on one factor, 0 to 100, with the direction applied (100 is best)."]
    ranked = [g["county"] for g in facts["groups"] if g["ranked"]]
    unranked = [g["county"] for g in facts["groups"] if not g["ranked"]]
    if ranked:
        parts.append(f"{' and '.join(dict.fromkeys(ranked))} (solid bars): scored among the {n:,} ranked counties under your weights, the same scores "
                     "the fit score uses, so the weighted average of a county's bars is its fit score.")
    if unranked:
        why = "no fit score can be made when every weight is 0" if not n else "not ranked under your weights"
        parts.append(f"{' and '.join(dict.fromkeys(unranked))} (lighter, hatched bars): {why}, so each bar is scored among all counties with a value for "
                     f"that factor and does not add up to a fit score. Counties with a value, by factor: {by_factor}. A factor with no bar has no value.")
    if n:
        parts.append("Only factors with a weight above 0 are drawn.")
    return " ".join(parts)
