# Data memo: capstone_counties.csv

Every number below was computed by code that ran (scripts/ in this folder); nothing is from memory.

## Source and pull date

Table: data_clean/capstone_counties.csv, built by scripts/build_capstone_counties.py from the lab county table and four of its companion files (copied into data_lab/ by scripts/copy_from_lab.py, logged in data_lab/copy_log.csv), the 2025 Census gazetteer, and two new downloads pulled on 2026-11-24 (data_raw/manifest.csv):

| file_name | url | time_of_pull | size_bytes | row_count |
|---|---|---|---|---|
| cbp23co_2026-11-24.zip | https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip | 2026-11-24T09:57:15-06:00 | 12,919,520 | 1,100,961 |
| qcew_2025_annual_industry52_2026-11-24.csv | https://data.bls.gov/cew/data/api/2025/a/industry/52.csv | 2026-11-24T09:59:19-06:00 | 720,187 | 4,204 |

The Census API for County Business Patterns answered with a redirect to a "missing key" page, so the flat file named as the fallback in the handoff was used.

## Rows and unit of observation

3,222 rows and 35 columns. One row is one county or county equivalent of the 2025 Census gazetteer (Alaska boroughs and census areas, Connecticut planning regions and Puerto Rico municipios included). GEOID is a 5-character text key, unique (0 duplicates), with leading zeros kept (318 codes start with 0). Rent history (data_clean/rent_history.csv) has 95,471 rows, one per county and month with a rent, for 1,366 Zillow counties.

## Period

The factors cover different years: median household income 2022; unemployment 2023; County Business Patterns establishments 2023; population and migration 2024; QCEW finance pay 2025 annual average; Zillow rent September 2026; FEMA declarations 2015 to October 2026. Rent history runs from 2015-01-31 to 2026-09-30.

## Missing and duplicates

Exact duplicate rows: 0. Duplicate GEOID: 0. Blank cells by column (columns with at least one blank; a blank is never a zero):

| column | blank | share |
|---|---|---|
| POPESTIMATE2024 | 78 | 2.4% |
| NPOPCHG2024 | 78 | 2.4% |
| BIRTHS2024 | 78 | 2.4% |
| DEATHS2024 | 78 | 2.4% |
| DOMESTICMIG2024 | 78 | 2.4% |
| INTERNATIONALMIG2024 | 78 | 2.4% |
| rent_share | 1,864 | 57.9% |
| mig_per_1000 | 78 | 2.4% |
| Metro_2023 | 1 | 0.0% |
| Civilian_labor_force_2023 | 10 | 0.3% |
| Unemployment_rate_2023 | 10 | 0.3% |
| Median_Household_Income_2022 | 79 | 2.5% |
| rent_2026_09 | 1,864 | 57.9% |
| fema_latest_declaration_date | 12 | 0.4% |
| cbsa_title | 1,307 | 40.6% |
| cbsa_area_type | 1,307 | 40.6% |
| cbp_fin_estab_2023 | 200 | 6.2% |
| qcew_fin_pay | 681 | 21.1% |
| qcew_fin_emp | 681 | 21.1% |
| qcew_fin_estab | 20 | 0.6% |
| qcew_year | 19 | 0.6% |
| rent_burden_pct | 1,864 | 57.9% |
| finance_jobs_per_10k | 200 | 6.2% |
| finance_pay | 681 | 21.1% |
| unemployment_pct | 10 | 0.3% |
| disaster_count | 11 | 0.3% |
| growth_per_1000 | 78 | 2.4% |
| metro_pop_2024 | 1,378 | 42.8% |
| place_band | 71 | 2.2% |

`disaster_count` is blank for 11 counties whose codes FEMA's records do not use (see Cleaning). Why the other blanks (from the checks in this handoff, not proof of CBP's rule): Puerto Rico's 78 municipios have no population estimate or migration; rent exists only for Zillow's counties; CBP does not list some very small counties (its smallest published count is 3) and leaves out Puerto Rico; QCEW withholds pay where disclosure_code is N.

## Cleaning

Raw files were never changed. Each rule is one step in output/cleaning_log.md (copied here); cleaning steps removed no row, filter steps are marked FILTER with rows before and after. The control total on the CBP steps is the sum of `est`, on the QCEW steps the sum of `annual_avg_estabs`.

