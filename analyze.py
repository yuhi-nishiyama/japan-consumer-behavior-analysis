from pathlib import Path
import csv
from statistics import mean
ROOT = Path(__file__).resolve().parent
def load(name):
    with (ROOT / "data" / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))
def growth(r):
    return (int(r["y2025"]) / int(r["y2024"]) - 1) * 100
lines = ["# Calculated results", "", "Source: Statistics Bureau, 2025 household survey. Yen per month, nominal.", ""]
for name, label in [("age.csv","age"),("category.csv","category"),("month.csv","month")]:
    rows = load(name)
    lines += ["## " + label, "", "| Group | 2024 | 2025 | YoY |", "|---|---:|---:|---:|"]
    for r in sorted(rows,key=lambda r:int(r["y2025"]),reverse=True):
        lines.append(f'| {r[label]} | {int(r["y2024"]):,} | {int(r["y2025"]):,} | {growth(r):+.1f}% |')
    lines.append("")
months = load("month.csv")
annual = 26928  # published annual average, not recomputed from rounded monthly estimates
peak = max(months,key=lambda r:int(r["y2025"]))
lines.append(f'Peak month: {peak["month"]}, {int(peak["y2025"])/annual-1:.1%} above the published annual monthly average.')
lines.append(f'Food contribution to published annual spending increase: {(5823-5225)/(26928-24928):.1%}.')
out=ROOT/"results"/"summary.md"
out.parent.mkdir(exist_ok=True)
out.write_text("\n".join(lines)+"\n",encoding="utf-8")
print("\n".join(lines))
