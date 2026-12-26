"""발행 결과를 텔레그램으로 알린다. 토큰은 출력하지 않는다. 알림이 실패해도 발행 결과에는 영향을 주지 않는다.
사용법: python3 notify.py result <publish 단계 결과> | python3 notify.py test | python3 notify.py draft"""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

NAME = "[푸드슐랭]"
RESULT = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "published.jsonl"

def messages(outcome, run_url):
    out = []
    if RESULT.exists():
        for line in RESULT.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            out.append(f"{NAME} 발행 완료\n{r['topic']}\n{r['permalink'] or '게시물 주소는 확인하지 못했습니다.'}")
    if outcome != "success": out.append(f"{NAME} 발행 실패\n원인 확인: {run_url}")
    return out

def send(text, photos=(), video=None):
    token, chat = (os.environ.get(k, "").strip() for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"))
    missing = [k for k, v in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat)) if not v]
    if missing:
        print("비어 있는 시크릿:", ", ".join(missing))
        return False
    if video: method, params = "sendVideo", {"video": video, "caption": text, "supports_streaming": "true"}  # 주소로 보낼 때 20MB까지
    elif len(photos) > 1:
        method, params = "sendMediaGroup", {"media": json.dumps([{"type": "photo", "media": u, **({"caption": text} if not i else {})} for i, u in enumerate(photos[:10])])}
    elif photos: method, params = "sendPhoto", {"photo": photos[0], "caption": text}
    else: method, params = "sendMessage", {"text": text}
    data = urllib.parse.urlencode({"chat_id": chat, **params}).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/{method}", data=data, timeout=60) as r:
            ok = json.load(r).get("ok", False)
    except urllib.error.HTTPError as ex:
        print(f"텔레그램 전송 실패: HTTP {ex.code}", ex.read().decode(errors="replace")[:200].replace(token, "***"))
        return False
    except Exception as ex:
        print("텔레그램 전송 실패:", type(ex).__name__)
        return False
    print("텔레그램 전송 완료" if ok else "텔레그램 전송 실패")
    return ok

if __name__ == "__main__":
    if sys.argv[1] == "test": sys.exit(0 if send(f"{NAME} 테스트 알림입니다. 앞으로 발행 결과를 여기로 보내드려요.") else 1)
    if sys.argv[1] == "draft":
        folder = Path(Path("drafts/latest.txt").read_text(encoding="utf-8").strip())
        raw = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ['GITHUB_SHA']}"
        urls = [f"{raw}/{p.as_posix()}" for p in sorted(folder.glob("*.jpg"))]
        clip = next((f"{raw}/{p.as_posix()}" for p in sorted(folder.glob("*.mp4"))), None)
        sys.exit(0 if send(f"{NAME} 시안\n" + (folder / "note.txt").read_text(encoding="utf-8").strip(), urls, clip) else 1)
    for m in messages(sys.argv[2], os.environ.get("RUN_URL", "")): send(m)
