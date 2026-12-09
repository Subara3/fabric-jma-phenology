# セットアップ：ワークスペース jma_phenology とレイクハウス jma_lh を作り、このリポジトリのノートブック00〜04を取り込む。
# 使い方：Fabricのどこかのノートブック（Python）のセルで、次の1行を実行する
#   import requests; exec(requests.get("https://raw.githubusercontent.com/Subara3/fabric-jma-phenology/main/tools/setup_in_fabric.py").text)
# 容量は、このノートブックがあるワークスペースと同じものを使う。取り込んだあと00〜04を順に動かす（RUN=False で動かさない、ONLY=["03"] でその番号だけ）
import requests, json, time, base64, urllib.parse
API = "https://api.fabric.microsoft.com/v1"
REPO = "https://raw.githubusercontent.com/Subara3/fabric-jma-phenology/main/notebooks/"
NAMES = ["00_データを取ってくる", "01_縦長の表にする", "02_気温で当たるか", "03_記録の変わり方", "04_レポート用の集計"]
WS_NAME, LH_NAME = globals().get("WS_NAME", "jma_phenology"), "jma_lh"
RUN = globals().get("RUN", True)
ONLY = globals().get("ONLY", None)  # 例 ["03", "04"]：その番号だけ動かす
H = {"Authorization": "Bearer " + notebookutils.credentials.getToken("pbi"), "Content-Type": "application/json"}


def lro(r):
    """長い処理（202）の終わりを待って、結果を返す"""
    if r.status_code in (200, 201):
        return r.json() if r.text else {}
    if r.status_code != 202:
        raise RuntimeError(f"{r.status_code} {r.text[:400]}")
    loc = r.headers["Location"]
    while True:
        time.sleep(int(r.headers.get("Retry-After", 3)))
        r = requests.get(loc, headers=H)
        st = r.json().get("status")
        if st == "Succeeded":
            res = requests.get(loc + "/result", headers=H)
            return res.json() if res.status_code == 200 and res.text else {}
        if st in ("Failed", "Cancelled"):
            raise RuntimeError(r.text[:400])


here = notebookutils.runtime.context["currentWorkspaceId"]
cap = requests.get(f"{API}/workspaces/{here}", headers=H).json()["capacityId"]
wss = [w for w in requests.get(f"{API}/workspaces", headers=H).json()["value"] if w["displayName"] == WS_NAME]
WS = wss[0]["id"] if wss else requests.post(f"{API}/workspaces", headers=H, json={"displayName": WS_NAME, "capacityId": cap}).json()["id"]
print("ワークスペース", WS_NAME)

items = requests.get(f"{API}/workspaces/{WS}/items", headers=H).json()["value"]
lh = [i for i in items if i["type"] == "Lakehouse" and i["displayName"] == LH_NAME]
LH = lh[0]["id"] if lh else lro(requests.post(f"{API}/workspaces/{WS}/lakehouses", headers=H, json={"displayName": LH_NAME}))["id"]
print("レイクハウス", LH_NAME)

have = {i["displayName"]: i["id"] for i in items if i["type"] == "Notebook"}
meta = {"language": "python", "language_group": "jupyter_python"}
ids = {}
for n in NAMES:
    nb = requests.get(REPO + urllib.parse.quote(n) + ".ipynb").json()
    nb["metadata"] = {"kernel_info": {"name": "jupyter", "jupyter_kernel_name": "python3.11"},
                      "kernelspec": {"name": "jupyter", "display_name": "Jupyter", "language": "Jupyter"},
                      "language_info": {"name": "python"}, "microsoft": dict(meta),
                      "dependencies": {"lakehouse": {"default_lakehouse": LH, "default_lakehouse_name": LH_NAME,
                                                     "default_lakehouse_workspace_id": WS, "known_lakehouses": [{"id": LH}]}}}
    for c in nb["cells"]:
        c.setdefault("metadata", {})["microsoft"] = dict(meta)
    d = {"format": "ipynb", "parts": [{"path": "notebook-content.ipynb", "payloadType": "InlineBase64",
                                        "payload": base64.b64encode(json.dumps(nb, ensure_ascii=False).encode()).decode()}]}
    if n in have:
        lro(requests.post(f"{API}/workspaces/{WS}/items/{have[n]}/updateDefinition", headers=H, json={"definition": d}))
        ids[n] = have[n]
    else:
        ids[n] = lro(requests.post(f"{API}/workspaces/{WS}/items", headers=H,
                                   json={"displayName": n, "type": "Notebook", "definition": d}))["id"]
    print("ノートブック", n)

if RUN:
    for n in [x for x in NAMES if not ONLY or x[:2] in ONLY]:
        t = time.time()
        r = requests.post(f"{API}/workspaces/{WS}/items/{ids[n]}/jobs/instances?jobType=RunNotebook", headers=H)
        if r.status_code != 202:
            raise RuntimeError(f"{n}: {r.status_code} {r.text[:300]}")
        loc = r.headers["Location"]
        while True:
            time.sleep(15)
            st = requests.get(loc, headers=H).json()
            if st.get("status") in ("Completed", "Failed", "Cancelled", "Deduped"):
                break
        print(f"実行 {n}: {st['status']}（{time.time() - t:.0f}秒）")
        if st["status"] != "Completed":
            print(st.get("failureReason"))
            break
