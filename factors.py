"""The factor definitions: the ONLY place where a factor's label, unit, direction,
source, date, description, display format and "why it matters" line are written.

The ranking table, the charts, the comparison page and the "How this works" page
all import from here, so they can never disagree. Rounding happens only when a
value is displayed (format_value); computation always uses the stored value.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Optional

# Direction words. "closer" is used only by the distance factor.
HIGHER, LOWER, CLOSER = "higher", "lower", "closer"

BETTER_WHEN_TEXT = {
    HIGHER: "higher is better",
    LOWER: "lower is better",
    CLOSER: "closer to your home county is better",
}

NO_DATA = "no data"  # shown for a blank; a blank is never shown as 0


@dataclass(frozen=True)
class Factor:
    key: str                 # short name used in weights and code
    column: Optional[str]    # column of data_clean/capstone_counties.csv (None = computed)
    label: str               # plain label shown to the visitor
    unit: str                # unit shown next to values and on axes
    direction: str           # HIGHER, LOWER or CLOSER
    source_date: str         # named source and its date
    description: str         # one plain sentence: what it measures
    why: str                 # short "why it matters" line
    fmt: Callable[[float], str]  # display format for one value
    better_text: str = ""        # replaces the standard "better when" words (used by factors that are 'closer')
    short_unit: str = ""         # a few words that follow a value in a small space ("a year", "per 10,000 residents")

    @property
    def better_when(self) -> str:
        return self.better_text or BETTER_WHEN_TEXT[self.direction]


def _pct(v):
    return f"{v:.1f}%"


FACTOR_LIST = [
    Factor(
        "rent_burden", "rent_burden_pct", "Rent burden", "% of median household income", LOWER,
        "Zillow Observed Rent Index, September 2026; USDA ERS median household income, 2022",
        "The share of a typical household's yearly income that a year of typical rent would take.",
        "Rent is the biggest bill for most households; a high share leaves little to save or invest.",
        _pct, short_unit="of household income"),
    Factor(
        "finance_jobs", "finance_jobs_per_10k", "Finance firms",
        "finance and insurance businesses per 10,000 residents", HIGHER,
        "Census County Business Patterns, 2023; Census population estimates, 2024",
        "How many finance and insurance businesses (banks, brokers, insurers and similar) the county has for every 10,000 residents.",
        "More such businesses usually means more places to work and more room to change employers without moving.",
        lambda v: f"{v:.1f}", short_unit="per 10,000 residents"),
    Factor(
        "finance_pay", "finance_pay", "Finance salary",
        "average annual pay in private finance and insurance jobs, $", HIGHER,
        "BLS Quarterly Census of Employment and Wages, 2025 annual averages",
        "Average yearly pay per job in private finance and insurance, 2025.",
        "It shows what a finance career pays there, before the cost of living is counted.",
        lambda v: f"${v:,.0f}", short_unit="a year"),
    Factor(
        "unemployment", "unemployment_pct", "Job market", "unemployment rate, %", LOWER,
        "USDA ERS, 2023",
        "The share of the county's labor force that is out of work and looking for a job, counted where people live.",
        "A low rate suggests it is easier to find a job or to change jobs.",
        _pct, short_unit="unemployment"),
    Factor(
        "disaster_risk", "disaster_count", "Disaster risk", "federal disaster declarations, 2015 to Oct 2026", LOWER,
        "FEMA OpenFEMA, pulled 2026-11-03",
        "How many different federal disaster declarations named the county from 2015 to October 2026.",
        "More declarations point to more storms, floods or fires, which can mean higher insurance costs and more disruption.",
        lambda v: f"{v:,.0f}", short_unit="declarations"),
    Factor(
        "growth", "growth_per_1000", "Growth", "net movers from other counties per 1,000 residents", HIGHER,
        "Census population estimates, 2024",
        "How many more people moved in from other U.S. counties than moved out in 2024, for every 1,000 residents.",
        "Places that attract newcomers tend to have growing job markets; places that lose people may offer fewer openings.",
        lambda v: f"{v:+.1f}", short_unit="movers per 1,000 residents"),
    Factor(
        "home_distance", None, "Distance to home", "miles, straight line", CLOSER,
        "Census county gazetteer, 2025 (internal points)",
        "The straight-line distance in miles between the middle point of your home county and the middle point of each county.",
        "Being near family and friends is worth something to many people.",
        lambda v: f"{v:,.0f} mi", short_unit="from home"),
    Factor(
        "place_size", None, "Place size", "size bands away from your choice", CLOSER,
        "Census Bureau metropolitan and micropolitan area delineations, July 2023; Census population estimates, 2024",
        "How far the county's place size is from the kind of place you chose: big city, mid-size city, small city or town, or countryside (0 bands away is an exact match).",
        "Some people want a big city's jobs and crowds; others want a small town or open country.",
        lambda v: "same band" if round(v) == 0 else f"{v:.0f} {'band' if round(v) == 1 else 'bands'} away",
        better_text="closer to the place size you chose is better"),
]

FACTORS = {f.key: f for f in FACTOR_LIST}

# where each factor comes from, for the "Where it comes from" column of the factor table: the county table built in class, or a new source
CLASS_TABLE = "County table from class (Weeks 8 to 11)"
NEW_SOURCE = "New source, joined by county code"
ORIGIN = {"rent_burden": CLASS_TABLE, "finance_jobs": f"{NEW_SOURCE} (County Business Patterns 2023)", "finance_pay": f"{NEW_SOURCE} (BLS QCEW 2025)",
          "unemployment": CLASS_TABLE, "disaster_risk": CLASS_TABLE, "growth": CLASS_TABLE,
          "home_distance": f"{CLASS_TABLE}: county gazetteer", "place_size": f"{CLASS_TABLE}: metro areas joined in Week 10"}
ALL_KEYS = [f.key for f in FACTOR_LIST]                 # in table order
DATA_KEYS = [f.key for f in FACTOR_LIST if f.column]    # the six data factors
DISTANCE_KEY = "home_distance"
PLACE_KEY = "place_size"
COMPUTED_KEYS = [DISTANCE_KEY, PLACE_KEY]      # factors with no column: computed from the visitor's choice
PLACE_COLUMN = "place_band"                    # the column the place-size factor is computed from
PLACE_BANDS = {1: "Big city (metro area of 1 million or more)", 2: "Mid-size city (metro area of 250,000 to 1 million)",
               3: "Small city or town (metro or micro area under 250,000)", 4: "Countryside (outside any metro or micro area)"}
BY_COLUMN = {f.column: f for f in FACTOR_LIST if f.column}


def format_value(key: str, value) -> str:
    """Display text for one value. A blank is shown as 'no data', never as 0."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return NO_DATA
    try:
        if value != value:  # NaN of another type (numpy, pandas)
            return NO_DATA
    except Exception:
        pass
    return FACTORS[key].fmt(float(value))


def value_with_unit(key: str, value) -> str:
    """Display text for one value with a few words of unit after it, for small spaces ('$96,387 a year'). A blank is 'no data'."""
    text = format_value(key, value)
    unit = FACTORS[key].short_unit
    if unit.endswith("declarations") and text == "1":
        unit = unit[:-1]
    return text if text == NO_DATA or not unit else f"{text} {unit}"


def factor_table_rows(keys=None):
    """Rows for the factor table on 'How this works': label, what it measures (with
    unit), better when, source and date, and where it comes from."""
    rows = []
    for k in (keys or ALL_KEYS):
        f = FACTORS[k]
        rows.append({
            "key": k, "label": f.label,
            "measures": f"{f.description} Unit: {f.unit}.",
            "better_when": f.better_when,
            "source_date": f.source_date,
            "origin": ORIGIN[k],
        })
    return rows
