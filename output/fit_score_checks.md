# fit_score.py checks

## Check 1. Weights from an order
| factor | weight | percent |
|---|---|---|
| finance_pay | 6 | 28.6 |
| finance_jobs | 5 | 23.8 |
| rent_burden | 4 | 19.0 |
| unemployment | 3 | 14.3 |
| growth | 2 | 9.5 |
| disaster_risk | 1 | 4.8 |
- **PASS** weights are 6, 5, 4, 3, 2, 1
- **PASS** percents are 28.6, 23.8, 19.0, 14.3, 9.5, 4.8
- **PASS** percents add up to 100
- **PASS** the weights returned are the weights used (summary weights equal the weights passed in, and the percents match)

## Check 2. All six data factors at weight 1
- **PASS** counties ranked = 1,320 (handoff 01 coverage): 1,320 ranked, 1,902 left out of 3,222
| factor | counties blank (left out because of it) | left out only because of this factor |
|---|---|---|
| rent_burden | 1864 | 1147 |
| finance_jobs | 200 | 0 |
| finance_pay | 681 | 38 |
| unemployment | 10 | 0 |
| disaster_risk | 11 | 0 |
| growth | 78 | 0 |

Top 10:
| rank | GEOID | county | state | fit_score |
|---|---|---|---|---|
| 1 | 46083 | Lincoln County | SD | 90.02 |
| 2 | 08035 | Douglas County | CO | 87.92 |
| 3 | 38089 | Stark County | ND | 86.52 |
| 4 | 19049 | Dallas County | IA | 85.76 |
| 5 | 39041 | Delaware County | OH | 85.60 |
| 6 | 38015 | Burleigh County | ND | 84.96 |
| 7 | 27163 | Washington County | MN | 84.95 |
| 8 | 18057 | Hamilton County | IN | 83.85 |
| 9 | 08014 | Broomfield County | CO | 83.37 |
| 10 | 18011 | Boone County | IN | 83.35 |

Benton County, Arkansas (05007): rank **87** of 1,320, fit score **70.3752**.
| factor | value | stored value | score |
|---|---|---|---|
| rent_burden | 22.3% | 22.332864365880216 | 76.9522 |
| finance_jobs | 12.6 | 12.62571291741042 | 55.1175 |
| finance_pay | $96,387 | 96387.0 | 71.3202 |
| unemployment | 2.4% | 2.4000000000000004 | 92.0123 |
| disaster_risk | 8 | 8.0 | 35.4918 |
| growth | +17.8 | 17.78795021861764 | 91.3571 |

## Check 3. Properties, checked on every row
- six factors at weight 1: rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.84e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: six factors at weight 1

Best and worst values on each factor (kept counties). A tied best group scores 100 and a tied worst group scores 0:
| factor | counties tied at best | score of the best | counties tied at worst | score of the worst |
|---|---|---|---|---|
| rent_burden | 1 | 100.0 | 1 | 0.0 |
| finance_jobs | 1 | 100.0 | 1 | 0.0 |
| finance_pay | 1 | 100.0 | 1 | 0.0 |
| unemployment | 1 | 100.0 | 1 | 0.0 |
| disaster_risk | 137 | 100.0 | 1 | 0.0 |
| growth | 1 | 100.0 | 1 | 0.0 |

- six factors, weights 6, 5, 4, 3, 2, 1: rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.84e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: six factors, weights 6, 5, 4, 3, 2, 1
- six factors plus distance from Benton: rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.84e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: six factors plus distance from Benton
- random weights 1 (rent_burden=2, finance_jobs=9, finance_pay=1, unemployment=9, disaster_risk=5, growth=1, home_distance=6, place_size=3): rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.84e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: random weights 1 (rent_burden=2, finance_jobs=9, finance_pay=1, unemployment=9, disaster_risk=5, growth=1, home_distance=6, place_size=3)
- random weights 2 (rent_burden=6, finance_jobs=5, finance_pay=1, unemployment=7, disaster_risk=1, growth=7, home_distance=2, place_size=4): rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.84e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: random weights 2 (rent_burden=6, finance_jobs=5, finance_pay=1, unemployment=7, disaster_risk=1, growth=7, home_distance=2, place_size=4)
- random weights 3 (rent_burden=6, finance_jobs=7, finance_pay=1, unemployment=6, disaster_risk=4, growth=9, home_distance=2, place_size=4): rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.13e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: random weights 3 (rent_burden=6, finance_jobs=7, finance_pay=1, unemployment=6, disaster_risk=4, growth=9, home_distance=2, place_size=4)
- random weights 4 (rent_burden=8, finance_pay=3, unemployment=8, disaster_risk=9, growth=3, place_size=8): rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.84e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: random weights 4 (rent_burden=8, finance_pay=3, unemployment=8, disaster_risk=9, growth=3, place_size=8)
- random weights 5 (rent_burden=4, finance_jobs=8, growth=4, home_distance=6, place_size=1): rows 1,358; scores in [0, 100]: True; contributions sum to fit, largest difference 2.84e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: random weights 5 (rent_burden=4, finance_jobs=8, growth=4, home_distance=6, place_size=1)

