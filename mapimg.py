"""좌표 주변 지도를 오픈스트리트맵 타일로 만든다. '© OpenStreetMap' 표기는 render.py가 지도 위에 넣는다."""
import io, math, urllib.request
from PIL import Image, ImageDraw

def make(lat, lon, out, size=640, zoom=16):
    n = 2 ** zoom * 256
    cx = (lon + 180) / 360 * n
    cy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    x0, y0 = int(cx - size / 2), int(cy - size / 2)
    img = Image.new("RGB", (size, size))
    for tx in range(x0 // 256, (x0 + size - 1) // 256 + 1):
        for ty in range(y0 // 256, (y0 + size - 1) // 256 + 1):
            req = urllib.request.Request(f"https://tile.openstreetmap.org/{zoom}/{tx}/{ty}.png", headers={"User-Agent": "food-card-maker/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                img.paste(Image.open(io.BytesIO(r.read())).convert("RGB"), (tx * 256 - x0, ty * 256 - y0))
    d, c = ImageDraw.Draw(img), size // 2
    d.polygon([(c - 21, c - 38), (c + 21, c - 38), (c, c)], fill="#DD1201")
    d.ellipse((c - 27, c - 76, c + 27, c - 22), fill="#DD1201", outline="white", width=4)
    d.ellipse((c - 10, c - 59, c + 10, c - 39), fill="white")
    img.save(out, quality=92)
