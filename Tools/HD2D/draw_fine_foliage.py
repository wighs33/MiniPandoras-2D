"""점 하나가 1.6cm(1/64칸)인 풀·나무(2026-12-27, 입체 땅 맵이 쓴다. 옛 맵의 풀·나무는 draw_lawn.py, draw_trees.py의 1/32칸 그림이다).

빛은 왼쪽 위 앞에서 온다. 잎은 한 장 한 장 겹쳐 그리고, 잎 덩어리 전체의 볼록함을 따라 밝기를 정한다.
줄기는 가지마다 둥근 부피를 재서 칠하고, 껍질은 가지를 따라 흐르는 골이다.

사용: python Tools/HD2D/draw_fine_foliage.py [그릴 폴더(없으면 게임 폴더)]
  Lawn/tufts_fine.png(24×16점 × 8×4), clumps_fine.png(40×28점 × 6×2)          FieldLawn이 옛 그림과 같은 칸 나눔으로 읽는다
  Trees/leaves_fine.png, needles_fine.png(잎 덩어리 8칸), <종류>_trunk.png, <종류>.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/PixelGen"))
import fine_tiles as ft  # noqa: E402

GRASS = ft.hexes("#1f3020", "#2a3f22", "#365026", "#44632b", "#557732", "#6a8c3a", "#829f47", "#9fb558", "#c0cc70")
LEAF = ft.hexes("#14211c", "#1e3222", "#2b4627", "#3c5d2c", "#517532", "#6b8f3b", "#8ba84a", "#aec05e", "#cfd77f")
NEEDLE = ft.hexes("#111d20", "#182b2a", "#213c31", "#2d5038", "#3e663e", "#557d46", "#739551", "#97ac63")
BARK = ft.hexes("#1f1719", "#30221f", "#453027", "#5d4231", "#77573d", "#91704d", "#ab8a62", "#c4a57b")
PINE_BARK = ft.hexes("#231719", "#39231f", "#533229", "#6f4533", "#8b5c42", "#a67856", "#bf9670")
MOSS = ft.MOSS
FLOWERS = [((240, 234, 214), (206, 190, 150)), ((232, 205, 96), (190, 140, 60)), ((198, 178, 226), (140, 118, 186)), ((240, 234, 214), (206, 190, 150))]
APPLE = ft.hexes("#5a1a22", "#8e2a2a", "#c04a36", "#e08a5a")
CLEAR = (0, 0, 0, 0)


class Canvas:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.pixels = np.zeros((height, width, 4), np.uint8)

    def put(self, x, y, colour):
        x, y = int(x), int(y)
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixels[y, x] = (*colour[:3], 255)

    def paste_into(self, sheet, left, top):
        here = self.pixels[..., 3] > 0
        sheet[top:top + self.height, left:left + self.width][here] = self.pixels[here]


def blade(canvas, x, y, height, lean, ramp, base, tip, wide=2):
    """밑동에서 휘어 오르는 풀잎. 끝으로 갈수록 밝고 가늘다."""
    previous = None
    for i in range(height):
        t = i / max(1, height - 1)
        px = round(x + lean * t * t)
        if previous is not None and abs(px - previous) > 1:
            px = previous + (1 if px > previous else -1)
        previous = px
        level = base + (tip - base) * t
        canvas.put(px, y - i, ramp[int(np.clip(round(level), 0, len(ramp) - 1))])
        if t < 0.55 and wide > 1:
            canvas.put(px + 1, y - i, ramp[int(np.clip(round(level) - 1, 0, len(ramp) - 1))])


# ── 풀 ─────────────────────────────────────────────────

def tufts():
    width, height, shapes = 24, 16, 8
    sheet = np.zeros((height * 4, width * shapes, 4), np.uint8)
    for shape in range(shapes):
        for row in range(4):
            rng = np.random.default_rng(300 + shape)
            canvas = Canvas(width, height)
            tone = (0, 1, 2, 1)[row]
            span = rng.uniform(8.5, 10.5)
            # 뒤 포기는 짙고 앞 포기는 밝다.
            for depth, count in ((0, 7), (1, 8)):
                for i in range(count):
                    share = (i + rng.uniform(0.1, 0.9)) / count * 2 - 1
                    tall = (13.5 - 5.5 * abs(share)) * rng.uniform(0.62, 1.0) * (1.0 if depth == 0 else 0.72)
                    blade(canvas, width / 2 + share * span * 0.8, height - 1, max(3, round(tall)), share * 4.5 + rng.uniform(-1.6, 1.6), GRASS,
                          0.6 + depth * 0.8 + tone * 0.7, 3.4 + depth * 1.0 + tone, 2)
            if row == 3:
                petal, heart = FLOWERS[shape % len(FLOWERS)]
                fx, fy = width // 2 + rng.integers(-4, 5), rng.integers(3, 7)
                for y in range(fy + 1, height - 2):
                    canvas.put(fx, y, GRASS[4])
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    canvas.put(fx + dx, fy + dy, petal)
                canvas.put(fx, fy, heart)
            canvas.paste_into(sheet, shape * width, row * height)
    return sheet


def clumps():
    width, height, shapes = 40, 28, 6
    sheet = np.zeros((height * 2, width * shapes, 4), np.uint8)
    for shape in range(shapes):
        for row in range(2):
            rng = np.random.default_rng(400 + shape)
            canvas = Canvas(width, height)
            for depth, count, scale in ((0, 9, 1.0), (1, 10, 0.86), (2, 8, 0.6)):
                for i in range(count):
                    share = (i + rng.uniform(0.1, 0.9)) / count * 2 - 1
                    tall = (26 - 9 * share * share) * scale * rng.uniform(0.72, 1.0)
                    blade(canvas, width / 2 + share * 7 + rng.uniform(-1, 1), height - 1, round(tall), share * 11 + rng.uniform(-2, 2), GRASS, 0.3 + depth * 0.7 + row * 0.6,
                          3.0 + depth * 1.1 + row * 0.9, 3 if depth else 2)
            if shape in (2, 5):                                     # 이삭
                for _ in range(3):
                    x, tall, lean = width / 2 + rng.uniform(-6, 6), rng.integers(21, 27), rng.uniform(-6, 6)
                    blade(canvas, x, height - 1, tall, lean, GRASS, 2, 5, 1)
                    for k in range(5):
                        canvas.put(round(x + lean) + (k % 2), height - tall + k, ft.STRAW[1 + k % 2])
            canvas.paste_into(sheet, shape * width, row * height)
    return sheet


# ── 잎 덩어리 ──────────────────────────────────────────

LIGHT = np.array((-0.42, 0.80, 0.43))


def bulge(x, y, blobs):
    """둥근 덩이 여럿의 앞면: 그 자리에서 가장 앞에 나온 덩이의 밝기(0~1)와 안쪽인 정도."""
    lit, inside = 0.0, -9.0
    front = -9.0
    for cx, cy, rx, ry, forward in blobs:
        dx, dy = (x - cx) / rx, (cy - y) / ry
        room = 1 - dx * dx - dy * dy
        inside = max(inside, room)
        if room > 0:
            z = math.sqrt(room) * min(rx, ry) + forward
            if z > front:
                front = z
                lit = max(0.0, dx * LIGHT[0] + dy * LIGHT[1] + math.sqrt(room) * LIGHT[2])
        elif front < 0 and room == inside:
            # 덩이 밖으로 비어져 나온 잎은 가장 가까운 테두리의 빛을 받는다.
            size = math.hypot(dx, dy)
            lit = max(0.0, (dx * LIGHT[0] + dy * LIGHT[1]) / size) * 0.95
    return lit, inside


def leaf(canvas, x, y, angle, length, wide, tone, ramp):
    """잎 한 장: 뾰족한 타원. 위쪽 반이 밝고 밑 테두리가 짙다."""
    ca, sa = math.cos(angle), math.sin(angle)
    reach = int(length) + 2
    for oy in range(-reach, reach + 1):
        for ox in range(-reach, reach + 1):
            u, v = (ox * ca + oy * sa) / (length / 2), (-ox * sa + oy * ca) / (wide / 2)
            edge = 1 - abs(u) ** 1.6
            if abs(u) <= 1 and abs(v) <= edge:
                upper = oy < -0.3 or (abs(oy) < 0.6 and ox < 0)
                level = tone + (1 if upper else 0) - (1 if v * (1 if ca >= 0 else -1) > edge - 0.55 else 0)
                canvas.put(x + ox, y + oy, ramp[int(np.clip(level, 0, len(ramp) - 1))])


def leaf_clump(rng, big, apples=0):
    width, height = 96, 88
    canvas = Canvas(width, height)
    size = rng.uniform(27, 31) if big else rng.uniform(18, 21)
    cx, cy = width / 2, height / 2 + 3
    blobs = [(cx, cy, size, size * 0.8, 0)]
    for i in range(6 if big else 4):
        a = math.pi * (0.06 + 0.88 * (i + rng.uniform(0.2, 0.8)) / (6 if big else 4))
        r = size * rng.uniform(0.42, 0.56)
        blobs.append((cx + math.cos(a) * size * 0.68, cy - math.sin(a) * size * 0.5 + 2, r, r * 0.86, rng.uniform(2, 7)))
    spots = []
    for _ in range(6000):
        x, y = rng.uniform(6, width - 6), rng.uniform(6, height - 6)
        lit, inside = bulge(x, y, blobs)
        if inside < rng.uniform(-0.12, 0.05):
            continue
        if all((x - ox) ** 2 + ((y - oy) * 1.2) ** 2 > 2.9 ** 2 for ox, oy, _, _ in spots):
            spots.append((x, y, lit, inside))
    spots.sort(key=lambda spot: -spot[1])
    # 속은 짙은 그늘이다.
    for x, y, lit, inside in spots:
        if inside > 0.1:
            leaf(canvas, x + 1, y + 2, rng.uniform(0, math.pi), 8, 5, 0, LEAF)
    for x, y, lit, inside in spots:
        out = math.atan2(y - cy, x - cx)
        angle = out + rng.uniform(-0.9, 0.9)
        level = 0.5 + lit * 6.0 + rng.uniform(-0.75, 0.75)
        leaf(canvas, x, y, angle, rng.uniform(6.0, 8.6), rng.uniform(3.4, 4.6), int(round(level)), LEAF)
    for _ in range(apples):
        x, y, lit, inside = spots[rng.integers(0, len(spots))]
        if inside > 0.2:
            for oy in range(-3, 4):
                for ox in range(-3, 4):
                    if ox * ox + oy * oy <= 9.5:
                        level = 2 - (ox + oy > 1) - (ox + oy > 3) + (ox == -1 and oy == -1)
                        canvas.put(x + ox, y + oy, APPLE[int(np.clip(level, 0, 3))])
            canvas.put(x, y - 4, BARK[1])
    return canvas


def needle_clump(rng, big):
    """소나무 가지 한 층: 옆으로 퍼진 납작한 솔 무더기. 바늘은 바깥쪽 위로 선다."""
    width, height = 96, 88
    canvas = Canvas(width, height)
    size = rng.uniform(35, 41) if big else rng.uniform(22, 26)
    cx, cy = width / 2, height / 2 + 6
    pads = [(cx, cy, size, size * 0.34, 0)]
    for i in range(5 if big else 3):
        share = (i + rng.uniform(0.25, 0.75)) / (5 if big else 3) * 2 - 1
        pads.append((cx + share * size * 0.72, cy - rng.uniform(0, 8) + abs(share) * 5, size * rng.uniform(0.3, 0.42), size * 0.24, rng.uniform(1, 5)))
    spots = []
    for _ in range(5000):
        x, y = rng.uniform(8, width - 8), rng.uniform(14, height - 6)
        lit, inside = bulge(x, y, pads)
        if inside > rng.uniform(-0.1, 0.1) and all((x - ox) ** 2 + ((y - oy) * 1.7) ** 2 > 3.4 ** 2 for ox, oy, _, _ in spots):
            spots.append((x, y, lit, inside))
    spots.sort(key=lambda spot: -spot[1])
    for x, y, lit, inside in spots:
        tone = 0.3 + lit * 5.2 + rng.uniform(-0.6, 0.6)
        lean = (x - cx) / size
        for k in range(7):
            angle = -math.pi / 2 + lean * 0.9 + (k - 3) * 0.33 + rng.uniform(-0.12, 0.12)
            length = rng.uniform(5.0, 8.0)
            for step in range(int(length)):
                level = tone - 1 + 2.2 * step / length
                canvas.put(x + math.cos(angle) * step, y + math.sin(angle) * step, NEEDLE[int(np.clip(round(level), 0, len(NEEDLE) - 1))])
    return canvas


def atlas(draw, count=8):
    sheet = np.zeros((88, 96 * count, 4), np.uint8)
    for i in range(count):
        draw(np.random.default_rng(500 + i), i < 4).paste_into(sheet, i * 96, 0)
    return sheet


# ── 줄기 ───────────────────────────────────────────────

def trunk(size, limbs, ramp, seed, moss=0.5):
    """limbs = [(x0, y0, r0, x1, y1, r1), …] 밑동 가운데가 원점이고 위가 +y인 점 자리. 가지마다 둥근 부피를 재서 앞의 것이 이긴다."""
    width, height = size
    yy, xx = np.mgrid[0:height, 0:width].astype(float)
    x, y = xx + 0.5 - width / 2, height - 0.5 - yy
    rng = np.random.default_rng(seed)
    front, lit, along, across = np.full(x.shape, -1.0), np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape)
    gone = 0.0
    wobble = ft.field((height, width), 14, 60, rng) - 0.5
    for x0, y0, r0, x1, y1, r1 in limbs:
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (length * length), 0, 1)
        ox, oy = x - x0 - dx * t, y - y0 - dy * t
        radius = (r0 + (r1 - r0) * t) * (1 + wobble * 0.34)
        room = 1 - (ox * ox + oy * oy) / np.maximum(radius, 0.8) ** 2
        z = np.sqrt(np.clip(room, 0, 1)) * radius
        nearer = (room > 0) & (z > front)
        nx, ny = ox / np.maximum(radius, 0.8), oy / np.maximum(radius, 0.8)
        light = np.clip(nx * -0.55 + ny * 0.45 + np.sqrt(np.clip(room, 0, 1)) * 0.7, 0, 1)
        front, lit = np.where(nearer, z, front), np.where(nearer, light, lit)
        along = np.where(nearer, gone + t * length, along)
        across = np.where(nearer, (ox * dy - oy * dx) / length + gone * 0.37, across)
        gone += length
    solid = front > 0
    # 껍질: 가지를 따라 길게 이어지는 골
    table = ft.field((256, 256), 2, 22, rng, (0.28, 1.5))
    groove = table[(along % 256).astype(int), ((across * 1.6) % 256).astype(int)]
    level = 0.08 + lit * 0.72 + 0.3 * (groove - 0.5)
    level = np.where(groove < 0.12, level - 0.16, level)
    index = np.clip(np.floor(level * len(ramp)), 0, len(ramp) - 1).astype(int)
    image = np.zeros((height, width, 4), np.uint8)
    image[..., :3], image[..., 3] = ramp[index], solid * 255
    # 왼쪽 밑동과 가지 윗면의 이끼
    damp = ft.field((height, width), 5, 26, rng)
    mossy = solid & (damp > 1 - moss * (0.55 * np.exp(-y / 34) + 0.16)) & (lit > 0.3)
    image[mossy, :3] = MOSS[np.clip((level * 6).astype(int), 0, 5)][mossy]
    padded = np.pad(solid, 1)
    rim = solid & ~(padded[2:, 1:-1] & padded[:-2, 1:-1] & padded[1:-1, 2:] & padded[1:-1, :-2])
    rim &= (x > 0) | (lit < 0.35)
    image[rim, :3] = ramp[0]
    return image


def roots(base, count, rng):
    out = []
    for i in range(count):
        share = (i + 0.5) / count * 2 - 1
        out.append((share * base * 0.5, base * 0.9, base * 0.55, share * base * 2.0 + rng.uniform(-3, 3), -1.5 + rng.uniform(0, 3), 1.8))
    return out


def lobes_on(points, crown, rng, back, small):
    """수관 타원체에 잎 덩어리를 건다. points는 앞면의 큰 덩어리 자리다."""
    cx, cy, rx, ry, rz = crown
    out = []

    def add(x, y, front, variant):
        dx, dy = (x - cx) / rx, (y - cy) / ry
        dz = math.sqrt(max(0.0, 1 - dx * dx - dy * dy)) * (-1 if front else 1)
        size = math.sqrt(dx * dx + (dy + 0.4) ** 2 + dz * dz) or 1
        out.append({"x": round(float(x), 1), "y": round(float(y), 1), "z": round(float(dz * rz), 1), "variant": int(variant),
                    "nx": round(float(dx / size), 3), "ny": round(float((dy + 0.4) / size), 3), "nz": round(float(dz / size), 3)})

    for _ in range(back):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0.05, 0.7))
        add(cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r, False, rng.integers(0, 4))
    for x, y in points:
        add(x, y, True, rng.integers(0, 4))
        for _ in range(small):
            a = rng.uniform(0, math.tau)
            add(x + math.cos(a) * 32, y + math.sin(a) * 20, True, rng.integers(4, 8))
    return out


def trees():
    """종류마다 (줄기 그림, 잎 덩어리 자리)."""
    out = {}
    rng = np.random.default_rng(61)
    # 넓은 잎 나무: 갈라진 줄기 위로 둥근 수관
    limbs = [(0, 0, 15, 5, 62, 11), (5, 62, 9, -30, 104, 6.5), (5, 62, 9, 36, 108, 6), (5, 62, 7.5, 8, 124, 5), (-30, 104, 5, -66, 128, 3), (-30, 104, 5, -34, 160, 3), (36, 108, 5, 76, 132, 3),
             (36, 108, 4.5, 44, 164, 3), (8, 124, 4, 4, 186, 2.5)] + roots(15, 4, rng)
    points = [(-78, 132), (-46, 172), (-4, 200), (44, 180), (82, 136), (-30, 134), (24, 142), (56, 112), (-58, 108)]
    out["fine_oak"] = trunk((220, 232), limbs, BARK, 71), lobes_on(points, (0, 146, 108, 74, 52), rng, 9, 1)
    # 묵은 과일나무: 낮고 뒤틀린 줄기, 옆으로 퍼진 수관
    limbs = [(-4, 0, 17, 8, 34, 13), (8, 34, 13, -6, 60, 10), (-6, 60, 9, -48, 84, 6), (-6, 60, 9, 34, 88, 7), (-48, 84, 6, -84, 92, 3), (-48, 84, 5, -60, 124, 3), (34, 88, 6, 80, 96, 3),
             (34, 88, 5, 40, 130, 3), (-6, 60, 6, -8, 118, 3.5), (8, 34, 5, 40, 44, 2)] + roots(17, 5, rng)
    points = [(-92, 98), (-60, 130), (-10, 142), (42, 136), (88, 102), (-34, 104), (28, 106)]
    out["fine_fruit"] = trunk((232, 160), limbs, BARK, 72, 0.9), lobes_on(points, (0, 108, 118, 50, 48), rng, 7, 1)
    # 벼랑 소나무: 한쪽으로 기운 줄기에 납작한 솔 층
    limbs = [(-14, 0, 13, 2, 58, 10.5), (2, 58, 10.5, -8, 128, 8.5), (-8, 128, 8.5, 14, 200, 6), (14, 200, 6, 10, 270, 3), (2, 70, 5, 62, 96, 3), (-8, 122, 5, -70, 142, 3), (6, 172, 4.5, 60, 192, 2.5),
             (10, 214, 4, -44, 232, 2.2), (0, 92, 3, -30, 100, 1.5)] + roots(13, 4, rng)
    tiers = [(66, 108, 1), (-76, 154, 1), (62, 204, 1), (-46, 244, 1), (24, 272, 1), (8, 300, 0), (18, 128, 1), (-24, 172, 1), (18, 224, 1)]
    lobes = []
    for x, y, large in tiers:
        for k in range(2):
            z = -26 if k == 0 else 22
            lobes.append({"x": float(x + rng.uniform(-10, 10) - k * 14), "y": float(y + rng.uniform(-3, 3)), "z": float(z), "variant": int(rng.integers(0, 4) if large else rng.integers(4, 8)),
                          "nx": round(x / 140, 3), "ny": 0.82, "nz": -0.4 if k == 0 else 0.3})
    out["fine_pine"] = trunk((200, 316), limbs, PINE_BARK, 73, 0.4), lobes
    # 덤불: 줄기 없이 땅에 앉은 잎 덩어리
    points = [(-26, 26), (24, 24), (0, 42)]
    out["fine_bush"] = trunk((64, 24), [(0, 0, 4, -10, 18, 2), (0, 0, 4, 12, 16, 2)], BARK, 74), lobes_on(points, (0, 26, 56, 36, 26), rng, 2, 1)
    return out


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Assets/MiniPandoras/Art/Foliage"
    (folder / "Lawn").mkdir(parents=True, exist_ok=True)
    (folder / "Trees").mkdir(parents=True, exist_ok=True)
    Image.fromarray(tufts()).save(folder / "Lawn/tufts_fine.png")
    Image.fromarray(clumps()).save(folder / "Lawn/clumps_fine.png")
    Image.fromarray(atlas(lambda rng, big: leaf_clump(rng, big))).save(folder / "Trees/leaves_fine.png")
    Image.fromarray(atlas(lambda rng, big: leaf_clump(rng, big, 5 if big else 2))).save(folder / "Trees/fruit_fine.png")
    Image.fromarray(atlas(needle_clump)).save(folder / "Trees/needles_fine.png")
    for kind, (picture, lobes) in trees().items():
        Image.fromarray(picture).save(folder / f"Trees/{kind}_trunk.png")
        spec = {"trunkWidth": picture.shape[1], "trunkHeight": picture.shape[0], "leafCell": [96, 88], "leafVariants": 8, "lobes": lobes}
        (folder / f"Trees/{kind}.json").write_text(json.dumps(spec, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