- CBP step 1, `GEOID` built as text from `fipstate` (2 characters) + `fipscty` (3 characters); rows affected: 1,100,961 (all; every code is 5 characters; no row removed).
- CBP step 2, FILTER on `fipscty` != 999 (drop 'statewide, not allocated to a county' rows): rows before 1,100,961, after 1,090,436, removed 10,525; columns 24; est total after 48,554,430.
- CBP step 3, FILTER on `naics` = 52---- (finance and insurance, sector level): rows before 1,090,436, after 3,022, removed 1,087,414; columns 24; est total after 459,502.
- CBP step 4, FILTER all-sizes, all-legal-forms totals only: the flat file has no size-class or legal-form rows (size classes are the n<5..n1000_4 columns), so rows before 3,022, after 3,022, removed 0; columns 24; est total after 459,502.
- CBP step 5, `est` kept; `cbp_fin_estab_2023` added as a whole number; rows affected: 3,022; codes treated as missing: 0 (est holds no N/NA/exempt codes). A county absent from CBP is not filled with zero here.

- QCEW step 1, FILTER on `agglvl_code` = 74 (County, NAICS Sector; drops the US and state rows): rows before 4,204, after 4,021, removed 183; columns 38; annual_avg_estabs total after 587,079.
- QCEW step 2, FILTER on `own_code` = 5 (Private ownership; drops federal, state and local government rows): rows before 4,021, after 3,257, removed 764; columns 38; annual_avg_estabs total after 585,937.
- QCEW step 3, FILTER out `area_fips` ending in 999 ('unknown or undefined county' of each state, not a county; added by me beyond the handoff's own_code/agglvl_code filter, and none could match the spine): rows before 3,257, after 3,206, removed 51; columns 38; annual_avg_estabs total after 513,201.
- QCEW step 4, `GEOID` built as text from `area_fips` (5 characters, leading zeros kept); rows affected: 3,206 (all).
- QCEW step 5, `avg_annual_pay` kept; `qcew_fin_pay` added (dollars) as a whole number with the code N made missing; rows affected: 664 set to missing (disclosure_code N: 664 of them read 0 in `avg_annual_pay`, 0 carried a value that was also set missing); 2,542 rows converted as they are (0 zeros among them); no row removed.
- QCEW step 6, `annual_avg_emplvl` kept; `qcew_fin_emp` added (jobs) as a whole number with the code N made missing; rows affected: 664 set to missing (disclosure_code N: 664 of them read 0 in `annual_avg_emplvl`, 0 carried a value that was also set missing); 2,542 rows converted as they are (0 zeros among them); no row removed.
- QCEW step 7, `annual_avg_estabs` kept; `qcew_fin_estab` added as a whole number; rows affected: 1 set to missing (disclosure_code N and the establishment count reads 0, like every other field of the row); 663 withheld rows keep their published count; 3,205 rows converted as they are; no row removed.
- QCEW step 8, `year` kept; `qcew_year` added as a whole number (2025); rows affected: 3,206 (all); no row removed.

- Build step 1, `disaster_count` (new column, from `fema_distinct_disasters`, which stays as copied from the lab) set to blank for 12 counties whose county codes FEMA's records do not use: the 9 Connecticut planning regions (09110 to 09190), Chugach Census Area (02063) and Copper River Census Area (02066), both split from Valdez-Cordova (02261) in 2019, and Oglala Lakota County (46102), which was Shannon County (46113) until 2015; rows affected: 12 (all had read ['0']); no row removed; rows 3,222, columns 33; sum of disaster_count before 24,289, after 24,289.
- Build step 2, `disaster_count` set to 5 for Oglala Lakota County (46102), the number of distinct disasters FEMA lists under Shannon County (46113) from 2015 on (46113 is the old code of the same county, renamed in 2015; FEMA has no rows under 46102); rows affected: 1; the 9 Connecticut planning regions, Chugach (02063) and Copper River (02066) stay blank (their old counties split, so a count cannot be divided); no row removed; rows 3,222, columns 33; sum of disaster_count before 24,289, after 24,294.
- Build step 3, `metro_pop_2024` added: for the 1,915 counties in a metro or micro area (935 areas), the sum of `POPESTIMATE2024` over every county with the same `cbsa_title`; blank for the 1,307 counties in no area and for the 71 counties of areas where a county has no population estimate (all Puerto Rico); rows affected: 1,844 with a value; no row removed; rows 3,222, columns 34; sum of metro_pop_2024 2,224,300,034.
- Build step 4, `place_band` added from `metro_pop_2024`: 1 = big city (1,000,000 or more) 443 counties; 2 = mid-size (250,000 to 999,999) 390; 3 = small city or town (under 250,000) 1,011; 4 = countryside (in no metro or micro area) 1,307; blank 71 (Puerto Rico counties whose area has no population estimate); rows affected: 3,151; no row removed; rows 3,222, columns 35.

By the owner's decisions, these changes are made in the capstone build only; the lab file county_table_fema.csv is untouched and `fema_distinct_disasters` keeps the lab's values. FEMA's records since 2015 (read from the lab's raw FEMA file, output/fema_old_codes.csv): 4 rows use the old code 02261 (Valdez-Cordova) and 5 rows use the old code 46113 (Shannon County); 0 rows use any of the 12 new codes. Apart from this step, the joins and factor columns added no cleaning: lab values are copied as text exactly as the lab file holds them.

