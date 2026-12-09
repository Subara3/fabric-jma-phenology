# %% [markdown]
# # 00 データを取ってくる
# 気象庁のホームページから、次の2つを取ってきてレイクハウスの`Files/raw/jma`に置きます。
#
# - 生物季節観測の累年値（1953〜2020年、65種目、zipで約380KB）
# - 観測地点ごとの、各月の平均気温（年ごとの値）のページ
#
# 気象庁のサーバーに負担をかけないように、ページは1秒に1つずつ取ります。すでに取ってあるファイルは取り直しません。

# %%
import re, time, zipfile, urllib.request

def fetch(url, path):
    if path.exists() and path.stat().st_size > 0:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "phenology-notebook"})
    path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    time.sleep(1)
    return True

fetch("https://www.data.jma.go.jp/sakura/data/ruinenchi/ruinenchi_all.zip", RAW / "ruinenchi_all.zip")
with zipfile.ZipFile(RAW / "ruinenchi_all.zip") as z:
    z.extractall(RAW)
csvs = sorted((RAW / "ruinenchi_all").glob("*.csv"))
print(f"生物季節観測：{len(csvs)}種目")

# %% [markdown]
# 気温のページは、都府県の番号と地点の番号で開きます。まず都府県ごとの地点一覧を取って、地点の番号・名前・緯度経度を集めます。

# %%
ETRN = "https://www.data.jma.go.jp/stats/etrn"
fetch(f"{ETRN}/select/prefecture00.php", RAW / "etrn" / "prefecture00.html")
top = (RAW / "etrn" / "prefecture00.html").read_text(encoding="utf-8", errors="replace")
precs = sorted(set(re.findall(r"prefecture\.php\?prec_no=(\d+)", top)))
for p in precs:
    fetch(f"{ETRN}/select/prefecture.php?prec_no={p}", RAW / "etrn" / f"pref_{p}.html")

stations = {}
for p in precs:
    h = (RAW / "etrn" / f"pref_{p}.html").read_text(encoding="utf-8", errors="replace")
    for a in re.findall(r"viewPoint\('s','(47\d{3})','([^']*)','[^']*','([\d.]+)','([\d.]+)','([\d.]+)','([\d.]+)'", h):
        blk, name, lat_d, lat_m, lon_d, lon_m = a
        stations[int(blk[2:])] = dict(prec_no=p, block_no=blk, station_name=name,
                                       lat=round(float(lat_d) + float(lat_m) / 60, 4), lon=round(float(lon_d) + float(lon_m) / 60, 4))
print(f"地点一覧：{len(stations)}地点")

# %%
need = set()
for f in csvs:
    for line in f.read_bytes().decode("cp932").splitlines()[2:]:
        head = line.split(",")[0].strip()
        if head.isdigit():
            need.add(int(head))
missing = sorted(need - set(stations))
print(f"生物季節観測の地点：{len(need)}（地点一覧に無いもの：{missing}）")
new = 0
for st in sorted(need & set(stations)):
    s = stations[st]
    new += fetch(f"{ETRN}/view/monthly_s3.php?prec_no={s['prec_no']}&block_no={s['block_no']}",
                 RAW / "etrn" / "monthly" / f"{s['block_no']}.html")
print(f"気温のページ：新しく{new}件取りました")
pd.DataFrame([dict(station=k, **v) for k, v in stations.items() if k in need]).to_csv(RAW / "stations.csv", index=False)
