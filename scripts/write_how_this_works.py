"""Write assets/how_this_works.md, the text of the How this works page (committed; docs/ stays private).

Built from factors.py (the factor table), fit_score.py's rule text (rules 1 to 6 and the conventions, word for word
from its docstring) and live numbers from data_clean/capstone_counties.csv and fit_score.rank_counties.
Rerun whenever factors.py, fit_score.py or the data change; scripts/check_app.py fails if the file is out of date.

  .venv/bin/python -I -B scripts/write_how_this_works.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402
import quiz as Q  # noqa: E402
import site_lib as SL  # noqa: E402

OUT = C / "assets" / "how_this_works.md"
f0 = lambda x: f"{int(x):,}"


def rules_from_docstring():
    """Rules 1 to 6 and the conventions of fit_score.py, joined into single lines per item, otherwise word for word."""
    doc = fs.__doc__
    body = doc.split("docs/fit_score_method.md):", 1)[1]
    items, cur = [], None
    for line in body.splitlines():
        m = re.match(r"^\s*(\d)\.\s+(.*)$", line) or re.match(r"^\s*(\*)\s+(.*)$", line)
        if m:
            cur = [m.group(1), m.group(2).strip()]
            items.append(cur)
        elif line.strip().startswith("Conventions the code follows"):
            items.append(["h", line.strip()])
            cur = None
        elif cur is not None and line.strip():
            cur[1] += " " + line.strip()
    rules = [t for n, t in items if n.isdigit()]
    head = [t for n, t in items if n == "h"][0]
    conv = [t for n, t in items if n == "*"]
    assert len(rules) == 6 and len(conv) == 4, (len(rules), len(conv))
    return rules, head, conv


def build() -> str:
    df = fs.load_counties()
    n_all = len(df)
    ALL1 = fs.Weights({k: 1 for k in F.DATA_KEYS})
    r = fs.rank_counties(ALL1)
    S, T = r.summary, r.table
    n = S["counties_ranked"]
    by = S["left_out_by_factor"]
    b = T[T.GEOID == "05007"].iloc[0]
    cnt = lambda col: int(df[col].notna().sum())
    rules, conv_head, conv = rules_from_docstring()

    # Benton worked example (finance salary in full)
    fp = T["finance_pay_value"].round(9)
    bv = round(float(b["finance_pay_value"]), 9)
    worse, better = int((fp < bv).sum()), int((fp > bv).sum())
    tied = n - 1 - worse - better
    score_fp = 100 * worse / (worse + better)
    assert abs(score_fp - float(b["finance_pay_score"])) < 1e-9
    ex_rows = "\n".join(
        f"| {F.FACTORS[k].label} | {F.format_value(k, b[f'{k}_value'])} | {b[f'{k}_score']:.2f} | 5 | {b[f'{k}_contribution']:.2f} |" for k in F.DATA_KEYS)
    ssum = sum(float(b[f"{k}_score"]) for k in F.DATA_KEYS)
    at5 = fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS})).table.set_index("GEOID").loc["05007"]      # the weights the table shows
    assert abs(at5["fit_score"] - b["fit_score"]) < 1e-9 and int(at5["rank"]) == int(b["rank"])

    # default sliders example
    default = fs.Weights({k: 5 for k in F.DATA_KEYS})
    dpct = default.percents[F.DATA_KEYS[0]]

    tie_n = int((T["disaster_risk_value"] == T["disaster_risk_value"].min()).sum())
    tie_v = F.format_value("disaster_risk", T["disaster_risk_value"].min())
    n_dis_blank = int(df.disaster_count.isna().sum())
    n_cbp_blank = int(df.finance_jobs_per_10k.isna().sum())
    n_pay_blank = int(df.finance_pay.isna().sum())
    n_rent = cnt("rent_burden_pct")
    drop_rent = fs.rank_counties(fs.Weights({k: 1 for k in F.DATA_KEYS if k != "rent_burden"})).summary["counties_ranked"]
    n_pr = int((df.USPS == "PR").sum())
    pr = df[df.USPS == "PR"]
    n_pr_band = int(pr["place_band"].notna().sum())
    assert pr["growth_per_1000"].isna().all() and pr["finance_jobs_per_10k"].isna().all()      # what the Puerto Rico caveat says
    n_ct = int((df.USPS == "CT").sum())

    bands = df["place_band"].value_counts()
    bc = lambda k: int(bands.get(float(k), 0))
    n_band_blank = int(df["place_band"].isna().sum())
    bent = df[df.GEOID == "05007"].iloc[0]
    micro_big = df[(df.cbsa_area_type.fillna("").str.startswith("Micro")) & (df.metro_pop_2024 >= 250000)].cbsa_title.unique()
    assert len(micro_big) == 1, micro_big                    # the sentence in Caveats names the one such area
    order6 = ["finance_pay", "finance_jobs", "rent_burden", "unemployment", "growth", "disaster_risk"]
    w6 = fs.weights_from_order(order6)
    ex6 = "\n".join(f"| {i + 1} | {F.FACTORS[k].label} | {w6[k]} | {w6.percents[k]:.1f}% |" for i, k in enumerate(order6))
    worst6, mean6, best6 = Q.comparison_stats(6)
    n_versions = min(len(v["versions"]) for v in Q.load_questions()["cards"].values())

    months = pd.read_csv(C / "data_clean" / "rent_history.csv", dtype={"month": str})["month"]
    assert (months.min()[:7], months.max()[:7]) == ("2015-01", "2026-09"), (months.min(), months.max())      # the span stated in section 8

    sources = [
        ("County list and middle point of each county", "Census Bureau 2025 county list (gazetteer)", cnt("lat")),
        ("Population and people moving in from other counties, 2024", "Census Bureau population estimates", cnt("mig_per_1000")),
        ("Unemployment rate 2023", "USDA Economic Research Service", cnt("unemployment_pct")),
        ("Median household income 2022 (for rent burden)", "USDA Economic Research Service", cnt("Median_Household_Income_2022")),
        ("Typical rent, September 2026 (for rent burden)", "Zillow Observed Rent Index", cnt("rent_2026_09")),
        ("Federal disaster declarations, 2015 to October 2026", "FEMA OpenFEMA", cnt("disaster_count")),
        ("Finance and insurance businesses, 2023", "Census Bureau County Business Patterns", cnt("cbp_fin_estab_2023")),
        ("Finance and insurance pay, 2025", "Bureau of Labor Statistics QCEW", cnt("qcew_fin_pay")),
        ("Metro or micro area and its 2024 population (for place size)", "Census Bureau area delineations, July 2023; population estimates", cnt("place_band")),
    ]
    src_rows = "\n".join(f"| {a} | {b_} | {c:,} of {n_all:,} |" for a, b_, c in sources)

    md = f"""# How this works

