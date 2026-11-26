"""Step 5 of handoff 02: write docs/fit_score_method.md, the text the "How this works" page will use
word for word. Every number comes from fit_score.py, factors.py and the data table."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402

f0 = lambda x: f"{int(x):,}"
counties = fs.load_counties()
SIX = F.DATA_KEYS
ALL1 = fs.Weights({k: 1 for k in SIX})
r = fs.rank_counties(ALL1)
S, T = r.summary, r.table
b = T[T.GEOID == "05007"].iloc[0]
n = S["counties_ranked"]

# weights example
order = ["finance_pay", "finance_jobs", "rent_burden", "unemployment", "growth", "disaster_risk"]
w6 = fs.weights_from_order(order)
w7 = fs.weights_from_order(order + ["home_distance"])
ex_w = "\n".join(f"| {i + 1} | {F.FACTORS[k].label} | {w6[k]} | {w6.percents[k]:.1f}% |" for i, k in enumerate(order))

# Benton worked example, finance pay in full
fp = T["finance_pay_value"]
bv = float(b["finance_pay_value"])
worse = int((fp.round(9) < round(bv, 9)).sum())          # counties that pay less (worse)
better = int((fp.round(9) > round(bv, 9)).sum())         # counties that pay more (better)
tied = n - 1 - worse - better                            # other counties with the same pay (left out)
score_fp = 100 * worse / (worse + better) if worse + better else 100.0
assert abs(score_fp - float(b["finance_pay_score"])) < 1e-9
rows = "\n".join(
    f"| {F.FACTORS[k].label} | {F.format_value(k, b[f'{k}_value'])} | {b[f'{k}_score']:.2f} | 1 | {b[f'{k}_contribution']:.2f} |" for k in SIX)
score_sum = sum(b[f"{k}_score"] for k in SIX)

# factor table
ft = "\n".join(f"| {x['label']} | {x['measures']} | {x['better_when'].capitalize()} | {x['source_date']} |"
               for x in F.factor_table_rows())

# caveat numbers
by = S["left_out_by_factor"]
n_rent = int(counties.rent_burden_pct.notna().sum())
n_pay_blank = int(counties.finance_pay.isna().sum())
n_cbp_blank = int(counties.finance_jobs_per_10k.isna().sum())
n_dis_blank = int(counties.disaster_count.isna().sum())
n_growth_blank = int(counties.growth_per_1000.isna().sum())
n_unemp_blank = int(counties.unemployment_pct.isna().sum())
tie_best = int((T["disaster_risk_value"] == T["disaster_risk_value"].min()).sum())
tie_score = float(T.loc[T["disaster_risk_value"] == T["disaster_risk_value"].min(), "disaster_risk_score"].iloc[0])
assert tie_score == 100.0
dis_min = F.format_value("disaster_risk", T["disaster_risk_value"].min())
dc_blank = bool(counties.loc[counties.GEOID == "11001", "finance_pay"].isna().iloc[0])

doc = f"""# How the fit score works (the text of "How this works")

All numbers on this page were computed by `fit_score.py` from `data_clean/capstone_counties.csv`. The factor table is generated from `factors.py`.

## 1. How your answers become weights

A weight says how much one factor counts. You put the factors in order, from the one that matters most to you to the one that matters least. With n factors in your order, the first gets a weight of n, the next n minus 1, and so on down to 1. The page shows each weight as a number and as a percent of all the weights added together.

For example, if you put the six data factors in this order, the weights are:

| Your order | Factor | Weight | Share of the total |
|---|---|---|---|
{ex_w}

The weights add up to {int(w6.total)}. If you also choose a home county, "Distance to home" joins your order and the weights run from 7 down to 1 (they add up to {int(w7.total)}). If you do not choose a home county, the distance factor is left out.

You can then change any weight with the sliders. The weights shown on the page are always exactly the weights used to score the counties. A factor with a weight of 0 is not used at all: it does not count in the score, and it does not remove any county from the ranking.

## 2. How the fit score is computed

1. **A factor is used when its weight is above 0.** A factor with weight 0 is ignored completely.
2. **Only counties with a value for every factor in use are ranked.** A county that has no value for even one factor you use is left out, because a missing value is not the same as zero. The page says how many counties were left out, and how many were left out because of each factor.
3. **Each factor gives each ranked county a score from 0 to 100.** A county's score is 100 times *worse* divided by (*worse* plus *better*). *Worse* is the number of other ranked counties that are strictly worse than it on this factor, and *better* is the number of other ranked counties that are strictly better. Counties with exactly the same value are left out of both counts, so tied counties get the same score. A county (or a group of tied counties) that nobody beats scores 100, and one that beats nobody scores 0. If every ranked county has the same value, they all score 100. "Worse" follows "better when": for a factor where higher is better, a smaller value is worse; for a factor where lower is better (rent burden, job market, disaster risk) or closer is better (distance), a larger value is worse. Values that differ only by tiny computer rounding errors (such as 2.4 and 2.4000000000000004) count as equal.
4. **The fit score is the weighted average of the scores:** add up (weight times score) for every factor in use, then divide by the sum of the weights in use.
5. **Each factor's contribution is its weight times its score, divided by the sum of the weights.** The contributions of all the factors add up to the fit score; the stacked bar chart shows them.
6. **Rank 1 is the highest fit score.** Counties with the same fit score share the same rank (the smaller one). The list is sorted by fit score, then by county name.

