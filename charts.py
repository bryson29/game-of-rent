"""The charts of the site, built with Plotly, with no Streamlit in here.

Each builder returns (figure, data, facts):
  figure  the Plotly figure
  data    a DataFrame with the numbers the chart drew, one row per mark
  facts   marks, smallest and largest value drawn, where each axis starts and ends

Every axis range is set explicitly, so the facts are exactly what is on screen.
A blank is never drawn as zero: a row with no value is left off the chart.
Colors: a starter heraldic palette (crimson, royal blue, forest green, gold, purple, slate, burnt orange, teal) on a
parchment background; scripts/check_app.py checks that every chart color keeps at least 3:1 contrast with the plot
background and the ink at least 7:1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import factors as F
import fit_score as fs
import site_lib as SL

HIST_STEP = 2.5     # fit score points per bar of the histogram
CHART_HEIGHT = 600  # pixels
MAP_HEIGHT = 800

INK = "#17202F"
PAGE_BG = "#EAEEF4"        # the solid light page the charts sit on (theme.SOLID); the charts themselves are transparent
PLOT_BG = "#EAEEF4"        # the plot area is transparent too; this is the color behind it, used to check contrast
GRID = "rgba(23,32,47,0.18)"   # gridlines: dark enough to read on the page
CRIMSON, BLUE, GREEN, GOLD, PURPLE, SLATE, ORANGE, TEAL = ("#8B1E1E", "#1F4E9E", "#2E6B34", "#A57800", "#6A3D8F", "#4F5D6B", "#C2571A", "#1F7A80")
PALETTE = {"rent_burden": CRIMSON, "finance_jobs": BLUE, "finance_pay": GREEN, "unemployment": GOLD,
           "disaster_risk": ORANGE, "growth": PURPLE, "home_distance": SLATE, "place_size": TEAL}
CHART_COLORS = list(PALETTE.values())
UNRANKED_GRAY = "#AEB7C4"
# map: ranked counties go from light blue (low fit score) to deep navy (high); the top counties are bright crimson with a bold outline
# (the same crimson as their dots in "Pay against rent"), home is forest green, the #1 county has a gold star
MAP_SCALE = [[0.0, "#CFE3F7"], [0.5, "#5C93CF"], [1.0, "#0A2350"]]
TOP_COLOR = "#D62839"


def _style(fig, height=CHART_HEIGHT):
    """Transparent chart on the page (no white box), dark and heavy axis titles and tick labels, gridlines that read on the page."""
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=INK, size=14),
                      colorway=CHART_COLORS, margin=dict(l=10, r=10, t=70, b=10), title_font=dict(size=20, color=INK))
    for ax in (fig.layout.xaxis, fig.layout.yaxis):
        ax.update(tickfont=dict(size=14, color=INK, weight=600), title_font=dict(size=16, color=INK, weight=700), gridcolor=GRID, linecolor=INK, zerolinecolor=GRID)
    return fig


def _facts(title, data_col, marks, x_axis, y_axis, extra=None):
    vals = pd.to_numeric(data_col, errors="coerce").dropna()
    d = {"title": title, "marks": int(marks), "smallest": float(vals.min()) if len(vals) else None,
         "largest": float(vals.max()) if len(vals) else None, "x_axis": x_axis, "y_axis": y_axis}
    if extra:
        d.update(extra)
    return d


# --------------------------------------------------------------- chart 1
BAR_PX = 40          # height of one county's bar plus its gap in the "why" chart


def chart_top(table: pd.DataFrame, used: list, n: int = 10, show_legend: bool = True):
    """Stacked horizontal bars of what each factor adds to the fit score of the first n rows of `table`.
    show_legend=False leaves the legend to the page (which draws one with the factor emblems in one row above the plot)."""
    top = table.head(n)
    n = len(top)
    labels = [f"#{r.rank} {r.county}, {r.state}" for r in top.itertuples()]
    fig = go.Figure()
    rows = []
    for k in used:
        f = F.FACTORS[k]
        contrib = top[f"{k}_contribution"].to_numpy()
        shown = [F.format_value(k, v) for v in top[f"{k}_value"]]
        fig.add_trace(go.Bar(
            y=labels, x=contrib, name=f.label, orientation="h", customdata=shown, marker=dict(color=PALETTE[k], line=dict(color=PLOT_BG, width=1)),
            hovertemplate="%{y}<br>" + f.label + ": %{customdata} (" + f.unit + ")<br>adds %{x:.1f} points<extra></extra>"))
        for lab, r, c, v in zip(labels, top["rank"], contrib, shown):
            rows.append({"county": lab, "rank": int(r), "factor": f.label, "value_shown": v, "points_added": float(c)})
    x_axis, y_axis = (0, 100), (0, n)
    fig.update_layout(
        barmode="stack", bargap=0.25, title=f"Why each county made your top {n}", showlegend=show_legend,
        xaxis=dict(title="Fit score, points added by each factor (0 to 100)", range=list(x_axis)),
        yaxis=dict(title="County (rank, name, state)", autorange="reversed", automargin=True, tickfont=dict(size=14)),
        legend=dict(title=dict(text="Factor "), orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, traceorder="normal"))
    _style(fig, BAR_PX * n + 240)                               # grows with the number of counties shown, with room for every name
    fig.update_layout(margin=dict(l=10, r=10, t=(120 if show_legend else 6), b=10))
    data = pd.DataFrame(rows)
    facts = _facts(f"Chart 1: why each county made your top {n}", data["points_added"], len(data),
                   f"starts at {x_axis[0]}, ends at {x_axis[1]} (points)", f"{n} counties, rank 1 at the top",
                   {"counties": n, "height_px": fig.layout.height, "totals": [round(float(v), 4) for v in top["fit_score"]]})
    return fig, data, facts


# --------------------------------------------------------------- chart 2: pay against rent
# the four areas of "Pay against rent": upper left (more pay, less rent), upper right, lower left, lower right
QUADRANT_FILLS = ["rgba(46,107,52,0.20)", "rgba(214,160,30,0.22)", "rgba(31,78,158,0.14)", "rgba(139,30,30,0.15)"]
QUADRANT_LABELS = ["More pay, less rent", "More pay, more rent", "Less pay, less rent", "Less pay, more rent"]
SCATTER_HEIGHT = 820
QUADRANT_TEXT = ["#1B4D22", "#6B4A00", "#163A78", "#7A1818"]


def _dodge_labels(points: list) -> list:
    """Where to put each rank number so that no two numbers touch. points: (x pixels, y pixels, text, marker radius) in drawing order.
    A number goes on its marker; if that would touch a number already placed, it goes above, below, right or left of its marker instead."""
    placed, out = [], []
    for px, py, text, r in points:
        w, h = 7 * len(text) + 4, 15
        choices = [("middle center", 0, 0), ("top center", 0, -(r + h / 2)), ("bottom center", 0, r + h / 2), ("middle right", r + w / 2 + 1, 0), ("middle left", -(r + w / 2 + 1), 0),
                   ("top right", r + w / 2, -(r + h / 2)), ("bottom right", r + w / 2, r + h / 2), ("top left", -(r + w / 2), -(r + h / 2)), ("bottom left", -(r + w / 2), r + h / 2)]
        pick = None
        for pos, dx, dy in choices:
            box = (px + dx - w / 2, py + dy - h / 2, px + dx + w / 2, py + dy + h / 2)
            if all(box[2] <= b[0] or b[2] <= box[0] or box[3] <= b[1] or b[3] <= box[1] for b in placed):
                pick = (pos, box)
                break
        if pick is None:
            pos, dx, dy = choices[0]
            pick = (pos, (px - w / 2, py - h / 2, px + w / 2, py + h / 2))
        placed.append(pick[1])
        out.append(pick[0])
    return out


NUMBERED_TOP = 10    # rank numbers are written on the markers of the first ten top counties only; the rest are plain crimson dots


def chart_pay_rent(counties: pd.DataFrame, table: pd.DataFrame, top_rows: pd.DataFrame, home_geoid: str | None = None, show_title: bool = True):
    """Every ranked county as a dot: rent burden (% of income) across, finance salary ($) up. The shown top counties are crimson (the first
    ten carry their rank number), the home county has its own color, all others are small and gray. Dashed lines at the median rent burden and the median finance
    salary of the counties drawn split the plot into four areas, each tinted and labeled (more pay or less pay, less rent or more rent). It is drawn from the data even if rent burden or finance
    pay is not one of the factors in use; the page's caption says so. A county with no value for either is left off, never drawn at 0."""
    rent_col, pay_col = F.FACTORS["rent_burden"].column, F.FACTORS["finance_pay"].column
    cidx = counties.set_index("GEOID")
    ranked = set(table["GEOID"])
    ranks = dict(zip(table["GEOID"], table["rank"]))
    has_both = cidx[rent_col].notna() & cidx[pay_col].notna()
    drawn_ids = [g for g in cidx.index if g in ranked and has_both[g]]
    top_all = [g for g in top_rows["GEOID"] if g in set(drawn_ids)]
    home_ok = bool(home_geoid and home_geoid in cidx.index and has_both[home_geoid])
    drawn_home = [home_geoid] if home_ok else []                    # drawn if it has both values, even when it is not ranked
    top_ids = [g for g in top_all if g != home_geoid]               # a home county that is also a top county is drawn once, in the home color
    numbered = [g for g in top_rows["GEOID"].head(NUMBERED_TOP) if g in set(top_all)]
    other_ids = [g for g in drawn_ids if g not in set(top_all) and g != home_geoid]
    n_left_off = len(ranked) - len(drawn_ids)

    def pts(ids):
        d = cidx.loc[ids]
        return d[rent_col].to_numpy(), d[pay_col].to_numpy(), [f"{r['NAME']}, {r['USPS']}" for _, r in d.iterrows()]

    def hover(ids):
        out = []
        for g in ids:
            r = cidx.loc[g]
            rk = f"Rank {int(ranks[g])}<br>" if g in ranks else "Not ranked under your weights<br>"
            out.append(f"<b>{r['NAME']}, {r['USPS']}</b><br>{rk}Rent burden: {F.format_value('rent_burden', r[rent_col])} (% of median household income)"
                       f"<br>Finance salary: {F.format_value('finance_pay', r[pay_col])} (average annual pay, $)")
        return out

    allx = cidx.loc[drawn_ids + drawn_home, rent_col] if (drawn_ids or drawn_home) else pd.Series(dtype=float)
    ally = cidx.loc[drawn_ids + drawn_home, pay_col] if (drawn_ids or drawn_home) else pd.Series(dtype=float)
    med_x, med_y = float(cidx.loc[drawn_ids, rent_col].median()) if drawn_ids else None, float(cidx.loc[drawn_ids, pay_col].median()) if drawn_ids else None
    fig = go.Figure()
    rows = []

    def add(ids, group, name, marker, text=None, mode="markers"):
        if not ids:
            return
        x, y, nm = pts(ids)
        fig.add_trace(go.Scatter(x=x, y=y, mode=mode, name=name, marker=marker, text=text, textposition="middle center",
                                 textfont=dict(size=11, color="#FFFFFF", weight=700),
                                 hovertext=hover(ids), hovertemplate="%{hovertext}<extra></extra>", cliponaxis=False))
        for g, xv, yv, nn in zip(ids, x, y, nm):
            rows.append({"GEOID": g, "county": nn, "group": group, "rank": int(ranks[g]) if g in ranks else None, "rent_burden_pct": float(xv), "finance_pay_dollars": float(yv)})

    add(other_ids, "other ranked", "Other ranked counties", dict(size=5, color="#8E8A80", opacity=0.55))
    top_nums = [str(int(ranks[g])) if g in set(numbered) else "" for g in top_ids]     # the rank number sits on the marker; the page lists the names in rank order
    sizes = [24 if g in set(numbered) else 13 for g in top_ids]
    add([g for g in top_ids if g not in set(numbered)] + [g for g in top_ids if g in set(numbered)], "top", f"Your top {len(top_all)} counties",
        dict(size=sorted(sizes), color=TOP_COLOR, line=dict(color=INK, width=1.5)),                     # numbered markers are drawn last, on top
        text=[t for t in top_nums if not t] + [t for t in top_nums if t], mode="markers+text")
    top_ids = [g for g in top_ids if g not in set(numbered)] + [g for g in top_ids if g in set(numbered)]
    add(drawn_home, "home", "Your home county", dict(size=22, color=GREEN, symbol="diamond", line=dict(color=INK, width=1.5)),
        text=[str(int(ranks[g])) if g in set(numbered) else "" for g in drawn_home], mode="markers+text")
    data = pd.DataFrame(rows)
    outside, n_outside, largest_outside = [], 0, None
    if len(data):
        keep = data[data["group"].isin(["top", "home"])]                    # your top counties and your home county are never cut off
        x_cut = max(float(np.ceil(data["rent_burden_pct"].quantile(0.995) / 10.0) * 10), float(keep["rent_burden_pct"].max()) if len(keep) else 0)
        y_cut = max(float(np.ceil(data["finance_pay_dollars"].quantile(0.995) / 50000.0) * 50000), float(keep["finance_pay_dollars"].max()) if len(keep) else 0)
        out = data[(data["rent_burden_pct"] > x_cut) | (data["finance_pay_dollars"] > y_cut)]
        n_outside = len(out)
        if n_outside:
            big = out.sort_values("finance_pay_dollars", ascending=False).iloc[0]
            largest_outside = (str(big["county"]), float(big["rent_burden_pct"]), float(big["finance_pay_dollars"]))
        data["drawn"] = ~data["GEOID"].isin(set(out["GEOID"]))
        inside = data[data["drawn"]]
        xlo, xhi = float(inside["rent_burden_pct"].min()), min(float(inside["rent_burden_pct"].max()), x_cut)
        ylo, yhi = float(inside["finance_pay_dollars"].min()), min(float(inside["finance_pay_dollars"].max()), y_cut)
        padx, pady = (xhi - xlo) * 0.04, (yhi - ylo) * 0.06
        x_axis, y_axis = (round(xlo - padx, 2), round(xhi + padx, 2)), (round(ylo - pady, 0), round(yhi + pady, 0))
        for (x0, x1, y0, y1), fill in zip(((x_axis[0], med_x, med_y, y_axis[1]), (med_x, x_axis[1], med_y, y_axis[1]), (x_axis[0], med_x, y_axis[0], med_y), (med_x, x_axis[1], y_axis[0], med_y)),
                                          QUADRANT_FILLS):
            fig.add_shape(type="rect", xref="x", yref="y", x0=x0, x1=x1, y0=y0, y1=y1, fillcolor=fill, line=dict(width=0), layer="below")
        fig.add_shape(type="line", xref="x", yref="y", x0=med_x, x1=med_x, y0=y_axis[0], y1=y_axis[1], line=dict(color=INK, width=1.5, dash="dash"), layer="below")
        fig.add_shape(type="line", xref="x", yref="y", x0=x_axis[0], x1=x_axis[1], y0=med_y, y1=med_y, line=dict(color=INK, width=1.5, dash="dash"), layer="below")
        for (ax, ay, xa, ya, xs, ys), label, color in zip(((x_axis[0], y_axis[1], "left", "top", 8, -6), (x_axis[1], y_axis[1], "right", "top", -8, -6),
                                                           (x_axis[0], y_axis[0], "left", "bottom", 8, 6), (x_axis[1], y_axis[0], "right", "bottom", -8, 6)),
                                                          QUADRANT_LABELS, QUADRANT_TEXT):
            fig.add_annotation(x=ax, y=ay, xref="x", yref="y", text="<b>" + label.replace(", ", ",<br>") + "</b>", showarrow=False, xanchor=xa, yanchor=ya, xshift=xs, yshift=ys, font=dict(size=15, color=color))
        fig.update_layout(xaxis=dict(range=list(x_axis)), yaxis=dict(range=list(y_axis)))
        # rank numbers: measured as on a phone (the narrowest page, about 300 x 620 pixels of plot), so they never touch at any width
        labelled = [(g, str(int(ranks[g])), 12) for g in numbered if g != home_geoid] + [(g, str(int(ranks[g])), 11) for g in drawn_home if g in set(numbered)]
        pos = _dodge_labels([((float(cidx.loc[g, rent_col]) - x_axis[0]) / (x_axis[1] - x_axis[0]) * 300, (y_axis[1] - float(cidx.loc[g, pay_col])) / (y_axis[1] - y_axis[0]) * 620, t, r)
                             for g, t, r in labelled])
        where = {g: p_ for (g, _, _), p_ in zip(labelled, pos)}
        for tr in fig.data:
            if tr.mode == "markers+text":
                ids_ = top_ids if tr.name.startswith("Your top") else drawn_home
                tr.textposition = [where.get(g, "middle center") for g in ids_]
                tr.textfont = dict(size=11, weight=700, color=[("#FFFFFF" if where.get(g, "middle center") == "middle center" else INK) for g in ids_])
    else:
        x_axis = y_axis = (None, None)
    fig.update_layout(title="Pay against rent" if show_title else "", meta={"title": "Pay against rent"}, xaxis_title="Rent burden (% of median household income; lower is better)",
                      yaxis_title="Finance salary (average annual pay, $; higher is better)", yaxis_tickprefix="$", yaxis_tickformat=",",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=17, color=INK), itemsizing="constant", itemwidth=40))
    _style(fig, SCATTER_HEIGHT)
    fig.update_layout(margin=dict(l=10, r=10, t=(110 if show_title else 70), b=10))
    drawn_rows = data[data["drawn"]] if len(data) else data
    facts = _facts("Chart 2: pay against rent", drawn_rows["finance_pay_dollars"] if len(data) else pd.Series(dtype=float), len(drawn_rows),
                   f"starts at {x_axis[0]}, ends at {x_axis[1]} (rent burden, % of income)", f"starts at {y_axis[0]}, ends at {y_axis[1]} (finance salary, dollars)",
                   {"n_ranked": len(ranked), "n_drawn_ranked": len(drawn_ids), "n_ranked_left_off": n_left_off, "top_key": [(int(ranks[g]), f"{cidx.loc[g, 'NAME']}, {cidx.loc[g, 'USPS']}") for g in sorted(numbered, key=lambda g: ranks[g])], "numbered": len(numbered), "top_drawn": len(top_all), "home_in_top": bool(home_geoid in top_all), "home_drawn": bool(drawn_home),
                    "median_rent_burden": med_x, "median_finance_pay": med_y,
                    "n_outside": n_outside, "largest_outside": largest_outside,
                    "x_smallest": float(drawn_rows["rent_burden_pct"].min()) if len(data) else None, "x_largest": float(drawn_rows["rent_burden_pct"].max()) if len(data) else None,
                    "height_px": fig.layout.height})
    return fig, data, facts


