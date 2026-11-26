"""Checks of fit_score.py (handoff 02, step 3). Writes output/fit_score_checks.md and
output/fit_score_checks.json; exits with an error if any check fails.

Run:  .venv/bin/python -I -B scripts/check_fit_score.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

CAPSTONE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAPSTONE))
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402

lines, results, J = [], [], {}


def say(s=""):
    lines.append(s)
    print(s)


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    say(f"- **{'PASS' if ok else 'FAIL'}** {name}" + (f": {detail}" if detail else ""))
    return ok


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(out)


counties = fs.load_counties()
SIX = F.DATA_KEYS
BENTON = "05007"
ALL_ONES = fs.Weights({k: 1 for k in SIX})

# ------------------------------------------------------------------ check 1
say("## Check 1. Weights from an order")
order = ["finance_pay", "finance_jobs", "rent_burden", "unemployment", "growth", "disaster_risk"]
w = fs.weights_from_order(order)
pcts = {k: round(v, 1) for k, v in w.percents.items()}
t1 = pd.DataFrame({"factor": order, "weight": [w[k] for k in order], "percent": [f"{pcts[k]:.1f}" for k in order]})
say(md(t1))
check("weights are 6, 5, 4, 3, 2, 1", [w[k] for k in order] == [6, 5, 4, 3, 2, 1])
check("percents are 28.6, 23.8, 19.0, 14.3, 9.5, 4.8", [pcts[k] for k in order] == [28.6, 23.8, 19.0, 14.3, 9.5, 4.8])
check("percents add up to 100", abs(sum(w.percents.values()) - 100) < 1e-9)
r1 = fs.rank_counties(w)
check("the weights returned are the weights used (summary weights equal the weights passed in, and the percents match)",
      r1.summary["weights"] == dict(w) and r1.summary["weight_percents"] == w.percents)
J["check1"] = {"order": order, "weights": [w[k] for k in order], "percents": [pcts[k] for k in order]}
say()

# ------------------------------------------------------------------ check 2
say("## Check 2. All six data factors at weight 1")
r2 = fs.rank_counties(ALL_ONES)
t2 = r2.table
S = r2.summary
check("counties ranked = 1,320 (handoff 01 coverage)", S["counties_ranked"] == 1320, f"{S['counties_ranked']:,} ranked, {S['counties_left_out']:,} left out of {S['counties_total']:,}")
lo = pd.DataFrame([{"factor": k, "counties blank (left out because of it)": S["left_out_by_factor"][k]["blank"],
                    "left out only because of this factor": S["left_out_by_factor"][k]["only_this_factor"]} for k in SIX])
say(md(lo))
say()
top = t2.head(10)[["rank", "GEOID", "county", "state", "fit_score"]].copy()
top["fit_score"] = top["fit_score"].map(lambda v: f"{v:.2f}")
say("Top 10:")
say(md(top))
say()
b = t2[t2.GEOID == BENTON].iloc[0]
bt = pd.DataFrame({"factor": SIX, "value": [F.format_value(k, b[f"{k}_value"]) for k in SIX],
                   "stored value": [repr(float(b[f"{k}_value"])) for k in SIX],
                   "score": [f"{b[f'{k}_score']:.4f}" for k in SIX]})
say(f"Benton County, Arkansas (05007): rank **{int(b['rank'])}** of {len(t2):,}, fit score **{b['fit_score']:.4f}**.")
say(md(bt))
J["check2"] = {"ranked": S["counties_ranked"], "left_out": S["counties_left_out"], "by_factor": S["left_out_by_factor"],
               "top10": t2.head(10)[["rank", "GEOID", "county", "state", "fit_score"]].to_dict("records"),
               "benton": {"rank": int(b["rank"]), "fit": float(b["fit_score"]),
                          "scores": {k: float(b[f"{k}_score"]) for k in SIX}, "values": {k: float(b[f"{k}_value"]) for k in SIX}}}
say()

# ------------------------------------------------------------------ check 3
say("## Check 3. Properties, checked on every row")
BRUTE_TOL = 1e-9


def brute_scores(values, direction):
    """Independent scorer for rule 3: every county compared with every other in a matrix.
    score = 100 x worse / (worse + better); ties left out; nobody worse or better -> 100."""
    v = np.round(np.asarray(values, float), fs.TIE_DECIMALS)
    smaller = (v[None, :] < v[:, None]).sum(axis=1)       # other counties with a smaller value
    larger = (v[None, :] > v[:, None]).sum(axis=1)
    worse, better = (smaller, larger) if direction == F.HIGHER else (larger, smaller)
    tot = worse + better
    return np.where(tot > 0, 100.0 * worse / np.where(tot > 0, tot, 1), 100.0)


def properties(label, rk, weights):
    t, s = rk.table, rk.summary
    used = s["factors_used"]
    tw = s["total_weight"]
    ok = True
    # a. scores between 0 and 100
    sc = t[[f"{k}_score" for k in used]]
    a = bool(((sc >= 0) & (sc <= 100)).all().all())
    # b. contributions add up to the fit score
    contrib = t[[f"{k}_contribution" for k in used]].sum(axis=1)
    b_ = float((contrib - t["fit_score"]).abs().max()) if len(t) else 0.0
    # c. fit score = weighted average of scores, recomputed
    recomputed = sum(weights[k] * t[f"{k}_score"] for k in used) / tw
    c = float((recomputed - t["fit_score"]).abs().max()) if len(t) else 0.0
    # d. the best value (or tied best group) scores 100 and the worst 0; if all are tied, everyone scores 100
    ends = []
    d_ok = True
    for k in used:
        v = t[f"{k}_value"].round(fs.TIE_DECIMALS)
        direction = F.FACTORS[k].direction
        best_v = v.max() if direction == F.HIGHER else v.min()
        worst_v = v.min() if direction == F.HIGHER else v.max()
        nb, nw = int((v == best_v).sum()), int((v == worst_v).sum())
        sb = t.loc[v == best_v, f"{k}_score"]
        sw = t.loc[v == worst_v, f"{k}_score"]
        if best_v == worst_v:
            d_ok &= bool((t[f"{k}_score"] == 100).all())
        else:
            d_ok &= bool((sb == 100).all() and (sw == 0).all())
            d_ok &= bool(t[f"{k}_score"].max() == 100 and t[f"{k}_score"].min() == 0)
        ends.append((k, nb, float(sb.iloc[0]), nw, float(sw.iloc[0])))
    # e. independent brute force scorer
    e = 0.0
    for k in used:
        e = max(e, float(np.abs(brute_scores(t[f"{k}_value"], F.FACTORS[k].direction) - t[f"{k}_score"].to_numpy()).max()))
    # f. sorted, rank rule
    f_sorted = bool((t["fit_score"].round(9).diff().dropna() <= 1e-12).all())
    exp_rank = t["fit_score"].round(9).map(lambda x: 1 + int((t["fit_score"].round(9) > x).sum()))
    f_rank = bool((exp_rank == t["rank"]).all())
    say(f"- {label}: rows {len(t):,}; scores in [0, 100]: {a}; contributions sum to fit, largest difference {b_:.2e}; "
        f"fit = weighted average recomputed, largest difference {c:.2e}; independent brute-force scores, largest difference {e:.2e}; "
        f"sorted by fit: {f_sorted}; ranks follow rule 6: {f_rank}; best group scores 100 and worst group 0 on each factor: {d_ok}")
    ok = a and b_ < 1e-9 and c < 1e-9 and e < BRUTE_TOL and f_sorted and f_rank and d_ok
    check(f"properties hold on every row: {label}", ok)
    return ends


ends_main = properties("six factors at weight 1", r2, ALL_ONES)
J["ends"] = ends_main
say()
say("Best and worst values on each factor (kept counties). A tied best group scores 100 and a tied worst group scores 0:")
say(md(pd.DataFrame(ends_main, columns=["factor", "counties tied at best", "score of the best", "counties tied at worst", "score of the worst"])))
say()
properties("six factors, weights 6, 5, 4, 3, 2, 1", r1, w)
r_home = fs.rank_counties(fs.Weights({**{k: i + 1 for i, k in enumerate(SIX)}, F.DISTANCE_KEY: 7}), home_geoid=BENTON)
properties("six factors plus distance from Benton", r_home, fs.Weights({**{k: i + 1 for i, k in enumerate(SIX)}, F.DISTANCE_KEY: 7}))
rng = np.random.default_rng(20261124)
for i in range(5):
    ww = fs.Weights({k: float(rng.integers(0, 10)) for k in F.ALL_KEYS})
    if not any(v > 0 for v in ww.values()):
        ww["finance_pay"] = 1.0
    rk = fs.rank_counties(ww, home_geoid=BENTON, place_band=3)
    properties(f"random weights {i + 1} ({', '.join(f'{k}={int(v)}' for k, v in ww.items() if v > 0)})", rk, ww)
say()

# direction check
lowest_in_kept = t2.loc[t2["rent_burden_value"].idxmin()]
check("direction: the kept county with the lowest rent burden scores 100 on rent burden",
      abs(lowest_in_kept["rent_burden_score"] - 100) < 1e-9,
      f"{lowest_in_kept['county']}, {lowest_in_kept['state']} ({lowest_in_kept['rent_burden_value']:.2f}%) scores {lowest_in_kept['rent_burden_score']:.4f}")
rb_only = fs.rank_counties(fs.Weights({"rent_burden": 1}))
lo_rb = rb_only.table.loc[rb_only.table["rent_burden_value"].idxmin()]
check("direction: with rent burden alone, the county with the lowest rent burden ranks 1 and scores 100",
      lo_rb["rank"] == 1 and abs(lo_rb["rent_burden_score"] - 100) < 1e-12,
      f"{lo_rb['county']}, {lo_rb['state']} ({lo_rb['rent_burden_value']:.2f}%), of {len(rb_only.table):,} counties")
hi = rb_only.table.loc[rb_only.table["rent_burden_value"].idxmax()]
check("direction: with rent burden alone the highest rent burden scores 0", abs(hi["rent_burden_score"]) < 1e-12,
      f"{hi['county']}, {hi['state']} ({hi['rent_burden_value']:.2f}%)")
for k, hb in (("finance_pay", True), ("growth", True), ("unemployment", False), ("disaster_risk", False), ("finance_jobs", True)):
    tt = fs.rank_counties(fs.Weights({k: 1})).table
    best_v = tt[f"{k}_value"].max() if hb else tt[f"{k}_value"].min()
    check(f"direction: alone, {k} ({'higher' if hb else 'lower'} is better): every county with the best value ({best_v:g}) ranks 1",
          bool((tt.loc[tt[f"{k}_value"] == best_v, "rank"] == 1).all()))
say()

# zero-weight check
say("Setting a factor's weight to 0 (all six at weight 1 otherwise):")
rows, ok_zero = [], True
for k in SIX:
    wz = fs.Weights({**{x: 1 for x in SIX}, k: 0})
    rz = fs.rank_counties(wz)
    others = [x for x in SIX if x != k]
    expect_kept = int(counties[[F.FACTORS[x].column for x in others]].notna().all(axis=1).sum())
    had_blanks = r2.summary["left_out_by_factor"][k]["only_this_factor"] > 0
    changed = rz.summary["counties_ranked"] != r2.summary["counties_ranked"]
    omitted = fs.rank_counties(fs.Weights({x: 1 for x in others}))
    no_trace = (not any(c.startswith(k + "_") for c in rz.table.columns)) and k not in rz.summary["factors_used"] \
        and k not in rz.summary["weights"] and k not in rz.summary["left_out_by_factor"] and k in rz.summary["factors_not_used"]
    same_as_omitted = rz.table.equals(omitted.table) and rz.summary["counties_ranked"] == omitted.summary["counties_ranked"]
    ok_zero &= no_trace and same_as_omitted and rz.summary["counties_ranked"] == expect_kept and (changed == had_blanks)
    rows.append([k, f"{rz.summary['counties_ranked']:,}", f"{expect_kept:,}", "yes" if changed else "no", "yes" if had_blanks else "no", no_trace, same_as_omitted])
say(md(pd.DataFrame(rows, columns=["factor set to 0", "counties ranked", "expected (complete on the other five)", "count changed from 1,320",
                                   "it had blanks among counties complete on the others", "no trace of it in the result", "identical to leaving it out of the weights"])))
check("a factor at weight 0 leaves no trace, and the kept count changes only if that factor had blanks", ok_zero)
say()

# hand-computed example with ties and a blank
say("A five-county example worked by hand (rent burden lower is better, weight 2; growth higher is better, weight 1; one county blank on growth):")
ex = pd.DataFrame({
    "GEOID": ["00001", "00002", "00003", "00004", "00005", "00006"],
    "NAME": ["A", "B", "C", "D", "E", "F"], "USPS": ["XX"] * 6,
    "lat": [0.0] * 6, "lon": [0.0] * 6,
    "rent_burden_pct": [10.0, 20.0, 20.0, 30.0, 40.0, 5.0],
    "growth_per_1000": [1.0, 2.0, 3.0, 3.0, 4.0, np.nan],
})
rx = fs.rank_counties({"rent_burden": 2, "growth": 1}, counties=ex)
# kept: A,B,C,D,E (F has no growth). Ties are left out of "worse" and "better".
# rent (lower better): A 10: worse 4, better 0 -> 100; B,C 20: worse 2 (30,40), better 1 (10) -> 66.67; D 30: worse 1, better 3 -> 25; E 40 -> 0
# growth (higher better): A 1 -> 0; B 2: worse 1, better 3 -> 25; C,D 3: worse 2 (1,2), better 1 (4) -> 66.67; E 4 -> 100
exp = {"A": (100 * 2 + 0 * 1) / 3, "B": (200 / 3 * 2 + 25) / 3, "C": (200 / 3 * 2 + 200 / 3) / 3, "D": (25 * 2 + 200 / 3) / 3, "E": (0 * 2 + 100) / 3}
got = rx.table.set_index("county")["fit_score"].to_dict()
say(md(rx.table[["rank", "county", "fit_score", "rent_burden_score", "growth_score"]].assign(fit_score=lambda d: d.fit_score.round(4))))
check("hand-computed fit scores match (A 66.67, B 52.78, C 66.67, D 38.89, E 33.33; F left out)",
      all(abs(got[c] - exp[c]) < 1e-12 for c in exp) and "F" not in got and rx.summary["counties_left_out"] == 1
      and rx.summary["left_out_by_factor"]["growth"]["blank"] == 1)
check("fit scores that are equal in arithmetic (A and C, both 66.67) share rank 1, then B is 3, D is 4, E is 5",
      rx.table.set_index("county")["rank"].to_dict() == {"A": 1, "C": 1, "B": 3, "D": 4, "E": 5} and list(rx.table["county"]) == ["A", "C", "B", "D", "E"],
      str(rx.table.set_index("county")["rank"].to_dict()))
ties = fs.rank_counties({"rent_burden": 1}, counties=ex.assign(growth_per_1000=1.0)).table
check("equal fit scores share the smaller rank (B and C tie at 3, so D is 5)",
      ties.set_index("county")["rank"].to_dict() == {"F": 1, "A": 2, "B": 3, "C": 3, "D": 5, "E": 6}, str(ties.set_index("county")["rank"].to_dict()))
check("ties are listed by county name (B before C)", list(ties["county"]) == ["F", "A", "B", "C", "D", "E"])
near = ex.assign(rent_burden_pct=[2.4, 2.4000000000000004, 9.0, 9.0, 9.0, 9.0], growth_per_1000=1.0)
nt = fs.rank_counties({"rent_burden": 1}, counties=near).table
check("2.4 and 2.4000000000000004 count as tied (same score, same rank)",
      nt.loc[nt.county.isin(["A", "B"]), "rent_burden_score"].nunique() == 1 and nt.loc[nt.county.isin(["A", "B"]), "rank"].nunique() == 1)
one = fs.rank_counties({"rent_burden": 1}, counties=ex.iloc[[0]])
check("a single kept county scores 100 (nothing to compare)", one.table["fit_score"].iloc[0] == 100.0)
alltied = fs.rank_counties({"rent_burden": 1, "growth": 1}, counties=ex.assign(rent_burden_pct=7.0, growth_per_1000=3.0)).table
check("if every kept county is tied on a factor, all score 100 on it", bool((alltied["rent_burden_score"] == 100).all() and (alltied["growth_score"] == 100).all() and (alltied["rank"] == 1).all()))
mixed = fs.rank_counties({"rent_burden": 1}, counties=ex.assign(rent_burden_pct=[5.0, 5.0, 9.0, 9.0, 9.0, 12.0])).table.set_index("county")["rent_burden_score"].round(6).to_dict()
check("tied groups, lower is better, values 5, 5, 9, 9, 9, 12: the tied best group (5, 5) scores 100, the middle group (9, 9, 9: worse 1, better 2) 33.33, the worst (12) 0",
      mixed["A"] == mixed["B"] == 100 and mixed["C"] == mixed["D"] == mixed["E"] == 33.333333 and mixed["F"] == 0, str(mixed))
say()

# input errors
say("Bad inputs raise a clear error:")
def raises(fn):
    try:
        fn()
    except ValueError as e:
        return str(e)
    return None
for name, fn in [("all weights 0", lambda: fs.rank_counties({k: 0 for k in SIX})),
                 ("negative weight", lambda: fs.rank_counties({"finance_pay": -1})),
                 ("unknown factor", lambda: fs.rank_counties({"weather": 1})),
                 ("distance weighted but no home county", lambda: fs.rank_counties({"home_distance": 1})),
                 ("home county not in the table", lambda: fs.rank_counties({"home_distance": 1}, home_geoid="99999")),
                 ("order repeats a factor", lambda: fs.weights_from_order(["growth", "growth"])),
                 ("not a number", lambda: fs.rank_counties({"growth": float("nan")}))]:
    msg = raises(fn)
    check(f"error: {name}", msg is not None, msg or "no error raised")
say()

# ------------------------------------------------------------------ check 4
say("## Check 4. Distance")
dist = fs.distance_miles(BENTON, counties)
wash, pul = float(dist["05143"]), float(dist["05119"])
check("Benton is 0 miles from itself", dist[BENTON] == 0.0)
say(f"- Benton County to Washington County AR (05143): **{wash:.1f} miles**. Benton County to Pulaski County AR (05119): **{pul:.1f} miles**.")
# independent formula: spherical law of cosines
lat = np.radians(counties["lat"].to_numpy()); lon = np.radians(counties["lon"].to_numpy())
h = counties.index[counties.GEOID == BENTON][0]
cosd = np.sin(lat[h]) * np.sin(lat) + np.cos(lat[h]) * np.cos(lat) * np.cos(lon - lon[h])
alt = fs.EARTH_RADIUS_MILES * np.arccos(np.clip(cosd, -1, 1))
check("haversine agrees with the law of cosines (largest difference under 0.01 mile, away from antipodes)",
      float(np.abs(alt - dist.to_numpy()).max()) < 0.01, f"largest difference {float(np.abs(alt - dist.to_numpy()).max()):.2e} miles")
rd = fs.rank_counties({"home_distance": 1}, home_geoid=BENTON)
bd = rd.table[rd.table.GEOID == BENTON].iloc[0]
check("distance alone: all 3,222 counties kept (every county has an internal point)", rd.summary["counties_ranked"] == 3222)
check("with home = Benton, Benton scores 100 on distance (and ranks 1)", abs(bd["home_distance_score"] - 100) < 1e-12 and bd["rank"] == 1,
      f"distance {bd['home_distance_value']} miles, score {bd['home_distance_score']:.4f}")
bh = r_home.table[r_home.table.GEOID == BENTON].iloc[0]
check("with six factors plus distance, Benton scores 100 on distance", abs(bh["home_distance_score"] - 100) < 1e-12,
      f"{r_home.summary['counties_ranked']:,} counties ranked, Benton rank {int(bh['rank'])}")
nearest = rd.table.head(6)[["rank", "county", "state", "home_distance_value"]].copy()
nearest["home_distance_value"] = nearest["home_distance_value"].map(lambda v: f"{v:.1f}")
say("Nearest six counties to Benton (sanity check):")
say(md(nearest))
J["check4"] = {"washington": wash, "pulaski": pul, "rank_with_distance": int(bh["rank"]), "ranked_with_distance": int(r_home.summary["counties_ranked"])}
say()

# ------------------------------------------------------------------ check 5
say("## Check 5. One factor alone: finance pay")
r5 = fs.rank_counties({"finance_pay": 1})
t5 = r5.table
paid = t5["finance_pay_value"]
check("counties ranked = counties with a finance pay value (2,541)", r5.summary["counties_ranked"] == int(counties["finance_pay"].notna().sum()) == 2541,
      f"{r5.summary['counties_ranked']:,}")
check("listed in order of finance pay, highest first", bool((paid.diff().dropna() <= 0).all()))
exp_rank = paid.map(lambda x: 1 + int((paid > x).sum()))
check("rank = 1 + number of counties with higher pay (equal pay shares a rank)", bool((exp_rank == t5["rank"]).all()))
check("fit score is the percentile score itself (one factor, weight 1)", float((t5["fit_score"] - t5["finance_pay_score"]).abs().max()) < 1e-12)
t5top = t5.head(5)[["rank", "county", "state", "finance_pay_value", "fit_score"]].copy()
t5top["finance_pay_value"] = t5top["finance_pay_value"].map(lambda v: F.format_value("finance_pay", v))
t5top["fit_score"] = t5top["fit_score"].map(lambda v: f"{v:.2f}")
say(md(t5top.rename(columns={"finance_pay_value": "finance pay"})))
J["check5"] = t5.head(5)[["rank", "county", "state", "finance_pay_value"]].to_dict("records")
say()

# ------------------------------------------------------------------ check 6
say("## Check 6. Weight doubling")
for mult in (2, 0.5, 7):
    wm = fs.Weights({k: v * mult for k, v in w.items()})
    rm = fs.rank_counties(wm)
    a = r1.table.set_index("GEOID")["fit_score"]
    bm = rm.table.set_index("GEOID")["fit_score"].reindex(a.index)
    diff = float((a - bm).abs().max())
    same_rank = bool((r1.table.set_index("GEOID")["rank"] == rm.table.set_index("GEOID")["rank"].reindex(a.index)).all())
    check(f"weights x {mult} give identical fit scores (largest difference {diff:.2e}) and identical ranks", diff < 1e-9 and same_rank)
J["check6"] = {"max_diff_x2": float(diff)}
say()

# ------------------------------------------------------------------ check 7
say("## Check 7. Place size (new factor, closer to the visitor's choice is better)")
bands = counties["place_band"]
exp_bands = {1: int((counties["metro_pop_2024"] >= 1_000_000).sum()),
             2: int(((counties["metro_pop_2024"] >= 250_000) & (counties["metro_pop_2024"] < 1_000_000)).sum()),
             3: int((counties["metro_pop_2024"] < 250_000).sum()), 4: int(counties["cbsa_title"].isna().sum())}
got_bands = {b_: int((bands == b_).sum()) for b_ in (1, 2, 3, 4)}
check("place_band counts equal the counts computed straight from metro_pop_2024 and cbsa_title", got_bands == exp_bands,
      f"band 1 {got_bands[1]:,}; band 2 {got_bands[2]:,}; band 3 {got_bands[3]:,}; band 4 {got_bands[4]:,}; blank {int(bands.isna().sum())}")
bn = counties.loc[counties.GEOID == BENTON].iloc[0]
check("Benton County is in band 2 (Fayetteville-Springdale-Rogers metro, 2024 total 605,615)", int(bn["place_band"]) == 2 and int(bn["metro_pop_2024"]) == 605615,
      f"{bn['cbsa_title']}, {int(bn['metro_pop_2024']):,}")
# independent area sums
chk = counties.dropna(subset=["cbsa_title"]).groupby("cbsa_title")["POPESTIMATE2024"].agg(["sum", lambda x: x.isna().any()])
chk.columns = ["sum", "any_blank"]
mp_expected = counties["cbsa_title"].map(chk.loc[~chk["any_blank"], "sum"])
check("metro_pop_2024 equals an independent sum over every county with the same cbsa_title (blank where a county has no estimate)",
      bool(((mp_expected.fillna(-1) - counties["metro_pop_2024"].fillna(-1)).abs() < 1e-6).all()))
big_ids = set(counties.loc[counties["metro_pop_2024"] >= 1_000_000, "GEOID"])
r7 = fs.rank_counties({"place_size": 1}, place_band=1)
t7 = r7.table.set_index("GEOID")
check("choosing Big city: every county in a 1-million metro scores 100 on place size", big_ids <= set(t7.index) and bool((t7.loc[list(big_ids), "place_size_score"] == 100).all()),
      f"{len(big_ids):,} counties, all 100")
check("choosing Big city: only those counties score 100, and they are 0 bands away", set(t7.index[t7.place_size_score == 100]) == big_ids and bool((t7.loc[list(big_ids), "place_size_value"] == 0).all()))
check("the 71 counties with a blank band (Puerto Rico) are left out, not scored as 0", r7.summary["left_out_by_factor"]["place_size"]["blank"] == int(bands.isna().sum()) == 71 and
      r7.summary["counties_ranked"] == 3222 - 71)
rows = []
for chosen in (1, 2, 3, 4):
    t_ = fs.rank_counties({"place_size": 1}, place_band=chosen).table
    sc_ = t_.groupby("place_size_value")["place_size_score"].agg(["first", "nunique", "size"])
    ok_ = bool((sc_["nunique"] == 1).all()) and abs(sc_.loc[0.0, "first"] - 100) < 1e-9 and bool(sc_["first"].is_monotonic_decreasing)
    rows.append([chosen, F.PLACE_BANDS[chosen], int(sc_.loc[0.0, "size"]), " / ".join(f"{int(k)} away: {v:.1f}" for k, v in sc_["first"].items()), ok_])
say(md(pd.DataFrame(rows, columns=["chosen band", "choice", "counties in that band (score 100)", "score by bands away", "exact match scores 100, farther scores less"])))
check("for each choice the exact-match band scores 100, every county the same distance away shares one score, and farther bands score less", all(r_[4] for r_ in rows))
check("place size without a chosen band raises an error", raises(lambda: fs.rank_counties({"place_size": 1})) is not None)
check("a place band outside 1 to 4 raises an error", raises(lambda: fs.rank_counties({"place_size": 1}, place_band=5)) is not None)
w_ps = fs.Weights({**{k: 3 for k in SIX}, "place_size": 4})
r_ps = fs.rank_counties(w_ps, place_band=2)
properties("six factors plus place size (band 2)", r_ps, w_ps)
check("place size at weight 0 leaves no trace (equal to leaving it out)", fs.rank_counties({**{k: 1 for k in SIX}, "place_size": 0}).table.equals(r2.table) and "place_size" not in r2.summary["factors_used"])
w3 = fs.Weights({**{k: 1 for k in SIX}, "place_size": 1})
bt = fs.rank_counties(w3, place_band=2).table.set_index("GEOID").loc[BENTON]
check("choosing Mid-size, Benton scores 100 on place size (it is in band 2)", abs(bt["place_size_score"] - 100) < 1e-9, f"rank {int(bt['rank'])}, fit {bt['fit_score']:.4f}")
r_sev = fs.rank_counties(fs.Weights({**{k: 1 for k in SIX}, "home_distance": 1, "place_size": 1}), home_geoid=BENTON, place_band=2)
check("all eight factors together rank counties and the summary lists place band and home county", r_sev.summary["place_band"] == 2 and r_sev.summary["home_geoid"] == BENTON and len(r_sev.summary["factors_used"]) == 8,
      f"{r_sev.summary['counties_ranked']:,} ranked")
J["check7"] = {"bands": got_bands, "blank": int(bands.isna().sum()), "big_city_counties_scoring_100": len(big_ids)}
say()

# ------------------------------------------------------------------ check 8
say("## Check 8. Filters hide counties but never change scores or ranks")
full = fs.rank_counties(ALL_ONES).table
snap = full.copy(deep=True)
f_ar = fs.filter_table(full, counties, states=["AR"])
m = f_ar.merge(full, on="GEOID", suffixes=("_f", ""))
check("filter 'Show only Arkansas': every row is in Arkansas and the count equals the number of ranked Arkansas counties",
      set(f_ar["state"]) == {"AR"} and len(f_ar) == int((full["state"] == "AR").sum()), f"{len(f_ar)} of {len(full):,} ranked counties")
check("scores, fit scores and ranks of the kept rows are identical to the national table (largest difference 0)",
      bool((m["fit_score_f"] == m["fit_score"]).all() and (m["rank_f"] == m["rank"]).all() and
           all((m[f"{k}_score_f"] == m[f"{k}_score"]).all() for k in SIX)))
check("ranks are not renumbered: Benton County is still rank 87 inside the Arkansas filter", int(f_ar.set_index("GEOID").loc[BENTON, "rank"]) == 87 and int(f_ar["rank"].min()) > 1)
check("the filter does not change the table it is given", full.equals(snap))
two = fs.filter_table(full, counties, states=["AR", "MO"])
check("two states: both appear and nothing else", set(two["state"]) == {"AR", "MO"} and len(two) == int(full["state"].isin(["AR", "MO"]).sum()))
check("an empty state list shows everything", len(fs.filter_table(full, counties, states=[])) == len(full) and len(fs.filter_table(full, counties)) == len(full))
dist = fs.distance_miles(BENTON, counties)
near = fs.filter_table(full, counties, home_geoid=BENTON, within_miles=100)
exp_near = set(full.loc[dist.reindex(full["GEOID"]).to_numpy() <= 100, "GEOID"])
mn = near.merge(full, on="GEOID", suffixes=("_f", ""))
check("'within 100 miles of home' keeps exactly the ranked counties within 100 miles of Benton, with unchanged fit scores and ranks",
      set(near["GEOID"]) == exp_near and BENTON in exp_near and bool((mn["fit_score_f"] == mn["fit_score"]).all() and (mn["rank_f"] == mn["rank"]).all()), f"{len(near)} counties")
both = fs.filter_table(full, counties, states=["AR"], home_geoid=BENTON, within_miles=100)
check("states and miles filters combine (both must hold)", set(both["GEOID"]) == set(f_ar["GEOID"]) & set(near["GEOID"]))
check("filtering does not change the number of ranked counties the engine reports (still 1,320)", fs.rank_counties(ALL_ONES).summary["counties_ranked"] == 1320)
say()

# ------------------------------------------------------------------ done
failed = [n for n, ok in results if not ok]
say(f"## Summary\n{len(results) - len(failed)} of {len(results)} checks passed." + (f" FAILED: {failed}" if failed else ""))
J["passed"] = len(results) - len(failed)
J["total"] = len(results)
(CAPSTONE / "output" / "fit_score_checks.md").write_text("# fit_score.py checks\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
(CAPSTONE / "output" / "fit_score_checks.json").write_text(json.dumps(J, indent=1, default=float), encoding="utf-8")
sys.exit(1 if failed else 0)
