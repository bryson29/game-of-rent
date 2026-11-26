# Inspection: BLS QCEW annual averages, industry 52 (qcew_2025_annual_industry52_2026-11-24.csv)

## 1. Rows and columns
4,204 rows and 38 columns.

## 2. Unit of observation
One row is one area (the U.S., a state, or a county) and one ownership type (federal, state, local, or private) for NAICS sector 52 (finance and insurance), with annual averages for one year.

## 3. Key column
Key: county code built from area_fips (text). Code length counts: {5: 4204}. Rows whose code starts with a zero (kept as text): 449. Distinct codes: 3,313 in 4,204 rows, so the code alone is NOT unique (the file has more than one row per county when it holds several industries or levels; see check 7 for the full key).

## 4. Columns
| column | type | example |
|---|---|---|
| area_fips | text | 01000 |
| own_code | text | 1 |
| industry_code | text | 52 |
| agglvl_code | text | 54 |
| size_code | text | 0 |
| year | text | 2025 |
| qtr | text | A |
| disclosure_code | text | N |
| annual_avg_estabs | whole number | 22 |
| annual_avg_emplvl | whole number | 148 |
| total_annual_wages | whole number | 17096066 |
| taxable_annual_wages | whole number | 0 |
| annual_contributions | whole number | 0 |
| annual_avg_wkly_wage | whole number | 2214 |
| avg_annual_pay | whole number | 115125 |
| lq_disclosure_code | text | N |
| lq_annual_avg_estabs | decimal | 1.97 |
| lq_annual_avg_emplvl | decimal | 0.87 |
| lq_total_annual_wages | decimal | 0.78 |
| lq_taxable_annual_wages | decimal | 0.00 |
| lq_annual_contributions | decimal | 0.00 |
| lq_annual_avg_wkly_wage | decimal | 0.89 |
| lq_avg_annual_pay | decimal | 0.89 |
| oty_disclosure_code | text | N |
| oty_annual_avg_estabs_chg | whole number | 2 |
| oty_annual_avg_estabs_pct_chg | decimal | 10.0 |
| oty_annual_avg_emplvl_chg | whole number | -7 |
| oty_annual_avg_emplvl_pct_chg | decimal | -4.5 |
| oty_total_annual_wages_chg | whole number | -46019 |
| oty_total_annual_wages_pct_chg | decimal | -0.3 |
| oty_taxable_annual_wages_chg | whole number | 0 |
| oty_taxable_annual_wages_pct_chg | decimal | 0.0 |
| oty_annual_contributions_chg | whole number | 0 |
| oty_annual_contributions_pct_chg | decimal | 0.0 |
| oty_annual_avg_wkly_wage_chg | whole number | 92 |
| oty_annual_avg_wkly_wage_pct_chg | decimal | 4.3 |
| oty_avg_annual_pay_chg | whole number | 4768 |
| oty_avg_annual_pay_pct_chg | decimal | 4.3 |

Date-like columns, both read as text: `year` (example 2025) and `qtr` (always A, for annual).

## 5. Period covered
Year 2025, quarter code A (A = annual average). One year only, so no gaps in time.

## 6. Missing values (blank cells) by column
| column | blank count | share |
|---|---|---|
| area_fips | 0 | 0.00% |
| own_code | 0 | 0.00% |
| industry_code | 0 | 0.00% |
| agglvl_code | 0 | 0.00% |
| size_code | 0 | 0.00% |
| year | 0 | 0.00% |
| qtr | 0 | 0.00% |
| disclosure_code | 3411 | 81.14% |
| annual_avg_estabs | 0 | 0.00% |
| annual_avg_emplvl | 0 | 0.00% |
| total_annual_wages | 0 | 0.00% |
| taxable_annual_wages | 0 | 0.00% |
| annual_contributions | 0 | 0.00% |
| annual_avg_wkly_wage | 0 | 0.00% |
| avg_annual_pay | 0 | 0.00% |
| lq_disclosure_code | 3411 | 81.14% |
| lq_annual_avg_estabs | 0 | 0.00% |
| lq_annual_avg_emplvl | 0 | 0.00% |
| lq_total_annual_wages | 0 | 0.00% |
| lq_taxable_annual_wages | 0 | 0.00% |
| lq_annual_contributions | 0 | 0.00% |
| lq_annual_avg_wkly_wage | 0 | 0.00% |
| lq_avg_annual_pay | 0 | 0.00% |
| oty_disclosure_code | 3338 | 79.40% |
| oty_annual_avg_estabs_chg | 0 | 0.00% |
| oty_annual_avg_estabs_pct_chg | 0 | 0.00% |
| oty_annual_avg_emplvl_chg | 0 | 0.00% |
| oty_annual_avg_emplvl_pct_chg | 0 | 0.00% |
| oty_total_annual_wages_chg | 0 | 0.00% |
| oty_total_annual_wages_pct_chg | 0 | 0.00% |
| oty_taxable_annual_wages_chg | 0 | 0.00% |
| oty_taxable_annual_wages_pct_chg | 0 | 0.00% |
| oty_annual_contributions_chg | 0 | 0.00% |
| oty_annual_contributions_pct_chg | 0 | 0.00% |
| oty_annual_avg_wkly_wage_chg | 0 | 0.00% |
| oty_annual_avg_wkly_wage_pct_chg | 0 | 0.00% |
| oty_avg_annual_pay_chg | 0 | 0.00% |
| oty_avg_annual_pay_pct_chg | 0 | 0.00% |

