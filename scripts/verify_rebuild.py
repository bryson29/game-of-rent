"""Rebuild capstone_counties.csv and rent_history.csv into a temporary folder and compare SHA-256
with the files in data_clean/. Writes output/rebuild_check.txt. Run as: python -I -B verify_rebuild.py"""
import hashlib
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
C = HERE.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
lines = [f"Rebuild check, {datetime.now().astimezone().isoformat(timespec='seconds')}"]
with tempfile.TemporaryDirectory() as tmp:
    for script, name in (("build_capstone_counties.py", "capstone_counties.csv"), ("build_rent_history.py", "rent_history.csv")):
        subprocess.run([sys.executable, "-I", "-B", str(HERE / script), "--out", tmp], check=True, capture_output=True)
        a, b = sha(C / "data_clean" / name), sha(Path(tmp) / name)
        lines.append(f"{name}: data_clean {a} | rebuilt {b} | {'SAME' if a == b else 'DIFFERENT'}")
(C / "output/rebuild_check.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
