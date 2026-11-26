# Inspection: CBP 2023 county file (cbp23co_2026-11-24.zip)

## 1. Rows and columns
1,100,961 rows and 23 columns.

## 2. Unit of observation
One row is one industry (NAICS code, from the all-industry total down to 6 digits) in one county or in the 'statewide, not allocated to a county' group (county code 999).

## 3. Key column
Key: county code built from fipstate, fipscty (text). Code length counts: {5: 1100961}. Rows whose code starts with a zero (kept as text): 132,588. Distinct codes: 3,192 in 1,100,961 rows, so the code alone is NOT unique (the file has more than one row per county when it holds several industries or levels; see check 7 for the full key).

## 4. Columns
| column | type | example |
|---|---|---|
| fipstate | text | 01 |
| fipscty | text | 001 |
| naics | text | ------ |
| emp_nf | text | G |
| emp | whole number | 12749 |
| qp1_nf | text | G |
| qp1 | whole number | 125014 |
| ap_nf | text | G |
| ap | whole number | 527009 |
| est | whole number | 968 |
| n<5 | whole number | 471 |
| n5_9 | whole number | 210 |
| n10_19 | whole number | 144 |
| n20_49 | whole number | 94 |
| n50_99 | whole number | 34 |
| n100_249 | whole number | 11 |
| n250_499 | whole number | 3 |
| n500_999 | whole number | N |
| n1000 | whole number | N |
| n1000_1 | whole number | N |
| n1000_2 | whole number | N |
| n1000_3 | whole number | N |
| n1000_4 | whole number | N |

No date-like columns; the file has no year column, the year 2023 comes from the file name.

## 5. Period covered
Data year 2023 only (employment for the week of March 12, payroll and establishments for calendar 2023). A single year, so there are no gaps in time.

## 6. Missing values (blank cells) by column
| column | blank count | share |
|---|---|---|
| fipstate | 0 | 0.00% |
| fipscty | 0 | 0.00% |
| naics | 0 | 0.00% |
| emp_nf | 0 | 0.00% |
| emp | 0 | 0.00% |
| qp1_nf | 0 | 0.00% |
| qp1 | 0 | 0.00% |
| ap_nf | 0 | 0.00% |
| ap | 0 | 0.00% |
| est | 0 | 0.00% |
| n<5 | 0 | 0.00% |
| n5_9 | 0 | 0.00% |
| n10_19 | 0 | 0.00% |
| n20_49 | 0 | 0.00% |
| n50_99 | 0 | 0.00% |
| n100_249 | 0 | 0.00% |
| n250_499 | 0 | 0.00% |
| n500_999 | 0 | 0.00% |
| n1000 | 0 | 0.00% |
| n1000_1 | 0 | 0.00% |
| n1000_2 | 0 | 0.00% |
| n1000_3 | 0 | 0.00% |
| n1000_4 | 0 | 0.00% |

## 7. Duplicates
Exact duplicate rows: 0.
Duplicate keys (state + county + NAICS): 0.

## 8. Numeric columns: min, median, mean, max

| column | n numeric | n non-numeric codes | codes (count) | min | median | mean | max |
|---|---|---|---|---|---|---|---|
| emp | 1100961 | 0 | - | 0.00 | 75.00 | 730.62 | 3,987,736.00 |
| qp1 | 1100961 | 0 | - | 0.00 | 818.00 | 12,993.29 | 109,765,074.00 |
| ap | 1100961 | 0 | - | 5.00 | 3,492.00 | 50,095.28 | 339,413,027.00 |
| est | 1100961 | 0 | - | 3.00 | 8.00 | 44.31 | 304,988.00 |
| n<5 | 747418 | 353543 | Nx353543 | 3.00 | 7.00 | 35.67 | 194,117.00 |
| n5_9 | 398596 | 702365 | Nx702365 | 3.00 | 6.00 | 19.98 | 44,699.00 |
| n10_19 | 299033 | 801928 | Nx801928 | 3.00 | 6.00 | 18.69 | 31,163.00 |
| n20_49 | 217407 | 883554 | Nx883554 | 3.00 | 5.00 | 18.36 | 21,960.00 |
| n50_99 | 89404 | 1011557 | Nx1011557 | 3.00 | 5.00 | 13.28 | 7,280.00 |
| n100_249 | 54367 | 1046594 | Nx1046594 | 3.00 | 5.00 | 11.37 | 4,089.00 |
| n250_499 | 16037 | 1084924 | Nx1084924 | 3.00 | 4.00 | 8.54 | 1,073.00 |
| n500_999 | 5699 | 1095262 | Nx1095262 | 3.00 | 4.00 | 7.47 | 362.00 |
| n1000 | 4047 | 1096914 | Nx1096914 | 3.00 | 4.00 | 8.04 | 252.00 |
| n1000_1 | 1513 | 1099448 | Nx1099448 | 3.00 | 4.00 | 6.29 | 118.00 |
| n1000_2 | 1158 | 1099803 | Nx1099803 | 3.00 | 4.00 | 6.00 | 72.00 |
| n1000_3 | 681 | 1100280 | Nx1100280 | 3.00 | 4.00 | 5.61 | 45.00 |
| n1000_4 | 324 | 1100637 | Nx1100637 | 3.00 | 4.00 | 6.40 | 72.00 |

## 9. Text columns with fewer than 60 distinct values

**fipstate** (51 distinct): 48 = 74,769; 06 = 45,231; 13 = 44,936; 12 = 44,131; 39 = 42,854; 37 = 42,824; 51 = 41,251; 42 = 40,686; 36 = 39,938; 26 = 35,723; 17 = 34,787; 18 = 33,910; 29 = 30,708; 55 = 30,489; 27 = 29,138; 47 = 28,904; 21 = 25,194; 19 = 24,750; 08 = 22,724; 01 = 22,502; 22 = 22,208; 53 = 20,751; 34 = 20,580; 45 = 20,565; 40 = 19,931; 28 = 18,939; 20 = 18,869; 05 = 18,355; 41 = 17,509; 24 = 15,873; 31 = 14,231; 25 = 13,526; 16 = 12,343; 54 = 12,045; 49 = 11,431; 30 = 11,119; 35 = 9,560; 46 = 9,500; 04 = 9,465; 09 = 8,793; 23 = 8,691; 38 = 8,049; 56 = 7,381; 33 = 6,878; 50 = 5,897; 32 = 5,771; 02 = 5,518; 44 = 4,031; 15 = 3,529; 10 = 3,182; 11 = 992

**emp_nf** (3 distinct): G = 398,087; J = 397,022; H = 305,852

**qp1_nf** (3 distinct): G = 444,057; H = 379,377; J = 277,527

**ap_nf** (3 distinct): G = 479,955; H = 386,378; J = 234,628

## 10. Wide or long
Long in industry (one row per county and NAICS code); the establishment-size counts (n<5 to n1000_4) are spread wide across columns.
