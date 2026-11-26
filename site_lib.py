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


def compare_sentence(key: str, name_a: str, name_b: str, va: float, vb: float) -> str:
    """One BestPlaces-style sentence for one factor that both counties have, built from the data."""
    f = F.FACTORS[key]
    noun = f.label.lower()
    ra, rb = round(float(va), fs.TIE_DECIMALS), round(float(vb), fs.TIE_DECIMALS)
    shown = F.format_value(key, va)
    if ra == rb:
        return f"For {noun}, {name_a} ({shown}) is the same as {name_b}."
    word = "higher" if ra > rb else "lower"
    if va > 0 and vb > 0:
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


def side_by_side(counties: pd.DataFrame, geoid_a: str, geoid_b: str, name_a: str, name_b: str) -> pd.DataFrame:
    """Factor | A | B | US median (counties with a value) | better. A blank shows 'no data', never 0."""
    a = counties.loc[counties.GEOID == geoid_a].iloc[0]
    b = counties.loc[counties.GEOID == geoid_b].iloc[0]
    rows = []
    for k in F.DATA_KEYS:
        col = F.FACTORS[k].column
        s = counties[col].dropna()
        rows.append({
            "Factor (unit)": factor_header(k),
            name_a: F.format_value(k, a[col]),
            name_b: F.format_value(k, b[col]),
            "US median over counties with a value": f"{F.format_value(k, s.median())} (n = {len(s):,})",
            "Better on this factor": better_of(k, a[col], b[col], name_a, name_b),
        })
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
    lines = ["| Factor | What it measures (unit) | Better when | Source and date |", "|---|---|---|---|"]
    for x in F.factor_table_rows():
        lines.append(f"| {x['label']} | {x['measures']} | {x['better_when'].capitalize()} | {x['source_date']} |")
    return "\n".join(lines)
