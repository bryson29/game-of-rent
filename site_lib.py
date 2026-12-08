"""Plain helpers for the site (no Streamlit here, so they can be tested and reused).

Nothing in this file re-implements a rule of the fit score: every score, weight and
rank comes from fit_score.py, every label, unit, direction and format from factors.py.
"""
from __future__ import annotations

import html
import math

import pandas as pd

import factors as F
import fit_score as fs
import theme

DATA_DATE = "2026-11-24"        # the day data_clean/capstone_counties.csv was last built
ZILLOW_DATE = "2026-11-03"      # the day the Zillow file was pulled
SOURCES_NOTE = "Each factor's source and date are on the How this works page."
NUMBERED_TOP = 10               # "Pay against rent" writes rank numbers on this many top markers at most

# state names as the Census Bureau's county population file spells them (checked against it in handoff 09), plus Puerto Rico
STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
    "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey",
    "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "PR": "Puerto Rico", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming"}


def state_label(code: str) -> str:
    """'AR' -> 'Arkansas (AR)', so typing the name or the two letters finds it."""
    return f"{STATE_NAMES[code]} ({code})"


def states_by_name(codes) -> list:
    return sorted(set(codes), key=lambda c: STATE_NAMES[c])


def arms(weights: dict, quiz_order=None) -> tuple:
    """Which coat of arms the weights earn: (top factor key or None, other keys tied with it, balanced).
    balanced: two or more factors are in use and every one has the same weight, so there is no top factor.
    A tie for the highest weight (but not all) goes to the factor the quiz ranked first; factors the quiz did not rank (distance, place size,
    or every factor after "Skip") follow in the order of the factor table."""
    used = [k for k in F.ALL_KEYS if weights.get(k, 0) > 0]
    if not used:
        return None, [], False
    if len(used) > 1 and len({weights[k] for k in used}) == 1:
        return None, [], True
    order = list(quiz_order or [])
    best = max(weights[k] for k in used)
    tied = sorted((k for k in used if weights[k] == best), key=lambda k: (order.index(k) if k in order else len(order), F.ALL_KEYS.index(k)))
    return tied[0], tied[1:], False


def tied_text(others: list) -> str:
    """'' or ' (tied with Growth)' or ' (tied with Growth and Rent burden)'."""
    if not others:
        return ""
    names = [F.FACTORS[k].label for k in others]
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f" (tied with {joined})"


def factor_header(key: str) -> str:
    """Plain column header with the unit, e.g. 'Finance salary (average annual pay ..., $)'."""
    f = F.FACTORS[key]
    return f"{f.label} ({f.unit})"


def county_label(name: str, state: str) -> str:
    return f"{name}, {state}"


def weights_table(weights: dict, home_geoid, place_pref=0) -> pd.DataFrame:
    """The table 'The weights used' from the same Weights object the fit score uses."""
    w = fs.Weights({k: v for k, v in weights.items()})
    pct = w.percents
    rows = []
    for k in F.ALL_KEYS:
        v = weights.get(k, 0)
        if k == F.DISTANCE_KEY and not home_geoid:
            status = "Off (no home county)"
        elif k == F.PLACE_KEY and place_pref not in (1, 2, 3, 4):
            status = "Off (no place size chosen)"
        elif v > 0:
            status = "Used"
        else:
            status = "Not used (weight 0)"
        rows.append({"Factor": F.FACTORS[k].label, "Weight (0 to 10)": int(v),
                     "Share of the total weight (%)": round(pct[k], 1), "Status": status})
    return pd.DataFrame(rows)


def weights_sentence(summary: dict) -> str:
    """'Finance salary 5 (16.7%), Rent burden 5 (16.7%), ...' for the factors in use."""
    parts = [f"{F.FACTORS[k].label} {summary['weights'][k]:g} ({summary['weight_percents'][k]:.1f}%)" for k in summary["factors_used"]]
    return ", ".join(parts)


