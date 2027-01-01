// 세로 영상(1080x1920, 가게 5곳이면 42초). 사용법: node reel.mjs <폴더> <out.mp4> [--stills 초,초,...]
// <폴더>/data.json의 가게마다 reel: {photos: 사진 5장, menu, reviews: 후기 요약 2개, review_source}와 map-<id>.jpg가 있어야 한다.
// 후기 항목은 문자열이거나, 후기가 아닌 소개를 쓸 때 {text, label}이다. 가게 만들기는 reel_make.py를 쓴다.
// 관광공사 제3유형 사진은 자르거나 글자를 얹지 않는다. 사진이 통째로 회전 벨트처럼 지나간다.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require(path.join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "playwright"));
const HERE = path.dirname(fileURLToPath(import.meta.url));
const [dir, out, flag, list] = process.argv.slice(2);
const FPS = 30;
const THEME = { "서울·경기": ["#7A1F2B", "#F3C27A"], 부산: ["#0B4F6C", "#F4C95D"], 경기: ["#2F5D3A", "#F6B65A"], 서울: ["#7A1F2B", "#F3C27A"], 강원: ["#2E3A6E", "#F5C26B"], 제주: ["#B84A0C", "#FFE08A"] };
const d = JSON.parse(readFileSync(path.join(dir, "data.json"), "utf8"));
const n = d.shops.length;
if (n < 3) throw new Error("영상은 가게 3곳부터 만들 수 있습니다");
// 가게마다 7초: 이름 2초, 후기 1.5초씩 2개, 주소 2초. 앞 표지 2초, 끝 안내 5초
const D = 7, B = [0, 1, 2, 3.5, 5], END = 2 + D * n, LEN = END + 5;
const uri = (...p) => pathToFileURL(path.resolve(...p)).href;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const lines = (s) => esc(s).split("\n").map((l) => `<span class=ln><i>${l}</i></span>`).join("");
const [bg, ac] = THEME[d.region];
const place = d.place || d.region;

// 벨트: 빠르게 지나가는 3장 → 첫 가게 → … → 마지막에 첫 사진으로 돌아와 반복 재생이 이어진다
const P = d.shops.map((s) => s.reel.photos);
const belt = [P[n - 1][0], P[1][0], P[2][0], ...P.flat(), P[1][0], P[2][0], P[0][0]];
const stops = [[0, 0], [0.95, 3]]; // [도착 시각, 사진 번호]
P.forEach((_, k) => B.forEach((b, j) => (k || j) && stops.push([2 + D * k + b, 3 + 5 * k + j])));
[0, 1.5, 3].forEach((b, j) => stops.push([END + b, 3 + 5 * n + j]));

