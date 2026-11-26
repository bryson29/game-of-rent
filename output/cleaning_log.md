# Cleaning log (capstone)

One line per step: the column, what changed, and the rows affected. A cleaning step never removes a row; filter steps are marked FILTER with rows before and after. Each section is rewritten by its own script.

<!-- cbp -->
- CBP step 1, `GEOID` built as text from `fipstate` (2 characters) + `fipscty` (3 characters); rows affected: 1,100,961 (all; every code is 5 characters; no row removed).
- CBP step 2, FILTER on `fipscty` != 999 (drop 'statewide, not allocated to a county' rows): rows before 1,100,961, after 1,090,436, removed 10,525; columns 24; est total after 48,554,430.
- CBP step 3, FILTER on `naics` = 52---- (finance and insurance, sector level): rows before 1,090,436, after 3,022, removed 1,087,414; columns 24; est total after 459,502.
- CBP step 4, FILTER all-sizes, all-legal-forms totals only: the flat file has no size-class or legal-form rows (size classes are the n<5..n1000_4 columns), so rows before 3,022, after 3,022, removed 0; columns 24; est total after 459,502.
- CBP step 5, `est` kept; `cbp_fin_estab_2023` added as a whole number; rows affected: 3,022; codes treated as missing: 0 (est holds no N/NA/exempt codes). A county absent from CBP is not filled with zero here.
<!-- end cbp -->

<!-- qcew -->
- QCEW step 1, FILTER on `agglvl_code` = 74 (County, NAICS Sector; drops the US and state rows): rows before 4,204, after 4,021, removed 183; columns 38; annual_avg_estabs total after 587,079.
- QCEW step 2, FILTER on `own_code` = 5 (Private ownership; drops federal, state and local government rows): rows before 4,021, after 3,257, removed 764; columns 38; annual_avg_estabs total after 585,937.
- QCEW step 3, FILTER out `area_fips` ending in 999 ('unknown or undefined county' of each state, not a county; added by me beyond the handoff's own_code/agglvl_code filter, and none could match the spine): rows before 3,257, after 3,206, removed 51; columns 38; annual_avg_estabs total after 513,201.
- QCEW step 4, `GEOID` built as text from `area_fips` (5 characters, leading zeros kept); rows affected: 3,206 (all).
- QCEW step 5, `avg_annual_pay` kept; `qcew_fin_pay` added (dollars) as a whole number with the code N made missing; rows affected: 664 set to missing (disclosure_code N: 664 of them read 0 in `avg_annual_pay`, 0 carried a value that was also set missing); 2,542 rows converted as they are (0 zeros among them); no row removed.
- QCEW step 6, `annual_avg_emplvl` kept; `qcew_fin_emp` added (jobs) as a whole number with the code N made missing; rows affected: 664 set to missing (disclosure_code N: 664 of them read 0 in `annual_avg_emplvl`, 0 carried a value that was also set missing); 2,542 rows converted as they are (0 zeros among them); no row removed.
- QCEW step 7, `annual_avg_estabs` kept; `qcew_fin_estab` added as a whole number; rows affected: 1 set to missing (disclosure_code N and the establishment count reads 0, like every other field of the row); 663 withheld rows keep their published count; 3,205 rows converted as they are; no row removed.
- QCEW step 8, `year` kept; `qcew_year` added as a whole number (2025); rows affected: 3,206 (all); no row removed.
<!-- end qcew -->

<!-- build -->
- Build step 1, `disaster_count` (new column, from `fema_distinct_disasters`, which stays as copied from the lab) set to blank for 12 counties whose county codes FEMA's records do not use: the 9 Connecticut planning regions (09110 to 09190), Chugach Census Area (02063) and Copper River Census Area (02066), both split from Valdez-Cordova (02261) in 2019, and Oglala Lakota County (46102), which was Shannon County (46113) until 2015; rows affected: 12 (all had read ['0']); no row removed; rows 3,222, columns 33; sum of disaster_count before 24,289, after 24,289.
- Build step 2, `disaster_count` set to 5 for Oglala Lakota County (46102), the number of distinct disasters FEMA lists under Shannon County (46113) from 2015 on (46113 is the old code of the same county, renamed in 2015; FEMA has no rows under 46102); rows affected: 1; the 9 Connecticut planning regions, Chugach (02063) and Copper River (02066) stay blank (their old counties split, so a count cannot be divided); no row removed; rows 3,222, columns 33; sum of disaster_count before 24,289, after 24,294.
- Build step 3, `metro_pop_2024` added: for the 1,915 counties in a metro or micro area (935 areas), the sum of `POPESTIMATE2024` over every county with the same `cbsa_title`; blank for the 1,307 counties in no area and for the 71 counties of areas where a county has no population estimate (all Puerto Rico); rows affected: 1,844 with a value; no row removed; rows 3,222, columns 34; sum of metro_pop_2024 2,224,300,034.
- Build step 4, `place_band` added from `metro_pop_2024`: 1 = big city (1,000,000 or more) 443 counties; 2 = mid-size (250,000 to 999,999) 390; 3 = small city or town (under 250,000) 1,011; 4 = countryside (in no metro or micro area) 1,307; blank 71 (Puerto Rico counties whose area has no population estimate); rows affected: 3,151; no row removed; rows 3,222, columns 35.
<!-- end build -->
