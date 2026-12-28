"""세계지도의 점 자리 계획. 지금과 바뀐 뒤를 나란히 그린다. 좌표는 world_map.json과 같은 가상 px이다.

사용: python Tools/LevelPlan/world_points_plan.py <프로젝트 루트>
  Docs/LevelDesign/world_points.png
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import plan as lp

# 뱀성: 점이 돌뱀처럼 좌우로 휘며 오른다. 지하만 바위 밑으로 내려가 있다.
CASTLE = {
    "castle": ("뱀성 가는 벼랑길", 191.6, 363.2), "castleYard": ("뱀성 바깥마당", 195.2, 356.6), "castleUnder": ("성 밑 수로와 감옥", 183.4, 358.6),
    "castleHall": ("뱀성 1층", 199.6, 350.4), "castleBarracks": ("뱀성 2층", 190.6, 345.6), "castleCoil": ("뱀의 등", 203.8, 340.6),
    "castleVault": ("뱀성 3층", 190.8, 335.6), "castleNeck": ("뱀의 목", 198.8, 328.6), "castleRoof": ("뱀성 꼭대기", 195.2, 320.4),
}
CASTLE_ROADS = [("hillia", "castle"), ("castle", "castleYard"), ("castleYard", "castleUnder"), ("castleYard", "castleHall"), ("castleHall", "castleBarracks"),
                ("castleBarracks", "castleCoil"), ("castleCoil", "castleVault"), ("castleVault", "castleNeck"), ("castleNeck", "castleRoof")]
# 그림과 어긋난 점 하나: 철갑 동굴은 산꼭대기가 아니라 그려 둔 굴 입구에 선다.
MOVED = {"ironCave": (92.2, 329.2)}
# 크게 볼 때 늘 이름을 적는 뱀성 점. 나머지는 고르거나 그 맵에 있을 때만 보인다.
NAMED = ("castle", "castleRoof")


def now(root):
    data = json.loads((root / "Assets/MiniPandoras/Art/PixelGen/UI/WorldMap/world_map.json").read_text(encoding="utf-8"))
    points = {p["map"]: (p["x"], p["y"]) for p in data["places"]}
    roads = [((r["ax"], r["ay"]), (r["bx"], r["by"])) for r in data["roads"]]
    return points, roads


def after(points, roads):
    """뱀성 점과 길을 갈고, 옮긴 점에 닿은 길의 끝도 옮긴다."""
    old = {m: p for m, p in points.items()}
    castle = {p for m, p in old.items() if m.startswith("castle")}
    near = lambda a, b: math.dist(a, b) < 0.05
    kept = [road for road in roads if not any(near(end, c) for end in road for c in castle)]
    moved = [tuple(next((MOVED[m] for m in MOVED if near(end, old[m])), end) for end in road) for road in kept]
    points = {m: p for m, p in old.items() if not m.startswith("castle")} | MOVED | {m: (x, y) for m, (_, x, y) in CASTLE.items()}
    return points, moved + [(points[a], points[b]) for a, b in CASTLE_ROADS]


def picture(world, points, roads, box, zoom, names):
    image = world.crop([int(v * 2) for v in box]).resize((int((box[2] - box[0]) * zoom), int((box[3] - box[1]) * zoom)), Image.NEAREST)
    draw = ImageDraw.Draw(image)
    at = lambda p: ((p[0] - box[0]) * zoom, (p[1] - box[1]) * zoom)
    for width, colour in ((0.62, (26, 20, 8)), (0.32, (246, 230, 180))):
        for a, b in roads:
            draw.line([at(a), at(b)], fill=colour, width=max(2, round(width * zoom)))
    for p in points.values():
        x, y = at(p)
        for r, colour in ((1.1, (26, 20, 8)), (0.8, (255, 208, 92))):
            draw.ellipse((x - r * zoom, y - r * zoom, x + r * zoom, y + r * zoom), fill=colour)
    face = lp.font(19, True)
    for m, text, side in names:
        x, y = at(points[m])
        w = draw.textlength(text, font=face)
        spot = {"r": (x + 18, y - 13), "l": (x - 18 - w, y - 13), "u": (x - w / 2, y - 42), "d": (x - w / 2, y + 14)}[side]
        draw.text(spot, text, font=face, fill=(255, 250, 225), stroke_width=3, stroke_fill=(14, 24, 32))
    return image


def spacing(points):
    """점끼리 가장 가까운 거리. 점 테두리 지름이 2.2라 3보다 멀어야 따로 보인다."""
    names = list(points)
    return min((math.dist(points[a], points[b]), a, b) for i, a in enumerate(names) for b in names[i + 1:])


def main(root):
    root = Path(root)
    world = Image.open(root / "Assets/MiniPandoras/Art/PixelGen/UI/WorldMap/world_map.png").convert("RGB")
    points, roads = now(root)
    points2, roads2 = after(points, roads)
    print("지금 가장 가까운 점", spacing(points))
    print("바꾼 뒤 가장 가까운 점", spacing(points2))
    print("뱀성 안에서 가장 가까운 점", spacing({m: points2[m] for m in CASTLE}))
    castle, cave = (168, 312, 222, 376), (66, 300, 120, 350)
    sides = {"castle": "l", "castleYard": "r", "castleUnder": "l", "castleHall": "r", "castleBarracks": "l", "castleCoil": "r", "castleVault": "l", "castleNeck": "r", "castleRoof": "r"}
    old_names = [("castle", "뱀성 입구", "r"), ("castleHall", "뱀성 1층", "r"), ("castleBarracks", "뱀성 2층", "r"), ("castleVault", "뱀성 3층", "r"), ("castleRoof", "뱀성 꼭대기", "r"), ("hillia", "시작의 숲", "d")]
    new_names = [(m, text, sides[m]) for m, (text, _, _) in CASTLE.items()] + [("hillia", "시작의 숲", "d")]
    zoom = 15
    cards = [("지금 · 뱀성", points, roads, castle, old_names), ("바꾼 뒤 · 뱀성", points2, roads2, castle, new_names),
             ("지금 · 철갑 동굴", points, roads, cave, [("ironCave", "철갑 동굴", "u")]), ("바꾼 뒤 · 철갑 동굴", points2, roads2, cave, [("ironCave", "철갑 동굴", "l")])]
    width, high = 54 * zoom, 64 * zoom
    page = Image.new("RGB", (width * 2 + 60, high + 50 * zoom + 150), lp.PAPER)
    draw = ImageDraw.Draw(page)
    for i, (title, p, r, box, names) in enumerate(cards):
        x, y = 20 + i % 2 * (width + 20), 16 + i // 2 * (high + 66)
        draw.text((x, y), title, font=lp.font(28, True), fill=lp.INK)
        page.paste(picture(world, p, r, box, zoom, names), (x, y + 44))
    page.save(root / "Docs/LevelDesign/world_points.png")


if __name__ == "__main__":
    main(sys.argv[1])
