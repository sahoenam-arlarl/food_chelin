"""tour/query.json의 조건으로 한국관광공사 음식점 정보를 찾아 tour/result.json에 쓴다. 인증키는 출력하지 않는다.
query.json 예: {"region": "부산", "keywords": ["국밥"], "ids": ["2869618"], "list": false}"""
import http.client, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

KEY = urllib.parse.unquote(os.environ.get("TOUR_API_KEY", "").strip())  # 인코딩/디코딩 키 모두 허용
REGION = {"부산": "26", "경기": "41", "서울": "11"}

def call(op, **params):
    q = urllib.parse.urlencode({"serviceKey": KEY, "MobileOS": "ETC", "MobileApp": "card", "_type": "json", "numOfRows": 1000, "pageNo": 1, **params})
    for attempt in range(10):  # 서버가 연결을 자주 끊어서 간격을 늘리며 다시 시도한다
        try:
            with urllib.request.urlopen(f"https://apis.data.go.kr/B551011/KorService2/{op}?{q}", timeout=10) as r:
                text = r.read().decode("utf-8")
            break
        except urllib.error.HTTPError as ex:
            if ex.code < 500 or attempt == 9: sys.exit(f"{op}: HTTP {ex.code} {ex.read().decode(errors='replace')[:300].replace(KEY, '***')}")
        except (OSError, http.client.HTTPException) as ex:
            print(f"{op}: {attempt + 1}번째 {type(ex).__name__} {getattr(ex, 'reason', '')}", flush=True)
            if attempt == 9: sys.exit(f"{op}: 연결 실패 {type(ex).__name__}")
        time.sleep(min(2 ** attempt, 5))
    time.sleep(0.1)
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
    print(f"후보 {len(ids)}곳", flush=True)
    out = {"query": q, "shops": [detail(c) for c in list(dict.fromkeys(ids))[:q.get("limit", 20)]]}
    if q.get("list"): out["list"] = [[x["contentid"], x["title"], x["addr1"]] for x in call("areaBasedList2", contentTypeId=39, lDongRegnCd=region)]
    Path("tour/result.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"음식점 {len(out['shops'])}곳, 목록 {len(out.get('list', []))}곳")

if __name__ == "__main__":
    main()