# --------------------------------------------------------------- chart 3
def factor_scores_all(counties: pd.DataFrame) -> dict:
    """For each data factor: the fit score's own 0-to-100 score (rule 3) of every county that has a value, computed among
    ALL such counties (100 = best, direction applied)."""
    out = {}
    for k in F.DATA_KEYS:
        s = counties.set_index("GEOID")[F.FACTORS[k].column].dropna()
        out[k] = fs.percentile_scores(s, F.FACTORS[k].direction)
    return out


def chart_scores(scores_all: dict, counties: pd.DataFrame, geoid_a: str, name_a: str, geoid_b: str, name_b: str,
                 ranking=None, home_geoid: str | None = None, place_pref: int = 0, show_title: bool = True):
    """Each county's 0-to-100 score on each factor in use. A ranked county's bars are the scores rank_counties made among the ranked
    counties, so their weighted average is its fit score. A county that is not ranked has no such scores: its bars are scored among all
    counties with a value for that factor and are drawn lighter and hatched. With no ranking (every weight 0) the six data factors are
    shown that second way."""
    used = ranking.summary["factors_used"] if ranking is not None else list(F.DATA_KEYS)
    ranked = ranking.table.set_index("GEOID") if ranking is not None else pd.DataFrame()
    values = {k: SL.factor_values(counties, k, home_geoid, place_pref) for k in used}
    every = {k: (scores_all[k] if k in scores_all else fs.percentile_scores(values[k].dropna(), F.FACTORS[k].direction)) for k in used}
    fig = go.Figure()
    rows, groups = [], []
    labels = [F.FACTORS[k].label for k in used]
    for gid, name, color in ((geoid_a, name_a, CRIMSON), (geoid_b, name_b, BLUE)):
        is_ranked = gid in ranked.index
        groups.append({"county": name, "ranked": bool(is_ranked)})
        xs, ys, shown = [], [], []
        for k in used:
            if not is_ranked and gid not in every[k].index:
                continue                                                      # no value: no bar, never a zero
            x = float(ranked.loc[gid, f"{k}_score"]) if is_ranked else float(every[k][gid])
            v = F.format_value(k, values[k][gid])
            xs.append(x); ys.append(F.FACTORS[k].label); shown.append(v)
            rows.append({"county": name, "factor": F.FACTORS[k].label, "value_shown": v, "score": x,
                         "scored_among": "ranked counties" if is_ranked else "all counties with a value",
                         "n_counties": int(len(ranked)) if is_ranked else int(len(every[k]))})
        marker = dict(color=color) if is_ranked else dict(color=color, opacity=0.55, line=dict(color=color, width=1.5),
                                                         pattern=dict(shape="/", fillmode="overlay", fgcolor="#FFFFFF", size=9, solidity=0.35))
        fig.add_trace(go.Bar(y=ys, x=xs, name=name if is_ranked else f"{name} (not ranked)", orientation="h", customdata=shown, marker=marker,
                             hovertemplate=name + "<br>%{y}: %{customdata}<br>score %{x:.1f}<extra></extra>"))
    x_axis = (0, 100)
    fig.update_layout(
        barmode="group", title="Who wins on each factor" if show_title else "", meta={"title": "Who wins on each factor"},
        xaxis=dict(title="Score, 0 to 100 (100 is best)", range=list(x_axis), tickmode="linear", tick0=0, dtick=20),
        yaxis=dict(title="Factor", categoryorder="array", categoryarray=labels, autorange="reversed"),
        showlegend=True, legend=dict(title="County", orientation="h", yanchor="top", y=-0.12))
    _style(fig)
    fig.update_layout(margin=dict(l=10, r=30, t=(70 if show_title else 10), b=10))
    data = pd.DataFrame(rows)
    facts = _facts("Chart 3: who wins on each factor", data["score"] if len(data) else pd.Series(dtype=float), len(data),
                   f"starts at {x_axis[0]}, ends at {x_axis[1]} (score, 100 is best)", f"{len(labels)} factors",
                   {"groups": groups, "n_ranked": int(len(ranked)), "factors": list(used), "n_by_factor": {F.FACTORS[k].label: int(len(every[k])) for k in used},
                    "height_px": fig.layout.height})
    return fig, data, facts


