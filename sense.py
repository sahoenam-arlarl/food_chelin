"""실시간 인기 검색어에서 음식 검색어를 찾아 JSON으로 출력한다.
음식이 없으면 food=[] 이다. 이때는 '검색어'라고 표기하지 않는다."""
import json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FOODS = sorted(Path(__file__).with_name("foods.txt").read_text(encoding="utf-8").split(), key=len, reverse=True)
SHORT = {"굴", "회", "방어", "갈비", "장어", "순대", "딸기", "문어"}  # 다른 뜻과 섞이기 쉬워 단어가 정확히 맞을 때만 인정

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
        return r.read().decode("utf-8")

def daum():
    t = get("https://www.daum.net/")
    m = re.search(r'"updatedAt":"([^"]+)","keywords":', t)
    if not m: raise ValueError("다음 실시간 트렌드 영역을 찾지 못함")
    rows, _ = json.JSONDecoder().raw_decode(t, m.end())
    return m[1], [(r["displayRank"], r["keyword"]) for r in rows]

def signal():
    d = json.loads(get("https://api.signal.bz/news/realtime"))
    return d["now"], [(r["rank"], r["keyword"]) for r in d["top10"]]

def google():
    items = ET.fromstring(get("https://trends.google.com/trending/rss?geo=KR")).iter("item")
    return None, [(i, x.findtext("title")) for i, x in enumerate(items, 1)]

def match(keyword):
    words = keyword.split()
    return next((f for f in FOODS if (f in words if f in SHORT else f in keyword)), None)

def run(item):
    name, fn = item
    try:
        at, rows = fn()
        return {"source": name, "updated": at, "rows": rows}
    except Exception as ex:
        return {"source": name, "error": f"{type(ex).__name__}: {ex}", "rows": []}

if __name__ == "__main__":
    with ThreadPoolExecutor() as p:
        res = list(p.map(run, (("다음", daum), ("시그널", signal), ("구글 트렌드", google))))
    food = [{"food": f, "keyword": k, "rank": r, "source": s["source"]} for s in res for r, k in s["rows"] if (f := match(k))]
    print(json.dumps({"food": food, "sources": res}, ensure_ascii=False, indent=1))
    sys.exit(0 if any(s["rows"] for s in res) else 1)
