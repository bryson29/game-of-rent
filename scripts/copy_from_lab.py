"""Copy named lab files into capstone/data_lab/ and log each copy.

Reads the lab folder (the parent of capstone/) and writes only inside capstone/.
Log: data_lab/copy_log.csv with source path, copy time, rows, columns, SHA-256
(plus the copied file name and its size so the log is easy to read).

Run only when the owner says "refresh from lab".

  python copy_from_lab.py                 # all files in FILES
  python copy_from_lab.py NAME [NAME...]  # only the files with these base names (owner named them)
"""
import csv
import hashlib
import io
import shutil
import struct
import sys
import zipfile
from datetime import datetime
from pathlib import Path

CAPSTONE = Path(__file__).resolve().parent.parent
LAB = CAPSTONE.parent
DEST = CAPSTONE / "data_lab"

FILES = [
    "data_clean/county_table.csv",
    "data_clean/county_table_labor.csv",
    "data_clean/county_table_rent.csv",
    "data_clean/county_table_fema.csv",
    "data_clean/county_table_cbsa.csv",
    "data_raw/2025_Gaz_counties_national_2026-10-13.zip",
    "data_raw/zillow_zori_county_2026-11-03.csv",
    "data_raw/cb_2025_us_county_20m_2026-11-19.zip",
    "data_raw/fema_disaster_declarations_2026-11-03.csv",  # added for handoff 02 (owner named it)
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def csv_shape(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = sum(1 for _ in reader)
    return rows, len(header)


def zip_shape(path):
    """Rows and columns of the table inside a zip: the pipe-separated gazetteer
    text file, or the .dbf attribute table of a shapefile."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        txt = [n for n in names if n.endswith(".txt")]
        dbf = [n for n in names if n.endswith(".dbf")]
        if txt:
            with z.open(txt[0]) as f:
                text = io.TextIOWrapper(f, encoding="utf-8")
                header = text.readline().rstrip("\r\n").split("|")
                rows = sum(1 for line in text if line.strip())
            return rows, len(header)
        if dbf:
            head = z.read(dbf[0])[:32]
            n_records = struct.unpack("<I", head[4:8])[0]
            header_len = struct.unpack("<H", head[8:10])[0]
            n_fields = (header_len - 33) // 32
            return n_records, n_fields
    raise ValueError(f"no table found in {path}")


def main():
    DEST.mkdir(exist_ok=True)
    log_path = DEST / "copy_log.csv"
    new_log = not log_path.exists()
    with open(log_path, "a", newline="", encoding="utf-8") as logf:
        w = csv.writer(logf)
        if new_log:
            w.writerow(["source_path", "copied_to", "copy_time", "rows",
                        "columns", "sha256", "size_bytes"])
        wanted = sys.argv[1:]
        todo = [r for r in FILES if not wanted or Path(r).name in wanted]
        assert len(todo) == (len(wanted) or len(FILES)), f"unknown file name in {wanted}"
        for rel in todo:
            src = LAB / rel
            dst = DEST / src.name
            shutil.copyfile(src, dst)  # source opened read-only
            digest = sha256(dst)
            assert digest == sha256(src), f"copy differs from source: {rel}"
            if dst.suffix == ".csv":
                rows, cols = csv_shape(dst)
            else:
                rows, cols = zip_shape(dst)
            stamp = datetime.now().astimezone().isoformat(timespec="seconds")
            w.writerow([f"../{rel}", f"data_lab/{dst.name}", stamp, rows, cols,
                        digest, dst.stat().st_size])
            print(f"{src.name}: rows={rows} cols={cols} sha256={digest[:12]}...")


if __name__ == "__main__":
    main()
