"""The fit score engine: answers -> weights -> ranked counties.

The website only displays what this module computes. The rules rank_counties
follows (the "How this works" page states them word for word, see
docs/fit_score_method.md):

 1. A factor is used when its weight is above 0. A factor with weight 0 is not
    used at all and does not remove any county.
 2. Keep only counties with a value for every factor in use. Report how many
    were left out and, per factor, how many were left out because of it.
 3. Score per factor, among the kept counties: score = 100 x worse / (worse +
    better), where "worse" and "better" count the OTHER kept counties that are
    strictly worse or strictly better on this factor (ties are left out). A tied
    best group scores 100 and a tied worst group scores 0; if every kept county
    is tied, all score 100. "Worse" follows the direction: for lower-is-better
    and closer-is-better factors a larger value is worse.
 4. Fit score = sum over factors in use of (weight x score) / sum of weights.
 5. Each factor's contribution = weight x score / sum of weights, so the
    contributions add up to the fit score.
 6. Rank 1 = the highest fit score. Equal fit scores share the same rank (the
    smaller one). The list is sorted by fit score, then county name.

Three small conventions, all stated on the methodology page:
 * Values are compared after rounding to 9 decimal places, so numbers that differ
   only by floating-point noise (2.4 and 2.4000000000000004) count as tied. The
   stored values are never changed.
 * Fit scores are compared after rounding to 9 decimal places for ranks and ties.
 * With exactly one kept county every county is tied, so it scores 100.

Two factors are computed from the visitor's choice instead of read from a column: distance to the home county
(miles, closer is better) and place size (|county's place band - chosen band|, 0 to 3, closer is better). Both are
scored by rule 3 like every other factor.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import factors as F

HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "data_clean" / "capstone_counties.csv"   # relative to this file, never a laptop path
EARTH_RADIUS_MILES = 3958.8
TIE_DECIMALS = 9
DISTANCE_COLUMN = "home_distance_miles"
PLACE_VALUE_COLUMN = "place_size_bands_away"


# --------------------------------------------------------------------------- data
def load_counties(path=None) -> pd.DataFrame:
    """Read data_clean/capstone_counties.csv with GEOID (and other identifiers) as text."""
    df = pd.read_csv(path or DATA_PATH, dtype={"GEOID": str, "USPS": str, "NAME": str})
    if not df["GEOID"].is_unique or not (df["GEOID"].str.len() == 5).all():
        raise ValueError("GEOID must be a unique 5-character text code")
    return df


def distance_miles(home_geoid: str, counties: pd.DataFrame | None = None) -> pd.Series:
    """Great-circle (haversine) miles from the home county's internal point to every
    county's internal point, radius 3,958.8 miles. The home county is 0.
    Returned as a Series indexed by GEOID."""
    df = counties if counties is not None else load_counties()
    home = df.loc[df["GEOID"] == home_geoid]
    if home.empty:
        raise ValueError(f"home county {home_geoid!r} is not in the table")
    lat1, lon1 = math.radians(float(home["lat"].iloc[0])), math.radians(float(home["lon"].iloc[0]))
    lat2, lon2 = np.radians(df["lat"].astype(float).to_numpy()), np.radians(df["lon"].astype(float).to_numpy())
    a = np.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    d = 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))
    return pd.Series(d, index=df["GEOID"].to_numpy(), name=DISTANCE_COLUMN)


def place_bands_away(place_band: int, counties: pd.DataFrame | None = None) -> pd.Series:
    """Place-size value for a visitor who chose `place_band` (1 big city, 2 mid-size, 3 small city or town,
    4 countryside): |county's place_band - chosen band|, 0 to 3, Series indexed by GEOID. A county with a blank
    place_band stays blank (never 0)."""
    if place_band not in F.PLACE_BANDS:
        raise ValueError(f"place band must be one of {sorted(F.PLACE_BANDS)}, got {place_band!r}")
    df = counties if counties is not None else load_counties()
    away = (df[F.PLACE_COLUMN].astype(float) - float(place_band)).abs()
    return pd.Series(away.to_numpy(), index=df["GEOID"].to_numpy(), name=PLACE_VALUE_COLUMN)


# ------------------------------------------------------------------------ weights
class Weights(dict):
    """factor key -> weight. The one object that drives the weights table, the score
    and the ranking, so the weights shown are the weights used. `.percents` gives
    each weight as a percent of the total."""

    @property
    def total(self) -> float:
        return float(sum(self.values()))

    @property
    def percents(self) -> dict:
        t = self.total
        return {k: (100.0 * v / t if t > 0 else 0.0) for k, v in self.items()}


def weights_from_order(order) -> Weights:
    """Rank weights. With n factors in the order, the first gets n, the next n-1,
    down to 1. Use .percents for each weight's percent of the total."""
    order = list(order)
    if not order:
        raise ValueError("the order is empty")
    if len(set(order)) != len(order):
        raise ValueError("a factor appears twice in the order")
    unknown = [k for k in order if k not in F.FACTORS]
    if unknown:
        raise ValueError(f"unknown factor(s): {unknown}")
    n = len(order)
    return Weights({k: n - i for i, k in enumerate(order)})


def _clean_weights(weights: Mapping) -> dict:
    unknown = [k for k in weights if k not in F.FACTORS]
    if unknown:
        raise ValueError(f"unknown factor(s): {unknown}")
    out = {}
    for k, v in weights.items():
        if isinstance(v, bool) or not isinstance(v, (int, float, np.integer, np.floating)) or not math.isfinite(v) or v < 0:
            raise ValueError(f"weight for {k!r} must be a finite number of at least 0, got {v!r}")
        out[k] = v
    if not any(v > 0 for v in out.values()):
        raise ValueError("at least one factor needs a weight above 0")
    return out


