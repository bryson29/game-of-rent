"""Screen 3, the results: the banner, a summary of the answers, "Your coat of arms and weights", and three tabs.

Only the tab that is open is drawn (st.tabs with on_change="rerun" and each tab's .open), so the map and the charts of one tab are
not rebuilt while the visitor is on another tab.
"""
import streamlit as st

import app_common as AC
import factors as F
import site_lib as SL
import theme
from views import tab_compare, tab_how, tab_ranking

TAB_NAMES = ["Your ranking", "Compare two counties", "How this works"]


def _home_picker(counties, ver):
    ss = st.session_state
    NONE = "Home doesn't matter to me"
    states = [NONE] + SL.states_by_name(counties["USPS"])
    cur = ss["home_geoid"]
    cur_state = counties.loc[counties.GEOID == cur, "USPS"].iloc[0] if cur else None
    state = st.selectbox("Home state", states, index=states.index(cur_state) if cur_state else 0, key=f"r_home_state_{ver}",
                         format_func=lambda c: c if c == NONE else SL.state_label(c))
    if state == NONE:
        ss["home_geoid"] = None
        return
    sub = counties[counties.USPS == state].sort_values("NAME")
    names = dict(zip(sub["GEOID"], sub["NAME"]))
    PH = "(choose a county)"
    opts = [PH] + list(sub["GEOID"])
    pick = st.selectbox("Home county", opts, index=opts.index(cur) if cur in opts else 0, format_func=lambda g: g if g == PH else names[g],
                        key=f"r_home_county_{state}_{ver}")
    ss["home_geoid"] = None if pick == PH else pick


def _answers_lines(counties, qs):
    """The lines of 'Your answers' for the weights now in force: (left column, right column)."""
    ss = st.session_state
    eff = AC.effective_weights()
    home = ss["home_geoid"]
    h = counties.loc[counties.GEOID == home].iloc[0] if home else None
    place = F.PLACE_BANDS.get(ss["place_pref"], "No preference").split(" (")[0]
    top, tied, balanced = SL.arms(eff, (ss.get("quiz") or {}).get("order"))
    if AC.is_custom():
        source = qs["results"]["custom"]
    else:
        source = qs["results"]["starting"] if ss["skipped"] else qs["results"]["from_answers"]
    if top:
        top_line = F.FACTORS[top].label + SL.tied_text(tied)
    else:
        top_line = "none (every weight in use is the same)" if balanced else "none (every weight is 0)"
    left = [f"**Home:** {h['NAME']}, {h['USPS']}" if h is not None else "**Home:** home doesn't matter to me",
            f"**Distance to home:** {'weight ' + str(eff[F.DISTANCE_KEY]) if eff[F.DISTANCE_KEY] else 'not used'}",
            f"**Place size:** {place}" + (f", weight {eff[F.PLACE_KEY]}" if eff[F.PLACE_KEY] else ", not used" if ss["place_pref"] in (1, 2, 3, 4) else "")]
    right = [f"**Your top factor:** {top_line}", f"**Weights:** {source}"]
    return left, right, (top, tied, balanced)


def _plaque(emblem_name, alt, label, name, motto):
    return (f'<div class="gor-arms">{theme.emblem(emblem_name, 120, alt)}<div class="label">{label}</div>'
            f'<div class="plaque"><div class="name">{name}</div><div class="motto">&ldquo;{motto}&rdquo;</div></div></div>')


def _arms(box, arms, qs):
    """Your coat of arms: the emblem of the factor with the most weight, large, and its motto; a neutral "Balanced" one when every weight
    in use is the same; "(tied with X)" on the label when the highest weight is shared."""
    top, tied, balanced = arms
    with box:
        if top:
            st.markdown(_plaque(top, "Your coat of arms: " + F.FACTORS[top].label, "YOUR COAT OF ARMS" + SL.tied_text(tied), F.FACTORS[top].label.upper(),
                                qs["mottos"][top]), unsafe_allow_html=True)
        elif balanced:
            st.markdown(_plaque("crossed_swords", "Your coat of arms: Balanced", "YOUR COAT OF ARMS", "BALANCED", qs["mottos"]["balanced"]),
                        unsafe_allow_html=True)
        else:
            st.markdown('<div class="gor-arms"><div class="label">YOUR COAT OF ARMS</div><div class="plaque"><div class="motto">Raise a weight to earn one.</div></div></div>', unsafe_allow_html=True)


