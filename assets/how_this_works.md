# How this works

The Game of Rent asks where a finance graduate should live. Every number on this site is computed from one data table (built 2026-11-24) by the code that runs this site. This page explains the data, the factors, how your answers become weights, how the fit score is computed, and what to keep in mind when you read the results.

## 1. The data

The site has one row for every US county or county equivalent in the Census Bureau's 2025 county list: **3,222 rows**. That includes Alaska's boroughs and census areas, Connecticut's nine planning regions, and Puerto Rico's 78 municipios. Each row is identified by the county's 5-digit code (state code plus county code, kept as text so that Arkansas's 05007 keeps its leading zero).

Each source below was joined to the list by that county code. Every join kept all 3,222 rows: no county was added or lost, and a county with no value in a source keeps a blank (a blank is never turned into 0).

| What | Where it comes from | Counties with a value |
|---|---|---|
| County list and middle point of each county | Census Bureau 2025 county list (gazetteer) | 3,222 of 3,222 |
| Population and people moving in from other counties, 2024 | Census Bureau population estimates | 3,144 of 3,222 |
| Unemployment rate 2023 | USDA Economic Research Service | 3,212 of 3,222 |
| Median household income 2022 (for rent burden) | USDA Economic Research Service | 3,143 of 3,222 |
| Typical rent, September 2026 (for rent burden) | Zillow Observed Rent Index | 1,358 of 3,222 |
| Federal disaster declarations, 2015 to October 2026 | FEMA OpenFEMA | 3,211 of 3,222 |
| Finance and insurance businesses, 2023 | Census Bureau County Business Patterns | 3,022 of 3,222 |
| Finance and insurance pay, 2025 | Bureau of Labor Statistics QCEW | 2,541 of 3,222 |
| Metro or micro area and its 2024 population (for place size) | Census Bureau area delineations, July 2023; population estimates | 3,151 of 3,222 |

## 2. The factors

The table lists what each factor measures, which direction is better, the source and its date, and where the factor comes from: the county table built in class, or a new source joined to it by county code.

<!-- FACTOR TABLE START -->
| Factor | What it measures (unit) | Better when | Source and date | Where it comes from |
|---|---|---|---|---|
| Rent burden | The share of a typical household's yearly income that a year of typical rent would take. Unit: % of median household income. | Lower is better | Zillow Observed Rent Index, September 2026; USDA ERS median household income, 2022 | County table from class (Weeks 8 to 11) |
| Finance firms | How many finance and insurance businesses (banks, brokers, insurers and similar) the county has for every 10,000 residents. Unit: finance and insurance businesses per 10,000 residents. | Higher is better | Census County Business Patterns, 2023; Census population estimates, 2024 | New source, joined by county code (County Business Patterns 2023) |
| Finance salary | Average yearly pay per job in private finance and insurance, 2025. Unit: average annual pay in private finance and insurance jobs, $. | Higher is better | BLS Quarterly Census of Employment and Wages, 2025 annual averages | New source, joined by county code (BLS QCEW 2025) |
| Job market | The share of the county's labor force that is out of work and looking for a job, counted where people live. Unit: unemployment rate, %. | Lower is better | USDA ERS, 2023 | County table from class (Weeks 8 to 11) |
| Disaster risk | How many different federal disaster declarations named the county from 2015 to October 2026. Unit: federal disaster declarations, 2015 to Oct 2026. | Lower is better | FEMA OpenFEMA, pulled 2026-11-03 | County table from class (Weeks 8 to 11) |
| Growth | How many more people moved in from other U.S. counties than moved out in 2024, for every 1,000 residents. Unit: net movers from other counties per 1,000 residents. | Higher is better | Census population estimates, 2024 | County table from class (Weeks 8 to 11) |
| Distance to home | The straight-line distance in miles between the middle point of your home county and the middle point of each county. Unit: miles, straight line. | Closer to your home county is better | Census county gazetteer, 2025 (internal points) | County table from class (Weeks 8 to 11): county gazetteer |
| Place size | How far the county's place size is from the kind of place you chose: big city, mid-size city, small city or town, or countryside (0 bands away is an exact match). Unit: size bands away from your choice. | Closer to the place size you chose is better | Census Bureau metropolitan and micropolitan area delineations, July 2023; Census population estimates, 2024 | County table from class (Weeks 8 to 11): metro areas joined in Week 10 |
<!-- FACTOR TABLE END -->

