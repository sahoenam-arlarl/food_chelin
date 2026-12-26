"""사용법: python3 render.py data.json 출력폴더  -> 1080x1350 JPEG 카드"""
import html, io, json, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

import history
import mapimg

HERE = Path(__file__).resolve().parent
HANDLE = "@food_chelin"
BRAND = f"<span class=brand><img src='{(HERE/'brand'/'logo.png').as_uri()}'>{HANDLE}</span>"
THEME = {"부산": ("#0B4F6C", "#F4C95D"), "경기": ("#2F5D3A", "#F6B65A"), "서울": ("#7A1F2B", "#F3C27A"), "강원": ("#2E3A6E", "#F5C26B"), "제주": ("#B84A0C", "#FFE08A")}
place = lambda d: d.get("place") or d["region"]  # 강원편은 "강원 속초"처럼 시·군까지 적는다
WHEN = {"강원": "목·금 저녁 강원 · 매일 부산·경기·서울", "제주": "토·일 아침 제주 · 매일 부산·경기·서울"}
e = lambda s: html.escape(str(s))
br = lambda s: e(s).replace("\n", "<br>")

def css(bg, ac):
    faces = "".join(f"@font-face{{font-family:P;font-weight:{w};src:url('{(HERE/'fonts'/f'Pretendard-{n}.otf').as_uri()}')}}"
                    for n, w in (("Medium", 500), ("Bold", 700), ("Black", 900)))
    return faces + f"""*{{box-sizing:border-box;margin:0}}:root{{--b:{bg};--a:{ac}}}
body{{width:1080px;height:1350px;font-family:P;word-break:keep-all;overflow:hidden;font-weight:500;color:#1d1d1b}}
main{{width:1080px;height:1350px;padding:84px;display:flex;flex-direction:column;position:relative}}
.dark{{background:var(--b);color:#fff}}.light{{background:#FBF6EC}}
.top{{display:flex;justify-content:space-between;align-items:center;font-size:34px;font-weight:700;margin-top:-24px}}
.brand{{display:flex;align-items:center;gap:20px;font-size:38px}}.brand img{{height:124px}}
h1{{font-size:128px;line-height:1.14;font-weight:900;letter-spacing:-4px;margin-top:28px}}
h2{{font-size:92px;line-height:1.2;font-weight:900;letter-spacing:-3px}}
.foot{{margin-top:auto;font-size:34px}}
.name{{font-size:52px;font-weight:700;color:var(--b);margin:60px 0 24px}}.desc{{font-size:44px;line-height:1.5;margin-top:44px}}
dl{{margin-top:auto;border-top:4px solid var(--b);padding-top:36px;display:grid;grid-template-columns:130px 1fr;gap:22px;font-size:38px;line-height:1.4}}
dt{{font-weight:700;color:var(--b)}}ol{{list-style:none;padding:0;margin-top:28px}}li{{font-size:48px;font-weight:700;padding:22px 0;border-bottom:2px solid #ffffff44}}
li span{{display:block;font-size:34px;font-weight:500;opacity:.8;margin-top:8px}}.hero{{position:absolute;left:0;top:190px;width:1080px;height:720px;display:grid;place-items:center;font-size:40px;background:#00000033}}.hero img{{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}}
.pill{{position:absolute;left:60px;top:938px;background:var(--a);color:#1d1d1b;font-size:38px;font-weight:900;padding:10px 26px;border-radius:40px}}.credit2{{position:absolute;right:60px;top:950px;font-size:24px;opacity:.8}}
.cover h1{{position:absolute;left:56px;top:1020px;margin:0;line-height:1.02;letter-spacing:-7px;height:320px;display:flex;flex-direction:column;justify-content:center;white-space:nowrap}}.hot{{color:var(--a)}}
.shop{{padding-bottom:0}}.photo{{position:absolute;left:0;top:200px;width:1080px;height:362px;display:grid;grid-template-columns:1fr 1fr;gap:8px}}figure{{position:relative;height:362px;background:#EFE7D6;display:grid;place-items:center;font-size:40px;color:#7a705c;overflow:hidden}}
.photo img{{width:100%;height:100%;object-fit:contain;position:absolute;inset:0}}.credit{{position:absolute;right:60px;top:574px;font-size:24px;color:#6b6250}}small{{position:absolute;right:0;bottom:0;background:#000000a6;color:#fff;font-size:24px;padding:6px 14px}}
.info{{position:absolute;left:60px;right:60px;top:650px;height:620px;display:grid;grid-template-columns:1fr 440px;gap:40px}}.info .name{{margin:0 0 22px;font-size:52px}}
.point{{font-size:50px;font-weight:900;line-height:1.3;letter-spacing:-1px}}.addr{{font-size:32px;line-height:1.55;margin-top:32px}}
.map{{position:relative;height:620px;border-radius:20px;overflow:hidden}}.map img{{width:100%;height:100%;object-fit:cover}}.map small{{font-size:19px;padding:4px 10px}}.many li{{font-size:34px;padding:12px 0}}.many li span{{display:inline;font-size:26px;margin-left:16px}}
.follow{{margin:30px 0 28px;background:var(--a);color:#1d1d1b;border-radius:24px;padding:32px 36px;font-size:32px}}.follow b{{display:block;font-size:46px;font-weight:900;letter-spacing:-1px;margin-bottom:8px}}.src{{margin-top:auto;font-size:30px;line-height:1.6;opacity:.85}}"""