- **PASS** direction: the kept county with the lowest rent burden scores 100 on rent burden: Benton County, IA (11.06%) scores 100.0000
- **PASS** direction: with rent burden alone, the county with the lowest rent burden ranks 1 and scores 100: Benton County, IA (11.06%), of 1,358 counties
- **PASS** direction: with rent burden alone the highest rent burden scores 0: Pitkin County, CO (130.52%)
- **PASS** direction: alone, finance_pay (higher is better): every county with the best value (469626) ranks 1
- **PASS** direction: alone, growth (higher is better): every county with the best value (62.5) ranks 1
- **PASS** direction: alone, unemployment (lower is better): every county with the best value (0.3) ranks 1
- **PASS** direction: alone, disaster_risk (lower is better): every county with the best value (1) ranks 1
- **PASS** direction: alone, finance_jobs (higher is better): every county with the best value (58.508) ranks 1

Setting a factor's weight to 0 (all six at weight 1 otherwise):
| factor set to 0 | counties ranked | expected (complete on the other five) | count changed from 1,320 | it had blanks among counties complete on the others | no trace of it in the result | identical to leaving it out of the weights |
|---|---|---|---|---|---|---|
| rent_burden | 2,467 | 2,467 | yes | yes | True | True |
| finance_jobs | 1,320 | 1,320 | no | no | True | True |
| finance_pay | 1,358 | 1,358 | yes | yes | True | True |
| unemployment | 1,320 | 1,320 | no | no | True | True |
| disaster_risk | 1,320 | 1,320 | no | no | True | True |
| growth | 1,320 | 1,320 | no | no | True | True |
- **PASS** a factor at weight 0 leaves no trace, and the kept count changes only if that factor had blanks

A five-county example worked by hand (rent burden lower is better, weight 2; growth higher is better, weight 1; one county blank on growth):
| rank | county | fit_score | rent_burden_score | growth_score |
|---|---|---|---|---|
| 1 | A | 66.6667 | 100.0 | 0.0 |
| 1 | C | 66.6667 | 66.66666666666667 | 66.66666666666667 |
| 3 | B | 52.7778 | 66.66666666666667 | 25.0 |
| 4 | D | 38.8889 | 25.0 | 66.66666666666667 |
| 5 | E | 33.3333 | 0.0 | 100.0 |
- **PASS** hand-computed fit scores match (A 66.67, B 52.78, C 66.67, D 38.89, E 33.33; F left out)
- **PASS** fit scores that are equal in arithmetic (A and C, both 66.67) share rank 1, then B is 3, D is 4, E is 5: {'A': 1, 'C': 1, 'B': 3, 'D': 4, 'E': 5}
- **PASS** equal fit scores share the smaller rank (B and C tie at 3, so D is 5): {'F': 1, 'A': 2, 'B': 3, 'C': 3, 'D': 5, 'E': 6}
- **PASS** ties are listed by county name (B before C)
- **PASS** 2.4 and 2.4000000000000004 count as tied (same score, same rank)
- **PASS** a single kept county scores 100 (nothing to compare)
- **PASS** if every kept county is tied on a factor, all score 100 on it
- **PASS** tied groups, lower is better, values 5, 5, 9, 9, 9, 12: the tied best group (5, 5) scores 100, the middle group (9, 9, 9: worse 1, better 2) 33.33, the worst (12) 0: {'A': 100.0, 'B': 100.0, 'C': 33.333333, 'D': 33.333333, 'E': 33.333333, 'F': 0.0}

Bad inputs raise a clear error:
- **PASS** error: all weights 0: at least one factor needs a weight above 0
- **PASS** error: negative weight: weight for 'finance_pay' must be a finite number of at least 0, got -1
- **PASS** error: unknown factor: unknown factor(s): ['weather']
- **PASS** error: distance weighted but no home county: the distance factor has a weight but no home county was given
- **PASS** error: home county not in the table: home county '99999' is not in the table
- **PASS** error: order repeats a factor: a factor appears twice in the order
- **PASS** error: not a number: weight for 'growth' must be a finite number of at least 0, got nan

## Check 4. Distance
- **PASS** Benton is 0 miles from itself
- Benton County to Washington County AR (05143): **25.0 miles**. Benton County to Pulaski County AR (05119): **153.8 miles**.
- **PASS** haversine agrees with the law of cosines (largest difference under 0.01 mile, away from antipodes): largest difference 5.90e-05 miles
- **PASS** distance alone: all 3,222 counties kept (every county has an internal point)
- **PASS** with home = Benton, Benton scores 100 on distance (and ranks 1): distance 0.0 miles, score 100.0000
- **PASS** with six factors plus distance, Benton scores 100 on distance: 1,320 counties ranked, Benton rank 12
Nearest six counties to Benton (sanity check):
| rank | county | state | home_distance_value |
|---|---|---|---|
| 1 | Benton County | AR | 0.0 |
| 2 | McDonald County | MO | 20.6 |
| 3 | Washington County | AR | 25.0 |
| 4 | Delaware County | OK | 30.9 |
| 5 | Barry County | MO | 34.3 |
| 6 | Madison County | AR | 37.2 |

