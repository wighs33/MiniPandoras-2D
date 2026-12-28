"""뱀성 맵들이 함께 쓰는 조각: 계단 난간, 총안, 둥근 탑, 돌뱀, 무너진 담, 소품과 나무 놓기, 맵 자료 쓰기(2026-12-27).

땅은 highland.py가 짓고, 맵마다 무엇이 어디 있는지는 castle_road.py(벼랑길)와 castle_yard.py(바깥마당)가 적는다.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

import highland as hl

ROOT = Path(__file__).resolve().parents[2]
MAPS = ROOT / "Assets/MiniPandoras/Art/PixelGen/Maps"
DRAWN = ROOT / "Docs/ArtUpgrade/PixelStudy/aseprite/props"      # Aseprite에서 다듬어 내보낸 그림
FLAME_SHAPES = 8
# 그림: (막는 반폭, 막는 깊이, 앞 끝에서 그림 아래 끝까지 점, 위에 붙일 빈 줄, 불꽃, 빛 반지름)
FEET = {
    "stakes": (1.15, 0.5, 5, 0, None, 0), "tent": (1.8, 2.2, 9, 0, None, 0), "barracks": (2.75, 2.8, 12, 0, None, 60), "cart": (1.2, 1.1, 7, 0, None, 0), "ballista": (1.4, 1.2, 7, 0, None, 0),
    "ram": (1.7, 1.5, 7, 0, None, 0), "campfire": (0.62, 0.75, 6, 0, "campfire_flame", 90), "stump": (0.42, 0.5, 8, 0, None, 0), "boulders": (1.2, 0.8, 7, 0, None, 0), "slab": (0.7, 0.7, 7, 0, None, 0),
    "supplies": (0.75, 0.7, 6, 0, None, 0), "rack": (0.75, 0.4, 4, 0, None, 0), "banner": (0.22, 0.3, 4, 0, None, 0), "brazier": (0.36, 0.45, 6, 32, "brazier_flame", 100),
    "well": (1.0, 1.7, 7, 0, None, 0), "stall": (1.6, 1.3, 7, 0, None, 0), "dummy": (0.36, 0.4, 5, 0, None, 0), "target": (0.6, 0.45, 5, 0, None, 0), "haystack": (0.95, 0.9, 7, 0, None, 0),
    "trough": (0.95, 0.5, 6, 0, None, 0), "forge": (1.15, 1.1, 7, 0, None, 90), "anvil": (0.5, 0.5, 6, 0, None, 0), "grindstone": (0.55, 0.5, 6, 0, None, 0), "coal": (0.85, 0.7, 6, 0, None, 0),
}


# ── 땅 ─────────────────────────────────────────────────

def nearest_value(mask, value):
    """mask에서 가장 가까운 자리의 값."""
    rows, cols = mask.shape
    known = np.where(mask, value, np.nan)
    for _ in range(max(rows, cols)):
        empty = np.isnan(known)
        if not empty.any():
            break
        around = np.stack([np.roll(known, step, axis) for step in (1, -1) for axis in (0, 1)])
        count = (~np.isnan(around)).sum(axis=0)
        filled = np.nansum(around, axis=0) / np.maximum(count, 1)
        known = np.where(empty & (count > 0), filled, known)
    return known


def plates(value, x, y, tall, wide, rng):
    """넓적한 바위(보로노이 조각)마다 가운데 값 하나로 고른다."""
    top, left = y.min() - 1, x.min() - 1
    rows, cols = int((y.max() - top) / tall) + 3, int((x.max() - left) / wide) + 3
    seeds = rng.uniform(0.08, 0.92, (rows, cols, 2))
    gy, gx = ((y - top) / tall).astype(int), ((x - left) / wide).astype(int)
    best, own = np.full(x.shape, np.inf), np.zeros(x.shape, int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cy, cx = np.clip(gy + dy, 0, rows - 1), np.clip(gx + dx, 0, cols - 1)
            sy, sx = top + (cy + seeds[cy, cx, 0]) * tall, left + (cx + seeds[cy, cx, 1]) * wide
            d = np.hypot((y - sy) * wide / tall, x - sx)
            closer = d < best
            best, own = np.where(closer, d, best), np.where(closer, cy * cols + cx, own)
    size = rows * cols
    count = np.bincount(own.ravel(), minlength=size)
    mean = np.bincount(own.ravel(), value.ravel(), size) / np.maximum(count, 1)
    return (mean + rng.uniform(-0.4, 0.4, size))[own]


def cut(land, mask, height, flow):
    land.level[mask], land.water[mask], land.floor[mask] = height, True, False
    land.side[mask] = "cliff"
    for axis in (0, 1):
        land.flow[..., axis][mask] = np.broadcast_to(flow[axis], mask.shape)[mask]


# ── 세우는 것 ──────────────────────────────────────────

def cheeks(land, x0, y0, x1, y1, low, high, sides="we"):
    """계단 양옆의 돌 난간벽: 두 칸마다 한 단씩 낮아지고 아래 끝에 기둥이 선다. 성벽에 붙은 쪽은 sides에서 뺀다."""
    for left, right in [(x0 - 0.5, x0)] * ("w" in sides) + [(x1, x1 + 0.5)] * ("e" in sides):
        count = max(2, round((y1 - y0) / 1.75))
        for i in range(count):
            top_y, foot_y = y0 + (y1 - y0) * i / count, y0 + (y1 - y0) * (i + 1) / count
            z = low + (high - low) * (y1 - top_y) / (y1 - y0) + 0.28
            land.box("ashlar", left, top_y, low - 0.2, right, foot_y, z, dark_foot=0.25)
            land.box("ashlar", left - 0.05, top_y, z, right + 0.05, foot_y + 0.05, z + 0.1, shade=1.0)
        middle = (left + right) / 2
        land.box("ashlar", middle - 0.36, y1 - 0.1, low - 0.2, middle + 0.36, y1 + 0.62, low + 0.95, dark_foot=0.3)
        land.box("ashlar", middle - 0.44, y1 - 0.18, low + 0.95, middle + 0.44, y1 + 0.7, low + 1.12)
        land.spike("ashlar", middle, y1 + 0.26, low + 1.12, 0.3, 0.42, sides=4)
        land.blocked[land.rect(left - 0.1, y0, right + 0.1, y1 + 0.75)] = True


def merlons(land, x0, x1, y0, y1, z, step=1.5, skip=(), tag=""):
    """총안: 동서로 늘어선 이빨. skip은 비울 x 자리다."""
    at = x0
    while at + 0.9 <= x1:
        if not any(a < at + 0.9 and at < b for a, b in skip):
            land.box("ashlar" + tag, at, y0, z, at + 0.9, y1, z + 0.72)
            land.box("ashlar" + tag, at - 0.06, y0 - 0.06, z + 0.72, at + 0.96, y1 + 0.06, z + 0.84)
        at += step


def merlons_down(land, x0, x1, y0, y1, z, step=1.5, skip=(), tag=""):
    """남북으로 늘어선 총안(동쪽·서쪽 성벽)."""
    at = y0
    while at + 0.9 <= y1:
        if not any(a < at + 0.9 and at < b for a, b in skip):
            land.box("ashlar" + tag, x0, at, z, x1, at + 0.9, z + 0.72)
            land.box("ashlar" + tag, x0 - 0.06, at - 0.06, z + 0.72, x1 + 0.06, at + 0.96, z + 0.84)
        at += step


def round_tower(land, cx, cy, radius, foot, top, tag=""):
    """벽에서 반쯤 나온 둥근 탑: 위가 벌어지고 총안이 둘렸다."""
    land.tower("ashlar" + tag, cx, cy, radius + 0.18, foot - 0.4, foot + 0.7)
    land.tower("ashlar" + tag, cx, cy, radius, foot + 0.7, top - 0.9)
    land.tower("ashlar" + tag, cx, cy, radius, top - 0.9, top - 0.45, flare=0.32)
    land.tower("ashlar" + tag, cx, cy, radius + 0.32, top - 0.45, top, top="flags" + tag)
    count = max(6, round(radius * 5))
    for i in range(count):
        angle = 2 * math.pi * (i + 0.5) / count
        px, py = cx + (radius + 0.12) * math.cos(angle), cy + (radius + 0.12) * math.sin(angle)
        land.box("ashlar" + tag, px - 0.28, py - 0.2, top, px + 0.28, py + 0.2, top + 0.62)


HEAD = [(0.0, 0.62, 0.52, 0.46), (0.22, 0.78, 0.62, 0.42), (0.48, 1.0, 0.70, 0.34), (0.8, 1.04, 0.66, 0.30), (1.15, 0.86, 0.52, 0.27), (1.5, 0.62, 0.38, 0.24), (1.78, 0.44, 0.27, 0.2),
        (1.98, 0.26, 0.15, 0.13), (2.06, 0.05, 0.03, 0.03)]


def serpent_head(land, name, at, way, size):
    """돌뱀 머리: 뒤가 넓고 주둥이가 뭉툭한 쐐기. 눈썹 돌 밑에 눈구멍이 파였고 입은 다물었다(혀는 없다)."""
    at, way = np.array(at, float), np.array(way, float)
    way /= np.linalg.norm(way)
    side = np.cross(way, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    over = np.cross(side, way)
    dark = "iron" + name[name.index("@"):] if "@" in name else "iron"
    line = [at + way * station * size for station, *_ in HEAD]
    land.coil(name, line, [(wide * size, high * size, low * size) for _, wide, high, low in HEAD], sides=14, under=0.7)
    jaw = [at + way * s * size - over * 0.30 * size for s in (0.2, 0.7, 1.2, 1.62, 1.84)]
    land.coil(name, jaw, [(w * size, 0.10 * size, h * size) for w, h in ((0.66, 0.2), (0.88, 0.26), (0.68, 0.22), (0.42, 0.16), (0.08, 0.04))], sides=12, shade=0.86, under=0.6)
    for sign in (-1, 1):
        def spot(ahead, across, rise):
            return tuple(at + (way * ahead + side * sign * across + over * rise) * size)
        land.beam(name, spot(0.5, 0.80, 0.52), spot(1.2, 0.60, 0.42), 0.3 * size, 0.17 * size, 1.0)
        land.beam(dark, spot(0.84, 0.83, 0.34), spot(1.14, 0.72, 0.29), 0.16 * size, 0.17 * size, 0.12)
        land.beam(dark, spot(1.74, 0.24, 0.23), spot(1.84, 0.20, 0.19), 0.09 * size, 0.09 * size, 0.12)


def snake_statue(land, number, x, y, turn=1, broken=False):
    """길가의 뱀 석상: 모난 받침 위에 똬리를 틀고 고개를 들어 길 쪽을 내려다본다. turn은 똬리와 고개가 도는 쪽이다."""
    base, name = land.ground_at(x, y), f"worn_scales@statue{number}"
    stone = f"ashlar@statue{number}"
    for reach, low, high in ((0.98, -0.2, 0.24), (0.84, 0.24, 0.84), (0.95, 0.84, 1.0)):
        land.box(stone, x - reach, y - reach, base + low, x + reach, y + reach, base + high, dark_foot=0.25 if low < 0 else 0.0)
    floor = base + 1.0
    rounds = []
    for i in range(52):
        share = i / 51
        angle = turn * (share * 2 * math.pi * 1.75 - 0.4)
        out = 0.62 - 0.2 * share
        rounds.append((x + out * math.cos(angle), y + out * math.sin(angle) * 0.94, floor + 0.2 + 0.72 * share))
    land.coil(name, rounds, [(r, r, r) for r in (0.04 + 0.2 * min(1, i / 16) for i in range(52))], sides=10, under=0.4)
    # 목은 납작하게 펼쳐 갓을 세웠다. 부러진 것은 갓 아래에서 끊겼다.
    stem = [(*rounds[-1], 0.2, 0.2), (x + 0.12 * turn, y - 0.3, floor + 1.0, 0.22, 0.2), (x, y - 0.3, floor + 1.35, 0.32, 0.17), (x, y - 0.2, floor + 1.75, 0.52, 0.14), (x, y - 0.08, floor + 2.1, 0.5, 0.14),
            (x, y + 0.04, floor + 2.36, 0.28, 0.17)]
    stem = hl.curve(stem[:3] if broken else stem, 0.05)
    land.coil(name, stem[:, :3], [(max(wide, 0.05), max(thick, 0.05), max(thick, 0.05)) for *_, wide, thick in stem], sides=14, up=(0, 1, 0), under=0.72)
    if broken:
        land.tower(stone, x, y - 0.3, 0.2, floor + 1.2, floor + 1.34, top="crag", sides=8)
        # 떨어진 머리는 받침 옆에 굴러 있다.
        serpent_head(land, name, (x - 1.9, y + 0.5, base + 0.24), (0.7, 0.8, 0.02), 0.46)
        land.blocked[land.rect(x - 2.3, y + 0.1, x - 1.05, y + 1.6)] = True
    else:
        serpent_head(land, name, (x, y - 0.05, floor + 2.34), (0.3 * turn, 1, -0.22), 0.5)
    land.blocked[land.rect(x - 1.05, y - 1.05, x + 1.05, y + 1.1)] = True


def gate_serpent(land, shift=(0, 0, 0), tag=""):
    """성문을 지키는 큰 돌뱀: 동쪽 탑을 감고 문루를 넘어 아치 위로 머리를 내민다. 자리는 벼랑길 맵의 것이고, 바깥마당은 shift만큼 옮겨 같은 뱀을 세운다."""
    def moved(points):
        return [(x + shift[0], y + shift[1], z + shift[2]) for x, y, z in points]
    way = hl.curve(moved([(39.0, 21.7, 6.6), (38.6, 23.4, 7.1), (37.3, 24.2, 7.8), (36.2, 23.75, 8.8), (35.6, 23.3, 10.0), (35.25, 23.1, 11.1), (34.5, 23.1, 12.0), (33.4, 23.2, 12.1), (32.6, 23.35, 11.5),
                          (32.5, 23.65, 10.95)]), 0.14)
    count = len(way)
    thick = [0.16 + 0.32 * min(1.0, i / (count * 0.35)) for i in range(count)]
    thick = [r - 0.08 * max(0.0, (i / count - 0.7) / 0.3) for i, r in enumerate(thick)]
    land.coil("small_scales" + tag, way, [(r, r, r) for r in thick], sides=14, under=0.86, climbs=True)
    serpent_head(land, "small_scales" + tag, moved([(32.5, 23.6, 11.0)])[0], (0, 1, -0.62), 0.72)
    # 서쪽 탑에는 꼬리만 한 바퀴 감겨 있다.
    ring = hl.curve(moved([(26.1, 22.2, 8.6), (27.0, 23.9, 8.9), (28.4, 24.2, 9.3), (29.6, 23.3, 9.9), (30.4, 23.05, 10.5), (31.2, 23.02, 10.7)]), 0.14)
    land.coil("small_scales" + tag, ring, [(0.36 - 0.31 * (i / len(ring)) ** 1.6,) * 3 for i in range(len(ring))], sides=12, under=0.86, climbs=True)


def tail_tube(land, line, half):
    """두 사람이 걸을 만큼 넓은 돌뱀 꼬리: 등은 비늘, 옆구리는 배 비늘이다. half(선 위 몫)는 등의 반폭."""
    top = [(-1.12, -0.95), (-1.05, -0.55), (-0.9, -0.22), (-0.62, -0.04), (-0.3, 0.03), (0, 0.05), (0.3, 0.03), (0.62, -0.04), (0.9, -0.22), (1.05, -0.55), (1.12, -0.95)]
    land.tube("scales", line, half, top, shade=[0.72, 0.85, 1, 1, 1, 1, 1, 1, 1, 0.85, 0.72])
    land.tube("belly", line, half, [(-1.12, -0.95), (-1.14, -1.5), (-1.08, -2.3), (-0.9, -3.2)], shade=[0.72, 0.62, 0.5, 0.4])
    land.tube("belly", line, half, [(0.9, -3.2), (1.08, -2.3), (1.14, -1.5), (1.12, -0.95)], u0=0.31, shade=[0.4, 0.5, 0.62, 0.72])


def broken_wall(land, number, x0, y0, x1, y1, rng):
    """무너진 담: 한 켜씩 이가 빠지고 끝으로 갈수록 낮다."""
    name = f"ashlar@wall{number}"
    lengthwise = x1 - x0 >= y1 - y0
    length = x1 - x0 if lengthwise else y1 - y0
    middle = (y0 + y1) / 2 if lengthwise else (x0 + x1) / 2
    at, height = 0.0, rng.uniform(0.9, 1.3)
    while at < length - 0.05:
        long = min(rng.uniform(0.55, 1.05), length - at)
        height = float(np.clip(height + rng.uniform(-0.5, 0.5), 0.5, 1.6))
        if min(at, length - at - long) < 0.5:
            height = min(height, 0.75)
        a, b = (x0 if lengthwise else y0) + at, (x0 if lengthwise else y0) + at + long
        base = land.ground_at((a + b) / 2, middle) if lengthwise else land.ground_at(middle, (a + b) / 2)
        thick = 0.36
        if lengthwise:
            land.box(name, a, middle - thick, base - 0.2, b, middle + thick, base + height, dark_foot=0.3)
        else:
            land.box(name, middle - thick, a, base - 0.2, middle + thick, b, base + height, dark_foot=0.3)
        at += long
    land.blocked[land.rect(x0 - 0.05, middle - 0.45, x1 + 0.05, middle + 0.45) if lengthwise else land.rect(middle - 0.45, y0 - 0.05, middle + 0.45, y1 + 0.05)] = True


# ── 나무와 소품 ────────────────────────────────────────

def plant(land, trees):
    """나무와 덤불 밑동은 막히고, 그 자리에는 돌계단도 길도 없다. trees = {그림: [칸, …]}"""
    for kind, cells in trees.items():
        reach = 0.62 if kind == "fine_bush" else 0.5
        for cx, cy in cells:
            spot = land.disc(cx + 0.5, cy + 0.8, reach)
            assert not (land.water[spot].any() or (~np.isnan(land.walk_over[spot])).any()), f"{kind} ({cx}, {cy})이 물이나 계단 위에 섰다"
            land.blocked[spot] = True


def furnish(land, props):
    """소품이 막는 자리. 물·계단·나무 위에 서면 멈춘다. props = [(그림, 가운데 x, 앞 끝 y), …]"""
    wrong = []
    for name, cx, foot in props:
        half, deep, *_ = FEET[name]
        spot = land.rect(cx - half, foot - deep, cx + half, foot)
        over = land.walk_over[spot]
        if land.water[spot].any() or np.isnan(over).any() != np.isnan(over).all() or (~np.isnan(over).any() and np.ptp(over) > 0.01):
            wrong.append(f"{name} ({cx}, {foot}) 물이나 계단 위")
        if land.blocked[spot].any():
            wrong.append(f"{name} ({cx}, {foot}) 다른 것과 겹침")
        if np.ptp(land.level[spot]) > 0.01:
            wrong.append(f"{name} ({cx}, {foot}) 턱에 걸침")
        land.blocked[spot] = True
    assert not wrong, "소품 자리: " + ", ".join(wrong)


def place_props(folder, props):
    """소품 그림을 맵 폴더로 옮기고 세울 자리와 빛을 적는다."""
    uprights, lights, sizes = [], [], {}
    for name in sorted({prop[0] for prop in props}):
        _, _, _, pad, flame, _ = FEET[name]
        picture = np.asarray(Image.open(DRAWN / f"{name}.png").convert("RGBA"))
        picture = np.pad(picture, ((pad, 0), (0, 0), (0, 0)))
        sizes[name] = picture.shape
        Image.fromarray(picture).save(folder / f"{name}.png")
        if flame:
            strip = np.asarray(Image.open(DRAWN / f"{flame}.png").convert("RGBA"))
            for i, shape in enumerate(np.split(strip, FLAME_SHAPES, axis=1)):
                assert shape.shape == picture.shape, f"{flame} 크기가 {name}과 다르다"
                Image.fromarray(shape).save(folder / f"{flame}_{i}.png")
    for name, cx, foot in props:
        _, _, sunk, _, flame, glow = FEET[name]
        tall, wide = sizes[name][:2]
        upright = {"image": name, "left": round(cx * 64 - wide / 2), "top": round(foot * 64) + sunk - tall, "foot": foot * 16}
        if flame:
            upright["flame"] = flame
        uprights.append(upright)
        if glow:
            lights.append({"x": cx * 16, "y": foot * 16 - 4, "radius": glow, "color": "#ffb45e", "flicker": True})
    return uprights, lights


# ── 맵 자료 ────────────────────────────────────────────

def write_map(folder, land, map_id, name, points, warps, ledges, trees, props):
    folder.mkdir(parents=True, exist_ok=True)
    uprights, lights = place_props(folder, props)
    data = {
        "id": map_id, "name": name, "theme": "castle", "music": "town", "width": land.width, "height": land.height, "tilePixels": 16, "artScale": 4,
        "collisionPerTile": hl.SUB, "collision": land.collision(), "props": [{"id": kind, "x": cx, "y": cy} for kind, cells in trees.items() for cx, cy in cells], "below": [],
        "points": [{"name": point, "cells": [{"x": x, "y": y} for x, y in cells]} for point, cells in points.items()],
        "warps": [{"point": point, "map": target, "target": arrival, "dir": facing} for point, target, arrival, facing in warps],
        "ledges": [{"x": x0, "y": y0, "width": round(x1 - x0, 3), "height": round(y1 - y0, 3), "dir": facing, "landing": landing} for x0, y0, x1, y1, facing, landing in ledges],
        "uprights": uprights, "decals": [], "animated": [], "glints": [], "lights": lights, "background": None, "ambient": None, "weather": None, "indoors": False, "looks": [],
        "normalMaps": "ground",
    }
    (folder / "map.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8", newline="\n")


def check(land, points, ledges, start="arrive"):
    """start 지점에서 모든 지점과 턱까지 걸어 닿는지."""
    seen = land.reach(points[start][0])
    for name, cells in points.items():
        reached = any(seen[y * hl.SUB:(y + 1) * hl.SUB, x * hl.SUB:(x + 1) * hl.SUB].any() for x, y in cells)
        print(f"  {name:10} {'닿음' if reached else '막힘!'}")
    for x0, y0, x1, y1, facing, landing in ledges:                  # 턱에 닿고, 어디서 뛰어도 길 위에 내려서는지
        if facing in ("left", "right"):
            lands = [seen[int(y * hl.SUB), int(landing * hl.SUB)] for y in np.arange(y0 + 0.2, y1 - 0.1, 0.1)]
        else:
            lands = [seen[int(landing * hl.SUB), int(x * hl.SUB)] for x in np.arange(x0 + 0.2, x1 - 0.1, 0.1)]
        edge = seen[int(y0 * hl.SUB):int(y1 * hl.SUB), int(x0 * hl.SUB):int(x1 * hl.SUB)].any()
        print(f"  턱 {facing} ({x0}, {y0}) {'닿음' if edge else '막힘!'}, 내려설 자리 {'열림' if all(lands) else '막힘!'}")
    print("  걷는 칸", int(seen.sum() / hl.SUB ** 2))
    return seen
