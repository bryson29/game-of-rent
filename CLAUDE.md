# Capstone: The Compounding Interest World, where should a finance graduate live?

This folder (capstone/) is my FDA I capstone: a Streamlit website, its own git
repository, pushed to a public GitHub repo and deployed on Streamlit Community
Cloud. docs/rubric.md is the grading rubric and docs/plan.md is the design.
Read both before any build step. If this file and the rubric disagree, follow
the rubric and tell me.

## Folder boundaries
- Create, edit, rename, or delete files only inside capstone/.
- You may READ ../data_raw/ and ../data_clean/ (the lab folder), but never
  write, edit, move, or delete anything outside capstone/.
- Lab files enter the capstone only through scripts/copy_from_lab.py, which
  copies the files I name into data_lab/ and adds one row per copy to
  data_lab/copy_log.csv: source path, copy time, rows, columns, SHA-256.
  Run it again only when I say "refresh from lab", then report what changed.
- Every rule in ../CLAUDE.md (raw files and manifest, identifiers as text,
  cleaning, joining, summarizing, charting, memos) applies here too. Each
  folder those rules name means the folder of the same name inside capstone/
  (data_raw/, data_clean/, scripts/, output/), never the lab folder. New
  downloads go in capstone/data_raw/ with their own capstone/data_raw/manifest.csv.

## Inspection checklist for every new download
Run these ten checks and report them as short tables or sentences, never as
printed rows: 1 rows and columns; 2 unit of observation in one sentence (ask
if unclear); 3 the key column, its type, uniqueness, and leading zeros; 4 one
line per column with name, plain type, and one example, saying which
date-like columns are text; 5 period covered and any gaps; 6 missing values
by column as count and share; 7 exact duplicate rows and duplicate keys;
8 min, median, mean, max of each numeric column; 9 value counts of each text
column with fewer than 60 distinct values; 10 wide or long shape.

## Data memo headings
Every data memo has, in order: Source and pull date; Rows and unit of
observation; Period; Missing and duplicates; Cleaning; Combining;
Summarizing; Visualizing; Caveats. Every number comes from code that ran.

## Factor rules (from the rubric)
- Every factor is one column of data_clean/capstone_counties.csv with one
  value per county, a direction (higher better, lower better, or closer to
  the visitor's choice better), a named source, and a date.
- After every join: report how many counties received a value, and the value
  for Benton County, Arkansas (GEOID 05007).
- A blank is never zero. A county with no value for a factor the visitor
  uses is left out of the ranking, and the site says how many were left out.

## The app
- app.py at the top of capstone/ is the entry point. requirements.txt lists
  every package the app imports, with versions.
- The app reads only committed files under data_clean/ (and assets/), using
  paths relative to the folder of app.py, never a path from my laptop, and
  never downloads anything while running.
- Every number on the site is computed from those files. The weights shown
  on the page are exactly the weights used in the fit score.
- Every table and chart has a plain title, labels with units, and a caption
  with the source and its date.
- .gitignore excludes data_raw/, data_lab/, docs/, handoff/, notes/, .venv/,
  __pycache__/, .DS_Store, and any file over 50 MB. No passwords or keys
  anywhere in the folder.
- After any change to the app, run it locally, confirm it starts with no
  errors, and tell me in plain sentences what changed.

## Handoffs
Tasks may arrive as files in handoff/. Follow them step by step and write the
report the handoff names. A handoff never overrides the rules above.