## Combining

Spine: data_lab/county_table.csv (3,222 rows). Every join is a LEFT join on GEOID (text on both sides, unique on both sides, one to one); the expected and the actual row count after every join was 3,222. Full reports in output/join_report_capstone.md.

| join | other_side | kind | rows in (spine) | rows in (other) | rows out | matched | unmatched spine | unmatched other |
|---|---|---|---|---|---|---|---|---|
| 1 | data_lab/county_table_labor.csv | left, one to one | 3222 | 3222 | 3222 | 3222 | 0 | 0 |
| 2 | data_lab/county_table_rent.csv | left, one to one | 3222 | 3222 | 3222 | 3222 | 0 | 0 |
| 3 | data_lab/county_table_fema.csv | left, one to one | 3222 | 3222 | 3222 | 3222 | 0 | 0 |
| 4 | data_lab/county_table_cbsa.csv | left, one to one | 3222 | 3222 | 3222 | 3222 | 0 | 0 |
| 5 | gazetteer 2025 (zip, pipe-separated) | left, one to one | 3222 | 3222 | 3222 | 3222 | 0 | 0 |
| 6 | County Business Patterns 2023, NAICS 52 (cleaned from data_raw/) | left, one to one | 3222 | 3022 | 3222 | 3022 | 200 | 0 |
| 7 | BLS QCEW 2025 annual averages, private, NAICS 52 (cleaned from data_raw/) | left, one to one | 3222 | 3206 | 3222 | 3203 | 19 | 3 |

Unmatched rows, up to three examples each:

- Join 1 (data_lab/county_table_labor.csv): spine examples none; other-side examples none.
- Join 2 (data_lab/county_table_rent.csv): spine examples none; other-side examples none.
- Join 3 (data_lab/county_table_fema.csv): spine examples none; other-side examples none.
- Join 4 (data_lab/county_table_cbsa.csv): spine examples none; other-side examples none.
- Join 5 (gazetteer 2025 (zip, pipe-separated)): spine examples none; other-side examples none.
- Join 6 (County Business Patterns 2023, NAICS 52 (cleaned from data_raw/)): spine examples 02013 (Aleutians East Borough, AK); 02016 (Aleutians West Census Area, AK); 02060 (Bristol Bay Borough, AK); other-side examples none.
- Join 7 (BLS QCEW 2025 annual averages, private, NAICS 52 (cleaned from data_raw/)): spine examples 02013 (Aleutians East Borough, AK); 02158 (Kusilvak Census Area, AK); 06003 (Alpine County, CA); other-side examples 78010, 78020, 78030.

## Summarizing

Unit of observation: one county. Percentile = percent of counties with a value whose value is below Benton County, Arkansas (05007); n is the number of counties with a value, and the blank counties are left out.

