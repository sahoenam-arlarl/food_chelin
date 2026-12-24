"""토큰 점검용. 읽기만 하고 아무것도 발행하지 않는다."""
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone

from ig import FB, TOKEN, USERNAME, ApiError, call, find_account

KST = timezone(timedelta(hours=9))


def day(ts):
    return datetime.fromtimestamp(ts, KST).strftime("%Y-%m-%d") if ts else "없음"


base, uid = find_account()
if base == FB:
    try:
        info = call(FB, "debug_token?input_token=" + urllib.parse.quote(TOKEN, safe=""))["data"]
        print("토큰 만료일:", day(info.get("expires_at")))
        print("데이터 접근 만료일:", day(info.get("data_access_expires_at")))
        if "instagram_content_publish" not in info.get("scopes", []):
            sys.exit(f"발행 권한(instagram_content_publish)이 없습니다. 현재 권한: {info.get('scopes')}")
    except ApiError as e:
        print("토큰 만료일을 확인하지 못했습니다:", e)
else:
    print("토큰 만료일: 이 방식의 토큰은 만든 날부터 60일입니다.")
try:
    print("발행 한도:", call(base, f"{uid}/content_publishing_limit"))
except ApiError as e:
    sys.exit(f"@{USERNAME} 계정은 찾았지만 발행 권한을 확인하지 못했습니다.\n{e}")
print(f"성공: @{USERNAME} 에 연결되었습니다.")
