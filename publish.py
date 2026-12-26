"""posts/<오늘>-<지역>/ 의 카드를 정해진 시각에 캐러셀로 발행한다. posted.json이 있으면 건너뛴다."""
import json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import history
import notify
from ig import ApiError, call, find_account

KST = timezone(timedelta(hours=9))
SLOTS = {"jeju": (7, 0), "busan": (9, 0), "gyeonggi": (11, 30), "seoul": (17, 0), "gangwon": (19, 0)}
EARLY, LATE = timedelta(minutes=60), timedelta(hours=2)  # 이 범위를 벗어난 지역은 발행하지 않는다

def caption_problems(text):
    tags = re.findall(r"#\w+", text)
    out = [] if len(set(tags)) == len(tags) == 5 else [f"해시태그는 서로 다른 5개여야 합니다 (현재 {len(tags)}개)"]
    return out if "팔로우" in text else out + ["팔로우 안내가 없습니다"]

def wait(base, container):
    for _ in range(30):
        status = call(base, f"{container}?fields=status_code")["status_code"]
        if status == "FINISHED": return
        if status in ("ERROR", "EXPIRED"): sys.exit(f"이미지 처리 실패: {container} {status}")
        time.sleep(10)
    sys.exit(f"이미지 처리 시간 초과: {container}")

def due(now):
    for region, (h, m) in SLOTS.items():
        folder, at = Path("posts") / f"{now:%Y-%m-%d}-{region}", now.replace(hour=h, minute=m, second=0, microsecond=0)
        if not (folder / "caption.txt").exists(): continue
        if (folder / "posted.json").exists(): print(f"{folder}: 이미 발행했습니다.")
        elif not at - EARLY <= now <= at + LATE: print(f"{folder}: 발행 시간대가 아닙니다.")
        else: yield folder, at

def publish(folder, at, base, uid, raw):
    images = sorted(folder.glob("card-[0-9]*.jpg"), key=lambda p: int(p.stem.split("-")[1]))
    if bad := history.problems(json.loads((folder / "data.json").read_text(encoding="utf-8"))): sys.exit("\n".join(bad))
    if not 2 <= len(images) <= 10: sys.exit(f"{folder}: 이미지는 2~10장이어야 합니다 (현재 {len(images)}장)")
    caption = (folder / "caption.txt").read_text(encoding="utf-8").strip()
    if bad := caption_problems(caption): sys.exit("\n".join(bad))
    children = [call(base, f"{uid}/media", image_url=f"{raw}/{p.as_posix()}", is_carousel_item="true")["id"] for p in images]
    for c in children: wait(base, c)
    parent = call(base, f"{uid}/media", media_type="CAROUSEL", children=",".join(children), caption=caption)["id"]
    wait(base, parent)
    time.sleep(max(0, (at - datetime.now(KST)).total_seconds()))  # 준비를 마친 뒤 정시까지 기다린다
    posted = {"id": call(base, f"{uid}/media_publish", creation_id=parent)["id"]}
    done = folder / "posted.json"
    done.write_text(json.dumps(posted))  # 중복 발행을 막기 위해 가장 먼저 기록한다
    try:
        posted["permalink"] = call(base, f"{posted['id']}?fields=permalink")["permalink"]
        done.write_text(json.dumps(posted))
    except (ApiError, KeyError) as e: print("게시물 주소 확인 실패:", e)
    history.record(folder, posted.get("permalink", ""))
    try:
        d = json.loads((folder / "data.json").read_text(encoding="utf-8"))
        with notify.RESULT.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"topic": f"{d.get('place') or d['region']} {d['keyword']} {len(d['shops'])}곳", "permalink": posted.get("permalink", "")}, ensure_ascii=False) + "\n")
    except Exception as ex: print("알림 준비 실패:", type(ex).__name__)
    print("발행 완료:", folder, posted)

def main():
    jobs = list(due(datetime.now(KST)))
    if not jobs: return print("지금 발행할 카드가 없습니다.")
    base, uid = find_account()
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    raw = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{sha}"
    try:
        for folder, at in jobs: publish(folder, at, base, uid, raw)
    except ApiError as e: sys.exit(str(e))

if __name__ == "__main__":
    main()
