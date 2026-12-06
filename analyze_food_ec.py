"""Compare household food EC spending by head-of-household age (Table 1-2)."""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from pathlib import Path
import unicodedata
from urllib.request import urlopen

import xlrd

URLS = {year: f"https://www.e-stat.go.jp/stat-search/file-download?fileKind=4&statInfId={id_}"
        for year,id_ in [(2024, "000040247255"), (2025, "000040408043")]}
AGES = {"平均":"全体", "~29歳":"20代以下", "30~39歳":"30代", "40~49歳":"40代",
        "50~59歳":"50代", "60~69歳":"60代", "70歳~":"70歳以上"}
ITEMS = {"52~54計(食料)":"total", "52食料品":"groceries", "53飲料":"beverages", "54出前":"delivery"}
ROOT = Path(__file__).resolve().parent


def normalize(s):
    return "".join(unicodedata.normalize("NFKC", str(s)).split())


def read_workbook(year, book):
    sheet = book.sheet_by_name("二人以上世帯")
    if normalize(sheet.cell_value(6,7)) != f"{year}年平均":
        raise ValueError(f"Expected annual data for {year}")
    found = {}
    for col in (8,29,30,31,32,33,37):
        key = normalize(sheet.cell_value(10,col))
        found[AGES[key]] = col
    if list(found) != list(AGES.values()) or "10歳階級B" not in normalize(sheet.cell_value(8,29)):
        raise ValueError("Unexpected age columns")
    item_rows = {ITEMS[item]:i for i in range(sheet.nrows)
                 if (item:=normalize(sheet.cell_value(i,7))) in ITEMS}
    if set(item_rows) != set(ITEMS.values()):
        raise ValueError("Missing food category")
    n_rows = [i for i in range(sheet.nrows) if normalize(sheet.cell_value(i,7)) == "集計世帯数"]
    if len(n_rows) != 1:
        raise ValueError("Missing or ambiguous sample-count row")
    result = {}
    for age,col in found.items():
        d = {k:sheet.cell_value(i,col) for k,i in item_rows.items()}
        if not all(isinstance(v,(int,float)) and v>=0 and int(v)==v for v in d.values()):
            raise ValueError(f"Invalid amount: {year}, {age}")
        if abs(d["total"]-d["groceries"]-d["beverages"]-d["delivery"]) > 2:
            raise ValueError(f"Categories do not reconcile: {year}, {age}")
        n = sheet.cell_value(n_rows[0], col)
        if not isinstance(n, (int, float)) or n <= 0 or int(n) != n:
            raise ValueError(f"Invalid tabulated household count: {year}, {age}")
        result[age] = {**{k:int(v) for k,v in d.items()}, "households": int(n)}
    return result


def pct(old,new):
    return (Decimal(new-old)*100/old).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP)


def summarize(tables):
    rows=[]
    for age in AGES.values():
        old,new=(tables[y][age] for y in (2024,2025))
        row={"age_of_household_head":age, "tabulated_households_2024":old["households"],
             "tabulated_households_2025":new["households"]}
        for key in ITEMS.values():
            row.update({f"{key}_2024_yen":old[key], f"{key}_2025_yen":new[key],
                        f"{key}_change_yen":new[key]-old[key], f"{key}_yoy_pct":pct(old[key],new[key])})
        rows.append(row)
    return rows


