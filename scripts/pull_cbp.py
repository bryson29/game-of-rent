"""Pull the Census County Business Patterns 2023 county flat file (fallback).

The Census API (api.census.gov/data/2023/cbp) answered every request with a
redirect to missing_key.html on 2026-11-24, so the flat file named in the
handoff is used instead. Saved unchanged to data_raw/ with the pull date.
"""
import io
import sys
import zipfile
from datetime import date

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from pull_util import download  # noqa: E402

URL = "https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip"


def count_rows(path):
    with zipfile.ZipFile(path) as z:
        name = [n for n in z.namelist() if n.lower().endswith(".txt")][0]
        with z.open(name) as f:
            return sum(1 for _ in io.TextIOWrapper(f, encoding="utf-8")) - 1


if __name__ == "__main__":
    info = download(URL, f"cbp23co_{date.today().isoformat()}.zip", count_rows)
    print(info)