def _controls(counties, qs, ver):
    """Home and place-size pickers, one dropdown per factor and the weights table. The definition of each factor and what higher or lower
    means are written here, once; everywhere else the site shows only a factor's label and unit."""
    ss = st.session_state
    eff = AC.effective_weights()
    c1, c2 = st.columns(2)
    with c1:
        _home_picker(counties, ver)
    with c2:
        opts = [0, 1, 2, 3, 4]
        ss["place_pref"] = st.selectbox("Place size you prefer", opts, index=opts.index(ss["place_pref"]), key=f"r_place_{ver}",
                                        format_func=lambda b: "No preference" if b == 0 else F.PLACE_BANDS[b])
    st.caption("Change any number below and the ranking updates at once. 0 means the factor is not used.")
    weights = dict(ss["weights"])
    for i in range(0, len(F.ALL_KEYS), 4):
        cols = st.columns(4)
        for col, k in zip(cols, F.ALL_KEYS[i:i + 4]):
            f = F.FACTORS[k]
            needs = (k == F.DISTANCE_KEY and not ss["home_geoid"]) or (k == F.PLACE_KEY and ss["place_pref"] not in (1, 2, 3, 4))
            with col:
                st.markdown(f'<div class="gor-factor">{theme.emblem(k, 40, "")}<div class="meta"><b>{f.label}</b></div></div>', unsafe_allow_html=True)
                weights[k] = st.selectbox(f"Weight for {f.label} (0 to 10)", list(range(11)), index=int(weights[k]), key=f"wd_{k}_{ver}", label_visibility="collapsed")
                st.caption(f"{f.description} Unit: {f.unit}. Better when: {f.better_when}. {qs['weight_help'][k]}" + (" Choose it above first." if needs else ""))
    ss["weights"] = weights
    eff = AC.effective_weights()
    st.markdown("**The weights used**")
    st.dataframe(SL.weights_table(eff, ss["home_geoid"], ss["place_pref"]), hide_index=True, width="stretch", key="weights_table", row_height=30,
                 column_config={"Share of the total weight (%)": st.column_config.NumberColumn(format="%.1f%%")})
    st.caption("Each weight divided by the sum of the weights in use gives its share. The fit score uses exactly these weights.")


def render():
    ss = st.session_state
    counties = AC.load_counties()
    qs = AC.load_questions()
    ver = ss["controls_version"]
    with st.container(key="banner"):
        head = st.columns([7, 1])
        head[0].title(qs["welcome"]["title"])
        head[1].button("Start over", key="start_over", type="tertiary", on_click=AC.start_over)

    with st.container(border=True):                       # drawn first on the page, filled after the controls so it always shows the current weights
        st.subheader(qs["results"]["banner"])
        c_arms, c_left, c_right = st.columns([1.3, 2, 2])
        arms_box, left_box, right_box = c_arms.container(), c_left.container(), c_right.container()
        with st.expander("Change your weights, home county, or place size, and see what each factor means", expanded=ss["panel_open"]):
            _controls(counties, qs, ver)
    left, right, arms = _answers_lines(counties, qs)
    _arms(arms_box, arms, qs)
    for box, lines in ((left_box, left), (right_box, right)):
        with box:
            st.markdown("**" + qs["results"]["summary"] + "**" if box is left_box else "&nbsp;")
            for ln in lines:
                st.markdown(f"- {ln}")

    tabs = st.tabs(TAB_NAMES, key="main_tabs", on_change="rerun")
    t_rank, t_cmp, t_how = tabs
    with t_rank:
        if t_rank.open:
            tab_ranking.render()
    with t_cmp:
        if t_cmp.open:
            tab_compare.render()
    with t_how:
        if t_how.open:
            tab_how.render()