| factor | direction | n (with value) | left out (blank) | min | median | max | Benton | Benton percentile |
|---|---|---|---|---|---|---|---|---|
| rent_burden_pct | lower is better | 1358 | 1864 | 11.06 | 26.29 | 130.52 | 22.33 | 22.97 |
| finance_jobs_per_10k | higher is better | 3022 | 200 | 1.60 | 12.23 | 58.51 | 12.63 | 53.08 |
| finance_pay | higher is better | 2541 | 681 | 30,182.00 | 73,017.00 | 469,626.00 | 96,387.00 | 83.47 |
| unemployment_pct | lower is better | 3212 | 10 | 0.30 | 3.40 | 17.30 | 2.40 | 10.27 |
| disaster_count | lower is better | 3211 | 11 | 1.00 | 6.00 | 33.00 | 8.00 | 58.55 |
| growth_per_1000 | higher is better | 3144 | 78 | -78.79 | 1.90 | 62.50 | 17.79 | 92.72 |

Counties with a value for all six factors: 1,320 of 3,222. Of the 1,358 counties with rent, 38 are lost because finance pay is blank; the largest by population are District of Columbia, DC (702,250); Sussex County, DE (271,134); Yolo County, CA (225,251); Hawaii County, HI (209,790); Madera County, CA (165,432).

Cross-check of the two new sources on the 3,021 counties in both files (CBP 2023 establishments against QCEW 2025 private establishments): Pearson correlation 0.986, median ratio 0.940; Benton County CBP 406 and QCEW 436. Place size (added in handoff 04): `metro_pop_2024` is the sum of the 2024 population over every county in the same metro or micro area; `place_band` is 1 (big city, 1,000,000 or more) for 443 counties, 2 (mid-size, 250,000 to 999,999) for 390, 3 (small city or town, under 250,000) for 1,011, 4 (countryside, in no metro or micro area) for 1,307, and blank for 71. Benton County, Arkansas is in the Fayetteville-Springdale-Rogers, AR metro area, 2024 total 605,615, band 2. Tables: output/factor_coverage.csv, output/cbp_vs_qcew.csv, output/cbp_vs_qcew_summary.csv, output/rent_counties_lost_finance_pay.csv.

## Visualizing

No chart was drawn in this handoff. data_clean/rent_history.csv is the table the later rent-over-time chart will be drawn from (95,471 rows; blank months left out, 1,366 counties).

## Caveats

- Rent exists only for Zillow's counties: 1,358 of 3,222 counties. Zillow still lists Connecticut's eight old counties, which are not in the 2025 spine (planning regions), so Connecticut has no rent.
- QCEW withholds pay in small counties (disclosure_code N): 681 counties have no finance pay (withheld or absent from QCEW). Withheld is missing, not zero.
- CBP and QCEW count establishments differently (CBP excludes some employers; QCEW counts establishments covered by unemployment insurance) and for different years (2023 and 2025). A county absent from CBP is blank, not zero: 200 counties have no CBP value, among them all of Puerto Rico (CBP publishes Puerto Rico in a separate file).
- The factors cover different years (2022 to 2026): see Period.
- FEMA counts county-named declarations only, so statewide declarations are not counted. FEMA's records use the county codes in force when each disaster was declared. 11 counties whose codes changed (the 9 Connecticut planning regions, Chugach 02063, Copper River 02066) have a blank `disaster_count`, not a 0: their old counties split, so the 4 FEMA rows since 2015 under the old code 02261 (Valdez-Cordova) and the old Connecticut county codes cannot be divided among the new counties. Oglala Lakota County (46102) is the exception: it is Shannon County (46113) renamed in 2015 with the same land, so its `disaster_count` is the 5 distinct disasters FEMA lists under 46113 since 2015 (5 rows). The number of counties that read 0 is 0; `fema_distinct_disasters` still shows the lab's 0 for those 11 counties and for 46102, and should not be used for them.
- Place size comes from the Census Bureau's July 2023 metropolitan and micropolitan area delineations and the 2024 population estimates. The bands use the area's total population whether the area is metro or micro (1 micropolitan area has 250,000 or more and is therefore band 2). Puerto Rico has no population estimate, so its 71 counties in areas have a blank band, not a guess; its 7 counties outside any area are band 4.
- The District of Columbia (11001) is not ranked on finance pay: BLS withholds its private finance and insurance pay at both the county level (11001) and the state level (11000), disclosure_code N in both rows, so there is no figure to use at either level (checked in the raw file: True). It is left out of any ranking that uses finance pay, and the site must say so.
- Unemployment is where people live, not where jobs are.
- Finance establishments per 10,000 residents divides 2023 establishments by 2024 population; small counties give unstable ratios.