## 3. The questions, and how your answers become weights

The site asks one question at a time and shows how many questions there can be at most (the exact number depends on your answers). The Back button undoes your last answer. On the welcome screen you can also skip the questions: every data factor then starts at weight 5, with no home county and no place-size choice, the summary says "Starting weights: all equal (change them below)", and you set the weights yourself.

1. **Home.** You pick a state and a county, or say that home doesn't matter to you.
2. **Distance** (only if you picked a home county). "Do you want to live close to home?" gives the distance factor a weight of 6 if it matters a lot, 3 if it would be nice, and leaves it out if it doesn't matter.
3. **Place size.** You pick the kind of place you want: a big city, a mid-size city, a small city or town, the countryside, or no preference.
4. **How much that matters** (only if you picked a kind of place). "A lot" gives the place-size factor a weight of 6 and "A little" gives it 3 (section 6).
5. **Trade-offs.** Each question puts two of your priorities side by side. Your choices sort them from most to least important, so we only ask the pairs we need. The six data factors (finance salary, finance firms, rent burden, job market, disaster risk and growth) are put in order with either/or questions: each shows two scenarios, each describing the good side of one factor, and you pick the one you would rather have. The questions are chosen by merge insertion, a classic method for sorting with the fewest comparisons. Ranking six factors takes at most 10 questions, and 9.6 on average over all the orders you could have in mind. The order of the questions and the side each scenario appears on are random. The factor you pick is the more important one. Each factor has 5 differently worded scenarios, used in a random order; none is shown twice in one quiz until all of them have been shown.

**From your answers to weights.** The six ranked factors get weights 6 for the first, 5 for the next, and so on down to 1 (the site's own function, the same one used everywhere). The distance and place-size answers give a weight of 6, 3 or not used, as described above. A factor that is not used has a weight of 0. For example, if your order from most to least important is Finance salary, Finance firms, Rent burden, Job market, Growth, Disaster risk, the weights are:

| Your order | Factor | Weight | Share of the six |
|---|---|---|---|
| 1 | Finance salary | 6 | 28.6% |
| 2 | Finance firms | 5 | 23.8% |
| 3 | Rent burden | 4 | 19.0% |
| 4 | Job market | 3 | 14.3% |
| 5 | Growth | 2 | 9.5% |
| 6 | Disaster risk | 1 | 4.8% |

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

1. A factor is used when its weight is above 0. A factor with weight 0 is not used at all and does not remove any county.
2. Keep only counties with a value for every factor in use. Report how many were left out and, per factor, how many were left out because of it.
3. Score per factor, among the kept counties: score = 100 x worse / (worse + better), where "worse" and "better" count the OTHER kept counties that are strictly worse or strictly better on this factor (ties are left out). A tied best group scores 100 and a tied worst group scores 0; if every kept county is tied, all score 100. "Worse" follows the direction: for lower-is-better and closer-is-better factors a larger value is worse.
4. Fit score = sum over factors in use of (weight x score) / sum of weights.
5. Each factor's contribution = weight x score / sum of weights, so the contributions add up to the fit score.
6. Rank 1 = the highest fit score. Equal fit scores share the same rank (the smaller one). The list is sorted by fit score, then county name.

Conventions the code follows:

- Values are compared after rounding to 9 decimal places, so numbers that differ only by floating-point noise (2.4 and 2.4000000000000004) count as tied. The stored values are never changed.
- Fit scores are compared after rounding to 9 decimal places for ranks and ties.
- With exactly one kept county every county is tied, so it scores 100.
- Two factors are computed from the visitor's choice instead of read from a column: distance to the home county (miles, closer is better) and place size (|county's place band - chosen band|, 0 to 3, closer is better). Both are scored by rule 3 like every other factor.

**In plain words.** First the site finds the counties that have a value for every factor you use. Then, for each factor, it gives each of those counties a score. It counts how many other ranked counties are worse on that factor and how many are better (counties with exactly the same value are not counted either way). The score is 100 times "worse" divided by "worse plus better". A county that nobody beats scores 100 and a county that beats nobody scores 0. Finally the fit score is the weighted average of a county's scores: each score times its weight, added up, divided by the sum of the weights.

