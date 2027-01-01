"""data.json의 가게 5곳으로 세로 영상을 만든다. 사용법: python3 reel_make.py <data.json이 있는 폴더> <spec.json> <작업 폴더> [--stills]
spec.json: {"<관광공사 id>": {"photos": [pool 사진 번호 5개], "menu": "...", "reviews": ["두 줄\\n요약", ...2개], "review_source": "폴레"}}
사진 번호는 sheet.py의 <id>-<번호>.jpg와 같다. --stills면 확인용 화면(<작업 폴더>/stills)만, 없으면 <작업 폴더>/reel.mp4를 만든다."""
import json, subprocess, sys, time, urllib.request
from pathlib import Path

import history
import mapimg

HERE = Path(__file__).resolve().parent
stills_at = lambda n: ",".join(map(str, [1.5] + [2 + 7 * k + t for k in range(n) for t in (0.9, 1.6, 3, 4.5, 6)] + [5 + 7 * n]))

def fetch(url, path):
    if path.exists(): return
    for n in range(4):  # 사진 서버가 가끔 연결을 끊는다
        try:
            path.write_bytes(urllib.request.urlopen(urllib.request.Request(url.replace("http://", "https://"), headers={"User-Agent": "food-card-maker/1.0"}), timeout=15).read())
            return
        except OSError:
            if n == 3: raise
            time.sleep(1 + n)

def main(post, spec, work, stills=False):
    d, spec, work = json.loads((Path(post) / "data.json").read_text(encoding="utf-8")), json.loads(Path(spec).read_text(encoding="utf-8")), Path(work)
    if bad := history.problems(d): sys.exit("\n".join(bad))
    pool = {}  # 서울·경기처럼 지역을 섞으면 가게마다 region을 적는다
    for region in {s.get("region") or d["region"] for s in d["shops"]}: pool |= json.loads((HERE / "pool" / f"{region}.json").read_text(encoding="utf-8"))["shops"]
    work.mkdir(parents=True, exist_ok=True)
    for s in d["shops"]:
        r, name = spec[s["id"]], s["name"]
        pics = list({p["url"]: p for p in pool[s["id"]]["photos"]}.values())
        n = r["photos"]
        if len(n) != 5 or any(a == b for a, b in zip(n, n[1:])): sys.exit(f"{name}: 사진은 5장이고 같은 사진이 연달아 나오면 안 됩니다")
        if len(r["reviews"]) != 2: sys.exit(f"{name}: 후기 요약은 2개여야 합니다")
        for x in r["reviews"]:
            text = x["text"] if isinstance(x, dict) else x
            if isinstance(x, dict) and not x.get("label") or not isinstance(x, dict) and not r.get("review_source"): sys.exit(f"{name}: 후기 출처가 없습니다")
            if len(text.split("\n")) != 2 or max(map(len, text.split("\n"))) > 12: sys.exit(f"{name}: 후기는 두 줄, 한 줄 12자까지입니다: {text!r}")
        for i in set(n):
            if pics[i]["license"] not in ("Type1", "Type3"): sys.exit(f"{name}: {i}번 사진의 이용 유형이 확인되지 않았습니다")
            fetch(pics[i]["url"], work / f"{s['id']}-{i}.jpg")
        s["reel"] = {**r, "photos": [f"{s['id']}-{i}.jpg" for i in n]}
        if not (m := work / f"map-{s['id']}.jpg").exists(): mapimg.make(s["lat"], s["lon"], m, size=900)
    (work / "data.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run(["node", HERE / "reel.mjs", work, *([work / "stills", "--stills", stills_at(len(d["shops"]))] if stills else [work / "reel.mp4"])], check=True)

if __name__ == "__main__":
    main(*sys.argv[1:4], stills="--stills" in sys.argv)
