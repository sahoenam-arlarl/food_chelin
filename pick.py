"""모아 둔 업체에서 아직 소개하지 않은 곳을 찾는다.
사용법: python3 pick.py 부산 국밥 곰탕 해장국 (메뉴를 비우면 전체)
        python3 pick.py 강원 --cities            시·군별 남은 업체 수와 마지막 게시일
        python3 pick.py 강원 --city 속초 [메뉴...]  한 시·군만"""
import json, sys
from collections import Counter
from pathlib import Path
import history

region, *words = sys.argv[1:]
city = ""
if "--city" in words:
    i = words.index("--city")
    city = words[i + 1]
    del words[i:i + 2]
cities = "--cities" in words
if cities: words.remove("--cities")
of = lambda address: (address.split() + ["", ""])[1]
past = history.rows()
ids, names = {r["id"] for r in past}, {history.norm(r["name"]) for r in past}
left = Counter()
for s in json.loads(Path("pool", f"{region}.json").read_text(encoding="utf-8"))["shops"].values():
    urls = list(dict.fromkeys(p["url"] for p in s["photos"]))
    text = " ".join(filter(None, (s["name"], s["main"], s["menu"])))
    if len(urls) < 2 or s["id"] in ids or history.norm(s["name"]) in names or (words and not any(w in text for w in words)): continue
    if city and not of(s["address"]).startswith(city): continue
    left[of(s["address"])] += 1
    if not cities: print(s["id"], s["name"], "|", s["address"], "|", s["main"], "|", s["hours"], "|", s["closed"], "| 사진", len(urls))
if cities:
    last = {}
    for r in past:
        if r["region"] == region: last[of(r["address"])] = max(r["date"], last.get(of(r["address"]), ""))
    for c, n in sorted(left.items(), key=lambda x: (last.get(x[0], ""), -x[1])): print(c, f"{n}곳", "마지막 게시", last.get(c, "없음"))