const fit = (s, max, w) => Math.min(max, Math.floor(w / [...s].reduce((a, c) => a + (c === " " ? 0.25 : /[\x20-\x7e]/.test(c) ? 0.58 : 0.87), 0)));
const hours = (s) => s.hours.split("\n").slice(0, 2).join(" · ");
const headSize = Math.min(...d.headline.map((h) => fit(h, 170, 960)));
const face = [["Medium", 500], ["Bold", 700], ["Black", 900]].map(([n, w]) => `@font-face{font-family:P;font-weight:${w};src:url('${uri(HERE, "fonts", `Pretendard-${n}.otf`)}')}`).join("");
const html = `<!DOCTYPE html><html lang=ko><meta charset=utf-8><style>${face}
*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;background:${bg};color:#fff;font-family:P;font-weight:500;word-break:keep-all}
body>*{position:absolute}i{font-style:normal;display:block;will-change:transform}
.top{left:60px;right:60px;top:150px;height:124px;display:flex;align-items:center;justify-content:space-between;font-size:38px;font-weight:700}
.top div{display:flex;align-items:center;gap:20px}.top img{height:124px}
#belt{left:0;top:310px;height:690px}#belt img{position:absolute;top:0;width:1000px;height:680px;object-fit:contain}
.sc{left:60px;width:960px;top:1040px;visibility:hidden}.ln{display:block;overflow:hidden;padding:.06em 0 .1em;margin-bottom:-.1em;white-space:nowrap}
.tag{font-size:42px;font-weight:700;color:${ac}}h1{font-weight:900;line-height:1.12;letter-spacing:-.045em}h1 .ln+.ln{color:${ac}}
.nm{left:60px;top:1040px;transform-origin:0 0;font-weight:900;line-height:1.2;letter-spacing:-.04em;color:${ac};white-space:nowrap;visibility:hidden}
.big{font-size:96px;font-weight:900;line-height:1.2;letter-spacing:-.045em}.menu{font-size:50px;font-weight:700;line-height:1.35}.menu .ln{white-space:normal}
.ad{font-size:42px;line-height:1.4;font-weight:700}
.map{left:0;width:1080px;height:900px;top:0;overflow:hidden;visibility:hidden;background:#eee}.map img{position:absolute;width:1260px;left:-90px;top:-410px}
.map small{position:absolute;left:0;top:0;background:#000000a6;color:#fff;font-size:24px;padding:6px 14px}
.end li{list-style:none;font-size:40px;font-weight:700;line-height:1.4}.fol{font-size:50px;font-weight:900;color:${ac}}
#cr{right:60px;top:1010px;font-size:26px;opacity:.9}
</style><body>
<div id=belt>${belt.map((f, i) => `<img src="${uri(dir, f)}" style="left:${i * 1024}px">`).join("")}</div>
<div class=top><div><img src="${uri(HERE, "brand/logo.png")}">@food_chelin</div><span id=no></span></div>
<p id=cr>사진: 한국관광공사</p>
<div class="sc" data-in=-1 data-out=2><p class=tag style="margin:14px 0 6px">${esc(place)} ${esc(d.keyword)} 맛집 TOP ${n}</p><h1 style="font-size:${headSize}px">${lines(d.headline.join("\n"))}</h1></div>
${d.shops.map((s, k) => { const t = 2 + D * k, z = fit(s.name, 170, 960); return `
<div class=nm data-t=${t} data-z=${z} style="font-size:${z}px"><span class=ln><i>${esc(s.name)}</i></span></div>
<div class="sc menu" data-in=${t + 0.15} data-out=${t + 2} style="top:${1040 + z * 1.36 + 14}px">${lines(s.area)}${lines(s.reel.menu)}</div>
${s.reel.reviews.map((r, j) => `<div class=sc data-in=${t + B[2 + j]} data-out=${t + B[3 + j]} style="top:1168px"><p class=tag style="color:#fff;font-weight:700;font-size:38px;margin-bottom:10px">${esc(r.label || `방문 후기 요약 · 출처 ${s.reel.review_source}`)}</p><div class=big>${lines(r.text || r)}</div></div>`).join("")}
<div class="sc ad" data-in=${t + B[4]} data-out=${t + D} style="top:1150px">${lines(s.address)}<div style="font-size:${fit(hours(s), 42, 960)}px">${lines(hours(s))}</div></div>
<div class=map data-t=${t}><img src="${uri(dir, `map-${s.id}.jpg`)}"><small>지도 © OpenStreetMap</small></div>`; }).join("")}
<div class="sc end" data-in=${END} data-out=99><div class=big style="font-size:84px">${lines("저장해 두고\n골라 가세요")}</div><ul style="padding:0;margin:20px 0 16px">${d.shops.map((s) => `<li><span class=ln><i>${esc(s.name)} · ${esc(s.area)}</i></span></li>`).join("")}</ul><div class=fol>${lines("@food_chelin 팔로우")}</div></div>
<script>
const S=${JSON.stringify(stops)},$=q=>[...document.querySelectorAll(q)],cl=x=>Math.max(0,Math.min(1,x));
const out=x=>1-Math.pow(1-cl(x),4),io=x=>{x=cl(x);return x<.5?8*x**4:1-Math.pow(-2*x+2,4)/2};
const cards=$(".sc").map(e=>({e,a:+e.dataset.in,b:+e.dataset.out,l:[...e.querySelectorAll(".ln i")],g:[...e.querySelectorAll(".tag")]}));
window.seek=t=>{
  let p=0,last=0;
  if(t<.95)p=3*out(t/.95);else for(let i=1;i<S.length;i++){const[a,n]=S[i];if(t>=a-.18){p=i==1?n:S[i-1][1]+(n-S[i-1][1])*io((t-a+.18)/.42);last=a}}
  // 멈춘 동안에도 사진 전체가 보이는 범위에서 천천히 흐른다
  const nx=(S.find(s=>s[0]>last+.01)||[${LEN}])[0],drift=t<.95?0:36*cl((t-last)/(nx-last));
  let prev=0;const idx=S.findIndex(s=>s[0]==last);if(idx>1)prev=36*(1-io((t-last+.18)/.42));
  document.getElementById("belt").style.transform="translateX("+(58-p*1024-(idx>1&&t-last<.24?Math.max(prev,0)+drift:drift))+"px)";
  const k=Math.floor((t-2)/${D});document.getElementById("no").textContent=t<2||k>=${n}?${JSON.stringify(`${place} · ${d.date}`)}:${JSON.stringify(d.shops.map((s) => s.region || place))}[k]+" "+(k+1)+"/${n}";
  for(const c of cards){const on=t>=c.a&&t<c.b;c.e.style.visibility=on?"visible":"hidden";if(!on)continue;
    c.g.forEach(g=>g.style.opacity=cl((t-c.a)/.15));
    c.l.forEach((l,i)=>l.style.transform="translateY("+110*(1-out((t-c.a-.06*i)/.45))+"%)")}
  for(const n of $(".nm")){const a=+n.dataset.t,z=+n.dataset.z,on=t>=a&&t<a+${D};n.style.visibility=on?"visible":"hidden";
    n.querySelector("i").style.transform="translateY("+110*(1-out((t-a)/.45))+"%)";
    n.style.transform="scale("+(1+(64/z-1)*io((t-a-1.7)/.4))+")"}
  for(const m of $(".map")){const a=+m.dataset.t,on=t>=a&&t<a+${D};m.style.visibility=on?"visible":"hidden";
    const up=io((t-a-${B[4] - 0.15})/.45);m.style.transform="translateY("+(1920-300*out((t-a)/.5)-320*up)+"px)"}
};seek(0)</script></body></html>`;

