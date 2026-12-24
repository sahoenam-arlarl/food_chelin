"""모아 둔 업체에서 아직 소개하지 않은 곳을 찾는다. 사용법: python3 pick.py 부산 국밥 곰탕 해장국 (메뉴를 비우면 전체)"""
import json, sys
from pathlib import Path
import history

region, *words = sys.argv[1:]
past = history.rows()
ids, names = {r["id"] for r in past}, {history.norm(r["name"]) for r in past}
for s in json.loads(Path("pool", f"{region}.json").read_text(encoding="utf-8"))["shops"].values():
    urls = list(dict.fromkeys(p["url"] for p in s["photos"]))
    text = " ".join(filter(None, (s["name"], s["main"], s["menu"])))
    if len(urls) < 2 or s["id"] in ids or history.norm(s["name"]) in names or (words and not any(w in text for w in words)): continue
    print(s["id"], s["name"], "|", s["address"], "|", s["main"], "|", s["hours"], "|", s["closed"], "| 사진", len(urls))
