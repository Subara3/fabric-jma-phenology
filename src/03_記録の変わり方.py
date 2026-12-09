# %% [markdown]
# # 03 記録の変わり方
# 種目ごとに、観測日が年を追ってどう動いたかと、記録そのものがどう減ったかを出します。
#
# - **10年あたりの変化**：地点ごとのいつもの日からのずれを、年に対して直線で当てはめた傾き（日／10年）。地点の入れかわりの影響を避けるため、地点ごとのずれで見ます
# - **記録できた割合**：その年に観測を続けていた気象台（うめかさくらの開花の記録がある地点）のうち、その種目を記録できた地点の割合。1988〜92年と2016〜20年で比べます。気象台そのものが無人化で減った分を除くためです
# - **「付近」で観測した割合**：リマーク9（付近）の割合。1987年以前は付近で観測しても構内と記録されていることがあるので、1990年代と2010年代で比べます
# - 秋の現象は温暖化で遅くなるのがふつうなので、春の現象（ふつう2〜5月に起きる）だけの比較も出します

# %%
pheno = load_table("phenology")
p = pheno[pheno.rm.isin([8, 9])].copy()
med = p.groupby(["item", "station"]).doy.transform("median")
p = p[(p.doy - med).abs() <= 60]
p["anom"] = p.doy - p.groupby(["item", "station"]).doy.transform("mean")
p["month"] = pd.to_datetime(p.date).dt.month

active = p[p.item.isin([1, 4])][["station", "year"]].drop_duplicates()
act_n = active.groupby("year").station.nunique()
rate = p.merge(active, on=["station", "year"]).groupby(["item", "year"]).station.nunique().unstack(0).div(act_n, axis=0)

rows = []
for code, g in p.groupby("item"):
    near = g[g.year >= 1990]
    rows.append(dict(item=code, item_name=g.item_name.iloc[0], kind=g.kind.iloc[0],
                     month=int(g.month.median()), spring=bool(2 <= g.month.median() <= 5),
                     trend10=float(np.polyfit(g.year, g.anom, 1)[0] * 10),
                     rate_1988_92=float(rate[code].loc[1988:1992].mean()), rate_2016_20=float(rate[code].loc[2016:2020].mean()),
                     near_1990s=float(near[near.year < 2000].rm.eq(9).mean()), near_2010s=float(near[near.year >= 2010].rm.eq(9).mean())))
tr = pd.DataFrame(rows)
save_table(tr.round(4), "item_trend")
sp = tr[tr.spring]
print("春の現象だけ")
print(sp.groupby("kind").agg(種目=("item", "size"), 遅くなった=("trend10", lambda s: int((s > 0).sum())),
                             変化の中央値=("trend10", "median"), 記録率90=("rate_1988_92", "median"), 記録率20=("rate_2016_20", "median")).round(2))

# %% [markdown]
# 年ごとの、春の現象のずれ（植物と動物それぞれの中央値）。グラフ用です。

# %%
spring_items = set(sp.item)
yr = (p[p.item.isin(spring_items)].groupby(["kind", "year"]).anom.median().rename("anom_median").reset_index())
save_table(yr.round(2), "yearly_anomaly")

# %% [markdown]
# 地点ごとに、春の動物の種目を記録できた年の数（1988〜92年と2016〜20年）。地図用です。

# %%
stations = load_table("stations")
sp_animal = set(sp[sp.kind == "動物"].item)
a = p[p.item.isin(sp_animal)].merge(active, on=["station", "year"])
def per(lo, hi):
    return a[a.year.between(lo, hi)].groupby("station").apply(lambda g: g.groupby("year").item.nunique().mean(), include_groups=False)
st = pd.DataFrame({"animal_items_1988_92": per(1988, 1992), "animal_items_2016_20": per(2016, 2020)}).reset_index()
st = st.merge(stations[["station", "station_name", "lat", "lon"]], on="station", how="left")
save_table(st.round(2), "station_animals")
