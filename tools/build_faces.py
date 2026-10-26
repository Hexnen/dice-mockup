"""Render per-face mockup textures from data/polygons.json.

Each <die>f<n>.webp is a full cell with the die's face polygon drawn as a black outline
(at the EXACT [0,1] coords from polygons.json) plus the face number; transparent
elsewhere. Used as DSN labels so the outline lands on the real face — if it doesn't hug
the bright red bevel edge in Foundry, adjust the polygon in tools/fit/ and re-bake.

    python tools/build_faces.py            # rebuild every die from polygons.json
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MOD = Path(__file__).resolve().parents[1]
TEX = MOD / "textures"
DATA = MOD / "data" / "polygons.json"
FONT_CANDIDATES = ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
PAD = 0           # polygons are full-cell [0,1]; no inset so the outline = the sampled edge
LINE = (15, 15, 18, 255)
NUM = (60, 60, 70, 160)
D4_FALLBACK = [[2, 4, 3], [1, 3, 4], [2, 1, 4], [1, 2, 3]]


def font(sz):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def _in_poly(x, y, poly):
    inside, n, j = False, len(poly), len(poly) - 1
    for i in range(n):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def _edge_dist(x, y, poly):
    best = 1e9
    for i in range(len(poly)):
        ax, ay = poly[i]; bx, by = poly[(i + 1) % len(poly)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
        best = min(best, math.hypot(x - (ax + t * dx), y - (ay + t * dy)))
    return best


def incenter(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    best, bc = -1, (sum(xs) / len(xs), sum(ys) / len(ys))
    for _ in range(3):
        step = (x1 - x0) / 28 or 1
        gx = x0
        while gx <= x1:
            gy = y0
            while gy <= y1:
                if _in_poly(gx, gy, poly):
                    d = _edge_dist(gx, gy, poly)
                    if d > best:
                        best, bc = d, (gx, gy)
                gy += step
            gx += step
        x0, x1, y0, y1 = bc[0] - step * 2, bc[0] + step * 2, bc[1] - step * 2, bc[1] + step * 2
    return bc


def draw_face(die, spec, idx, cell):
    img = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(120)
    if spec.get("shape") == "coin" or spec.get("polygon") is None:
        r = spec.get("radius", 0.48) * cell
        c = cell / 2
        d.ellipse([c - r, c - r, c + r, c + r], outline=LINE, width=5)
        nums = spec.get("numbers") or [str(i + 1) for i in range(spec["faces"])]
        d.text((c, c), nums[idx], font=f, fill=NUM, anchor="mm")
        return img
    pts = [(x * cell, y * cell) for x, y in spec["polygon"]]
    d.polygon(pts, outline=LINE, width=5)
    if spec.get("shape") == "d4":
        triple = (spec.get("triplets") or D4_FALLBACK)[idx]
        cx = sum(p[0] for p in pts) / 3; cy = sum(p[1] for p in pts) / 3
        tf = font(64)
        for (vx, vy), t in zip(pts, triple):
            dx, dy = vx - cx, vy - cy
            ax, ay = cx + dx * 0.52, cy + dy * 0.52
            tmp = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
            ImageDraw.Draw(tmp).text((60, 60), str(t), font=tf, fill=NUM, anchor="mm")
            tmp = tmp.rotate(-math.degrees(math.atan2(dx, -dy)), expand=True, resample=Image.BICUBIC)
            img.alpha_composite(tmp, (int(ax - tmp.width / 2), int(ay - tmp.height / 2)))
    else:
        nums = spec.get("numbers") or [str(i + 1) for i in range(spec["faces"])]
        cx, cy = incenter(spec["polygon"])
        d.text((cx * cell, cy * cell), nums[idx], font=f, fill=NUM, anchor="mm")
    return img


def main():
    cfg = json.loads(DATA.read_text(encoding="utf-8"))
    cell = cfg.get("cell", 400)
    TEX.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (cell, cell), (0, 0, 0, 0)).save(TEX / "blank.webp", "WEBP", lossless=True)
    for die, spec in cfg["dice"].items():
        for i in range(spec["faces"]):
            draw_face(die, spec, i, cell).save(TEX / f"{die}f{i + 1}.webp", "WEBP", lossless=True)
        print(f"{die}: baked {spec['faces']} faces")


if __name__ == "__main__":
    main()
