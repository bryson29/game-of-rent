"""Step 4 of handoff 02: write output/fit_check.xlsx, a hand check of the fit score in Excel.

Sheets: data (the 1,320 counties kept with all six factors at weight 1), scores (percentile
scores and fit score as Excel formulas, weights in cells at the top), compare (Python's fit
score next to Excel's). openpyxl cannot calculate formulas, so after writing the file this
script re-opens it, counts the formulas, and evaluates every formula string with a small
Python reader of its own (labelled as such) to check that the formulas say what rule 3 and
rule 4 say. Excel itself must be opened by the owner.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

CAPSTONE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CAPSTONE))
import factors as F  # noqa: E402
import fit_score as fs  # noqa: E402

SIX = F.DATA_KEYS
rk = fs.rank_counties(fs.Weights({k: 1 for k in SIX}))
t = rk.table.sort_values("GEOID").reset_index(drop=True)
N = len(t)                                  # 1,320
LAST = N + 1                                # last data row on sheet "data"
FIRST_S, LAST_S = 6, 5 + N                  # rows of counties on sheets "scores" and "compare"
fcol = {k: get_column_letter(4 + i) for i, k in enumerate(SIX)}      # D..I on every sheet
BENTON = "05007"

wb = openpyxl.Workbook()
bold = Font(bold=True)
head_fill = PatternFill("solid", fgColor="DDE6F0")
input_fill = PatternFill("solid", fgColor="FFF2CC")
benton_fill = PatternFill("solid", fgColor="E2F0D9")

# ----------------------------------------------------------------------- data
ws = wb.active
ws.title = "data"
ws.append(["GEOID", "County", "State"] + [f"{k} ({F.FACTORS[k].unit}; {F.FACTORS[k].better_when})" for k in SIX])
for r in t.itertuples(index=False):
    row = [r.GEOID, r.county, r.state] + [round(float(getattr(r, f"{k}_value")), fs.TIE_DECIMALS) for k in SIX]
    ws.append(row)
for i in range(2, LAST + 1):
    ws.cell(i, 1).number_format = "@"                    # GEOID stays text
for c in ws[1]:
    c.font, c.fill, c.alignment = bold, head_fill, Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "D2"
ws.column_dimensions["A"].width = 9
ws.column_dimensions["B"].width = 34
for c in "DEFGHI":
    ws.column_dimensions[c].width = 22
ws.row_dimensions[1].height = 62
ws["K1"] = ("Values are rounded to 9 decimal places, the same rounding the Python engine uses to decide ties. "
            "The 1,320 counties are the ones with a value on all six factors.")
ws["K1"].alignment = Alignment(wrap_text=True, vertical="top")
ws.column_dimensions["K"].width = 60

# --------------------------------------------------------------------- scores
sc = wb.create_sheet("scores")
sc["A1"] = "Scores (rule 3: 100 x worse / (worse + better), ties left out) and fit score (rule 4), all as formulas. Change the yellow weights in D2:I2."
sc["A1"].font = bold
sc["A2"], sc["C2"] = "Weights", "weight >"
for k in SIX:
    sc[f"{fcol[k]}2"] = 1
    sc[f"{fcol[k]}2"].fill = input_fill
sc["J2"] = "=SUM(D2:I2)"
sc["K2"] = "total weight"
sc["A3"] = "Better when"
sc["A4"] = "Counties kept (n)"
for k in SIX:
    c = fcol[k]
    sc[f"{c}3"] = F.FACTORS[k].direction
    sc[f"{c}4"] = f"=COUNT(data!{c}$2:{c}${LAST})"
hdr = ["GEOID", "County", "State"] + [f"{k} score" for k in SIX] + ["Fit score", "Rank"]
for j, h in enumerate(hdr, 1):
    cell = sc.cell(5, j, h)
    cell.font, cell.fill, cell.alignment = bold, head_fill, Alignment(wrap_text=True)
for i in range(N):
    r, d = FIRST_S + i, 2 + i           # row on scores, row on data
    sc.cell(r, 1, f"=data!A{d}")
    sc.cell(r, 2, f"=data!B{d}")
    sc.cell(r, 3, f"=data!C{d}")
    for k in SIX:
        c = fcol[k]
        op = "<" if F.FACTORS[k].direction == F.HIGHER else ">"        # worse = smaller if higher is better, else larger
        rng = f"data!{c}$2:{c}${LAST}"
        v = f"data!{c}{d}"
        # rule 3: 100 x worse / (worse + better); ties left out; nobody worse or better -> 100
        sc[f"{c}{r}"] = (f'=IF(COUNTIFS({rng},"<"&{v})+COUNTIFS({rng},">"&{v})=0,100,'
                         f'100*COUNTIFS({rng},"{op}"&{v})/(COUNTIFS({rng},"<"&{v})+COUNTIFS({rng},">"&{v})))')
    sc[f"J{r}"] = f"=SUMPRODUCT($D$2:$I$2,D{r}:I{r})/$J$2"
    sc[f"K{r}"] = f"=1+SUMPRODUCT(--(ROUND($J${FIRST_S}:$J${LAST_S},9)>ROUND(J{r},9)))"
sc.freeze_panes = "D6"
sc.column_dimensions["A"].width = 18
sc.column_dimensions["B"].width = 34
for c in "DEFGHIJK":
    sc.column_dimensions[c].width = 14
benton_row = FIRST_S + int(t.index[t.GEOID == BENTON][0])
for j in range(1, 12):
    sc.cell(benton_row, j).fill = benton_fill

# -------------------------------------------------------------------- compare
cp = wb.create_sheet("compare")
cp["A1"] = "Python's fit score next to Excel's (Python column is for all six weights = 1; it will differ if you change the weights on 'scores')"
cp["A1"].font = bold
cp["A2"], cp["D2"] = "Largest difference in fit score", f"=MAX(F{FIRST_S}:F{LAST_S})"
cp["A3"], cp["D3"] = "Counties whose rank differs", f"=SUMPRODUCT(--(G{FIRST_S}:G{LAST_S}<>H{FIRST_S}:H{LAST_S}))"
cp["A4"] = "Benton County (05007): Python fit / Excel fit"
cp["D4"] = f'=INDEX(D{FIRST_S}:D{LAST_S},MATCH("{BENTON}",A{FIRST_S}:A{LAST_S},0))'
cp["E4"] = f'=INDEX(E{FIRST_S}:E{LAST_S},MATCH("{BENTON}",A{FIRST_S}:A{LAST_S},0))'
for j, h in enumerate(["GEOID", "County", "State", "Python fit score", "Excel fit score", "Difference", "Python rank", "Excel rank", "Rank difference"], 1):
    cell = cp.cell(5, j, h)
    cell.font, cell.fill, cell.alignment = bold, head_fill, Alignment(wrap_text=True)
for i, r_ in enumerate(t.itertuples(index=False)):
    r = FIRST_S + i
    cp.cell(r, 1, f"=scores!A{r}")
    cp.cell(r, 2, f"=scores!B{r}")
    cp.cell(r, 3, f"=scores!C{r}")
    cp.cell(r, 4, float(r_.fit_score))
    cp.cell(r, 5, f"=scores!J{r}")
    cp.cell(r, 6, f"=ABS(D{r}-E{r})")
    cp.cell(r, 7, int(r_.rank))
    cp.cell(r, 8, f"=scores!K{r}")
    cp.cell(r, 9, f"=G{r}-H{r}")
cp.freeze_panes = "D6"
cp.column_dimensions["A"].width = 18
cp.column_dimensions["B"].width = 34
for c in "DEFGHI":
    cp.column_dimensions[c].width = 16
for j in range(1, 10):
    cp.cell(benton_row, j).fill = benton_fill
wb.calculation.fullCalcOnLoad = True
out = CAPSTONE / "output" / "fit_check.xlsx"
wb.save(out)

# ----------------------------------------------------- re-open and inspect with openpyxl
wb2 = openpyxl.load_workbook(out)
formulas = {s.title: sum(1 for row in s.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")) for s in wb2}
dat = wb2["data"]
geoids = [dat.cell(i, 1).value for i in range(2, LAST + 1)]
assert all(isinstance(g, str) and len(g) == 5 for g in geoids) and len(set(geoids)) == N
assert geoids[:1] == [t.GEOID.iloc[0]] and "05007" in geoids

# ------- evaluate every formula string with a small reader written for this check (NOT Excel)
vals = {k: np.array([dat.cell(i, 4 + j).value for i in range(2, LAST + 1)], float) for j, k in enumerate(SIX)}
pat = re.compile(r'^=IF\(COUNTIFS\(data!([D-I])\$2:\1\$%d,"<"&data!\1(\d+)\)\+COUNTIFS\(data!\1\$2:\1\$%d,">"&data!\1\2\)=0,100,'
                 r'100\*COUNTIFS\(data!\1\$2:\1\$%d,"([<>])"&data!\1\2\)/\(COUNTIFS\(data!\1\$2:\1\$%d,"<"&data!\1\2\)\+COUNTIFS\(data!\1\$2:\1\$%d,">"&data!\1\2\)\)\)$'
                 % (LAST, LAST, LAST, LAST, LAST))
s2 = wb2["scores"]
w = np.array([s2.cell(2, 4 + j).value for j in range(6)], float)
emu = np.zeros((N, 6))
bad = 0
for i in range(N):
    r = FIRST_S + i
    for j, k in enumerate(SIX):
        m = pat.match(s2.cell(r, 4 + j).value)
        if not m or int(m.group(2)) != 2 + i or m.group(1) != fcol[k]:
            bad += 1
            continue
        v, col = vals[k], vals[k][i]
        lt, gt = int((v < col).sum()), int((v > col).sum())      # what the two COUNTIFS return
        worse = lt if m.group(3) == "<" else gt
        emu[i, j] = 100.0 if lt + gt == 0 else 100.0 * worse / (lt + gt)
fit_emu = (emu * w).sum(axis=1) / w.sum()
py_scores = np.column_stack([t[f"{k}_score"].to_numpy() for k in SIX])
note = {
    "file": "output/fit_check.xlsx", "counties": N, "formulas_per_sheet": formulas, "formulas_unreadable": bad,
    "emulated_score_max_diff_vs_python": float(np.abs(emu - py_scores).max()),
    "emulated_fit_max_diff_vs_python": float(np.abs(fit_emu - t["fit_score"].to_numpy()).max()),
    "benton_row_scores_and_compare": benton_row, "benton_python_fit": float(t.loc[t.GEOID == BENTON, "fit_score"].iloc[0]),
    "benton_python_rank": int(t.loc[t.GEOID == BENTON, "rank"].iloc[0]),
    "first_score_formula": s2.cell(FIRST_S, 4).value, "first_fit_formula": s2.cell(FIRST_S, 10).value,
    "last_row": LAST_S,
}
(CAPSTONE / "output" / "fit_check_xlsx_notes.json").write_text(json.dumps(note, indent=1))
print(json.dumps(note, indent=1))
assert bad == 0 and note["emulated_score_max_diff_vs_python"] < 1e-9 and note["emulated_fit_max_diff_vs_python"] < 1e-9