## 7. Duplicates
Exact duplicate rows: 0.
Duplicate keys (area + ownership + industry + level + size): 0.

## 8. Numeric columns: min, median, mean, max

| column | n numeric | n non-numeric codes | codes (count) | min | median | mean | max |
|---|---|---|---|---|---|---|---|
| annual_avg_estabs | 4204 | 0 | - | 0.00 | 22.00 | 418.48 | 583,995.00 |
| annual_avg_emplvl | 4204 | 0 | - | 0.00 | 112.00 | 4,513.55 | 6,316,381.00 |
| total_annual_wages | 4204 | 0 | - | 0.00 | 7,756,107.50 | 689,407,584.84 | 966,666,752,201.00 |
| taxable_annual_wages | 4204 | 0 | - | 0.00 | 1,198,674.00 | 80,135,888.50 | 112,892,871,159.00 |
| annual_contributions | 4204 | 0 | - | 0.00 | 6,848.50 | 1,235,900.34 | 1,735,132,146.00 |
| annual_avg_wkly_wage | 4204 | 0 | - | 0.00 | 1,398.00 | 1,388.52 | 9,031.00 |
| avg_annual_pay | 4204 | 0 | - | 0.00 | 72,678.00 | 72,202.88 | 469,626.00 |
| lq_annual_avg_estabs | 4204 | 0 | - | 0.00 | 1.07 | 5.17 | 2,272.59 |
| lq_annual_avg_emplvl | 4204 | 0 | - | 0.00 | 0.52 | 1.36 | 395.71 |
| lq_total_annual_wages | 4204 | 0 | - | 0.00 | 0.37 | 1.23 | 525.98 |
| lq_taxable_annual_wages | 4204 | 0 | - | 0.00 | 0.36 | 1.05 | 896.70 |
| lq_annual_contributions | 4204 | 0 | - | 0.00 | 0.22 | 1.22 | 1,143.71 |
| lq_annual_avg_wkly_wage | 4204 | 0 | - | 0.00 | 0.69 | 0.62 | 5.29 |
| lq_avg_annual_pay | 4204 | 0 | - | 0.00 | 0.69 | 0.62 | 5.29 |
| oty_annual_avg_estabs_chg | 4204 | 0 | - | -1,197.00 | 0.00 | 1.66 | 2,318.00 |
| oty_annual_avg_estabs_pct_chg | 4204 | 0 | - | -100.00 | 0.00 | 0.35 | 300.00 |
| oty_annual_avg_emplvl_chg | 4204 | 0 | - | -7,749.00 | 0.00 | 18.76 | 26,070.00 |
| oty_annual_avg_emplvl_pct_chg | 4204 | 0 | - | -100.00 | 0.00 | 0.75 | 1,700.00 |
| oty_total_annual_wages_chg | 4204 | 0 | - | -688,763,641.00 | 175,608.50 | 46,847,620.91 | 66,687,028,816.00 |
| oty_total_annual_wages_pct_chg | 4204 | 0 | - | -100.00 | 3.20 | 5.18 | 923.60 |
| oty_taxable_annual_wages_chg | 4204 | 0 | - | -1,396,248,512.00 | 0.00 | 953,757.98 | 1,330,796,218.00 |
| oty_taxable_annual_wages_pct_chg | 4204 | 0 | - | -100.00 | 0.00 | 1.27 | 163.00 |
| oty_annual_contributions_chg | 4204 | 0 | - | -11,445,550.00 | 0.00 | 76,164.15 | 108,434,401.00 |
| oty_annual_contributions_pct_chg | 4204 | 0 | - | -100.00 | 0.00 | 4.26 | 3,069.50 |
| oty_annual_avg_wkly_wage_chg | 4204 | 0 | - | -5,471.00 | 61.00 | 72.93 | 2,569.00 |
| oty_annual_avg_wkly_wage_pct_chg | 4204 | 0 | - | -100.00 | 4.30 | 4.82 | 162.70 |
| oty_avg_annual_pay_chg | 4204 | 0 | - | -284,498.00 | 3,146.00 | 3,792.31 | 133,597.00 |
| oty_avg_annual_pay_pct_chg | 4204 | 0 | - | -100.00 | 4.30 | 4.82 | 162.60 |

## 9. Text columns with fewer than 60 distinct values

**own_code** (4 distinct): 5 = 3,311; 1 = 608; 3 = 173; 2 = 112

**industry_code** (1 distinct): 52 = 4,204

**agglvl_code** (3 distinct): 74 = 4,021; 54 = 179; 14 = 4

**size_code** (1 distinct): 0 = 4,204

**year** (1 distinct): 2025 = 4,204

**qtr** (1 distinct): A = 4,204

**disclosure_code** (2 distinct): (blank) = 3,411; N = 793

**lq_disclosure_code** (2 distinct): (blank) = 3,411; N = 793

**oty_disclosure_code** (2 distinct): (blank) = 3,338; N = 866

**Rows by ownership code and aggregation level:** own 1 / level 14 = 1; own 1 / level 54 = 53; own 1 / level 74 = 554; own 2 / level 14 = 1; own 2 / level 54 = 34; own 2 / level 74 = 77; own 3 / level 14 = 1; own 3 / level 54 = 39; own 3 / level 74 = 133; own 5 / level 14 = 1; own 5 / level 54 = 53; own 5 / level 74 = 3,257

## 10. Wide or long
Long in area and ownership (one row per area and ownership type); the measures (establishments, employment, wages, pay) are separate columns.
