# %% [markdown]
# ## 共通の準備
# どのノートブックも、最初にこのセルを実行します。置き場所の決まりと、テーブルの読み書きの道具をまとめています。
#
# - Fabricでは、ノートブックに付けたレイクハウスが`/lakehouse/default`に見えます。`Files`が置き場、`Tables`がテーブルです
# - 手元のパソコンで動かすときは、`local_lakehouse`フォルダを同じ形で使います

# %%
import os
from pathlib import Path
import numpy as np
import pandas as pd

ON_FABRIC = Path("/lakehouse/default/Files").exists()
if not ON_FABRIC:
    try:
        import notebookutils  # Fabricのノートブックにだけ入っている
        raise RuntimeError("レイクハウスが付いていません。左のエクスプローラーからレイクハウスを追加して、もう一度実行してください")
    except ImportError:
        pass  # 手元のパソコン
BASE = Path("/lakehouse/default") if ON_FABRIC else Path(os.environ.get("PHENO_BASE", "local_lakehouse"))
FILES, TABLES = BASE / "Files", BASE / "Tables"
RAW = FILES / "raw" / "jma"
pd.set_option("display.width", 250)

# 動物の種目（気象庁の種目番号）。2021年からは観測していない
ANIMAL = {17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 95, 97, 99, 102, 103, 106, 111, 112, 113, 114, 115, 116, 119}


def _onelake(name):
    import notebookutils
    ctx = notebookutils.runtime.context
    return f"abfss://{ctx['defaultLakehouseWorkspaceId']}@onelake.dfs.fabric.microsoft.com/{ctx['defaultLakehouseId']}/Tables/{name}"


def _onelake_opts():
    import notebookutils
    return {"bearer_token": notebookutils.credentials.getToken("storage"), "use_fabric_endpoint": "true"}


def save_table(df, name):
    """pandasの表を、レイクハウスのテーブルとして保存する（同じ名前があれば上書き）"""
    df = df.copy()
    if ON_FABRIC:
        import pyarrow as pa
        from deltalake import write_deltalake
        t = pa.Table.from_pandas(df, preserve_index=False)
        try:
            write_deltalake(str(TABLES / name), t, mode="overwrite", schema_mode="overwrite")
        except Exception as e:
            print(f"（/lakehouse/default で書けなかったので OneLake のパスで書きます：{type(e).__name__}）")
            write_deltalake(_onelake(name), t, mode="overwrite", schema_mode="overwrite", storage_options=_onelake_opts())
    else:
        TABLES.mkdir(parents=True, exist_ok=True)
        df.to_parquet(TABLES / f"{name}.parquet", index=False)
    print(f"テーブル{name}に{len(df):,}行を書きました")


def load_table(name):
    """レイクハウスのテーブルをpandasの表として読む"""
    if ON_FABRIC:
        from deltalake import DeltaTable
        try:
            return DeltaTable(str(TABLES / name)).to_pandas()
        except Exception:
            return DeltaTable(_onelake(name), storage_options=_onelake_opts()).to_pandas()
    return pd.read_parquet(TABLES / f"{name}.parquet")