const tmp = mkdtempSync(path.join(tmpdir(), "reel-"));
const page0 = path.join(tmp, "reel.html");
writeFileSync(page0, html);
const browser = await chromium.launch({ args: ["--allow-file-access-from-files"] });
const open = async () => {
  const p = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto(pathToFileURL(page0).href);
  await p.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map((i) => i.decode())); });
  return p;
};
const shot = async (p, t) => { await p.evaluate((x) => window.seek(x), t); return p.screenshot({ type: "jpeg", quality: 94 }); };
try {
  if (flag === "--stills") {
    mkdirSync(out, { recursive: true });
    const p = await open();
    for (const t of list.split(",")) writeFileSync(path.join(out, `t${t}.jpg`), await shot(p, +t));
  } else {
    const wav = path.join(tmp, "a.wav");
    execFileSync("python3", [path.join(HERE, "reel_music.py"), wav, JSON.stringify(stops.map((s) => s[0])), String(LEN)]);
    const N = FPS * LEN, W = 4, pages = await Promise.all(Array.from({ length: W }, open));
    await Promise.all(pages.map(async (p, w) => { for (let i = w; i < N; i += W) writeFileSync(path.join(tmp, `${String(i).padStart(4, "0")}.jpg`), await shot(p, i / FPS)); }));
    execFileSync("ffmpeg", ["-y", "-v", "error", "-framerate", String(FPS), "-i", path.join(tmp, "%04d.jpg"), "-i", wav, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
      "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M", "-g", "60", "-flags", "+cgop", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
      "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", String(LEN), "-movflags", "+faststart", out], { stdio: "inherit" });
  }
} finally { await browser.close(); rmSync(tmp, { recursive: true, force: true }); }
