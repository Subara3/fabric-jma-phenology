# %% [markdown]
# # 04 レポート用の集計
# 02と03の結果を1つの表にまとめて、Power BIのレポートで使います。

# %%
ev = load_table("item_eval")
tr = load_table("item_trend")
s = ev.merge(tr.drop(columns=["item_name", "kind", "month"]), on="item")
s["season"] = np.where(s.spring, "春", "春以外")
save_table(s, "report_items")
s.groupby(["season", "kind"])[["gain_lin", "gain_ml", "trend10"]].median().round(3)
