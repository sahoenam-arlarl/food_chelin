"""한국관광공사에서 사진 있는 음식점을 지역별로 모아 pool/<지역>.json에 쌓는다. 인증키는 출력하지 않는다.
서버가 자주 응답하지 않아 여러 번 나눠 실행하고, 끊겨도 그때까지 받은 것은 저장한다."""
import http.client, json, os, sys, time, urllib.parse
from pathlib import Path

KEY = urllib.parse.unquote(os.environ.get("TOUR_API_KEY", "").strip())  # 인코딩/디코딩 키 모두 허용
REGION = {"부산": "26", "경기": "41", "서울": "11"}

CONN = None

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
        sys.exit(f"{op}: 연결하지 못했습니다")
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
        for x in todo[:PER_RUN]: pool["shops"][x["contentid"]] = detail(x)
    finally:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(pool, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{name}: 목록 {len(pool['list'])}곳, 상세 {len(pool['shops'])}곳", flush=True)

def main():
    if not KEY: sys.exit("TOUR_API_KEY 시크릿이 비어 있습니다.")
    count = lambda n: len(json.loads(p.read_text(encoding="utf-8"))["shops"]) if (p := Path("pool") / f"{n}.json").exists() else 0
    for name in sorted(REGION, key=count): fill(name, REGION[name])  # 적게 모인 지역부터

if __name__ == "__main__":
    main()
