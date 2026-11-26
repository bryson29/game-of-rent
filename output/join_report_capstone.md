# Joins for capstone_counties.csv

Spine: data_lab/county_table.csv, 3,222 rows, 11 columns, GEOID text and unique: True.

### Join 1: data_lab/county_table_labor.csv
- Before: key on the spine side `GEOID` (text, [5] characters, unique: True); key on the other side `GEOID` (text, [5] characters, unique: True).
- Kind: LEFT join onto the spine, one to one. Columns kept: Metro_2023, Civilian_labor_force_2023, Unemployment_rate_2023, Median_Household_Income_2022.
- Expected rows after: 3,222 (the spine's rows; the other side is unique, so no row can be added).
- After: rows in 3,222 (spine) and 3,222 (other side); rows out 3,222; rows matched 3,222.
- Unmatched on the spine side: 0 (examples: none).
- Unmatched on the other side: 0 (examples: none).
- Counties that received a value: Metro_2023 3,221; Civilian_labor_force_2023 3,212; Unemployment_rate_2023 3,212; Median_Household_Income_2022 3,143.
- Benton County, Arkansas (05007): Metro_2023 = 1; Civilian_labor_force_2023 = 154952; Unemployment_rate_2023 = 2.4000000000000004; Median_Household_Income_2022 = 86374.

### Join 2: data_lab/county_table_rent.csv
- Before: key on the spine side `GEOID` (text, [5] characters, unique: True); key on the other side `GEOID` (text, [5] characters, unique: True).
- Kind: LEFT join onto the spine, one to one. Columns kept: rent_2026_09.
- Expected rows after: 3,222 (the spine's rows; the other side is unique, so no row can be added).
- After: rows in 3,222 (spine) and 3,222 (other side); rows out 3,222; rows matched 3,222.
- Unmatched on the spine side: 0 (examples: none).
- Unmatched on the other side: 0 (examples: none).
- Counties that received a value: rent_2026_09 1,358.
- Benton County, Arkansas (05007): rent_2026_09 = 1607.482355615448.

### Join 3: data_lab/county_table_fema.csv
- Before: key on the spine side `GEOID` (text, [5] characters, unique: True); key on the other side `GEOID` (text, [5] characters, unique: True).
- Kind: LEFT join onto the spine, one to one. Columns kept: fema_distinct_disasters, fema_latest_declaration_date.
- Expected rows after: 3,222 (the spine's rows; the other side is unique, so no row can be added).
- After: rows in 3,222 (spine) and 3,222 (other side); rows out 3,222; rows matched 3,222.
- Unmatched on the spine side: 0 (examples: none).
- Unmatched on the other side: 0 (examples: none).
- Counties that received a value: fema_distinct_disasters 3,222; fema_latest_declaration_date 3,210.
- Benton County, Arkansas (05007): fema_distinct_disasters = 8; fema_latest_declaration_date = 2026-01-24.

### Join 4: data_lab/county_table_cbsa.csv
- Before: key on the spine side `GEOID` (text, [5] characters, unique: True); key on the other side `GEOID` (text, [5] characters, unique: True).
- Kind: LEFT join onto the spine, one to one. Columns kept: cbsa_title, cbsa_area_type.
- Expected rows after: 3,222 (the spine's rows; the other side is unique, so no row can be added).
- After: rows in 3,222 (spine) and 3,222 (other side); rows out 3,222; rows matched 3,222.
- Unmatched on the spine side: 0 (examples: none).
- Unmatched on the other side: 0 (examples: none).
- Counties that received a value: cbsa_title 1,915; cbsa_area_type 1,915.
- Benton County, Arkansas (05007): cbsa_title = Fayetteville-Springdale-Rogers, AR; cbsa_area_type = Metropolitan Statistical Area.

### Join 5: gazetteer 2025 (zip, pipe-separated)
- Before: key on the spine side `GEOID` (text, [5] characters, unique: True); key on the other side `GEOID` (text, [5] characters, unique: True).
- Kind: LEFT join onto the spine, one to one. Columns kept: lat, lon.
- Expected rows after: 3,222 (the spine's rows; the other side is unique, so no row can be added).
- After: rows in 3,222 (spine) and 3,222 (other side); rows out 3,222; rows matched 3,222.
- Unmatched on the spine side: 0 (examples: none).
- Unmatched on the other side: 0 (examples: none).
- Counties that received a value: lat 3,222; lon 3,222.
- Benton County, Arkansas (05007): lat = 36.337819; lon = -94.256298.

### Join 6: County Business Patterns 2023, NAICS 52 (cleaned from data_raw/)
- Before: key on the spine side `GEOID` (text, [5] characters, unique: True); key on the other side `GEOID` (text, [5] characters, unique: True).
- Kind: LEFT join onto the spine, one to one. Columns kept: cbp_fin_estab_2023.
- Expected rows after: 3,222 (the spine's rows; the other side is unique, so no row can be added).
- After: rows in 3,222 (spine) and 3,022 (other side); rows out 3,222; rows matched 3,022.
- Unmatched on the spine side: 200 (examples: 02013 (Aleutians East Borough, AK); 02016 (Aleutians West Census Area, AK); 02060 (Bristol Bay Borough, AK)).
- Unmatched on the other side: 0 (examples: none).
- Counties that received a value: cbp_fin_estab_2023 3,022.
- Benton County, Arkansas (05007): cbp_fin_estab_2023 = 406.

### Join 7: BLS QCEW 2025 annual averages, private, NAICS 52 (cleaned from data_raw/)
- Before: key on the spine side `GEOID` (text, [5] characters, unique: True); key on the other side `GEOID` (text, [5] characters, unique: True).
- Kind: LEFT join onto the spine, one to one. Columns kept: qcew_fin_pay, qcew_fin_emp, qcew_fin_estab, qcew_year.
- Expected rows after: 3,222 (the spine's rows; the other side is unique, so no row can be added).
- After: rows in 3,222 (spine) and 3,206 (other side); rows out 3,222; rows matched 3,203.
- Unmatched on the spine side: 19 (examples: 02013 (Aleutians East Borough, AK); 02158 (Kusilvak Census Area, AK); 06003 (Alpine County, CA)).
- Unmatched on the other side: 3 (examples: 78010, 78020, 78030).
- Counties that received a value: qcew_fin_pay 2,541; qcew_fin_emp 2,541; qcew_fin_estab 3,202; qcew_year 3,203.
- Benton County, Arkansas (05007): qcew_fin_pay = 96387; qcew_fin_emp = 3056; qcew_fin_estab = 436; qcew_year = 2025.

### Factor columns
- rent_burden_pct = rent_share. Check against 12 x rent_2026_09 / Median_Household_Income_2022 x 100: compared on 1,358 counties; largest absolute difference 1.42e-14; counties where the formula has both inputs but rent_share is blank: 0; counties with rent_share but a blank input: 0.
- finance_jobs_per_10k = cbp_fin_estab_2023 / POPESTIMATE2024 x 10,000; blank where either input is blank (population blank in 78 counties; zero population in 0).
- finance_pay = qcew_fin_pay; unemployment_pct = Unemployment_rate_2023; disaster_count = fema_distinct_disasters; growth_per_1000 = mig_per_1000 (copied as they are).
### Cleaning steps on the factor columns
- Build step 1, `disaster_count` (new column, from `fema_distinct_disasters`, which stays as copied from the lab) set to blank for 12 counties whose county codes FEMA's records do not use: the 9 Connecticut planning regions (09110 to 09190), Chugach Census Area (02063) and Copper River Census Area (02066), both split from Valdez-Cordova (02261) in 2019, and Oglala Lakota County (46102), which was Shannon County (46113) until 2015; rows affected: 12 (all had read ['0']); no row removed; rows 3,222, columns 33; sum of disaster_count before 24,289, after 24,289.
- Build step 2, `disaster_count` set to 5 for Oglala Lakota County (46102), the number of distinct disasters FEMA lists under Shannon County (46113) from 2015 on (46113 is the old code of the same county, renamed in 2015; FEMA has no rows under 46102); rows affected: 1; the 9 Connecticut planning regions, Chugach (02063) and Copper River (02066) stay blank (their old counties split, so a count cannot be divided); no row removed; rows 3,222, columns 33; sum of disaster_count before 24,289, after 24,294.
- Build step 3, `metro_pop_2024` added: for the 1,915 counties in a metro or micro area (935 areas), the sum of `POPESTIMATE2024` over every county with the same `cbsa_title`; blank for the 1,307 counties in no area and for the 71 counties of areas where a county has no population estimate (all Puerto Rico); rows affected: 1,844 with a value; no row removed; rows 3,222, columns 34; sum of metro_pop_2024 2,224,300,034.
- Build step 4, `place_band` added from `metro_pop_2024`: 1 = big city (1,000,000 or more) 443 counties; 2 = mid-size (250,000 to 999,999) 390; 3 = small city or town (under 250,000) 1,011; 4 = countryside (in no metro or micro area) 1,307; blank 71 (Puerto Rico counties whose area has no population estimate); rows affected: 3,151; no row removed; rows 3,222, columns 35.
- Place size, counties that received a value: metro_pop_2024 1,844; place_band 3,151. Benton County, Arkansas (05007): cbsa_title Fayetteville-Springdale-Rogers, AR; metro_pop_2024 = 605615; place_band = 2.
- Counties with a value in disaster_count after both steps: 3,211; fema_distinct_disasters still 3,222.
- Counties with a value, factor columns (after the step above): rent_burden_pct 1,358; finance_jobs_per_10k 3,022; finance_pay 2,541; unemployment_pct 3,212; disaster_count 3,211; growth_per_1000 3,144.

Wrote /Users/brysonlee/FDA_Python/fda1-housing/capstone/data_clean/capstone_counties.csv: 3,222 rows, 35 columns, SHA-256 d96610fe3b15aa1d1acc42d7410bf6d7b82a583740e6510ea0880c29528b9f97.
