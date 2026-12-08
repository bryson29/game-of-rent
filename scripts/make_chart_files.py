"""Save the five charts, drawn with the default answers, as pictures with a data file of the same name.

Default answers: the six data factors at weight 5, no home county; compare Benton County, AR with Pulaski County, AR.
Writes output/charts/<name>.csv (the numbers drawn, one row per mark), <name>.png and output/charts/chart_facts.json
(marks, smallest and largest value, where each axis starts and ends).
The PNG needs kaleido and Chrome, which the site does not use; run this script with an environment that has them
(see the handoff 03 report); without kaleido the data files and facts are still written.
"""
import json
import sys
import textwrap
from pathlib import Path

import pandas as pd

C = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(C))
import charts  # noqa: E402
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402
import site_lib as SL  # noqa: E402

OUT = C / "output" / "charts"
OUT.mkdir(parents=True, exist_ok=True)
df = fs.load_counties()
hist = pd.read_csv(C / "data_clean" / "rent_history.csv", dtype={"GEOID": str, "month": str})
r = fs.rank_counties(fs.Weights({k: 5 for k in F.DATA_KEYS}))
table, used = r.table, r.summary["factors_used"]
n = r.summary["counties_ranked"]

caps = {}
f1 = charts.chart_top(table, used, 10)
caps["chart1_top10_default"] = (f1, f"Each bar is a county's fit score split into the points each factor adds. n = 10 counties of {n:,} ranked. "
                                    f"Sources and dates: How this works page. Data table built {SL.DATA_DATE}.")
f2 = charts.chart_pay_rent(df, table, table.head(10))
caps["chart2_pay_against_rent_default"] = (f2, f"Each dot is one ranked county (n = {f2[2]['marks']:,} dots drawn of {n:,} ranked; {f2[2]['n_outside']:,} fall outside the axes, the largest is {f2[2]['largest_outside'][0]}). "
                                              f"Crimson numbered markers are the top 10 (key: " + "; ".join(f"{n} {nm}" for n, nm in f2[2]["top_key"]) + "). The dashed lines are the median rent burden and the median finance salary of the counties drawn. "
                                              f"Finance salary: BLS QCEW 2025. Rent burden: Zillow Observed Rent Index (September 2026) and USDA ERS median household income (2022). Data table built {SL.DATA_DATE}.")
sc = charts.factor_scores_all(df)
f3 = charts.chart_scores(sc, df, "05007", "Benton County", "05119", "Pulaski County", ranking=r)
assert all(g["ranked"] for g in f3[2]["groups"])
caps["chart3_compare_benton_pulaski"] = (f3, f"Each bar is a county's 0-to-100 score on one factor among the {n:,} ranked counties (100 is best), the same scores the fit score uses. "
                                             f"Sources and dates: How this works page. Data table built {SL.DATA_DATE}.")
f4 = charts.chart_rent(hist, [("05007", "Benton County"), ("05119", "Pulaski County")])
span = f"{f4[1]['month'].min()} to {f4[1]['month'].max()}"
caps["chart4_rent_benton_pulaski"] = (f4, f"Monthly rent, {span}. Source: Zillow Observed Rent Index, county file, pulled {SL.ZILLOW_DATE}.")

gj = json.loads((C / "assets" / "counties_2025.geojson").read_text(encoding="utf-8"))
feats = {f["id"]: f for f in gj["features"]}
f5 = charts.chart_map(feats, table, used, df, set(df["GEOID"]), 25, home_geoid=None, n_ranked=n)
caps["chart5_map_default"] = (f5, f"Fit score of every ranked county ({n:,}); the top 25 are crimson with a bold outline, the star is #1, gray counties are not ranked "
                                  f"(no data for a factor you chose). Boundaries: Census Bureau 2025. Data table built {SL.DATA_DATE}.")
try:
    import kaleido  # noqa: F401
    have_png = True
except ImportError:
    have_png = False

facts = {}
for name, ((fig, data, fct), caption) in caps.items():
    data.to_csv(OUT / f"{name}.csv", index=False)
    fct = dict(fct)
    fct["caption"] = caption
    fct["data_file"] = f"output/charts/{name}.csv"
    if have_png:
        fig2 = fig
        wrapped = "<br>".join(textwrap.wrap(caption, 100))
        fig2.update_layout(paper_bgcolor=charts.PAGE_BG)
        is_map = "map" in name                                           # the map keeps its own big legend and color bar under it (235 px) and has no figure title in the page
        H, T, B = (fig2.layout.height or 450) + 160 + (60 if "pay_against" in name else 0), (70 if is_map else 110), (235 + 130 if is_map else 190)   # picture height and margins in pixels
        fig2.update_layout(height=H, width=1000, margin=dict(l=10, r=30, t=T, b=B), paper_bgcolor=charts.PAGE_BG)     # r=30: room for the last tick label
        plot_h = H - T - B
        fig2.add_annotation(text=wrapped, xref="paper", yref="paper", x=0.0, y=-(B - 8) / plot_h, showarrow=False,
                            xanchor="left", yanchor="bottom", font=dict(size=12), align="left")
        fig2.write_image(OUT / f"{name}.png", scale=2)
        fct["picture"] = f"output/charts/{name}.png"
    facts[name] = fct
(OUT / "chart_facts.json").write_text(json.dumps(facts, indent=1, default=str), encoding="utf-8")
for name, f_ in facts.items():
    print(name, "| marks", f_["marks"], "| smallest", f_["smallest"], "| largest", f_["largest"], "| x:", f_["x_axis"], "| y:", f_["y_axis"], "| png:", f_.get("picture", "no (kaleido missing)"))