def left_out_table(summary: dict) -> pd.DataFrame:
    rows = []
    for k in summary["factors_used"]:
        d = summary["left_out_by_factor"][k]
        rows.append({"Factor in use": F.FACTORS[k].label, "Counties with no value (left out)": d["blank"],
                     "Left out only because of this factor": d["only_this_factor"]})
    return pd.DataFrame(rows)


def left_out_sentence(summary: dict) -> str:
    n_left = summary["counties_left_out"]
    if n_left == 0:
        return "No county was left out."
    parts = [f"{F.FACTORS[k].label} {summary['left_out_by_factor'][k]['blank']:,}" for k in summary["factors_used"]
             if summary["left_out_by_factor"][k]["blank"] > 0]
    return (f"{n_left:,} counties are left out because they have no value for at least one factor you use. "
            f"Counties with no value, by factor: {', '.join(parts)}. A county can be missing more than one factor.")


def top_reasons(row: pd.Series, used: list, n: int = 2) -> list:
    """The n factors that add the most points to this county's fit score."""
    order = sorted(used, key=lambda k: (-float(row[f"{k}_contribution"]), F.ALL_KEYS.index(k)))
    return order[:n]


def ranking_html(table: pd.DataFrame, used: list, top_n: int) -> str:
    """The ranking table as a condensed HTML table: no index column, a small row height, the emblem and the unit in each factor's header.
    The numbers are the ones fit_score.rank_counties made; values are formatted by factors.py."""
    t = table.head(top_n)
    head = ['<th class="num">Rank</th>', "<th>County</th>", "<th>State</th>", '<th class="num">Fit score<small>0 to 100</small></th>']
    for k in used:
        f = F.FACTORS[k]
        head.append(f'<th class="num">{theme.emblem(k, 22, "")}{html.escape(f.label)}<small>{html.escape(f.unit)}</small></th>')
    rows = []
    for _, r in t.iterrows():
        cells = [f'<td class="num">{int(r["rank"])}</td>', f"<td>{html.escape(str(r['county']))}</td>", f"<td>{html.escape(str(r['state']))}</td>",
                 f'<td class="num"><b>{r["fit_score"]:.1f}</b></td>']
        cells += [f'<td class="num">{html.escape(F.format_value(k, r[f"{k}_value"]))}</td>' for k in used]
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return ('<div class="gor-tablewrap"><table class="gor-table"><thead><tr>' + "".join(head) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")


def top_card_html(row: pd.Series, used: list, place: int = 1) -> str:
    """One of the top three counties, as a gold (1), silver (2) or bronze (3) card: rank badge, 'County, ST', fit score and its two
    strongest factors with their values. Rank 1 is bigger."""
    items = []
    for k in top_reasons(row, used):
        f = F.FACTORS[k]
        items.append(f'<li>{theme.emblem(k, 30 if place == 1 else 26, "")}<span>{html.escape(f.label)}: <b>{html.escape(F.value_with_unit(k, row[f"{k}_value"]))}</b></span></li>')
    cls = f"gor-top gor-top{place}"
    return (f'<div class="{cls}"><div class="rank"><span class="badge">{place}</span><span>Rank {int(row["rank"])}</span></div>'
            f'<div class="name">{html.escape(county_label(row["county"], row["state"]))}</div>'
            f'<div class="score">Fit score <b>{row["fit_score"]:.1f}</b> out of 100</div>'
            f'<div class="why">Adds the most to its score:</div><ul>{"".join(items)}</ul></div>')


def top_key_html(top_key: list) -> str:
    """The key under "Pay against rent": each top county's rank number as drawn on its marker, then its name, in rank order."""
    items = "".join(f'<span class="item"><span class="num">{n}</span>{html.escape(name)}</span>' for n, name in top_key)
    return f'<div class="gor-key" aria-label="Key to the numbered markers">{items}</div>'


def map_legend_html(legend: list) -> str:
    """The legend under the map: one entry for each kind of county drawn (a swatch and its words). It is HTML so it wraps on a phone."""
    items = "".join(f'<span class="item"><span class="sw {kind}"></span>{html.escape(text)}</span>' for kind, text in legend)
    return f'<div class="gor-maplegend" aria-label="Map legend">{items}</div>'


def ranking_display(table: pd.DataFrame, used: list, top_n: int) -> pd.DataFrame:
    """The ranking table as shown: plain header names with units, values formatted by factors.py."""
    t = table.head(top_n)
    out = pd.DataFrame({"Rank": t["rank"].to_numpy(), "County": t["county"].to_numpy(), "State": t["state"].to_numpy(),
                        "Fit score (0 to 100)": t["fit_score"].map(lambda v: f"{v:.1f}").to_numpy()})
    for k in used:
        out[factor_header(k)] = [F.format_value(k, v) for v in t[f"{k}_value"]]
    return out


# ------------------------------------------------------------------ compare page
def _pct_text(p: float) -> str:
    return f"{p:.1f}" if abs(p) < 10 else f"{p:,.0f}"


PERCENT_KEYS = ("rent_burden", "unemployment")       # values that are already percentages: their gap is stated in percentage points


def band_words(band) -> str:
    """'Mid-size city' for a county's place band; 'no data' for a blank."""
    return F.NO_DATA if pd.isna(band) else F.PLACE_BANDS[int(band)].split(" (")[0]


def band_phrase(band) -> str:
    """'a mid-size city', 'countryside': a county's own band inside a sentence."""
    words = band_words(band).lower()
    return words if words == "countryside" else f"a {words}"


def compare_sentence(key: str, name_a: str, name_b: str, va: float, vb: float, band_a=None, band_b=None) -> str:
    """One BestPlaces-style sentence for one factor that both counties have, built from the data. For place size, va and vb are the bands
    away from the visitor's choice and band_a and band_b are the counties' own bands."""
    f = F.FACTORS[key]
    noun = f.label.lower()
    ra, rb = round(float(va), fs.TIE_DECIMALS), round(float(vb), fs.TIE_DECIMALS)
    shown = F.format_value(key, va)
    if key == F.PLACE_KEY:
        core = (f"For {noun}, {name_a} is {band_phrase(band_a)} ({shown}) and {name_b} is {band_phrase(band_b)} "
                f"({F.format_value(key, vb)}).")
        if ra == rb:
            return f"{core} Neither comes out ahead on this factor."
        return f"{core} {name_a if ra < rb else name_b} comes out ahead on this factor ({f.better_when})."
    if ra == rb:
        return f"For {noun}, {name_a} ({shown}) is the same as {name_b}."
    word = "higher" if ra > rb else "lower"
    if key == F.DISTANCE_KEY:
        gap = abs(round(va) - round(vb))
        far = "less than 1 mile" if gap == 0 else f"{gap:,} {'mile' if gap == 1 else 'miles'}"
        core = (f"For {noun}, {name_a} is {va:,.0f} miles from your home county against {vb:,.0f} miles for {name_b}, "
                f"{far} {'farther' if ra > rb else 'closer'}.")
    elif key in PERCENT_KEYS:
        gap = abs(round(va, 1) - round(vb, 1))                                  # from the two numbers as shown, so the reader can check it
        points = "less than 0.1 percentage points" if gap < 0.05 else f"{gap:.1f} percentage points"
        core = f"For {noun}, {name_a} is {shown} against {F.format_value(key, vb)} in {name_b}, {points} {word}."
    elif va > 0 and vb > 0:
        pct = (abs(va - vb) / vb) * 100.0
        core = f"For {noun}, {name_a} ({shown}) is {_pct_text(pct)} percent {word} than {name_b}."
    else:
        core = (f"For {noun}, {name_a} ({shown}) is {word} than {name_b} by {abs(va - vb):,.1f} "
                f"({f.unit}).")
    a_better = (ra > rb) if f.direction == F.HIGHER else (ra < rb)
    winner = name_a if a_better else name_b
    return f"{core} {winner} comes out ahead on this factor ({f.better_when})."


def better_of(key: str, va, vb, name_a: str, name_b: str) -> str:
    if pd.isna(va) or pd.isna(vb):
        return "no data"
    ra, rb = round(float(va), fs.TIE_DECIMALS), round(float(vb), fs.TIE_DECIMALS)
    if ra == rb:
        return "Tie"
    higher_better = F.FACTORS[key].direction == F.HIGHER
    return name_a if ((ra > rb) == higher_better) else name_b


def factor_values(counties: pd.DataFrame, key: str, home_geoid=None, place_pref=0) -> pd.Series:
    """Every county's value for one factor, indexed by GEOID (blank stays blank). Distance and place size are computed by fit_score
    from the visitor's choice; the other factors are columns of the table."""
    if key == F.DISTANCE_KEY:
        return fs.distance_miles(home_geoid, counties)
    if key == F.PLACE_KEY:
        return fs.place_bands_away(int(place_pref), counties)
    return counties.set_index("GEOID")[F.FACTORS[key].column]


def compare_keys(used) -> list:
    """The factors the compare tab lists: the six data factors, plus distance and place size when their weight is above 0."""
    return F.DATA_KEYS + [k for k in F.COMPUTED_KEYS if k in used]


def side_by_side(counties: pd.DataFrame, geoid_a: str, geoid_b: str, name_a: str, name_b: str, used=(), home_geoid=None, place_pref=0) -> pd.DataFrame:
    """Factor | A | B | US median (counties with a value) | better. A blank shows 'no data', never 0. `used` are the factors with a weight
    above 0: distance and place size get a row only when they are in use; place size has a second row with each county's own band in words
    (a row of its own, so no cell is cut off)."""
    bands = counties.set_index("GEOID")[F.PLACE_COLUMN]
    rows = []
    for k in compare_keys(used):
        v = factor_values(counties, k, home_geoid, place_pref)
        s = v.dropna()
        va, vb = v[geoid_a], v[geoid_b]
        header = "Distance to home (miles from your home county, straight line)" if k == F.DISTANCE_KEY else factor_header(k)
        median = s.median()
        shown_median = f"{median:g} bands away" if k == F.PLACE_KEY and median != round(median) else F.format_value(k, median)
        rows.append({
            "Factor (unit)": header,
            name_a: F.format_value(k, va),
            name_b: F.format_value(k, vb),
            "US median over counties with a value": f"{shown_median} (n = {len(s):,})",
            "Better on this factor": better_of(k, va, vb, name_a, name_b),
        })
        if k == F.PLACE_KEY:
            rows.append({"Factor (unit)": "Place size (the county's own size band)", name_a: band_words(bands[geoid_a]), name_b: band_words(bands[geoid_b]),
                         "US median over counties with a value": "none (words)", "Better on this factor": "see the row above"})
    return pd.DataFrame(rows)


def unranked_reason(counties: pd.DataFrame, geoid: str, used: list) -> str:
    """The factors in use for which this county has no value (so it is not ranked). Distance is computed for every county, so it is never
    the reason. Place size has no column of its own: it is blank when the county's place band is blank (Puerto Rico)."""
    row = counties.loc[counties.GEOID == geoid].iloc[0]
    missing = []
    for k in used:
        if k == F.DISTANCE_KEY:
            continue
        col = F.FACTORS[k].column or F.PLACE_COLUMN
        if pd.isna(row[col]):
            missing.append(F.FACTORS[k].label)
    return ", ".join(missing)


def factor_table_markdown() -> str:
    """The factor table of the How this works page, straight from factors.py."""
    lines = ["| Factor | What it measures (unit) | Better when | Source and date | Where it comes from |", "|---|---|---|---|---|"]
    for x in F.factor_table_rows():
        lines.append(f"| {x['label']} | {x['measures']} | {x['better_when'].capitalize()} | {x['source_date']} | {x['origin']} |")
    return "\n".join(lines)
