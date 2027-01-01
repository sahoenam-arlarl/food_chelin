"""reel/<날짜-지역> 브랜치에 담긴 reels/<날짜-지역>/reel.mp4를 릴스로 발행한다. 지역 정시 10분 뒤에 올린다.
발행하면 posts/<날짜-지역>/(data.json, reel.json)과 가게 기록 data/shops.csv를 main에 남긴다.
main의 posts/<날짜-지역>/reel.json이 있으면 이미 발행한 것이라 건너뛴다. 토큰은 출력하지 않는다."""
import json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import history
import notify
from ig import FB, TOKEN, ApiError, call, find_account
from publish import KST, SLOTS, caption_problems, wait

AFTER, EARLY, LATE = timedelta(minutes=10), timedelta(minutes=75), timedelta(hours=3)

def prepare(base, uid, video, caption, raw):
    """올리고 처리가 끝날 때까지 기다린다. 아직 게시 전이라 여러 번 시도해도 중복되지 않는다. 마지막엔 공개 주소로 넘긴다."""
    for n in range(4):
        try:
            box = upload(base, uid, video, caption, raw, direct=n < 3)
            wait(base, box)
            return box
        except (ApiError, OSError, SystemExit) as e:
            if n == 3: raise ApiError(str(e)) from None
            print(f"영상 준비 {n + 1}번째 실패, 다시 시도합니다: {e}", flush=True)
            time.sleep(20 * (n + 1))

def upload(base, uid, video, caption, raw, direct=True):
    """파일을 직접 올린다. 이 방식을 쓸 수 없는 토큰이면 공개 주소로 넘긴다."""
    args = {"media_type": "REELS", "caption": caption, "share_to_feed": "true", "thumb_offset": 1500}
    if base == FB and direct:
        box = call(base, f"{uid}/media", upload_type="resumable", **args)
        size = video.stat().st_size
        req = urllib.request.Request(f"https://rupload.facebook.com/ig-api-upload/{FB.rsplit('/', 1)[1]}/{box['id']}", data=video.read_bytes(),
                                     headers={"Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(size), "Content-Type": "application/octet-stream"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r: ok = json.load(r).get("success")
        except urllib.error.HTTPError as e:
            raise ApiError(f"영상 업로드: {e.code} {e.read().decode(errors='replace').replace(TOKEN, '***')[:500]}") from None
        if not ok: raise ApiError("영상 업로드가 끝나지 않았습니다")
        return box["id"]
    return call(base, f"{uid}/media", video_url=f"{raw}/{video.as_posix()}", **args)["id"]

def save(slug, posted, d):
    """중복 발행을 막기 위해 발행 직후 main에 기록한다."""
    sh = lambda *a: subprocess.run(["git", *a], check=True)
    sh("config", "user.name", "github-actions"); sh("config", "user.email", "github-actions@users.noreply.github.com")
    for n in range(5):
        sh("fetch", "-q", "origin", "main"); sh("checkout", "-q", "-B", "record", "FETCH_HEAD")
        folder = Path("posts") / slug
        folder.mkdir(parents=True, exist_ok=True); (folder / "reel.json").write_text(json.dumps(posted))
        (folder / "data.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        history.record(folder, posted.get("permalink", ""))
        sh("add", str(folder), "data/shops.csv"); sh("commit", "-qm", f"Record published reel {slug}")
        if subprocess.run(["git", "push", "-q", "origin", "HEAD:main"]).returncode == 0: return
        time.sleep(3 + 3 * n)
    sys.exit("발행은 됐지만 기록을 저장하지 못했습니다. 다시 실행하지 마세요.")

def main(slug):
    folder = Path("reels") / slug
    video, caption = folder / "reel.mp4", (folder / "caption.txt").read_text(encoding="utf-8").strip()
    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    if subprocess.run(["git", "cat-file", "-e", f"FETCH_HEAD:posts/{slug}/reel.json"], capture_output=True).returncode == 0:
        return print("이미 발행한 영상입니다.")
    if bad := caption_problems(caption): sys.exit("\n".join(bad))
    d = json.loads((folder / "data.json").read_text(encoding="utf-8"))
    with tempfile.NamedTemporaryFile(suffix=".csv") as f:  # 브랜치가 아니라 최신 main의 기록과 겹치는지 본다
        f.write(subprocess.check_output(["git", "show", "FETCH_HEAD:data/shops.csv"])); f.flush()
        if bad := history.problems(d, history.rows(f.name)): sys.exit("\n".join(bad))
    h, m = SLOTS[slug[11:]]
    at = datetime.strptime(slug[:10], "%Y-%m-%d").replace(hour=h, minute=m, tzinfo=KST) + AFTER
    now = datetime.now(KST)
    if not (folder / "late_ok").exists() and not at - EARLY <= now <= at + LATE: sys.exit(f"{slug}: 발행 시간대가 아닙니다.")
    base, uid = find_account()
    raw = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ['GITHUB_SHA']}"
    try:
        box = prepare(base, uid, video, caption, raw)
        print("영상 준비 완료", flush=True)
        time.sleep(max(0, (at - datetime.now(KST)).total_seconds()))
        posted = {"id": call(base, f"{uid}/media_publish", creation_id=box)["id"]}
    except ApiError as e: sys.exit(str(e))
    try: posted["permalink"] = call(base, f"{posted['id']}?fields=permalink")["permalink"]
    except (ApiError, KeyError) as e: print("게시물 주소 확인 실패:", e)
    with notify.RESULT.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"topic": f"[릴스] {d.get('place') or d['region']} {d['keyword']} {len(d['shops'])}곳", "permalink": posted.get("permalink", "")}, ensure_ascii=False) + "\n")
    print("발행 완료:", slug, posted, flush=True)
    save(slug, posted, d)

if __name__ == "__main__":
    main(sys.argv[1])