**Worked example: Benton County, Arkansas, with the six data factors at the same weight (no home county, no place-size choice).** 1,320 counties have a value for all six factors, so 1,320 counties are ranked. Benton County's finance salary is $96,387 a year. Among the other 1,319 ranked counties, 940 pay less (worse), 378 pay more (better), and 1 pays exactly the same (left out). Its finance salary score is 100 x 940 / (940 + 378) = 71.32. The same steps on the other five factors give:

| Factor | Benton County's value | Score (0 to 100) | Weight | Contribution (points) |
|---|---|---|---|---|
| Rent burden | 22.3% | 76.95 | 5 | 12.83 |
| Finance firms | 12.6 | 55.12 | 5 | 9.19 |
| Finance salary | $96,387 | 71.32 | 5 | 11.89 |
| Job market | 2.4% | 92.01 | 5 | 15.34 |
| Disaster risk | 8 | 35.49 | 5 | 5.92 |
| Growth | +17.8 | 91.36 | 5 | 15.23 |

With equal weights the fit score is the average of the six scores: (76.95 + 55.12 + 71.32 + 92.01 + 35.49 + 91.36) / 6 = 70.38. (The table is rounded to two decimals for display; the computation uses the unrounded numbers.) That is rank **87** of 1,320 ranked counties.

## 6. Place size

Place size says what kind of place a county is in. Each county is in a metropolitan or micropolitan area or in none (Census Bureau area delineations, July 2023). The site adds up the 2024 population (Census population estimates) of every county in the same area, and sorts counties into four bands:

| Band | Place | Counties |
|---|---|---|
| 1 | Big city: area population of 1,000,000 or more | 443 |
| 2 | Mid-size city: 250,000 to 999,999 | 390 |
| 3 | Small city or town: under 250,000 | 1,011 |
| 4 | Countryside: in no metro or micro area | 1,307 |

71 counties (Puerto Rico) have no band because their area has no population estimate. Benton County, Arkansas is in the Fayetteville-Springdale-Rogers, AR metro area, 2024 population 605,615, so it is in band 2. A county's place-size value is the number of bands it is away from your choice (0 to 3; 0 is an exact match), and closer is better. If you choose Big city, every county in a metro area of one million or more scores 100 on this factor.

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
- **Rent over time:** typical monthly rent for the two counties from the Zillow Observed Rent Index, county file, monthly, January 2015 to September 2026, pulled 2026-11-03. A month with no value is a gap, not zero, and a county Zillow does not cover has no line.

## 9. Caveats

