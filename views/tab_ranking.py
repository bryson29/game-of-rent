"""Tab 1, Your ranking, from top to bottom: the top three, the map, the ranking table, "Why each county made your top N" and "Pay against rent"."""
import streamlit as st

import app_common as AC
import charts
import factors as F
import site_lib as SL
import theme
from views import shared


def _top_three(shown, used):
    st.header("Your top three")
    n = min(3, len(shown))
    cols = st.columns([1.5, 1, 1][:n])
    for i, (col, (_, row)) in enumerate(zip(cols, shown.head(3).iterrows())):
        col.markdown(SL.top_card_html(row, used, place=i + 1), unsafe_allow_html=True)
    st.markdown('<div class="gor-gap"></div>', unsafe_allow_html=True)         # clear space between the top three and the map below


def render():
    counties = AC.load_counties()
    ss = st.session_state
    r = AC.ranking()
    if r is None:
        st.warning("Every weight is 0, so no factor is used and there is nothing to rank. Raise at least one number above.")
        return
    s, table, used = r.summary, r.table, r.summary["factors_used"]
    st.markdown(f"**{s['counties_ranked']:,} of {s['counties_total']:,} counties are ranked.** {SL.left_out_sentence(s)}")
    st.markdown(f"**Weights in use:** {SL.weights_sentence(s)}.")
    if s["home_geoid"]:
        h = counties.loc[counties.GEOID == s["home_geoid"]].iloc[0]
        st.caption(f"Home county for the distance factor: {h['NAME']}, {h['USPS']}.")
    if s["place_band"]:
        st.caption(f"Place size you chose: {F.PLACE_BANDS[s['place_band']]}.")
    if table.empty:
        st.warning("No county has a value for every factor in use, so nothing can be ranked. Set one of the weights to 0.")
        return

    with st.container(border=True, key="filters"):
        st.subheader("Filters")
        st.caption("Filters hide counties; they do not change scores.")
        shared.show_controls(counties)
        shown = AC.shown_table(table, counties)
        shared.filter_note(s["counties_ranked"], len(shown))
    top_n = ss["top_n"]
    if shown.empty:
        st.warning("No ranked county matches these filters. Widen the filters above.")
        return

    # 1. the top three
    _top_three(shown, used)

    # 2. the map
    top = shown.head(top_n)
    visible = AC.visible_ids(counties)
    fig_m, data_m, facts_m = charts.chart_map(AC.geojson_features(), table, used, counties, visible, top_n, home_geoid=ss["home_geoid"],
                                              n_ranked=s["counties_ranked"], top_rows=top, show_title=False, show_legend=False)
    st.markdown(f"### {fig_m.layout.meta['title']}")
    with st.container(key="chart_map"):                      # the frame: the map, its color bar and its legend
        st.plotly_chart(fig_m, width="stretch", key="chart_map_plot", config=charts.MAP_CONFIG)
        st.markdown(SL.map_legend_html(facts_m["legend"]), unsafe_allow_html=True)
    st.caption(f"Each ranked county is colored by its fit score (0 to 100; {s['counties_ranked']:,} counties ranked), from light blue (low) to deep navy (high). "
               f"The top {len(top)} counties, the same ones as in the table below, are crimson with a strong outline; the star marks the #1 county"
               f"{' and the green county is your home' if ss['home_geoid'] else ''}. "
               f"Gray counties are not ranked: they have no data for a factor you chose ({s['counties_left_out']:,} counties). "
               f"Puerto Rico is outside the map view. Hover over a county for its rank, fit score and each factor in use with its unit. "
               f"Use the zoom in, zoom out and reset buttons at the top right of the map; the scroll wheel and dragging do not move it. "
               f"{SL.SOURCES_NOTE} Boundaries: Census Bureau 2025 cartographic boundary file. Data table built {SL.DATA_DATE}.")

    # 3. the ranking table, condensed
    st.header("The ranking")
    st.markdown(SL.ranking_html(shown, used, top_n), unsafe_allow_html=True)
    st.caption(f"Ranked by fit score out of 100 under your weights; counties with the same fit score share a rank. "
               f"The unit of each factor is under its name. n = {s['counties_ranked']:,} ranked counties; the table shows the top {min(top_n, len(shown))}. "
               f"{SL.SOURCES_NOTE}")

    # 4. why each county made the top N
    fig1, d1, f1 = charts.chart_top(shown, used, top_n, show_legend=False)
    st.markdown(f"### {fig1.layout.title.text}")
    st.markdown(theme.legend_html([(k, F.FACTORS[k].label, charts.PALETTE[k]) for k in used]), unsafe_allow_html=True)
    fig1.update_layout(title_text="")
    st.plotly_chart(fig1, width="stretch", key="chart_top")
    st.caption(f"Each bar is one county's fit score for your top {f1['counties']}, split into the points each factor adds "
               f"(weight times score, divided by the total weight); the pieces add up to the fit score. "
               f"{f1['marks']} bar pieces drawn. {SL.SOURCES_NOTE} Data table built {SL.DATA_DATE}.")

    # 5. pay against rent
    st.header("Pay against rent")
    fig2, d2, f2 = charts.chart_pay_rent(counties, table, top, home_geoid=ss["home_geoid"], show_title=False)
    st.plotly_chart(fig2, width="stretch", key="chart_pay_rent")
    if f2["top_key"]:
        st.markdown(SL.top_key_html(f2["top_key"]), unsafe_allow_html=True)
    both_in_use = "rent_burden" in used and "finance_pay" in used
    note = "" if both_in_use else (" Rent burden or finance salary is not one of the factors you use, so this chart is drawn from the data for those two factors anyway;"
                                   f" {f2['n_ranked_left_off']:,} ranked counties have no value for one of them and are left off.")
    if both_in_use and f2["n_ranked_left_off"]:
        note = f" {f2['n_ranked_left_off']:,} ranked counties have no value for one of the two and are left off."
    home_note = " Your home county is the green diamond." if f2["home_drawn"] else ""
    if f2["n_outside"]:
        name, rb, fp = f2["largest_outside"]
        note += (f" The axes are cut so that the crowd of counties can be read: {f2['n_outside']:,} ranked counties fall outside them "
                 f"(the largest is {name}, with finance salary of ${fp:,.0f} and rent burden of {rb:.1f}%).")
    if f2["top_drawn"] > f2["numbered"]:
        top_note = (f"The {f2['top_drawn']} crimson markers are your top counties: the first {f2['numbered']} are numbered by rank (the key under the chart "
                    "gives their names), the others are smaller dots without numbers; hover over any marker for its name; ")
    else:
        top_note = (f"The {f2['top_drawn']} crimson markers are your top counties, numbered by rank (the key under the chart gives the names; hover for the "
                    "full name); ")
    st.caption(f"Each dot is one ranked county (n = {f2['marks']:,} dots drawn of {f2['n_ranked']:,} ranked). {top_note}"
               f"all other ranked counties are small and gray.{home_note} The dashed lines are at the median rent burden ({f2['median_rent_burden']:.1f}% of income) and the median "
               f"finance salary (${f2['median_finance_pay']:,.0f} a year) of the {f2['n_drawn_ranked']:,} ranked counties with both values, so half of those counties are on each side of each line; "
               f"the four areas they make are tinted and labeled: more pay or less pay, less rent or more rent.{note} "
f"Finance salary: BLS Quarterly Census of Employment and Wages, 2025. Rent burden: Zillow Observed Rent Index (September 2026) and USDA ERS median household income (2022). "
               f"Data table built {SL.DATA_DATE}.")
