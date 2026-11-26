"""Pull BLS QCEW annual averages for industry 52 (finance and insurance).

Tries 2025 first and falls back to 2024 only if 2025 is not published
(HTTP 404). Saved unchanged to data_raw/ with the pull date; logged in the
manifest. The User-Agent names this class project (no email).
"""
import sys
import urllib.error
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pull_util import download  # noqa: E402


def count_rows(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f) - 1


if __name__ == "__main__":
    for year in (2025, 2024):
        url = f"https://data.bls.gov/cew/data/api/{year}/a/industry/52.csv"
        try:
            info = download(url, f"qcew_{year}_annual_industry52_{date.today().isoformat()}.csv", count_rows)
            print(info)
            break
        except urllib.error.HTTPError as e:
            print(f"{year}: HTTP {e.code} {e.reason} for {url}")
            if e.code not in (403, 404):
                raise
            if e.code == 403:
                print("BLS refused the request; stop and tell the owner.")
                raise
