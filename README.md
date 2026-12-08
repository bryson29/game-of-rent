# The Game of Rent: Where should a finance graduate live?

A website that helps a finance graduate choose where in the United States to live. The visitor answers a few questions (home county, how much distance and city size matter, and which of six priorities matter most), and the site ranks every county that has a value for each factor you use (1,320 counties with all six data factors) with a fit score from 0 to 100. Every number on the site is computed from the data files in this repository; the weights shown on the page are exactly the weights used in the score.

**Live site:** https://game-of-rent-ijbjnb2dnozmsyzto3bezk.streamlit.app

## Run it on your own computer

You need Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501. The site reads only the files in this folder and downloads nothing while it runs. To check it, run `python scripts/check_fit_score.py` and `python scripts/check_app.py` (each writes a report in `output/`).

## Folder layout

| Folder or file | What is in it |
|---|---|
| `app.py` | The entry point: the welcome screen, the questions and the results |
| `views/` | One file for each screen or tab (welcome, questions, results, ranking, compare, how this works) |
| `fit_score.py`, `factors.py`, `quiz.py` | The fit score, the factor definitions (labels, units, directions, sources, dates) and the question order |
| `charts.py`, `theme.py`, `site_lib.py`, `app_common.py` | The charts and the map, the castle look, and shared helpers |
| `data_clean/` | The cleaned data the site reads: `capstone_counties.csv` (one row per county, one column per factor) and the files it was built from |
| `assets/` | Questions, the "How this works" text, the emblems, the county outlines (GeoJSON) and the music |
| `scripts/` | The scripts that pulled, cleaned and joined the data, built the files above, and check the site |
| `output/` | Memos, cleaning and join logs, chart pictures with their data files, and the check reports |
| `.streamlit/config.toml` | The site's colors |

The raw downloads (`data_raw/`) and working notes are not in the repository; every cleaned file can be rebuilt from the raw files with the scripts in `scripts/`.

## Data sources

| Factor | Source and date |
|---|---|
| Rent burden | Zillow Observed Rent Index, September 2026; USDA ERS median household income, 2022 |
| Finance firms | Census County Business Patterns, 2023; Census population estimates, 2024 |
| Finance salary | BLS Quarterly Census of Employment and Wages, 2025 annual averages |
| Job market (unemployment) | USDA ERS, 2023 |
| Disaster risk | FEMA OpenFEMA, pulled 2026-11-03 |
| Growth | Census population estimates, 2024 |
| Distance to home | Census county gazetteer, 2025 (internal points) |
| Place size | Census Bureau metropolitan and micropolitan area delineations, July 2023; Census population estimates, 2024 |

The site's "How this works" tab credits the fonts (Google Fonts, Open Font License) and the music ("Greensleeves", a traditional tune in the public domain, played with the MIT-licensed MuseScore_General sound bank).

Built for FINN 43203 Financial Data Analytics I, University of Arkansas, by Bryson Lee.
