"""Shared helpers for pulling raw files into capstone/data_raw/.

A pulled file is saved byte for byte as the server sent it, with the date of
the pull in its name, and one row is added to data_raw/manifest.csv:
file name, URL, time of the pull, size in bytes, SHA-256, row count.
"""
import csv
import hashlib
import urllib.request
from datetime import datetime
from pathlib import Path

CAPSTONE = Path(__file__).resolve().parent.parent
RAW = CAPSTONE / "data_raw"
MANIFEST = RAW / "manifest.csv"
USER_AGENT = "FDA-I-class-project (finance data analytics course; county data pull)"


def download(url, dest_name, row_count_fn):
    """Download url to data_raw/dest_name unchanged; log it in the manifest."""
    RAW.mkdir(exist_ok=True)
    dest = RAW / dest_name
    if dest.exists():
        raise FileExistsError(f"{dest} already exists; raw files are never overwritten")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    pulled_at = datetime.now().astimezone().isoformat(timespec="seconds")
    with urllib.request.urlopen(req, timeout=180) as resp:
        status = resp.status
        body = resp.read()
    dest.write_bytes(body)
    digest = hashlib.sha256(body).hexdigest()
    rows = row_count_fn(dest)
    new = not MANIFEST.exists()
    with open(MANIFEST, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["file_name", "url", "time_of_pull", "size_bytes",
                        "sha256", "row_count"])
        w.writerow([dest_name, url, pulled_at, len(body), digest, rows])
    return dict(file=dest_name, url=url, pulled_at=pulled_at, status=status,
                size=len(body), sha256=digest, rows=rows)


CLEANING_LOG = CAPSTONE / "output" / "cleaning_log.md"
LOG_HEAD = ("# Cleaning log (capstone)\n\nOne line per step: the column, what "
            "changed, and the rows affected. A cleaning step never removes a "
            "row; filter steps are marked FILTER with rows before and after. "
            "Each section is rewritten by its own script.\n")


def write_log_section(name, lines):
    """Replace (or add) the section <name> of output/cleaning_log.md."""
    CLEANING_LOG.parent.mkdir(exist_ok=True)
    text = CLEANING_LOG.read_text(encoding="utf-8") if CLEANING_LOG.exists() else LOG_HEAD
    start, end = f"<!-- {name} -->", f"<!-- end {name} -->"
    block = start + "\n" + "\n".join(lines) + "\n" + end
    if start in text and end in text:
        a, b = text.index(start), text.index(end) + len(end)
        text = text[:a] + block + text[b:]
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
    CLEANING_LOG.write_text(text, encoding="utf-8")