# --------------------------------------------------------------- chart 4
def chart_rent(history: pd.DataFrame, picks: list, show_title: bool = True):
    """picks: list of (geoid, display name). A county with no rows draws no line. Blank months are gaps."""
    months = sorted(history["month"].unique())
    x_all = pd.to_datetime(pd.Series(months))
    fig = go.Figure()
    rows, drawn = [], []
    for (gid, name), color in zip(picks, (CRIMSON, BLUE)):
        h = history[history.GEOID == gid].set_index("month")["rent"]
        if h.empty:
            continue
        y = h.reindex(months)                       # months with no rent become gaps (NaN), never 0
        fig.add_trace(go.Scatter(x=x_all, y=y.to_numpy(), mode="lines", name=name, connectgaps=False, line=dict(color=color, width=3),
                                 hovertemplate=name + "<br>%{x|%b %Y}: $%{y:,.0f}<extra></extra>"))
        for m, v in h.items():
            rows.append({"county": name, "month": m, "rent_dollars": float(v)})
        drawn.append((name, h.index.min(), h.index.max()))
    data = pd.DataFrame(rows)
    if len(data):
        lo, hi = data["rent_dollars"].min(), data["rent_dollars"].max()
        y_axis = (float(np.floor(lo / 100.0) * 100 - 100), float(np.ceil(hi / 100.0) * 100 + 100))
        x_axis = (data["month"].min(), data["month"].max())
        fig.update_layout(xaxis=dict(range=[x_axis[0], x_axis[1]]), yaxis=dict(range=list(y_axis)))
    else:
        y_axis, x_axis = (None, None), (None, None)
    fig.update_layout(title="Rent over time" if show_title else "", meta={"title": "Rent over time"}, showlegend=True, xaxis_title="Month", yaxis_title="Typical monthly rent ($)",
                      legend=dict(title="County", orientation="h", yanchor="top", y=-0.12))
    _style(fig)
    if not show_title:
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10))
    facts = _facts("Chart 4: rent over time", data["rent_dollars"] if len(data) else pd.Series(dtype=float), len(data),
                   f"starts {x_axis[0]}, ends {x_axis[1]} (month)", f"starts at {y_axis[0]}, ends at {y_axis[1]} (dollars; a line chart, so it does not start at 0)",
                   {"drawn": drawn, "height_px": fig.layout.height})
    return fig, data, facts