def render(rows, output):
    ages={d["age_of_household_head"]:d for d in rows}
    youth, thirties, forties=(ages[a] for a in ("20代以下","30代","40代"))
    ink, muted, teal, rule = "#122942", "#4a6077", "#087d75", "#deebf0"
    font="Noto Sans CJK JP, Noto Sans JP, Yu Gothic, Meiryo, sans-serif"
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1340" viewBox="0 0 1200 1340" role="img" aria-labelledby="title"><title id="title">食品EC、世帯主の年代で支出はどう違う？</title>']
    def box(x,y,w,h,fill,r=0):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')
    def label(x,y,s,size=25,c=ink,b=False,a="start"):
        svg.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{700 if b else 400}" fill="{c}" text-anchor="{a}">{escape(str(s))}</text>')
    box(0,0,1200,1340,"#edf3f7")
    box(0,0,1200,247,ink)
    label(66,54,"家計消費状況調査  |  2024–2025",22,"#a9e5df",True)
    label(66,127,"食品EC、世帯主の年代で支出はどう違う？",47,"white",True)
    label(66,181,"支出額は30代と40代がほぼ同水準。伸び率は20代以下が最も高い。",27,"#d8e6ee")
    label(66,221,"食料品・飲料・出前の合計  |  二人以上世帯の月平均",19,"#b7cbd9")
    box(48,275,1104,521,"white",22)
    label(76,324,"世帯主の年代別：食料のネット支出",31,b=True)
    label(76,370,"世帯主の年齢",20,muted)
    label(762,370,"2025年 月平均",20,muted,a="end")
    label(901,370,"前年比",20,muted,a="end")
    label(1093,370,"集計世帯数",20,muted,a="end")
    for i,d in enumerate(rows[1:]):
        y=387+i*60
        name=d["age_of_household_head"]
        focus=name in ("20代以下","30代","40代")
        box(75,y,1049,1,rule)
        label(77,y+38,name,25,b=focus)
        box(250,y+17,338,19,"#eaf1f5",9)
        box(250,y+17,round(d["total_2025_yen"]*338/9000,2),19,teal if focus else "#90a8b9",9)
        label(762,y+38,f'{d["total_2025_yen"]:,}円',28,b=focus,a="end")
        label(901,y+38,f'{d["total_yoy_pct"]:+.1f}%',25,teal if focus else ink,focus,"end")
        label(1093,y+38,f'{d["tabulated_households_2025"]:,}',25,b=name=="20代以下",a="end")
    label(1093,772,f"全年代平均 {rows[0]['total_2025_yen']:,}円  |  前年比 {rows[0]['total_yoy_pct']:+.1f}%  |  集計 {rows[0]['tabulated_households_2025']:,}世帯",19,muted,a="end")
    box(48,822,1104,260,"#e0f2ef",22)
    label(76,869,"20代以下：伸びを押し上げたのは食料品",30,b=True)
    label(76,914,f"合計 {youth['total_change_yen']:+,}円 ／ 食料品 {youth['groceries_change_yen']:+,}円・飲料 {youth['beverages_change_yen']:+,}円・出前 {youth['delivery_change_yen']:+,}円",25,teal,True)
    label(76,961,f"30代と40代の食料支出の差は{thirties['total_2025_yen']-forties['total_2025_yen']:,}円。食料品だけなら40代が最多（{forties['groceries_2025_yen']:,}円）。",23)
    label(76,1005,"施策案：20代以下では少量のお試しセットを小規模に検証。",23)
    label(76,1044,"評価は初回購入率と顧客獲得単価。データから施策効果は判断できない。",21,muted)
    box(66,1128,1068,1,"#bbcad6")
    label(66,1170,"対象：ネットで購入しない世帯も含む。個人の支出ではなく、世帯主の年齢で分類。20代以下は29歳以下。",20,muted)
    label(66,1208,"金額は名目値。端数処理により、内訳の増減額の合計と食料全体の増減額には1円の差。",20,muted)
    label(66,1246,f"集計世帯数は2025年の公表値。20代以下は{youth['tabulated_households_2025']}世帯と少なく、伸び率は参考値。",20,muted)
    label(66,1284,"出典：総務省統計局「家計消費状況調査」2024年・2025年 年平均 第1-2表",20,muted)
    svg.append("</svg>")
    output.write_text("\n".join(svg)+"\n",encoding="utf-8")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir",type=Path,help="Reuse local 2024.xls and 2025.xls")
    args=p.parse_args()
    tables={}
    for year,url in URLS.items():
        if args.source_dir:
            book=xlrd.open_workbook(args.source_dir / f"{year}.xls")
        else:
            with urlopen(url,timeout=40) as response:
                book=xlrd.open_workbook(file_contents=response.read())
        tables[year]=read_workbook(year,book)
    rows=summarize(tables)
    with (ROOT/"data/food_ec_2024_2025_by_age.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    render(rows,ROOT/"reports/japan-food-ec-by-age-2025.svg")


if __name__ == "__main__":
    main()