## Check 5. One factor alone: finance pay
- **PASS** counties ranked = counties with a finance pay value (2,541): 2,541
- **PASS** listed in order of finance pay, highest first
- **PASS** rank = 1 + number of counties with higher pay (equal pay shares a rank)
- **PASS** fit score is the percentile score itself (one factor, weight 1)
| rank | county | state | finance pay | fit_score |
|---|---|---|---|---|
| 1 | Western Connecticut Planning Region | CT | $469,626 | 100.00 |
| 2 | New York County | NY | $454,713 | 99.96 |
| 3 | San Francisco County | CA | $407,326 | 99.92 |
| 4 | San Mateo County | CA | $402,333 | 99.88 |
| 5 | Teton County | WY | $381,831 | 99.84 |

## Check 6. Weight doubling
- **PASS** weights x 2 give identical fit scores (largest difference 0.00e+00) and identical ranks
- **PASS** weights x 0.5 give identical fit scores (largest difference 0.00e+00) and identical ranks
- **PASS** weights x 7 give identical fit scores (largest difference 2.84e-14) and identical ranks

## Check 7. Place size (new factor, closer to the visitor's choice is better)
- **PASS** place_band counts equal the counts computed straight from metro_pop_2024 and cbsa_title: band 1 443; band 2 390; band 3 1,011; band 4 1,307; blank 71
- **PASS** Benton County is in band 2 (Fayetteville-Springdale-Rogers metro, 2024 total 605,615): Fayetteville-Springdale-Rogers, AR, 605,615
- **PASS** metro_pop_2024 equals an independent sum over every county with the same cbsa_title (blank where a county has no estimate)
- **PASS** choosing Big city: every county in a 1-million metro scores 100 on place size: 443 counties, all 100
- **PASS** choosing Big city: only those counties score 100, and they are 0 bands away
- **PASS** the 71 counties with a blank band (Puerto Rico) are left out, not scored as 0
| chosen band | choice | counties in that band (score 100) | score by bands away | exact match scores 100, farther scores less |
|---|---|---|---|---|
| 1 | Big city (metro area of 1 million or more) | 443 | 0 away: 100.0 / 1 away: 84.0 / 2 away: 61.1 / 3 away: 0.0 | True |
| 2 | Mid-size city (metro area of 250,000 to 1 million) | 390 | 0 away: 100.0 / 1 away: 77.0 / 2 away: 0.0 | True |
| 3 | Small city or town (metro or micro area under 250,000) | 1011 | 0 away: 100.0 / 1 away: 30.5 / 2 away: 0.0 | True |
| 4 | Countryside (outside any metro or micro area) | 1307 | 0 away: 100.0 / 1 away: 38.9 / 2 away: 16.0 / 3 away: 0.0 | True |
- **PASS** for each choice the exact-match band scores 100, every county the same distance away shares one score, and farther bands score less
- **PASS** place size without a chosen band raises an error
- **PASS** a place band outside 1 to 4 raises an error
- six factors plus place size (band 2): rows 1,320; scores in [0, 100]: True; contributions sum to fit, largest difference 2.13e-14; fit = weighted average recomputed, largest difference 0.00e+00; independent brute-force scores, largest difference 0.00e+00; sorted by fit: True; ranks follow rule 6: True; best group scores 100 and worst group 0 on each factor: True
- **PASS** properties hold on every row: six factors plus place size (band 2)
- **PASS** place size at weight 0 leaves no trace (equal to leaving it out)
- **PASS** choosing Mid-size, Benton scores 100 on place size (it is in band 2): rank 21, fit 74.6073
- **PASS** all eight factors together rank counties and the summary lists place band and home county: 1,320 ranked

## Check 8. Filters hide counties but never change scores or ranks
- **PASS** filter 'Show only Arkansas': every row is in Arkansas and the count equals the number of ranked Arkansas counties: 17 of 1,320 ranked counties
- **PASS** scores, fit scores and ranks of the kept rows are identical to the national table (largest difference 0)
- **PASS** ranks are not renumbered: Benton County is still rank 87 inside the Arkansas filter
- **PASS** the filter does not change the table it is given
- **PASS** two states: both appear and nothing else
- **PASS** an empty state list shows everything
- **PASS** 'within 100 miles of home' keeps exactly the ranked counties within 100 miles of Benton, with unchanged fit scores and ranks: 20 counties
- **PASS** states and miles filters combine (both must hold)
- **PASS** filtering does not change the number of ranked counties the engine reports (still 1,320)

## Summary
71 of 71 checks passed.
