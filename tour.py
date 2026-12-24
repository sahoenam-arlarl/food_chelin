"""tour/query.json의 조건으로 한국관광공사 음식점 정보를 찾아 tour/result.json에 쓴다. 인증키는 출력하지 않는다.
query.json 예: {"region": "부산", "keywords": ["국밥"], "ids": ["2869618"], "list": false}"""
import http.client, json, os, sys, time, urllib.parse
from pathlib import Path

import history

KEY = urllib.parse.unquote(os.environ.get("TOUR_API_KEY", "").strip())  # 인코딩/디코딩 키 모두 허용
REGION = {"부산": "26", "경기": "41", "서울": "11"}

CONN = None

def call(op, **params):
    """연결을 자주 새로 열면 서버가 막아서, 연결 하나를 계속 쓰고 요청 사이를 띄운다."""
    global CONN
    q = urllib.parse.urlencode({"serviceKey": KEY, "MobileOS": "ETC", "MobileApp": "card", "_type": "json", "numOfRows": 1000, "pageNo": 1, **params})
    for attempt in range(8):
        try:
            CONN = CONN or http.client.HTTPSConnection("apis.data.go.kr", timeout=15)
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
        time.sleep(15)
    else:
        sys.exit(f"{op}: 연결하지 못했습니다")
    if r.status != 200: sys.exit(f"{op}: HTTP {r.status} {text[:300].replace(KEY, '***')}")
    time.sleep(1)
    try:
        items = json.loads(text)["response"]["body"]["items"]
    except (ValueError, KeyError, TypeError):
        sys.exit(f"{op}: {text[:300].replace(KEY, '***')}")
    return items["item"] if items else []

def detail(cid):
    c, i = (call(op, contentId=cid, **p) for op, p in (("detailCommon2", {}), ("detailIntro2", {"contentTypeId": 39})))
    c, i = (c or [{}])[0], (i or [{}])[0]
    pics = [{"menu": yn == "N", "url": p["originimgurl"], "license": p.get("cpyrhtDivCd")} for yn in "NY" for p in call("detailImage2", contentId=cid, imageYN=yn)]
    if c.get("firstimage"): pics.append({"menu": None, "url": c["firstimage"], "license": c.get("cpyrhtDivCd")})
    return {"id": cid, "name": c.get("title"), "address": c.get("addr1"), "lat": c.get("mapy"), "lon": c.get("mapx"), "modified": c.get("modifiedtime"),
            "hours": i.get("opentimefood"), "closed": i.get("restdatefood"), "main": i.get("firstmenu"), "menu": i.get("treatmenu"), "photos": pics}

def main():
    if not KEY: sys.exit("TOUR_API_KEY 시크릿이 비어 있습니다.")
    q = json.loads(Path("tour/query.json").read_text(encoding="utf-8")); region = REGION[q["region"]]
    ids = list(q.get("ids", []))
    for k in q.get("keywords", []):
        ids += [x["contentid"] for x in call("searchKeyword2", keyword=k, contentTypeId=39, lDongRegnCd=region)]
    used = {r["id"] for r in history.rows()}
    ids = [i for i in ids if i not in used]  # 이미 소개한 가게는 뺀다
    print(f"후보 {len(ids)}곳", flush=True)
    out = {"query": q, "shops": [detail(c) for c in list(dict.fromkeys(ids))[:q.get("limit", 20)]]}
    if q.get("list"):  # 사진이 있는 가게만
        out["list"] = [[x["contentid"], x["title"], x["addr1"], x["cpyrhtDivCd"]] for x in call("areaBasedList2", contentTypeId=39, lDongRegnCd=region) if x.get("firstimage") and x["contentid"] not in used]
    print(f"음식점 {len(out['shops'])}곳, 목록 {len(out.get('list', []))}곳")

if __name__ == "__main__":
    main()