- **Only counties with a value for every factor in use are ranked.** With all six data factors, 1,320 of 3,222 counties have a value for every factor, so 1,902 are left out. Counties with no value, by factor: rent burden 1,864, finance firms 200, finance salary 681, job market 10, disaster risk 11, growth 78 (a county can be missing more than one). Turning a factor off (weight 0) brings counties back: for example, leaving out rent burden ranks 2,467 counties. The site always says how many counties were left out.
- **Rent exists only for Zillow's counties:** 1,358 of 3,222. Rent burden also needs the county's median household income. Zillow still lists Connecticut's eight old counties, while this site uses Connecticut's nine planning regions, so Connecticut has no rent.
- **Finance salary is withheld in small counties.** The Bureau of Labor Statistics hides pay where it could identify an employer, and 681 counties have no finance salary (withheld, or not listed). A blank is never counted as 0. The District of Columbia is not ranked on finance salary, because BLS withholds its finance salary at both the county and the state level.
- **Finance firms and finance salary count differently and cover different years.** Finance firms are businesses counted by the Census Bureau for 2023; finance salary comes from BLS unemployment-insurance records for 2025, so the two do not match exactly (they agree closely: where both exist, the counts are strongly correlated). 200 counties have no finance-firms value: Puerto Rico, and very small counties where the Census Bureau's file has no finance entry.
- **Small counties give unstable ratios.** Finance firms per 10,000 residents divides 2023 businesses by 2024 population; a few businesses in a small county can swing the number.
- **The factors cover different years (2022 to 2026):** income 2022, unemployment 2023, businesses 2023, population and movers 2024, finance salary 2025, rent September 2026, disasters 2015 to October 2026.
- **Disaster risk counts only declarations that name the county.** Statewide declarations are not counted. FEMA records use the county codes in force when each disaster was declared, so 11 counties whose codes changed (Connecticut's 9 planning regions, and the Alaska census areas Chugach and Copper River) have no disaster count and are left out when disaster risk is used. Oglala Lakota County, South Dakota, was renamed from Shannon County in 2015, so it uses the disasters FEMA lists for Shannon County.
- **Unemployment is where people live, not where jobs are.**
- **Puerto Rico** has no population or movers estimate in this table, so its 78 municipios are left out whenever growth or finance firms are used (and 71 of them when place size is used, since only 7 have a size band).
- **Place size is by area, not by county.** A county's band comes from the total population of its whole metro or micro area (one micropolitan area, Seaford, DE, has 250,000 or more people and so is band 2). Counties outside any area are "countryside", including some with a town of a few thousand people. The areas are the Census Bureau's July 2023 delineations and the population is 2024.
- **Distance to home is a straight line** between the middle points of two counties, not a driving distance.
- **Many counties tie on some factors.** Disaster risk is a small whole number, so 137 of the 1,320 ranked counties tie for the fewest (2 declarations); each scores 100, because a county that nobody beats scores 100. Tied counties always get the same score on that factor.
- **Scores are relative.** A score of 80 means that, of the ranked counties that are not tied with it on that factor, 80 percent are worse than it. It does not say a value is good or bad on its own, and it changes if the set of ranked counties changes (for example when you change a weight to 0).
- **The fit score is a way to sort counties by the weights you chose.** It is not a prediction, and it does not include taxes, schools, weather, or anything else that is not in the factor table.

## 10. Credits and links

- County list and middle points: [Census Bureau 2025 Gazetteer, counties](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_counties_national.zip)
- Population and migration estimates: [Census Bureau, County Population Totals 2020-2024](https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv)
- Unemployment rate and median household income: [USDA Economic Research Service, County-level data sets](https://ers.usda.gov/sites/default/files/_laserfiche/DataFiles/48747/Unemployment2023.xlsx)
- Metro and micro area names: [Census Bureau delineation file, 2023](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx)
- Finance and insurance businesses: [Census Bureau, County Business Patterns 2023](https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip)
- Finance and insurance pay: [Bureau of Labor Statistics, Quarterly Census of Employment and Wages, 2025 annual averages](https://data.bls.gov/cew/data/api/2025/a/industry/52.csv)
- Rent: [Zillow Observed Rent Index](https://www.zillow.com/research/data/), county file, from the course's data snapshot of 2026-10-26, pulled 2026-11-03.
- Disaster declarations: [FEMA OpenFEMA, Disaster Declarations Summaries](https://www.fema.gov/about/openfema/data-sets), from the course's data snapshot of 2026-10-26, pulled 2026-11-03.
- County boundaries for the map: [Census Bureau 2025 cartographic boundary file, counties 1:20,000,000](https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_county_20m.zip)
- Built with [Streamlit](https://streamlit.io) and [Plotly](https://plotly.com/python/).
- Fonts, from [Google Fonts](https://fonts.google.com) under the SIL Open Font License 1.1: [Cinzel Decorative](https://fonts.google.com/specimen/Cinzel+Decorative) for the title, [Cinzel](https://fonts.google.com/specimen/Cinzel) for headings, tabs and buttons, and [EB Garamond](https://fonts.google.com/specimen/EB+Garamond) for body text. Your browser loads them from Google Fonts when it shows the page; if it cannot, it uses its own serif font.
- Music: "Greensleeves", a traditional English tune (public domain). Sounds: the [MuseScore_General SoundFont](https://musescore.org/en/handbook/3/soundfonts-and-sfz-files) (MIT license), made from FluidR3 by Frank Wen (Copyright (c) 2000-02), with the mono conversion by Michael Cowgill (2014-17) and the adaptation for MuseScore_General by S. Christian Collins (2018-19). Arranged and rendered for this site with a classical guitar and a harp (a flute joins on the chorus).
- Emblems, crossed swords, castle and the night-sky and stone look: drawn for this site (original artwork made in code; no image or icon was copied).