The Game of Rent asks where a finance graduate should live. Every number on this site is computed from one data table (built {SL.DATA_DATE}) by the code that runs this site. This page explains the data, the factors, how your answers become weights, how the fit score is computed, and what to keep in mind when you read the results.

## 1. The data

The site has one row for every US county or county equivalent in the Census Bureau's 2025 county list: **{n_all:,} rows**. That includes Alaska's boroughs and census areas, Connecticut's nine planning regions, and Puerto Rico's {n_pr} municipios. Each row is identified by the county's 5-digit code (state code plus county code, kept as text so that Arkansas's 05007 keeps its leading zero).

Each source below was joined to the list by that county code. Every join kept all {n_all:,} rows: no county was added or lost, and a county with no value in a source keeps a blank (a blank is never turned into 0).

| What | Where it comes from | Counties with a value |
|---|---|---|
{src_rows}

## 2. The factors

The table lists what each factor measures, which direction is better, the source and its date, and where the factor comes from: the county table built in class, or a new source joined to it by county code.

<!-- FACTOR TABLE START -->
{SL.factor_table_markdown()}
<!-- FACTOR TABLE END -->

## 3. The questions, and how your answers become weights

The site asks one question at a time and shows how many questions there can be at most (the exact number depends on your answers). The Back button undoes your last answer. On the welcome screen you can also skip the questions: every data factor then starts at weight 5, with no home county and no place-size choice, the summary says "Starting weights: all equal (change them below)", and you set the weights yourself.

