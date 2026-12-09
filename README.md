# 気象庁の生物季節観測を Microsoft Fabric で調べる

気象庁は2021年に、ウグイスの初鳴きやツバメの初見など、動物の季節の観測をすべてやめました。
このリポジトリは、1953〜2020年の観測記録と各地の気温を Microsoft Fabric に取り込み、次の2つを確かめるノートブックです。

- 観測日は、その年の気温でどれくらい当てられるか（植物と動物で比べる）
- 観測日と、記録できた地点の割合は、年を追ってどう変わったか

## ノートブック

| 番号 | やること | 作るテーブル |
|---|---|---|
| 00 | 気象庁のホームページから、生物季節観測の累年値と、地点ごとの月平均気温を取ってくる | ― |
| 01 | 横長のファイルを、1件の記録が1行の表にする | `phenology`、`monthly_temp`、`stations` |
| 02 | 種目ごとに、平年値・気温の直線・機械学習で観測日を当てて比べる。結果はFabricの実験（`phenology_temperature`）に記録する | `item_eval` |
| 03 | 10年あたりの変化、記録できた地点の割合、「付近」で観測した割合を出す | `item_trend`、`yearly_anomaly`、`station_animals` |
| 04 | Power BIのレポート用に1つの表にまとめる | `report_items` |

## 動かし方

### Fabric
1. ワークスペースにレイクハウスを作る
2. `notebooks/` の .ipynb をインポートして、言語をPythonにし、レイクハウスを付ける
3. 00から04までを順に実行する（00は気象庁のページを1秒に1つずつ取るので、3分ほどかかります）

### 手元のパソコン
```
pip install pandas pyarrow lxml scikit-learn
python -P tools/run_local.py
```
`local_lakehouse/` をレイクハウスの代わりに使います。mlflowが入っていなければ、実験への記録は飛ばします。

`src/` の .py を直したら、`python -P tools/build_ipynb.py` で `notebooks/` の .ipynb を作り直します。

## 出典
- 気象庁ホームページ「生物季節観測累年値ファイル」（https://www.data.jma.go.jp/sakura/data/download_ruinenchi.html）を加工して作成
- 気象庁ホームページ「過去の気象データ検索」の各月の平均気温（https://www.data.jma.go.jp/stats/etrn/）を加工して作成
