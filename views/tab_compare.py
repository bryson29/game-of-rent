"""Tab 2, Compare two counties: pickers, plain sentences, side-by-side table, fit scores, chart 3 (scores) and chart 4 (rent)."""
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

    st.header("In plain words")
    sent, missing = [], []
    for k in F.DATA_KEYS:
        col = F.FACTORS[k].column
        if ra[col] != ra[col] or rb[col] != rb[col]:          # NaN != NaN: at least one county has no value
            missing.append(F.FACTORS[k].label)
        else:
            sent.append(SL.compare_sentence(k, na, nb, float(ra[col]), float(rb[col])))
    if sent:
        for t in sent:
            st.markdown(f"- {t}")
    else:
        st.write("These two counties have no factor in common with a value.")
    if missing:
        st.caption("No sentence for: " + ", ".join(missing) + " (at least one of the two counties has no value).")

    st.header("Side by side")
    st.dataframe(SL.side_by_side(counties, ga, gb, na, nb), hide_index=True, width="stretch", key="side_by_side")
    st.caption("\"no data\" means the county has no value; it is never shown as 0. The US median is the middle value over all counties "
               f"that have a value (n is in each cell). {SL.SOURCES_NOTE}")

    st.header("Fit score under your weights")
    r = AC.ranking()
    if r is None:
        st.write("Every weight is 0, so there is no fit score. Raise a number above.")
    else:
        rk = r.table.set_index("GEOID")
        used = r.summary["factors_used"]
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

    fig3, d3, f3 = charts.chart_scores(AC.factor_scores_all(), counties, ga, na, gb, nb)
    st.plotly_chart(fig3, width="stretch", key="chart_scores")
    n_txt = "; ".join(f"{k} {v:,}" for k, v in f3["n_by_factor"].items())
    st.caption(f"Each bar is the county's score on one factor (100 is best, direction applied). This is the same 0-to-100 score the fit score uses, "
               f"computed among every county with a value for that factor (ties are left out). A factor with no bar means the county has no value. "
               f"Counties with a value, by factor: {n_txt}. {SL.SOURCES_NOTE}")

    st.header("Rent over time")
    no_rent = [nm for gid, nm in ((ga, na), (gb, nb)) if history[history.GEOID == gid].empty]
    for nm in no_rent:
        st.info(f"{nm} has no rent data (Zillow does not cover every county), so no line is drawn for it.")
    fig4, d4, f4 = charts.chart_rent(history, [(ga, na), (gb, nb)])
    if f4["marks"]:
        st.plotly_chart(fig4, width="stretch", key="chart_rent")
        spans = "; ".join(f"{nm}: {a} to {b}" for nm, a, b in f4["drawn"])
        st.caption(f"Monthly rent, first and last month drawn: {spans}. A month with no value is a gap, not zero. "
                   f"Source: Zillow Observed Rent Index, county file, pulled {SL.ZILLOW_DATE}.")
    else:
        st.write("Neither county has rent data, so there is no rent chart.")
