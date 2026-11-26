"""Step 4: compare CBP 2023 establishments with QCEW 2025 private establishments.

Reads data_clean/cbp_fin_estab_2023.csv, data_clean/qcew_fin_2025.csv and the
county names in data_lab/county_table.csv. Writes output/cbp_vs_qcew.csv (one row
per county in both files) and output/cbp_vs_qcew_summary.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent.parent
cbp = pd.read_csv(C / "data_clean/cbp_fin_estab_2023.csv", dtype={"GEOID": str})[["GEOID", "cbp_fin_estab_2023"]]
q = pd.read_csv(C / "data_clean/qcew_fin_2025.csv", dtype={"GEOID": str})[["GEOID", "qcew_fin_estab"]]
names = pd.read_csv(C / "data_lab/county_table.csv", dtype={"GEOID": str})[["GEOID", "USPS", "NAME", "POPESTIMATE2024"]]

both = cbp.merge(q, on="GEOID", how="inner")
n_both = len(both)
n_blank = int(both["qcew_fin_estab"].isna().sum() + both["cbp_fin_estab_2023"].isna().sum())
use = both.dropna().copy()
use = use[(use.cbp_fin_estab_2023 > 0) & (use.qcew_fin_estab > 0)]
use["ratio_cbp_over_qcew"] = use.cbp_fin_estab_2023 / use.qcew_fin_estab
use["gap_cbp_minus_qcew"] = use.cbp_fin_estab_2023 - use.qcew_fin_estab
use = use.merge(names, on="GEOID", how="left")
use.to_csv(C / "output/cbp_vs_qcew.csv", index=False)

pear = use.cbp_fin_estab_2023.corr(use.qcew_fin_estab)
spear = use.cbp_fin_estab_2023.rank().corr(use.qcew_fin_estab.rank())  # Spearman = Pearson on ranks (no scipy here)
logp = np.log(use.cbp_fin_estab_2023).corr(np.log(use.qcew_fin_estab))
med = use.ratio_cbp_over_qcew.median()
top = use.reindex(use.gap_cbp_minus_qcew.abs().sort_values(ascending=False).index).head(5)
top_ratio = use.reindex((np.log(use.ratio_cbp_over_qcew)).abs().sort_values(ascending=False).index).head(5)
b = use[use.GEOID == "05007"].iloc[0]

summary = pd.DataFrame([
    ["counties in both files", n_both], ["counties with both values (n)", len(use)],
    ["left out (blank in either)", n_both - len(use)],
    ["pearson correlation (counts)", round(pear, 4)], ["spearman rank correlation", round(spear, 4)],
    ["pearson correlation of logs", round(logp, 4)],
    ["median ratio CBP 2023 / QCEW 2025", round(med, 4)],
    ["mean ratio", round(use.ratio_cbp_over_qcew.mean(), 4)],
    ["min ratio", round(use.ratio_cbp_over_qcew.min(), 4)], ["max ratio", round(use.ratio_cbp_over_qcew.max(), 4)],
    ["sum CBP (these counties)", int(use.cbp_fin_estab_2023.sum())], ["sum QCEW (these counties)", int(use.qcew_fin_estab.sum())],
    ["Benton CBP 2023", int(b.cbp_fin_estab_2023)], ["Benton QCEW 2025", int(b.qcew_fin_estab)],
    ["Benton ratio", round(b.ratio_cbp_over_qcew, 4)],
], columns=["measure", "value"])
summary.to_csv(C / "output/cbp_vs_qcew_summary.csv", index=False)
print(summary.to_string(index=False))
cols = ["GEOID", "USPS", "NAME", "cbp_fin_estab_2023", "qcew_fin_estab", "gap_cbp_minus_qcew", "ratio_cbp_over_qcew"]
print("\nlargest absolute gaps:\n", top[cols].round(3).to_string(index=False))
print("\nlargest ratio gaps (log scale):\n", top_ratio[cols].round(3).to_string(index=False))
print("counties with CBP > 2x or < 0.5x QCEW:", int(((use.ratio_cbp_over_qcew > 2) | (use.ratio_cbp_over_qcew < 0.5)).sum()))
print("CBP-only counties:", len(cbp) - n_both, "QCEW-only:", len(q) - n_both)
