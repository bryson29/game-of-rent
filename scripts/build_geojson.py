"""Build assets/counties_2025.geojson from data_lab/cb_2025_us_county_20m_2026-11-19.zip (Census cartographic
boundary file, 1:20,000,000, counties 2025).

Reads the shapefile (.shp polygons and .dbf attributes) with the standard library only (no pyshp, so nothing
is added to requirements.txt). Keeps GEOID (text) and NAME, rounds coordinates to 3 decimals (about 100 meters, far finer than a 1:20,000,000 map needs) and drops
repeated points. Exterior rings keep the shapefile's clockwise order, which is what the map library (d3-geo) expects.

  .venv/bin/python -I -B scripts/build_geojson.py
"""
import json
import struct
import zipfile
from pathlib import Path

C = Path(__file__).resolve().parent.parent
ZIP = C / "data_lab" / "cb_2025_us_county_20m_2026-11-19.zip"
OUT = C / "assets" / "counties_2025.geojson"
DECIMALS = 3


def read_dbf(data: bytes):
    n, header_len, rec_len = struct.unpack("<IHH", data[4:12])
    fields, pos = [], 32
    while data[pos] != 0x0D:
        name = data[pos:pos + 11].split(b"\x00")[0].decode("ascii")
        fields.append((name, data[pos + 16]))
        pos += 32
    rows = []
    for i in range(n):
        rec = data[header_len + i * rec_len: header_len + (i + 1) * rec_len]
        off, row = 1, {}
        for name, ln in fields:
            row[name] = rec[off:off + ln].decode("utf-8").strip()
            off += ln
        rows.append(row)
    return rows


def read_polygons(data: bytes):
    """Yield, for each record, a list of rings (each a list of (x, y)), in file order."""
    pos, out = 100, []
    while pos < len(data):
        _, length = struct.unpack(">ii", data[pos:pos + 8])
        body = data[pos + 8: pos + 8 + length * 2]
        pos += 8 + length * 2
        shape_type = struct.unpack("<i", body[:4])[0]
        if shape_type == 0:
            out.append([])
            continue
        assert shape_type == 5, shape_type
        n_parts, n_points = struct.unpack("<ii", body[36:44])
        parts = struct.unpack(f"<{n_parts}i", body[44:44 + 4 * n_parts])
        pts_off = 44 + 4 * n_parts
        pts = struct.unpack(f"<{2 * n_points}d", body[pts_off: pts_off + 16 * n_points])
        pts = list(zip(pts[0::2], pts[1::2]))
        rings = [pts[a: (parts[i + 1] if i + 1 < n_parts else n_points)] for i, a in enumerate(parts)]
        out.append(rings)
    return out


def area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / 2.0


def clean(ring):
    r = [(round(x, DECIMALS), round(y, DECIMALS)) for x, y in ring]
    r = [p for i, p in enumerate(r) if i == 0 or p != r[i - 1]]
    return r if len(r) >= 4 else None


def main():
    with zipfile.ZipFile(ZIP) as z:
        names = {n.rsplit(".", 1)[-1]: n for n in z.namelist() if n.endswith((".shp", ".dbf"))}
        attrs = read_dbf(z.read(names["dbf"]))
        shapes = read_polygons(z.read(names["shp"]))
    assert len(attrs) == len(shapes)
    features = []
    for a, rings in zip(attrs, shapes):
        polys = []
        for ring in rings:
            r = clean(ring)
            if r is None:
                continue
            if area(r) < 0:                    # clockwise in a y-up system = exterior ring in a shapefile
                polys.append([[list(p) for p in r]])
            elif polys:                        # counter-clockwise = hole of the last exterior ring
                polys[-1].append([list(p) for p in r])
        if not polys:
            continue
        geom = ({"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys})
        features.append({"type": "Feature", "id": a["GEOID"], "properties": {"GEOID": a["GEOID"], "NAME": a["NAME"]}, "geometry": geom})
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")), encoding="utf-8")
    ids = [f["id"] for f in features]
    print(f"features {len(features):,}; unique GEOID {len(set(ids)) == len(ids)}; all 5 characters {all(len(i) == 5 for i in ids)}; "
          f"size {OUT.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
