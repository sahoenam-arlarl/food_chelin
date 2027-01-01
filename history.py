"""게시한 가게 기록(data/shops.csv). 한 번 게시한 가게는 지역과 시간대에 상관없이 다시 쓰지 않는다."""
import csv, json, re
from pathlib import Path

FILE = Path(__file__).with_name("data") / "shops.csv"
FIELDS = ["date", "region", "keyword", "id", "name", "address", "permalink"]
norm = lambda s: re.sub(r"[\s()·,.-]", "", s or "")

def rows(file=None):
    file = Path(file or FILE)
    if not file.exists(): return []
    with file.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))

def problems(d, past=None):
    """가게가 5곳이 아니거나, 카드 안에서 또는 예전 게시와 겹치면 이유를 돌려준다."""
    out, past = [], rows() if past is None else past
    ids, names = {r["id"] for r in past}, {norm(r["name"]) for r in past}
    if d.get("sample"): out.append("샘플 카드는 게시할 수 없습니다")
    if len(d["shops"]) != 5: out.append(f"가게는 5곳이어야 합니다 (현재 {len(d['shops'])}곳)")
    for s in d["shops"]:
        if not s.get("id"): out.append(f"{s['name']}: 관광공사 id가 없습니다")
        elif str(s["id"]) in ids or norm(s["name"]) in names: out.append(f"{s['name']}: 이미 소개한 가게입니다")
        ids.add(str(s.get("id"))); names.add(norm(s["name"]))
    return out

def record(folder, permalink):
    d, old = json.loads((folder / "data.json").read_text(encoding="utf-8")), rows()
    old += [{"date": folder.name[:10], "region": s.get("region") or d["region"], "keyword": d["keyword"], "id": s["id"], "name": s["name"], "address": s["address"], "permalink": permalink} for s in d["shops"]]
    FILE.parent.mkdir(exist_ok=True)
    with FILE.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(old)
