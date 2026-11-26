"""The ten-check inspection of a new download (capstone/CLAUDE.md).

inspect_table(df, ...) returns markdown text with the ten checks as short
tables and sentences. It never prints rows. df must be read with every column
as text (dtype=str, keep_default_na=False) so identifiers keep leading zeros
and blanks stay visible as empty strings.
"""
import pandas as pd


def _md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |",
             "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(v) for v in r.tolist()) + " |")
    return "\n".join(lines)


def _plain_type(series, numeric):
    if series.name in numeric:
        vals = pd.to_numeric(series[series != ""], errors="coerce").dropna()
        if len(vals) and (vals == vals.round()).all():
            return "whole number"
        return "decimal"
    return "text"


def inspect_table(df, name, unit_sentence, key_cols, key_builder, numeric,
                  period_cols, period_text, date_like_note, shape_sentence,
                  code_cols=()):
    """key_cols: columns that make up the identifier; key_builder(df) returns
    the county code (text); period_cols: columns giving the period (or None)."""
    out = [f"# Inspection: {name}", ""]
    n, k = df.shape
    out += ["## 1. Rows and columns", f"{n:,} rows and {k} columns.", ""]
    out += ["## 2. Unit of observation", unit_sentence, ""]

    code = key_builder(df)
    lens = code.str.len().value_counts().to_dict()
    lead0 = int(code.str.startswith("0").sum())
    out += ["## 3. Key column",
            f"Key: county code built from {', '.join(key_cols)} (text). "
            f"Code length counts: {lens}. Rows whose code starts with a zero "
            f"(kept as text): {lead0:,}. Distinct codes: {code.nunique():,} "
            f"in {n:,} rows, so the code alone is "
            f"{'unique' if code.is_unique else 'NOT unique'} "
            "(the file has more than one row per county when it holds several "
            "industries or levels; see check 7 for the full key).", ""]

    rows = []
    for c in df.columns:
        nonblank = df[c][df[c] != ""]
        ex = nonblank.iloc[0] if len(nonblank) else "(all blank)"
        rows.append([c, _plain_type(df[c], numeric), ex])
    out += ["## 4. Columns", _md(pd.DataFrame(rows, columns=["column", "type", "example"])),
            "", date_like_note, ""]

    out += ["## 5. Period covered", period_text, ""]

    miss = []
    for c in df.columns:
        b = int((df[c] == "").sum())
        miss.append([c, b, f"{100 * b / n:.2f}%"])
    out += ["## 6. Missing values (blank cells) by column",
            _md(pd.DataFrame(miss, columns=["column", "blank count", "share"])), ""]

    exact = int(df.duplicated().sum())
    out += ["## 7. Duplicates",
            f"Exact duplicate rows: {exact:,}.",
            ""]
    return "\n".join(out), code


def numeric_and_text_tables(df, numeric, max_distinct=60):
    out = ["## 8. Numeric columns: min, median, mean, max", ""]
    rows = []
    for c in numeric:
        s = df[c]
        v = pd.to_numeric(s.where(s != ""), errors="coerce")
        tokens = s[(s != "") & v.isna()]
        tok = ", ".join(f"{t}x{cnt}" for t, cnt in tokens.value_counts().head(5).items())
        rows.append([c, int(v.notna().sum()), int(len(tokens)), tok or "-",
                     f"{v.min():,.2f}", f"{v.median():,.2f}",
                     f"{v.mean():,.2f}", f"{v.max():,.2f}"])
    out.append(_md(pd.DataFrame(rows, columns=[
        "column", "n numeric", "n non-numeric codes", "codes (count)",
        "min", "median", "mean", "max"])))
    out += ["", "## 9. Text columns with fewer than 60 distinct values", ""]
    for c in df.columns:
        if c in numeric:
            continue
        nd = df[c].nunique()
        if nd < max_distinct:
            vc = df[c].replace("", "(blank)").value_counts()
            out.append(f"**{c}** ({nd} distinct): " +
                       "; ".join(f"{i} = {v:,}" for i, v in vc.items()))
            out.append("")
    return "\n".join(out)