# --------------------------------------------------------------- chart 5: the map
NOT_RANKED_NAME = "not ranked (no data for a factor you chose)"


# Plotly's own buttons for the map: zoom in, zoom out, reset. The wheel and dragging do not move the map. The buttons are always
# visible (theme.py makes them large, on a dark bar).
MAP_CONFIG = {"scrollZoom": False, "doubleClick": False, "displayModeBar": True, "displaylogo": False,
              "modeBarButtons": [["zoomInGeo", "zoomOutGeo", "resetGeo"]]}


class LightFeature(dict):
    """A GeoJSON feature that Plotly may share instead of copying. Plotly deep-copies everything it is given, and copying the shapes of
    3,222 counties on every run was the slowest part of building the map. The features are made once and never changed."""

    def __deepcopy__(self, memo):
        return self


def _hover(table: pd.DataFrame, used: list, n_ranked: int, extra: str = ""):
    """(customdata, hovertemplate) for ranked counties. The factor labels and units live once in the template and each county sends only
    its name, rank, fit score and formatted values, which keeps the map small."""
    names = (table["county"] + ", " + table["state"]).tolist()
    ranks = table["rank"].astype(int).astype(str).tolist()
    fits = [f"{v:.1f}" for v in table["fit_score"]]
    vals = [[F.format_value(k, v) for v in table[f"{k}_value"]] for k in used]
    custom = [[names[i], ranks[i], fits[i]] + [col[i] for col in vals] for i in range(len(names))]
    tpl = "<b>%{customdata[0]}</b><br>Rank %{customdata[1]} of " + f"{n_ranked:,}" + "<br>Fit score %{customdata[2]} (0 to 100)"
    for j, k in enumerate(used):
        f = F.FACTORS[k]
        tpl += f"<br>{f.label}: %{{customdata[{3 + j}]}} ({f.unit})"
    return custom, tpl + extra + "<extra></extra>"


