"""Time how long the server takes to build the map and how many bytes it sends (handoff 05, step 7).

Builds the map for the default answers (the six data factors at weight 5, top 10) five times and reports the median time to build the
Plotly figure, the time to turn it into the JSON that goes to the browser, and the size of that JSON. The same measurement was taken
before the changes of handoff 05 (see handoff/05_theme_and_polish_report.md). The time in the browser is measured by scripts/check_layout.py.

  .venv/bin/python -I -B scripts/map_speed.py
"""
import json
import statistics
import sys
import time
from pathlib import Path

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
import charts  # noqa: E402
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402

counties = fs.load_counties()
gj = json.loads((C / "assets" / "counties_2025.geojson").read_text(encoding="utf-8"))
feats = {f["id"]: charts.LightFeature({"type": "Feature", "id": f["id"], "geometry": f["geometry"]}) for f in gj["features"]}
r = fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS}), counties=counties)
T, used = r.table, r.summary["factors_used"]
vis = set(counties["GEOID"])
build = []
for _ in range(5):
    t = time.perf_counter()
    fig, _, _ = charts.chart_map(feats, T, used, counties, vis, 10, None, r.summary["counties_ranked"], T.head(10))
    build.append(time.perf_counter() - t)
t = time.perf_counter()
js = fig.to_json()
to_json = time.perf_counter() - t
out = {"build_ms": round(statistics.median(build) * 1000), "to_json_ms": round(to_json * 1000), "json_bytes": len(js),
       "geojson_file_bytes": (C / "assets" / "counties_2025.geojson").stat().st_size}
(C / "output" / "map_speed.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(out)