# ------------------------------------------------------------------------ scoring
def percentile_scores(values: pd.Series, direction: str) -> pd.Series:
    """Rule 3 for one factor, among the counties in `values` (all non-blank).
    Score = 100 x worse / (worse + better); worse and better count the other
    counties that are strictly worse or strictly better. If nobody is worse or
    better (all tied, or one county), every county scores 100."""
    if direction not in (F.HIGHER, F.LOWER, F.CLOSER):
        raise ValueError(f"unknown direction {direction!r}")
    if values.isna().any():
        raise ValueError("scores are computed only for counties with a value")
    n = len(values)
    if n == 0:
        return values.astype(float)
    key = values.astype(float).round(TIE_DECIMALS)
    smaller = key.rank(method="min") - 1            # counties with a strictly smaller value
    larger = n - key.rank(method="max")             # counties with a strictly larger value
    if direction == F.HIGHER:                       # worse = smaller, better = larger
        worse, better = smaller, larger
    else:                                           # lower / closer: worse = larger, better = smaller
        worse, better = larger, smaller
    total = worse + better
    score = 100.0 * worse / total.where(total > 0, 1)
    return score.where(total > 0, 100.0)


@dataclass
class Ranking:
    table: pd.DataFrame
    summary: dict


def rank_counties(weights: Mapping, home_geoid: str | None = None,
                  counties: pd.DataFrame | None = None, place_band: int | None = None) -> Ranking:
    """Rank counties by fit score (rules 1 to 6). `weights` maps factor key -> weight;
    a key that is missing or 0 is not used. `home_geoid` is needed when the distance factor is used and
    `place_band` (1 to 4) when the place-size factor is used."""
    w = _clean_weights(weights)
    df = counties if counties is not None else load_counties()
    used = [k for k in F.ALL_KEYS if w.get(k, 0) > 0]                     # rule 1
    unused = [k for k in F.ALL_KEYS if k not in used]

    if F.DISTANCE_KEY in used:
        if not home_geoid:
            raise ValueError("the distance factor has a weight but no home county was given")
        dist = distance_miles(home_geoid, df)
    else:
        dist = None

    if F.PLACE_KEY in used:
        if place_band is None:
            raise ValueError("the place-size factor has a weight but no place size was chosen")
        away = place_bands_away(int(place_band), df)
    else:
        away = None

    vals = pd.DataFrame(index=df.index)
    for k in used:
        if k == F.DISTANCE_KEY:
            vals[k] = dist.reindex(df["GEOID"]).to_numpy()
        elif k == F.PLACE_KEY:
            vals[k] = away.reindex(df["GEOID"]).to_numpy()
        else:
            vals[k] = df[F.FACTORS[k].column].astype(float).to_numpy()

    present = vals.notna().all(axis=1)                                    # rule 2
    blank = {k: int(vals[k].isna().sum()) for k in used}
    only = {k: int((vals[k].isna() & vals.drop(columns=k).notna().all(axis=1)).sum()) for k in used}
    kept = vals[present]
    n_kept = len(kept)

    total_w = float(sum(w[k] for k in used))
    out = pd.DataFrame({"GEOID": df.loc[kept.index, "GEOID"], "county": df.loc[kept.index, "NAME"],
                        "state": df.loc[kept.index, "USPS"]})
    fit = pd.Series(0.0, index=kept.index)
    for k in used:
        s = percentile_scores(kept[k], F.FACTORS[k].direction)            # rule 3
        c = w[k] * s / total_w                                            # rule 5
        out[f"{k}_value"], out[f"{k}_score"], out[f"{k}_contribution"] = kept[k], s, c
        fit = fit + w[k] * s                                              # rule 4
    out["fit_score"] = fit / total_w if n_kept else fit
    out["_f"] = out["fit_score"].round(TIE_DECIMALS)
    out = out.sort_values(["_f", "county", "GEOID"], ascending=[False, True, True])   # rule 6
    out["rank"] = out["_f"].rank(method="min", ascending=False).astype(int)
    cols = ["rank", "GEOID", "county", "state", "fit_score"] + [f"{k}_{p}" for k in used for p in ("value", "score", "contribution")]
    out = out[cols].reset_index(drop=True)

    wused = Weights({k: w[k] for k in used})
    summary = {
        "counties_total": int(len(df)),
        "counties_ranked": int(n_kept),
        "counties_left_out": int(len(df) - n_kept),
        "left_out_by_factor": {k: {"blank": blank[k], "only_this_factor": only[k]} for k in used},
        "factors_used": used,
        "factors_not_used": unused,
        "weights": dict(wused),
        "weight_percents": wused.percents,
        "total_weight": total_w,
        "home_geoid": home_geoid if F.DISTANCE_KEY in used else None,
        "place_band": int(place_band) if F.PLACE_KEY in used else None,
    }
    return Ranking(out, summary)


def filter_table(table: pd.DataFrame, counties: pd.DataFrame | None = None, states=None,
                 home_geoid: str | None = None, within_miles: float | None = None) -> pd.DataFrame:
    """A "Show only" filter. It only HIDES rows of an already ranked table: scores, fit scores and ranks are not
    recomputed, so they stay national. `states` is a list of two-letter codes (None or empty = all states);
    `within_miles` (with a home county) keeps counties no farther than that from the home county's internal point."""
    out = table
    if states:
        out = out[out["state"].isin(list(states))]
    if within_miles is not None and home_geoid:
        d = distance_miles(home_geoid, counties if counties is not None else load_counties())
        out = out[d.reindex(out["GEOID"]).to_numpy() <= float(within_miles)]
    return out
