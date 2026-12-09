# %% [markdown]
# # 02 気温で当たるか
# 種目ごとに「その年の気温を知っていたら、観測日をどれだけ当てられるか」を測ります。
#
# - 比べる相手は**平年値**（その地点の、ほかの年の平均の日）。気温を使わない一番かんたんな当て方です
# - **気温の直線**：その種目がふつう起きる月と、その前の2か月の平均気温が、地点のふだんより何℃高いかで、日付をずらします
# - **機械学習**：その月までの6か月の気温（地点のふだんとの差）を全部使い、勾配ブースティングで当てます
#
# 当てる年は、学習に使いません。年を5つの組に分け、1組ずつ外して残りで学習し、外した組を当てます。
# 「誤差がどれだけ減ったか」（gain）が0なら気温は役に立っておらず、1に近いほどよく当たります。
# 結果はFabricの「実験」に、種目ごとに1回ずつ記録します。

# %%
from sklearn.ensemble import HistGradientBoostingRegressor
try:
    import mlflow
    mlflow.set_experiment("phenology_temperature")
    mlflow.autolog(disable=True)  # Fabricは学習を自動で記録するので止める。種目ごとに1回だけ、自分で記録する
except Exception as e:  # 手元でmlflowが無いときは記録しない
    mlflow = None
    print("mlflowが無いので、実験には記録しません")

pheno = load_table("phenology")
temp = load_table("monthly_temp")
wide = temp.pivot_table(index=["station", "year"], columns="month", values="tmean")
wide.columns = [f"t{m}" for m in wide.columns]
wide = wide.reset_index()

# %%
def prepare(code):
    u = pheno[(pheno.item == code) & pheno.rm.isin([8, 9])].copy()
    # 地点のいつもの日から60日以上ずれた記録（冬に鳴いた、など）は外す
    med = u.groupby("station").doy.transform("median")
    u = u[(u.doy - med).abs() <= 60]
    m = int(pd.to_datetime(u.date).dt.month.median())  # ふつう起きる月
    months = [(m - k - 1) % 12 + 1 for k in range(5, -1, -1)]  # その月までの6か月
    d = u.merge(wide, on=["station", "year"]).dropna(subset=[f"t{x}" for x in months])
    return d, m, months

def evaluate(code, folds=5):
    d, m, months = prepare(code)
    cols = [f"t{x}" for x in months]
    lin_cols = cols[-3:]
    grp = (d.year.rank(method="dense").astype(int) - 1) % folds
    pred = pd.DataFrame(index=d.index, columns=["clim", "lin", "ml"], dtype=float)
    for k in range(folds):
        tr, te = d[grp != k], d[grp == k]
        te = te[te.station.isin(tr.station)]
        clim = tr.groupby("station").doy.mean()
        base = tr.groupby("station")[cols].mean()
        xa_tr = tr[cols] - base.loc[tr.station].values
        xa_te = te[cols] - base.loc[te.station].values
        ya_tr = tr.doy - tr.station.map(clim)
        b = np.polyfit(xa_tr[lin_cols].mean(axis=1), ya_tr, 1)[0]
        ml = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_depth=3, random_state=0).fit(xa_tr, ya_tr)
        c = te.station.map(clim)
        pred.loc[te.index, "clim"] = c
        pred.loc[te.index, "lin"] = c + b * xa_te[lin_cols].mean(axis=1)
        pred.loc[te.index, "ml"] = c + ml.predict(xa_te)
    ok = pred.dropna().index
    err = {k: float((d.loc[ok, "doy"] - pred.loc[ok, k]).abs().mean()) for k in ["clim", "lin", "ml"]}
    return dict(item=code, item_name=d.item_name.iloc[0], kind=d.kind.iloc[0], month=m, n=len(ok),
                stations=d.station.nunique(), mae_clim=err["clim"], mae_lin=err["lin"], mae_ml=err["ml"],
                gain_lin=1 - err["lin"] / err["clim"], gain_ml=1 - err["ml"] / err["clim"])

# %%
rows = []
for code in sorted(pheno.item.unique()):
    r = evaluate(code)
    rows.append(r)
    if mlflow:
        with mlflow.start_run(run_name=f"{code:03d}_{r['item_name']}"):
            mlflow.log_params(dict(item=code, item_name=r["item_name"], kind=r["kind"], month=r["month"], folds=5))
            mlflow.log_metrics({k: r[k] for k in ["n", "mae_clim", "mae_lin", "mae_ml", "gain_lin", "gain_ml"]})
ev = pd.DataFrame(rows)
save_table(ev.round(4), "item_eval")
print(ev.groupby("kind")[["gain_lin", "gain_ml"]].median().round(3))
ev[ev.item.isin([4, 1, 18, 19, 20, 22])].round(2)