def pages(d, base, maps):
    tag = "샘플" if d.get("sample") else d["date"]
    c = d.get("cover") or next((s["food"] for s in d["shops"] if s.get("food")), None)
    hero = f"<img src='{(base / c['file']).resolve().as_uri()}'>" if c else "음식 사진 자리"
    # 사진을 자르지 않고 가로를 꽉 채운다. 4:3 사진이면 그만큼 제목 자리를 줄인다.
    tall = 720
    if c:
        w, h = Image.open(base / c["file"]).size
        tall = max(720, min(810, round(1080 * h / w)))
    low = tall - 720
    size = min(148 - low // 3, int(980 / max(len(h.replace(" ", "")) + h.count(" ") * 0.3 for h in d["headline"])))
    lines = "".join(f"<span class={'hot' if i else 'cool'}>{e(h)}</span>" for i, h in enumerate(d["headline"]))
    yield "dark cover", f"<div class=top>{BRAND}<span>{e(place(d))} · {e(tag)}</span></div><div class=hero style='height:{tall}px'>{hero}</div><p class=pill style='top:{938 + low * 9 // 10}px'>{e(place(d))} {e(d['keyword'])} 맛집 {len(d['shops'])}곳</p><p class=credit2 style='top:{950 + low * 9 // 10}px'>{e(d.get('label', '오늘의 검색어'))} | 사진: {e(c['credit']) if c else ''}</p><h1 style='font-size:{size}px;top:{1020 + low}px;height:{320 - low}px'>{lines}</h1>"
    for i, s in enumerate(d["shops"], 1):
        photo = "".join(f"<figure><img src='{(base / s[k]['file']).resolve().as_uri()}'></figure>" if s.get(k)
                        else f"<figure>{label} 사진 자리</figure>" for k, label in (("store", "가게"), ("food", "음식")))
        credit = "왼쪽 가게 · 오른쪽 음식 | 사진: " + ", ".join(dict.fromkeys(e(s[k]["credit"]) for k in ("store", "food") if s.get(k)))
        yield "light shop", f"<div class=top>{BRAND}<span>{e(place(d))} {e(d['keyword'])} · {i}/{len(d['shops'])}</span></div><div class=photo>{photo}</div><p class=credit>{credit}</p><div class=info><div><p class=name>{e(s['name'])}</p><p class=point>{br(s['point'])}</p><p class=addr>{e(s['address']).replace('-', '&#8288;-&#8288;')}<br>{br(s['hours'])}</p></div><div class=map><img src='{(maps / f'{i}.jpg').as_uri()}'><small>© OpenStreetMap</small></div></div>"
    li = "".join(f"<li>{e(s['name'])}<span>{e(s['area'])}</span></li>" for s in d["shops"])
    yield "dark", f"<div class=top>{BRAND}<span>{e(place(d))} · {e(tag)}</span></div><h2 style='margin-top:44px;font-size:76px'>저장해 두고<br>골라 가세요</h2><ol class={'many' if len(d['shops']) > 3 else 'few'}>{li}</ol><div class=follow><b>팔로우하고 매일 맛집 소식 받으세요</b><span>{HANDLE} · {WHEN.get(d['region'], '아침 부산 · 점심 경기 · 저녁 서울')}</span></div><p class=src>출처: {'<br>'.join(map(e, d['sources']))}<br>영업시간은 바뀔 수 있으니 방문 전에 확인하세요.</p>"

def main(src, out):
    d = json.loads(Path(src).read_text(encoding="utf-8")); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    if not d.get("sample") and (bad := history.problems(d)):
        sys.exit("\n".join(bad))
    missing = [s["name"] for s in d["shops"] if not (s.get("store") and s.get("food") and s.get("lat") and s.get("lon"))]
    for s in d["shops"]:
        for k in ("store", "food"):
            if s.get(k) and s[k].get("license") not in ("Type1", "Type3", "Provided"): sys.exit(f"{s['name']}: {k} 사진의 이용 유형이 확인되지 않았습니다")
    if missing and not d.get("sample"):
        sys.exit(f"사진이나 좌표가 없어 만들지 않습니다: {missing}")
    style = css(*THEME[d["region"]])
    with tempfile.TemporaryDirectory() as t:
        for i, s in enumerate(d["shops"], 1):
            mapimg.make(s["lat"], s["lon"], Path(t, f"{i}.jpg"))
        def shot(item):
            n, (cls, body) = item
            h, p = Path(t, f"{n}.html"), Path(t, f"{n}.png")
            h.write_text(f"<!DOCTYPE html><html lang=ko><meta charset=utf-8><style>{style}</style><body><main class='{cls}'>{body}</main></body></html>", encoding="utf-8")
            subprocess.run(["google-chrome", "--headless=new", f"--user-data-dir={t}/profile-{n}", "--no-sandbox", "--hide-scrollbars", "--allow-file-access-from-files",
                            "--window-size=1080,1500", f"--screenshot={p}", h.as_uri()], check=True, capture_output=True, timeout=60)
            Image.open(p).convert("RGB").crop((0, 0, 1080, 1350)).save(out / f"card-{n}.jpg", quality=92)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(shot, enumerate(pages(d, Path(src).parent, Path(t)), 1)))

if __name__ == "__main__":
    main(*sys.argv[1:3])
