# %% [markdown]
# # 01 縦長の表にする
# 気象庁のファイルは「地点が行、年が列」の横長の形です。分析しやすいように「1件の記録が1行」の縦長の表に直して、テーブルに保存します。
#
# - 生物季節観測：日付は「月×100＋日」（例：905は9月5日）、0は観測なし。リマークの8と9が正規の種目（8は構内、9は付近で観測）、6と7は代わりの種目
# - 気温：値の後ろの「)」は準正常値で使い、「]」（資料不足）と「×」（欠測）は使わない

# %%
import csv, io, re, datetime as dt

rows = []
for f in sorted((RAW / "ruinenchi_all").glob("*.csv")):
    r = list(csv.reader(io.StringIO(f.read_bytes().decode("cp932"))))
    code, name = int(r[0][0]), r[0][1]
    head = r[1]
    for line in r[2:]:
        if not line or not line[0].strip().isdigit():
            continue
        st = int(line[0])
        for i in range(2, len(head) - 1, 2):
            if not head[i].isdigit():
                break
            v, rm = int(line[i] or 0), int(line[i + 1] or 0)
            if v:
                y = int(head[i]); d = dt.date(y, v // 100, v % 100)
                rows.append((code, name, "動物" if code in ANIMAL else "植物", st, y, d, d.timetuple().tm_yday, rm))
pheno = pd.DataFrame(rows, columns=["item", "item_name", "kind", "station", "year", "date", "doy", "rm"])
print(pheno.groupby("kind").agg(種目=("item", "nunique"), 記録=("item", "size")))
save_table(pheno, "phenology")

# %%
def parse_monthly(path):
    h = path.read_text(encoding="utf-8", errors="replace")
    t = max(pd.read_html(io.StringIO(h)), key=lambda x: x.shape[0])
    t.columns = ["year"] + list(range(1, 13)) + ["annual"]
    out = []
    for _, r in t.iterrows():
        y = str(r["year"])[:4]
        if not y.isdigit():
            continue
        for m in range(1, 13):
            v = str(r[m]).strip()
            if v.endswith("]") or "×" in v:
                continue
            v = v.rstrip(")").strip()
            try:
                out.append((int(y), m, float(v)))
            except ValueError:
                pass
    return out

stations = pd.read_csv(RAW / "stations.csv", dtype={"prec_no": str, "block_no": str})
temp = []
for s in stations.itertuples():
    p = RAW / "etrn" / "monthly" / f"{s.block_no}.html"
    if p.exists():
        temp += [(s.station, y, m, v) for y, m, v in parse_monthly(p)]
temp = pd.DataFrame(temp, columns=["station", "year", "month", "tmean"])
print(f"気温：{temp.station.nunique()}地点、{temp.year.min()}〜{temp.year.max()}年")
save_table(temp, "monthly_temp")
save_table(stations, "stations")