def chart_map(geojson_features: dict, table: pd.DataFrame, used: list, counties: pd.DataFrame, visible: set, top_n: int,
              home_geoid: str | None = None, n_ranked: int | None = None, top_rows: pd.DataFrame | None = None, show_title: bool = True, show_legend: bool = True):
    """US county map. geojson_features: GEOID -> GeoJSON feature (with an 'id', see app_common.geojson_features). table: the ranked
    table (national ranks). visible: the GEOIDs that pass the "Show only" filters (the others are hidden, not recolored). top_rows: the
    top counties to highlight (default: the first top_n visible rows of the table, so the table and the map show the same set)."""
    n_ranked = n_ranked if n_ranked is not None else len(table)
    cidx = counties.set_index("GEOID")
    ranked_ids_all = set(table["GEOID"])
    ranked_vis = table[table["GEOID"].isin(visible)]
    top = top_rows if top_rows is not None else ranked_vis.head(top_n)
    top_ids = list(top["GEOID"])
    rest = ranked_vis[~ranked_vis["GEOID"].isin(top_ids)]
    unranked_ids = [g for g in counties["GEOID"] if g in visible and g not in ranked_ids_all]

    def fc(ids):
        return {"type": "FeatureCollection", "features": [geojson_features[g] for g in ids]}

    fig = go.Figure()
    line_thin = dict(color="#FFFFFF", width=0.3)
    # 1. unranked counties in a plain gray (a county outside the map file, Puerto Rico, is not drawn)
    ids_u = [g for g in unranked_ids if g in geojson_features]
    u = cidx.loc[ids_u]
    missing_by_factor = [(F.FACTORS[k].label, u[F.FACTORS[k].column or F.PLACE_COLUMN].isna().to_numpy()) for k in used if k != F.DISTANCE_KEY]
    miss = [[f"{n}, {st_}", ", ".join(lab for lab, m in missing_by_factor if m[i]) or "a factor you chose"]
            for i, (n, st_) in enumerate(zip(u["NAME"], u["USPS"]))]
    fig.add_trace(go.Choropleth(geojson=fc(ids_u), locations=ids_u, z=[0] * len(ids_u), colorscale=[[0, UNRANKED_GRAY], [1, UNRANKED_GRAY]], showscale=False,
                                marker_line=line_thin, customdata=miss, hovertemplate="<b>%{customdata[0]}</b><br>Not ranked: no data for %{customdata[1]}<extra></extra>",
                                name=NOT_RANKED_NAME, showlegend=True))
    # 2. ranked counties, filled by fit score
    rest_d = rest[rest["GEOID"].isin(geojson_features)]
    ids_r = list(rest_d["GEOID"])
    cd, tpl = _hover(rest_d, used, n_ranked)
    fig.add_trace(go.Choropleth(geojson=fc(ids_r), locations=ids_r, z=rest_d["fit_score"], zmin=0, zmax=100, colorscale=MAP_SCALE, marker_line=line_thin,
                                name="Ranked counties", showlegend=False, colorbar=dict(title=dict(text="<b>Fit score, 0 to 100</b>", side="top", font=dict(size=18, color=INK)), orientation="h", x=0.5, xanchor="center", y=(-0.15 if show_legend else -0.03), yanchor="top",
                                                len=0.6, thickness=26, outlinewidth=1, outlinecolor=INK, tickfont=dict(size=16, color=INK, weight=600)),
                                customdata=cd, hovertemplate=tpl))
    # 3. the top counties: a distinct color and a strong outline
    top_d = top[top["GEOID"].isin(geojson_features)]
    ids_t = list(top_d["GEOID"])
    cd, tpl = _hover(top_d, used, n_ranked)
    fig.add_trace(go.Choropleth(geojson=fc(ids_t), locations=ids_t, z=[1] * len(ids_t), colorscale=[[0, TOP_COLOR], [1, TOP_COLOR]], showscale=False,
                                marker_line=dict(color=INK, width=3), customdata=cd, hovertemplate=tpl,
                                name=f"Top {len(top)} counties (strong outline)", showlegend=True))
    # 4. the home county
    home_drawn = False
    if home_geoid and home_geoid in visible and home_geoid in geojson_features:
        h = cidx.loc[home_geoid]
        home_row = table[table["GEOID"] == home_geoid]
        if len(home_row):
            cd, tpl = _hover(home_row, used, n_ranked, extra="<br><b>Your home county</b>")
        else:
            cd, tpl = [[f"{h['NAME']}, {h['USPS']}"]], "<b>%{customdata[0]}</b><br>Your home county<br>Not ranked: no data for a factor you chose<extra></extra>"
        fig.add_trace(go.Choropleth(geojson=fc([home_geoid]), locations=[home_geoid], z=[1], colorscale=[[0, GREEN], [1, GREEN]], showscale=False,
                                    marker_line=dict(color=INK, width=2.5), customdata=cd, hovertemplate=tpl, name="Home", showlegend=True))
        fig.add_trace(go.Scattergeo(lon=[float(h["lon"])], lat=[float(h["lat"])], mode="text", text=["Home"], textposition="top center",
                                    textfont=dict(color=INK, size=14), showlegend=False, hoverinfo="skip"))
        home_drawn = True
    # 5. a marker on the #1 county
    if len(top):
        one = top.iloc[0]
        c1 = cidx.loc[one["GEOID"]]
        fig.add_trace(go.Scattergeo(lon=[float(c1["lon"])], lat=[float(c1["lat"])], mode="markers", name=f"#1 {one['county']}, {one['state']}",
                                    marker=dict(symbol="star", size=28, color="#F2B705", line=dict(color=INK, width=1.5)),
                                    hovertext=[f"<b>#1 {one['county']}, {one['state']}</b><br>Fit score {one['fit_score']:.1f}"], hovertemplate="%{hovertext}<extra></extra>"))
    fig.update_geos(scope="usa", projection_type="albers usa", visible=False, showlakes=False, bgcolor="rgba(0,0,0,0)")
    fig.update_layout(dragmode=False)                    # no zooming or moving by dragging; the buttons in MAP_CONFIG zoom and reset
    # show_title=False leaves the title to the page, which draws it as a heading above the map's frame (so a frame, buttons and title never collide)
    fig.update_layout(title=dict(text=f"Where your top {len(top)} counties are" if show_title else "", x=0.01, xanchor="left", y=0.975, yanchor="top", font=dict(size=22, color=INK)),
                      meta={"title": f"Where your top {len(top)} counties are"},
                      legend=dict(orientation="h", yanchor="top", y=0.0, xanchor="left", x=0.0, bgcolor="rgba(0,0,0,0)", font=dict(size=18, color=INK),
                                  itemsizing="constant", itemwidth=50, tracegroupgap=10))
    _style(fig, MAP_HEIGHT)
    if show_legend:
        fig.update_layout(margin=dict(l=10, r=10, t=(70 if show_title else 20), b=205))
    else:                                                # the page draws the legend (as HTML under the chart, where it wraps by itself on a phone)
        fig.update_layout(showlegend=False, margin=dict(l=10, r=10, t=(70 if show_title else 20), b=110))
    rows = ([{"GEOID": g, "status": "top", "rank": int(r), "fit_score": float(s)} for g, r, s in zip(top_d["GEOID"], top_d["rank"], top_d["fit_score"])] +
            [{"GEOID": g, "status": "ranked", "rank": int(r), "fit_score": float(s)} for g, r, s in zip(rest_d["GEOID"], rest_d["rank"], rest_d["fit_score"])] +
            [{"GEOID": g, "status": "not ranked", "rank": None, "fit_score": None} for g in ids_u])
    data = pd.DataFrame(rows)
    facts = _facts(f"Chart 5: map of fit scores, top {len(top)} highlighted", data["fit_score"], len(data), "US counties, Albers USA projection", "fit score 0 to 100 (color scale)",
                   {"top": len(top), "ranked_drawn": int(len(top_d) + len(rest_d)), "not_ranked_drawn": len(ids_u), "home_drawn": home_drawn,
                    "not_in_map_file": int(sum(1 for g in set(top_ids) | set(rest["GEOID"]) | set(unranked_ids) if g not in geojson_features)),
                    "height_px": fig.layout.height,
                    "legend": [("gray", NOT_RANKED_NAME), ("top", f"Top {len(top)} counties (strong outline)")] + ([("home", "Home")] if home_drawn else [])
                              + ([("star", f"#1 {top.iloc[0]['county']}, {top.iloc[0]['state']}")] if len(top) else [])})
    return fig, data, facts
