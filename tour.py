"""한국관광공사에서 사진 있는 음식점을 지역별로 모아 pool/<지역>.json에 쌓는다. 인증키는 출력하지 않는다.
서버가 자주 응답하지 않아 여러 번 나눠 실행하고, 끊겨도 그때까지 받은 것은 저장한다."""
import http.client, json, os, sys, time, urllib.parse
from collections import Counter
from pathlib import Path

import history

KEY = urllib.parse.unquote(os.environ.get("TOUR_API_KEY", "").strip())  # 인코딩/디코딩 키 모두 허용
REGION = {"부산": "26", "경기": "41", "서울": "11", "강원": "51", "제주": "50"}

city = lambda address: (address.split() + ["", ""])[1]

CONN = None
PLENTY = 150  # 안 쓴 업체가 이만큼 있는 지역은 더 받지 않는다(관광공사 요청 한도 절약)
ENOUGH = 30  # 지역마다 아직 안 쓴 업체가 이만큼 있으면 한 번 끊긴 것은 실패로 보지 않는다(약 10일치)

class Unreachable(Exception):
    """관광공사 서버가 응답하지 않거나 요청 한도를 넘음. 다음 실행에서 이어 받으면 된다."""

def call(op, **params):
    """연결을 자주 새로 열면 서버가 막아서, 연결 하나를 계속 쓰고 요청 사이를 띄운다."""
    global CONN
    q = urllib.parse.urlencode({"serviceKey": KEY, "MobileOS": "ETC", "MobileApp": "card", "_type": "json", "numOfRows": 1000, "pageNo": 1, **params})
    for attempt in range(3):
        try:
            CONN = CONN or http.client.HTTPSConnection("apis.data.go.kr", timeout=12)
            CONN.request("GET", f"/B551011/KorService2/{op}?{q}")
            r = CONN.getresponse()
            text = r.read().decode("utf-8", "replace")
            if r.status < 500: break
            why = f"HTTP {r.status}"
        except (OSError, http.client.HTTPException) as ex:
            why = type(ex).__name__
            CONN.close()
            CONN = None
        print(f"{op}: {attempt + 1}번째 시도 실패 ({why})", flush=True)
        time.sleep(4)
    else:
        raise Unreachable(f"{op}: 연결하지 못했습니다")
    if r.status == 429: raise Unreachable(f"{op}: 요청 한도 초과")
    if r.status != 200: sys.exit(f"{op}: HTTP {r.status} {text[:300].replace(KEY, '***')}")
    time.sleep(1)
    try:
        items = json.loads(text)["response"]["body"]["items"]
    except (ValueError, KeyError, TypeError):
        sys.exit(f"{op}: {text[:300].replace(KEY, '***')}")
    return items["item"] if items else []

PER_RUN = int(os.environ.get("PER_RUN", "25"))

def detail(x):
    cid = x["contentid"]
    i = (call("detailIntro2", contentId=cid, contentTypeId=39) or [{}])[0]
    pics = [{"menu": yn == "N", "url": p["originimgurl"], "license": p.get("cpyrhtDivCd")} for yn in "NY" for p in call("detailImage2", contentId=cid, imageYN=yn)]
    if x.get("firstimage"): pics.append({"menu": None, "url": x["firstimage"], "license": x.get("cpyrhtDivCd")})
    return {"id": cid, "name": x["title"], "address": x["addr1"], "lat": float(x["mapy"]), "lon": float(x["mapx"]), "modified": x["modifiedtime"],
            "hours": i.get("opentimefood"), "closed": i.get("restdatefood"), "main": i.get("firstmenu"), "menu": i.get("treatmenu"), "photos": pics}

def fill(name, code):
    path = Path("pool") / f"{name}.json"
    pool = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"listed": 0, "list": [], "shops": {}}
    try:
        if time.time() - pool["listed"] > 7 * 86400:
            keep = ("contentid", "title", "addr1", "mapx", "mapy", "modifiedtime", "firstimage", "cpyrhtDivCd")
            pool["list"] = [{k: x.get(k) for k in keep} for x in call("areaBasedList2", contentTypeId=39, lDongRegnCd=code, arrange="Q") if x.get("firstimage")]
            pool["listed"] = int(time.time())
        todo = [x for x in pool["list"] if (pool["shops"].get(x["contentid"]) or {}).get("modified") != x["modifiedtime"]]
        if name == "강원":  # 시·군을 돌아가며 소개하므로 시·군마다 고르게 모은다
            have = Counter(city(s["address"]) for s in pool["shops"].values())
            rank = {}
            for x in todo: rank[x["contentid"]] = have[city(x["addr1"])]; have[city(x["addr1"])] += 1
            todo.sort(key=lambda x: rank[x["contentid"]])
        per = PER_RUN if len(pool["shops"]) >= 100 else PER_RUN * 2  # 새로 추가한 지역은 더 빨리 채운다
        for x in todo[:per]: pool["shops"][x["contentid"]] = detail(x)
    finally:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(pool, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{name}: 목록 {len(pool['list'])}곳, 상세 {len(pool['shops'])}곳", flush=True)

def unused(name):
    """발행에 쓸 수 있는(사진 2장 이상, 게시한 적 없는) 업체 수"""
    path = Path("pool") / f"{name}.json"
    if not path.exists(): return 0
    used = {r["id"] for r in history.rows()}
    return sum(1 for s in json.loads(path.read_text(encoding="utf-8"))["shops"].values() if s["id"] not in used and len({p["url"] for p in s["photos"]}) > 1)

def main():
    if not KEY: sys.exit("TOUR_API_KEY 시크릿이 비어 있습니다.")
    count = lambda n: len(json.loads(p.read_text(encoding="utf-8"))["shops"]) if (p := Path("pool") / f"{n}.json").exists() else 0
    try:
        for name in sorted(REGION, key=count):  # 적게 모인 지역부터
            if unused(name) < PLENTY: fill(name, REGION[name])
            else: print(f"{name}: 업체가 충분해 건너뜁니다", flush=True)
    except Unreachable as ex:
        left = {n: unused(n) for n in REGION}
        print(f"{ex}. 남은 업체: {left}", flush=True)
        if min(left.values()) < ENOUGH: sys.exit("남은 업체가 부족한데 관광공사에서 새로 받지 못했습니다")

if __name__ == "__main__":
    main()
