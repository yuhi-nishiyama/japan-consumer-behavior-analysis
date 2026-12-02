"""Category-level segmentation and timing; separate marginal tables, not joint cells."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def read(name):
    with (ROOT / "data" / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))

age = read("category_by_age_2025.csv")
month = read("category_by_month_2025.csv")
annual = read("category_annual_2025.csv")[0]
assert len(age) == 5 and len(month) == 12
out = ROOT / "results" / "category_priorities.csv"
out.parent.mkdir(exist_ok=True)
with out.open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["category","top_age","age_yen","peak_month","peak_yen","annual_yen","peak_vs_annual_pct"])
    for cat in ("food","drinks","delivery","tickets"):
        a = max(age,key=lambda r:int(r[cat]))
        m = max(month,key=lambda r:int(r[cat]))
        base = int(annual[cat])
        w.writerow([cat,a["age"],a[cat],m["month"],m[cat],base,f'{(int(m[cat])/base-1)*100:.1f}'])
print(out)