1. **Home.** You pick a state and a county, or say that home doesn't matter to you.
2. **Distance** (only if you picked a home county). "Do you want to live close to home?" gives the distance factor a weight of 6 if it matters a lot, 3 if it would be nice, and leaves it out if it doesn't matter.
3. **Place size.** You pick the kind of place you want: a big city, a mid-size city, a small city or town, the countryside, or no preference.
4. **How much that matters** (only if you picked a kind of place). "A lot" gives the place-size factor a weight of 6 and "A little" gives it 3 (section 6).
5. **Trade-offs.** Each question puts two of your priorities side by side. Your choices sort them from most to least important, so we only ask the pairs we need. The six data factors (finance salary, finance firms, rent burden, job market, disaster risk and growth) are put in order with either/or questions: each shows two scenarios, each describing the good side of one factor, and you pick the one you would rather have. The questions are chosen by merge insertion, a classic method for sorting with the fewest comparisons. Ranking six factors takes at most {worst6} questions, and {mean6:.1f} on average over all the orders you could have in mind. The order of the questions and the side each scenario appears on are random. The factor you pick is the more important one. Each factor has {n_versions} differently worded scenarios, used in a random order; none is shown twice in one quiz until all of them have been shown.

**From your answers to weights.** The six ranked factors get weights 6 for the first, 5 for the next, and so on down to 1 (the site's own function, the same one used everywhere). The distance and place-size answers give a weight of 6, 3 or not used, as described above. A factor that is not used has a weight of 0. For example, if your order from most to least important is Finance salary, Finance firms, Rent burden, Job market, Growth, Disaster risk, the weights are:

| Your order | Factor | Weight | Share of the six |
|---|---|---|---|
{ex6}

The page shows each weight as a number and as a share of the total of all the weights in use.

## 4. Changing your answers afterward

You do not have to retake the questions. Under "Your coat of arms and weights" at the top of the results is your coat of arms, and a panel (closed after the questions, open after you skip them) lets you change your home county and place size and set one dropdown (0 to 10) for every factor, with a line on what the factor measures and what the number means. Every change ranks the counties again at once.

**Your coat of arms** comes from the weights in use:

- The factor with the most weight gives you its emblem and motto.
- When two or more factors are in use and every one of them has the same weight (for example right after you skip the questions), there is no top factor and you get the "Balanced" coat of arms, the crossed swords.
- When some of them, but not all, share the highest weight, the coat of arms shows the one your answers ranked first and adds "(tied with ...)" with the others. Distance to home and place size are not ranked by the questions, so they come after the six ranked factors; with no ranking at all (after skipping), the order of the factor table decides.

About the weights:

- A weight of 0 means the factor is not used at all. It does not count in the fit score and it does not remove any county from the ranking.
- The distance factor needs a home county and the place-size factor needs a place-size choice; without one, that factor stays off.
- If you change a weight yourself, the summary says the weights were set by you instead of by your answers.
- The weights table (weight and share) always shows exactly the weights used to compute the fit score.

## 5. How the fit score is computed

The fit score is one number from 0 to 100 for each county. Distance to home and place size have no column of data: they are computed for every county from your choice (miles from your home county, and how many size bands the county is from the place size you chose) and then scored by the same rules as every other factor. These are the rules, word for word as the code states them:

1. {rules[0]}
2. {rules[1]}
3. {rules[2]}
4. {rules[3]}
5. {rules[4]}
6. {rules[5]}

{conv_head}

- {conv[0]}
- {conv[1]}
- {conv[2]}
- {conv[3]}

**In plain words.** First the site finds the counties that have a value for every factor you use. Then, for each factor, it gives each of those counties a score. It counts how many other ranked counties are worse on that factor and how many are better (counties with exactly the same value are not counted either way). The score is 100 times "worse" divided by "worse plus better". A county that nobody beats scores 100 and a county that beats nobody scores 0. Finally the fit score is the weighted average of a county's scores: each score times its weight, added up, divided by the sum of the weights.

**Worked example: Benton County, Arkansas, with the six data factors at the same weight (no home county, no place-size choice).** {f0(n)} counties have a value for all six factors, so {f0(n)} counties are ranked. Benton County's finance salary is {F.format_value('finance_pay', float(b['finance_pay_value']))} a year. Among the other {f0(n - 1)} ranked counties, {f0(worse)} pay less (worse), {f0(better)} pay more (better), and {f0(tied)} {'pays' if tied == 1 else 'pay'} exactly the same (left out). Its finance salary score is 100 x {f0(worse)} / ({f0(worse)} + {f0(better)}) = {score_fp:.2f}. The same steps on the other five factors give:

| Factor | Benton County's value | Score (0 to 100) | Weight | Contribution (points) |
|---|---|---|---|---|
{ex_rows}

With equal weights the fit score is the average of the six scores: ({" + ".join(f"{b[f'{k}_score']:.2f}" for k in F.DATA_KEYS)}) / 6 = {ssum / 6:.2f}. (The table is rounded to two decimals for display; the computation uses the unrounded numbers.) That is rank **{int(b['rank'])}** of {f0(n)} ranked counties.

## 6. Place size

Place size says what kind of place a county is in. Each county is in a metropolitan or micropolitan area or in none (Census Bureau area delineations, July 2023). The site adds up the 2024 population (Census population estimates) of every county in the same area, and sorts counties into four bands:

| Band | Place | Counties |
|---|---|---|
| 1 | Big city: area population of 1,000,000 or more | {bc(1):,} |
| 2 | Mid-size city: 250,000 to 999,999 | {bc(2):,} |
| 3 | Small city or town: under 250,000 | {bc(3):,} |
| 4 | Countryside: in no metro or micro area | {bc(4):,} |

{n_band_blank} counties (Puerto Rico) have no band because their area has no population estimate. Benton County, Arkansas is in the {bent.cbsa_title} metro area, 2024 population {int(bent.metro_pop_2024):,}, so it is in band {int(bent.place_band)}. A county's place-size value is the number of bands it is away from your choice (0 to 3; 0 is an exact match), and closer is better. If you choose Big city, every county in a metro area of one million or more scores 100 on this factor.

## 7. The results page: the filters, the map, the table and the charts

"Your ranking" shows, from top to bottom: a count of the ranked counties and the weights in use; the Filters panel; your top three counties (gold, silver and bronze cards with the two factors that add the most to each score); the map; the ranking table; "Why each county made your top 10" (or 25 or 50); and "Pay against rent".

**The filters** panel holds the one "Show top" choice (10, 25 or 50), which the map, the table and the charts all follow, "Show only these states", and "Within this many miles of home" when you have a home county. The state and distance filters only hide counties. Scores and ranks stay national: a county's rank is its rank among all the ranked counties, whatever you hide.

**The map** colors ranked counties in blues by fit score (light blue is low, deep navy is high) and shows counties with no data for a factor you chose in gray. Your top counties are crimson with a bold outline, the #1 county has a gold star, and your home county, if you chose one, is green and labeled "Home". Hover over a county to see its rank, fit score and every factor in use with its unit. The buttons in the top right corner zoom in, zoom out and reset; the scroll wheel and dragging do not move the map. Puerto Rico is outside the map view.

**The ranking table** lists rank, county, state, fit score and the value of every factor in use, with each unit under the factor's name.

**Why each county made your top 10** (or 25 or 50) draws one bar per county, split into the points each factor adds to its fit score; the pieces add up to the fit score.

**Pay against rent** draws every ranked county as one dot: rent burden across and finance salary up. Two dashed lines at the median rent burden and the median finance salary of the counties drawn split the chart into four tinted areas, each labeled (more pay or less pay, less rent or more rent). Your top counties are crimson markers; the first ten carry their rank number, with a key under the chart giving their names, and any others are smaller dots whose names show when you hover. Your home county is a green diamond, and all other counties are small and gray. The chart uses the data for those two factors even if you gave one of them a weight of 0, and its caption says so. Its axes stop short of the few extreme counties, and the caption says how many fall outside and names the largest.

## 8. Compare two counties

Pick any two counties on the "Compare two counties" tab. The tab shows, from top to bottom:

- **In plain words:** one sentence per factor that both counties have, saying which is higher, lower, closer or the same and which comes out ahead. Rent burden and unemployment are already percentages, so their gap is given in percentage points; other positive values are compared in percent.
- **Side by side:** each county's value, the US median (the middle value over all counties that have a value, with that number of counties as n) and which county is better. The six data factors are always listed.
- **Distance to home and place size** are added to the sentences, the table and the chart only when their weight is above 0: miles from your home county, and how many size bands each county is from your choice, with the county's own size band in words.
- **Fit score under your weights:** each county's rank and fit score, or which factor it has no value for.
- **Who wins on each factor:** one bar per county and factor in use, from 0 to 100. For a ranked county the bars are the very scores the fit score uses (rule 3, among the ranked counties), so their weighted average is the county's fit score. A county that is not ranked has no such scores: its bars are lighter and hatched and are scored among all counties with a value for that factor, so they do not add up to a fit score. If every weight is 0, the six data factors are shown that second way.
- **Rent over time:** typical monthly rent for the two counties from the Zillow Observed Rent Index, county file, monthly, January 2015 to September 2026, pulled {SL.ZILLOW_DATE}. A month with no value is a gap, not zero, and a county Zillow does not cover has no line.

## 9. Caveats

- **Only counties with a value for every factor in use are ranked.** With all six data factors, {f0(n)} of {f0(S['counties_total'])} counties have a value for every factor, so {f0(S['counties_left_out'])} are left out. Counties with no value, by factor: rent burden {f0(by['rent_burden']['blank'])}, finance firms {f0(by['finance_jobs']['blank'])}, finance salary {f0(by['finance_pay']['blank'])}, job market {f0(by['unemployment']['blank'])}, disaster risk {f0(by['disaster_risk']['blank'])}, growth {f0(by['growth']['blank'])} (a county can be missing more than one). Turning a factor off (weight 0) brings counties back: for example, leaving out rent burden ranks {f0(drop_rent)} counties. The site always says how many counties were left out.
- **Rent exists only for Zillow's counties:** {f0(n_rent)} of {f0(n_all)}. Rent burden also needs the county's median household income. Zillow still lists Connecticut's eight old counties, while this site uses Connecticut's nine planning regions, so Connecticut has no rent.
- **Finance salary is withheld in small counties.** The Bureau of Labor Statistics hides pay where it could identify an employer, and {f0(n_pay_blank)} counties have no finance salary (withheld, or not listed). A blank is never counted as 0. The District of Columbia is not ranked on finance salary, because BLS withholds its finance salary at both the county and the state level.
- **Finance firms and finance salary count differently and cover different years.** Finance firms are businesses counted by the Census Bureau for 2023; finance salary comes from BLS unemployment-insurance records for 2025, so the two do not match exactly (they agree closely: where both exist, the counts are strongly correlated). {f0(n_cbp_blank)} counties have no finance-firms value: Puerto Rico, and very small counties where the Census Bureau's file has no finance entry.
- **Small counties give unstable ratios.** Finance firms per 10,000 residents divides 2023 businesses by 2024 population; a few businesses in a small county can swing the number.
- **The factors cover different years (2022 to 2026):** income 2022, unemployment 2023, businesses 2023, population and movers 2024, finance salary 2025, rent September 2026, disasters 2015 to October 2026.
- **Disaster risk counts only declarations that name the county.** Statewide declarations are not counted. FEMA records use the county codes in force when each disaster was declared, so {f0(n_dis_blank)} counties whose codes changed (Connecticut's {n_ct} planning regions, and the Alaska census areas Chugach and Copper River) have no disaster count and are left out when disaster risk is used. Oglala Lakota County, South Dakota, was renamed from Shannon County in 2015, so it uses the disasters FEMA lists for Shannon County.
- **Unemployment is where people live, not where jobs are.**
- **Puerto Rico** has no population or movers estimate in this table, so its {n_pr} municipios are left out whenever growth or finance firms are used (and {n_pr - n_pr_band} of them when place size is used, since only {n_pr_band} have a size band).
- **Place size is by area, not by county.** A county's band comes from the total population of its whole metro or micro area (one micropolitan area, {micro_big[0]}, has 250,000 or more people and so is band 2). Counties outside any area are "countryside", including some with a town of a few thousand people. The areas are the Census Bureau's July 2023 delineations and the population is 2024.
- **Distance to home is a straight line** between the middle points of two counties, not a driving distance.
- **Many counties tie on some factors.** Disaster risk is a small whole number, so {tie_n} of the {f0(n)} ranked counties tie for the fewest ({tie_v} {'declaration' if tie_v == '1' else 'declarations'}); each scores 100, because a county that nobody beats scores 100. Tied counties always get the same score on that factor.
- **Scores are relative.** A score of 80 means that, of the ranked counties that are not tied with it on that factor, 80 percent are worse than it. It does not say a value is good or bad on its own, and it changes if the set of ranked counties changes (for example when you change a weight to 0).
- **The fit score is a way to sort counties by the weights you chose.** It is not a prediction, and it does not include taxes, schools, weather, or anything else that is not in the factor table.

## 10. Credits and links

- County list and middle points: [Census Bureau 2025 Gazetteer, counties](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_counties_national.zip)
- Population and migration estimates: [Census Bureau, County Population Totals 2020-2024](https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv)
- Unemployment rate and median household income: [USDA Economic Research Service, County-level data sets](https://ers.usda.gov/sites/default/files/_laserfiche/DataFiles/48747/Unemployment2023.xlsx)
- Metro and micro area names: [Census Bureau delineation file, 2023](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx)
- Finance and insurance businesses: [Census Bureau, County Business Patterns 2023](https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip)
- Finance and insurance pay: [Bureau of Labor Statistics, Quarterly Census of Employment and Wages, 2025 annual averages](https://data.bls.gov/cew/data/api/2025/a/industry/52.csv)
- Rent: [Zillow Observed Rent Index](https://www.zillow.com/research/data/), county file, from the course's data snapshot of 2026-10-26, pulled {SL.ZILLOW_DATE}.
- Disaster declarations: [FEMA OpenFEMA, Disaster Declarations Summaries](https://www.fema.gov/about/openfema/data-sets), from the course's data snapshot of 2026-10-26, pulled {SL.ZILLOW_DATE}.
- County boundaries for the map: [Census Bureau 2025 cartographic boundary file, counties 1:20,000,000](https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_county_20m.zip)
- Built with [Streamlit](https://streamlit.io) and [Plotly](https://plotly.com/python/).
- Fonts, from [Google Fonts](https://fonts.google.com) under the SIL Open Font License 1.1: [Cinzel Decorative](https://fonts.google.com/specimen/Cinzel+Decorative) for the title, [Cinzel](https://fonts.google.com/specimen/Cinzel) for headings, tabs and buttons, and [EB Garamond](https://fonts.google.com/specimen/EB+Garamond) for body text. Your browser loads them from Google Fonts when it shows the page; if it cannot, it uses its own serif font.
- Music: "Greensleeves", a traditional English tune (public domain). Sounds: the [MuseScore_General SoundFont](https://musescore.org/en/handbook/3/soundfonts-and-sfz-files) (MIT license), made from FluidR3 by Frank Wen (Copyright (c) 2000-02), with the mono conversion by Michael Cowgill (2014-17) and the adaptation for MuseScore_General by S. Christian Collins (2018-19). Arranged and rendered for this site with a classical guitar and a harp (a flute joins on the chorus).
- Emblems, crossed swords, castle and the night-sky and stone look: drawn for this site (original artwork made in code; no image or icon was copied).
"""
    return md


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    print("written", OUT, len(OUT.read_text()), "characters")
