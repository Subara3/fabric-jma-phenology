"""ノートブックの中身を、手元のパソコンで順に動かして確かめる。local_lakehouse/ をレイクハウスの代わりに使う。
使い方: python -P tools/run_local.py [番号 ...]"""
import os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
os.environ["PHENO_BASE"] = str(HERE / "local_lakehouse")
common = (HERE / "src" / "_common.py").read_text(encoding="utf-8")
only = sys.argv[1:]
for f in sorted((HERE / "src").glob("[0-9]*.py")):
    if only and f.name[:2] not in only:
        continue
    print(f"\n==================== {f.stem} ====================", flush=True)
    t = time.time()
    ns = {"__name__": "__main__"}
    exec(compile(common + "\n" + f.read_text(encoding="utf-8"), str(f), "exec"), ns)
    print(f"（{time.time() - t:.0f} 秒）")