**Worked example: Benton County, Arkansas, with all six data factors at weight 1.** {f0(n)} counties have a value for all six factors, so {f0(n)} counties are ranked. Benton County's finance pay is {F.format_value('finance_pay', bv)} a year. Among the other {f0(n - 1)} ranked counties, {f0(worse)} pay less (worse), {f0(better)} pay more (better), and {f0(tied)} {'pays' if tied == 1 else 'pay'} exactly the same (left out). Its finance pay score is therefore 100 x {f0(worse)} / ({f0(worse)} + {f0(better)}) = {score_fp:.2f}. The same steps on the other five factors give:

| Factor | Benton County's value | Score (0 to 100) | Weight | Contribution |
|---|---|---|---|---|
{rows}

With every weight equal to 1 the weights add up to 6, so Benton County's fit score is ({" + ".join(f"{b[f'{k}_score']:.2f}" for k in SIX)}) / 6 = {score_sum / 6:.2f}. (The scores and contributions in the table are rounded to two decimals for display; the computation uses the unrounded numbers.) That is rank **{int(b['rank'])}** of {f0(n)} counties.

## 3. The factors

| Factor | What it measures (unit) | Better when | Source and date |
|---|---|---|---|
{ft}

## 4. Caveats

- **The ranking covers only counties with every factor in use.** With all six data factors, {f0(n)} of {f0(S['counties_total'])} counties have a value for every factor, so {f0(S['counties_left_out'])} are left out. Counties blank on each factor: rent burden {f0(by['rent_burden']['blank'])}, finance jobs {f0(by['finance_jobs']['blank'])}, finance pay {f0(by['finance_pay']['blank'])}, job market {f0(by['unemployment']['blank'])}, disaster risk {f0(by['disaster_risk']['blank'])}, growth {f0(by['growth']['blank'])} (a county can be blank on more than one). Turning a factor off (weight 0) can bring counties back: for example, leaving out rent burden ranks {f0(fs.rank_counties(fs.Weights({k: 1 for k in SIX if k != 'rent_burden'})).summary['counties_ranked'])} counties.
- **Rent exists only for Zillow's counties:** {f0(n_rent)} of {f0(S['counties_total'])} counties. Rent burden also needs the county's median household income. Zillow still lists Connecticut's eight old counties, while this site uses Connecticut's nine planning regions, so Connecticut has no rent.
- **Finance pay is withheld in small counties.** The Bureau of Labor Statistics hides pay where it could identify an employer, and {f0(n_pay_blank)} counties have no finance pay (withheld, or not listed). The District of Columbia is not ranked on finance pay, because BLS withholds its finance pay at both the county and the state level.
- **Finance jobs and finance pay count differently and cover different years.** Finance jobs are businesses counted by the Census Bureau for 2023; finance pay comes from BLS unemployment-insurance records for 2025. {f0(n_cbp_blank)} counties have no finance-jobs value: Puerto Rico, and very small counties where the Census Bureau's file has no finance entry.
- **Small counties give unstable ratios.** Finance jobs per 10,000 residents divides 2023 businesses by 2024 population; a few businesses in a small county can swing the number.
- **The factors cover different years (2022 to 2026):** income 2022, unemployment 2023, businesses 2023, population and movers 2024, finance pay 2025, rent September 2026, disasters 2015 to October 2026.
- **Disaster risk counts only declarations that name the county.** Statewide declarations are not counted. FEMA records use the county codes in force when each disaster was declared, so {f0(n_dis_blank)} counties whose codes changed (Connecticut's planning regions, and two Alaska census areas) have no disaster count and are left out when disaster risk is used. Oglala Lakota County, South Dakota, was renamed from Shannon County in 2015, so it uses the disasters FEMA lists for Shannon County.
- **Unemployment is where people live, not where jobs are.**
- **Many counties tie on some factors.** Disaster risk is a small whole number, so {tie_best} of the {f0(n)} ranked counties tie for the fewest ({dis_min} {'declaration' if dis_min == '1' else 'declarations'}); each of them scores {tie_score:.0f}, because a county that nobody beats scores 100. Tied counties always get the same score on that factor.
- **Scores are relative.** A score of 80 means that, of the ranked counties that are not tied with it on that factor, 80 percent are worse than it. It does not say the value is good or bad on its own, and it changes if the set of ranked counties changes.
- **The fit score is a way to sort counties by the weights you chose.** It is not a prediction, and it does not include taxes, schools, weather, or anything else that is not in the table above.
"""
(C / "docs").mkdir(exist_ok=True)
(C / "docs" / "fit_score_method.md").write_text(doc, encoding="utf-8")
print("written", len(doc), "characters")
