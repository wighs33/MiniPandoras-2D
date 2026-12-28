"""뱀성 가는 벼랑길(castleRoad, 2026-12-27). 도면은 Tools/LevelPlan/snake_castle_plan.py의 cliff_road().

같은 성문으로 오르는 길이 셋이다. 가운데 큰길은 단마다 병사가 지키고, 서쪽 벼랑 샛길은 하수구로 숨어들고, 동쪽은 돌뱀 꼬리를 타고 성벽 위로 오른다.
땅은 highland.py가 짓는다. 여기서는 어디가 얼마나 높고 무엇이 깔렸는지, 무엇을 세우는지만 적는다.

사용: python Tools/PixelGen/castle_road.py            그림·메시를 굽는다(뒤이어 Unity에서 MapImporter.ImportMap("castleRoad"))
      python Tools/PixelGen/castle_road.py check      길만 검사한다
"""
import sys

import numpy as np

import castle_kit as kit
import highland as hl
from castle_kit import broken_wall, cheeks, cut, gate_serpent, merlons, nearest_value, plates, round_tower, snake_statue

FOLDER = kit.MAPS / "castleRoad"
WIDTH, HEIGHT = 64, 84
RIVER = -0.9
LEDGE = 1.05              # 바위턱 한 단의 높이
WALL_TOP = 10.0

MEADOW = [(-9, 75.6), (73, 75.6), (73, 95), (-9, 95)]
CHECKPOINT = [(3, 62), (13, 60), (28, 62), (44, 62), (56, 60), (61, 64), (61, 71), (3, 71)]
ORCHARD = [(15, 51), (30, 49), (46, 50), (57, 48), (59, 56), (50, 59), (38, 58), (26, 59), (15, 57)]
LOOKOUT = [(11, 38), (30, 37), (47, 36), (48, 45), (40, 47), (28, 46), (16, 47), (11, 43)]
PLAZA = [(17, 21), (48, 21), (48, 31), (42, 34), (22, 34), (17, 30)]
ROADS = [([(32, 90), (32, 67), (42, 64), (42.5, 62)], 0), ([(42.5, 57), (36, 54), (21.5, 53)], 2), ([(21.5, 45), (28, 42), (38.5, 41), (38.5, 38)], 4)]
TRAIL = [(7.5, 62), (7, 50), (6, 40), (8, 26)]
STAIRS = [(41, 56, 44, 63, 0, 2), (20, 44, 23, 52, 2, 4), (37, 31, 40, 38, 4, 6), (6, 53, 9, 61, 0, 3)]
TAIL = [(54, 54), (57, 47), (52, 39), (57, 31), (55, 21.6)]
TAIL_HALF = 1.7
STATUES = [(28.5, 25.2), (36.5, 25.2), (28.5, 28.8), (36.5, 28.8)]
TREES = {
    "fine_oak": [(6, 79), (12, 82), (18, 78), (24, 82), (41, 79), (47, 82), (53, 78), (58, 81), (15, 64), (58, 67)],
    "fine_fruit": [(17, 53), (26, 56), (36, 50), (46, 54), (50, 52)],
    "fine_pine": [(5, 66), (20, 67), (56, 62), (14, 40), (22, 38), (46, 44), (20, 24), (45, 24)],
    "fine_bush": [(3, 77), (9, 80), (21, 80), (27, 78), (38, 81), (44, 77), (50, 80), (61, 78), (11, 62), (24, 63), (54, 68), (56, 66), (28, 51), (47, 56), (39, 58), (18, 56), (13, 44), (27, 45),
                  (18, 22), (46, 30), (19, 32)],
}
# 세운 소품: (그림, 가운데 x, 앞 끝 y). 막는 자리와 그림 자리는 castle_kit.FEET가 정한다.
PROPS = [
    # 들머리 풀밭
    ("cart", 36.6, 79.6), ("boulders", 27.6, 81.8), ("slab", 24.4, 78.4), ("stump", 21.2, 83.0), ("boulders", 49.6, 78.6), ("slab", 57.0, 79.0), ("boulders", 15.4, 80.6),
    # 검문소
    ("banner", 29.2, 68.8), ("banner", 34.9, 68.8), ("stakes", 36.0, 64.4), ("stakes", 38.6, 67.7), ("stakes", 45.0, 67.0), ("campfire", 41.7, 65.9), ("rack", 45.6, 63.4), ("barracks", 50.6, 66.6),
    ("supplies", 39.8, 62.9), ("boulders", 13.2, 67.6), ("stump", 16.8, 66.2),
    # 과수원
    ("cart", 40.4, 53.7), ("supplies", 44.6, 54.6), ("stump", 21.8, 56.2), ("slab", 51.6, 57.2), ("boulders", 48.8, 51.6),
    # 망루 터
    ("tent", 27.0, 40.4), ("tent", 44.4, 40.6), ("campfire", 25.2, 43.2), ("rack", 28.3, 44.4), ("ballista", 36.2, 45.6), ("ballista", 42.0, 45.6), ("banner", 36.4, 38.8), ("banner", 40.8, 38.8),
    ("supplies", 17.2, 42.4),
    # 성문 앞
    ("ram", 22.6, 29.0), ("brazier", 30.4, 25.6), ("brazier", 34.6, 25.6), ("banner", 25.6, 25.2), ("banner", 39.5, 25.2), ("supplies", 43.0, 24.4), ("stakes", 41.6, 29.2), ("boulders", 26.0, 33.4),
]
RUINS = [(23, 53, 29, 54), (36, 52, 37, 57), (41, 51, 46, 52), (17.5, 39, 23.5, 40), (37, 42, 44, 43), (21.5, 31, 27.5, 32), (42, 26, 47, 27)]


def tail_line():
    """돌뱀 꼬리 등줄기: 첫째 단에서 성벽 위까지 휘어 오르고, 끝은 성벽 속으로 파묻힌다."""
    way = hl.curve([(*point, 0) for point in TAIL], 0.25)
    gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(way[:, :2], axis=0).T))]) / 1.0
    share = gone / gone[-1]
    way[:, 2] = 2 + (WALL_TOP - 2) * share
    return way


def build():
    land = hl.Highland(WIDTH, HEIGHT, (8, 13, 14, 6), seed=41)
    rng = np.random.default_rng(7)
    x, y = land.x, land.y
    w = land.weights

    # ── 단과 길 ──
    meadow, checkpoint = land.poly(MEADOW, 0.6), land.poly(CHECKPOINT)
    orchard, lookout, plaza = land.poly(ORCHARD), land.poly(LOOKOUT), land.poly(PLAZA, 0.8)
    lookout |= land.disc(47.6, 37.8, 1.9, 0.4)                                     # 돌뱀 꼬리에서 뛰어내려 닿는 턱
    trail_gap, _, _ = land.along(TRAIL, 0.35)
    trail = (trail_gap <= 1.55) & (y < 57) & (y > 25)
    trail |= land.disc(8.6, 41, 2.0, 0.4) | land.rect(2.2, 44, 6, 48, 0.3)       # 뛰어내리는 자리, 굴
    tail = tail_line()
    tail_gap, tail_share, _ = hl.along([tuple(point[:2]) for point in tail[::4]] + [tuple(tail[-1][:2])], x, y)
    tail_height = 2 + (WALL_TOP - 2) * tail_share

    # ── 단 사이의 바위턱: 둘레 땅 높이를 섞고, 넓적한 바위마다 한 높이로 끊는다 ──
    west_height = np.where(y < 43, 7.4, np.where(y < 49, 5.6, np.where(y < 60, 3.4, 2.0)))
    east_height = np.interp(y, [28, 45, 58, 66, 78], [8.5, 5.5, 2.6, 1.9, 1.2])
    sources = [(meadow | checkpoint, 0.0), (orchard, 2.0), (lookout, 4.0), (plaza, 6.0), (trail, 3.0), (tail_gap < 1.6, np.maximum(tail_height - 1.5, 1.6)),
               (x < 1.5, west_height), (x > 62.5, east_height), (land.rect(-9, 21, 16, 24), 8.2), (land.rect(49, 21, 73, 24), 7.6)]
    total, share = np.zeros_like(x), np.zeros_like(x)
    for mask, height in sources:
        near = 1 / (hl.distance_to(mask) / hl.SUB + 0.35) ** 2.4
        if np.ndim(height):
            height = nearest_value(mask, height)
        total += near * height
        share += near
    blend = total / share
    # 얕은 턱이 잘게 겹치면 벼랑이 아니라 테두리로 보인다. 크고 또렷한 단으로만 끊는다.
    level = plates(blend, x + land.sway[0] * 0.8, y + land.sway[1] * 0.8, 2.7, 3.9, rng)
    # 샛길 서쪽은 남쪽을 보는 큰 벼랑 셋으로만 오른다(동쪽을 보는 낮은 턱이 겹치면 화면에서 톱니처럼 눌린다).
    level = np.where(x + land.sway[0] * 0.5 < np.interp(y, [38, 50, 62], [4.6, 5.0, 5.6]), nearest_band(y + land.sway[1] * 0.9 - 0.35 * x), level)
    land.level[:] = np.round((level - 0.35) / LEDGE) * LEDGE + 0.35
    mouth = land.rect(3.8, 26.5, 12.4, 30.5, 0.4)
    land.level[mouth] = np.minimum(land.level[mouth], 3.0)
    land.level[land.rect(3.0, 21, 13.0, 26.6, 0.5)] = 7.7
    for mask, height in ((meadow | checkpoint, 0), (orchard, 2), (lookout, 4), (plaza, 6), (trail, 3)):
        land.level[mask] = height
        land.floor[mask] = True

    # ── 물: 앞을 가로지르는 강과, 단을 가르며 세 번 떨어지는 골짜기 ──
    river = land.rect(-9, 70, 73, 76, 0.55)
    cut(land, river, RIVER, (0.9, 0.0))
    for points, half, low, high, height in (([(33, 35.2), (32, 41), (33, 48)], 1.15, 35.4, 47.8, 3.0), ([(33, 47), (31, 53), (32, 61)], 1.15, 47.8, 60.0, 1.0),
                                            ([(32, 59), (28, 65), (25, 71)], 1.1, 60.0, 70.6, RIVER)):
        gap, _, (fx, fy) = land.along(points, 0.35)
        cut(land, (gap <= half) & (y >= low) & (y < high) & ~river, height, (fx, fy))
    # 폭포는 아래 물길이 받는 폭으로만 떨어진다. 그 밖의 가장자리는 물을 막는 바위 둔덕이 된다.
    spill = np.zeros_like(river)
    for axis in (0, 1):
        for step in (1, -1):
            spill |= land.water & ~np.roll(land.water, step, axis) & (land.level - np.roll(land.level, step, axis) > 0.45)
    land.water[spill] = False
    land.level[spill] += 0.4
    stones = np.zeros_like(river)
    for row in range(70, 76):                                       # 징검다리: 돌이 좌우로 어긋난다
        stones |= land.disc(9.1 + 0.8 * (row % 2), row + 0.5, 0.62 + 0.12 * (row % 3), 0.15)
    stones &= river
    land.level[stones], land.water[stones], land.side[stones] = 0.0, False, "cliff"
    # 돌 사이의 좁은 물은 성큼 건넌다.
    hop = land.rect(8.4, 69.4, 10.6, 76.8)
    land.walk_over[hop], land.floor[hop], land.forced[hop] = 0.0, True, True

    # ── 성벽 ──
    wall = land.rect(-9, 17, 73, 22)
    land.level[wall], land.side[wall], land.floor[wall] = WALL_TOP, "ashlar", False
    behind = y < 17
    land.level[behind], land.floor[behind], land.side[behind] = 5.0, False, "ashlar"
    gate = land.rect(31, 16, 34, 22)
    land.level[gate] = 6.0
    land.floor[gate & (y >= 18)] = True
    walkway = land.rect(53, 18, 57, 22)
    land.floor[walkway] = True
    drain = land.rect(7, 25, 9, 27.2)
    land.level[drain], land.floor[drain] = 3.0, True

    # ── 바닥 재질 ──
    paint_ground(land, meadow | checkpoint, orchard, lookout, plaza, trail_gap, tail_gap, river, wall, rng)

    for x0, y0, x1, y1, low, high in STAIRS:
        land.stair(x0, y0, x1, y1, low, high)
        cheeks(land, x0, y0, x1, y1, low, high)

    # ── 다리 ──
    plank_bridge(land, 30, 69, 34, 77, 0.0, rng)
    for x0, y0, x1, y1, height in ((29.6, 39, 35.4, 41, 4.0), (28.6, 56, 34.4, 58, 2.0), (23.8, 66, 30.2, 68, 0.0)):
        log_bridge(land, x0, y0, x1, y1, height, rng)

    # ── 돌뱀 꼬리 ──
    on_tail = (tail_gap <= TAIL_HALF) & (y > 21.6)
    land.walk_over[on_tail] = tail_height[on_tail]
    land.floor[on_tail] = True
    land.water[on_tail] = False
    serpent_tail(land, tail)

    ramparts(land)
    ward_roofs(land)
    gatehouse(land)
    gate_serpent(land)
    for number, (sx, sy) in enumerate(STATUES):
        snake_statue(land, number, sx, sy, turn=1 if sx < 32.5 else -1, broken=number == 2)
    drain_mouth(land)
    for number, ruin in enumerate(RUINS):
        broken_wall(land, number, *ruin, rng)
    kit.plant(land, TREES)
    kit.furnish(land, PROPS)
    land.finish()
    return land


def nearest_band(y):
    """샛길 서쪽 벼랑의 높이. 남쪽으로 갈수록 한 단씩 낮다."""
    return np.select([y < 34, y < 42, y < 51, y < 60], [8.75, 7.7, 5.6, 3.5], 1.4)


def paint_ground(land, low, orchard, lookout, plaza, trail_gap, tail_gap, river, wall, rng):
    x, y, w = land.x, land.y, land.weights
    patch, wide = land.smooth_noise(rng, 2.6), land.smooth_noise(rng, 6.0)
    meadows = low | orchard | lookout
    road = np.zeros_like(x)
    for points, height in ROADS:
        gap, _, _ = land.along(points, 0.45)
        here = np.abs(land.level - height) < 0.2
        road = np.maximum(road, np.clip((1.95 - gap) / 0.9, 0, 1) * here)
    road = np.maximum(road, np.clip((1.7 - trail_gap) / 0.8, 0, 1) * (y < 63))
    camp = np.maximum.reduce([np.clip((r - np.hypot((x - cx) * 0.8, y - cy)) / 1.6, 0, 1) for cx, cy, r in ((41, 65, 5), (27, 40.5, 3.6), (42, 40, 3.6), (37, 55, 2.6))])
    road = np.maximum(road, camp * 0.92)
    w["soil"][:] = np.where(meadows | (trail_gap < 1.7), road, 0)
    w["turf"][:] = np.where(meadows, 1 - road, 0)
    # 바위턱: 넓은 데에는 풀이 앉는다
    rock = ~(meadows | plaza | wall | (trail_gap < 1.7)) & ~land.water
    w["turf"][:] += np.where(rock, np.clip(wide * 1.4 + patch * 0.6 + np.interp(land.level, [0, 5, 8], [0.75, 0.35, -0.2]), 0, 1), 0)
    w["crag"][:] = np.where(rock, 1 - w["turf"], 0)
    # 셋째 단은 판석이고, 가장자리와 몇 군데는 풀에 먹혔다
    inside = hl.distance_to(~plaza) / hl.SUB
    eaten = np.clip(1.05 - inside / 2.2 + patch * 0.5, 0, 1) + np.clip(wide * 1.8 - 1.0, 0, 1)
    w["turf"][:] = np.where(plaza, np.clip(eaten, 0, 0.95), w["turf"])
    w["flags"][:] = np.where(plaza, 1 - w["turf"], 0)
    w["flags"][land.rect(31, 16, 34, 25)] = 1
    w["turf"][land.rect(31, 16, 34, 25)] = 0
    w["flags"][wall | (y < 17)] = 1
    # 물가 자갈
    wet = np.clip(1.5 - hl.distance_to(land.water) / hl.SUB / 0.95, 0, 1) * (~wall) * (land.level < 5.5)
    for name in ("soil", "turf", "crag", "flags"):
        w[name][:] *= 1 - wet * 0.9
    w["shingle"][:] = wet
    under_tail = np.clip((2.6 - tail_gap) / 0.9, 0, 1) * (~meadows) * (~wall)
    w["turf"][:] *= 1 - under_tail
    w["crag"][:] = np.maximum(w["crag"], under_tail * (1 - wet))
    # 맵 밖 둘레는 칸마다 재질이 하나라, 단마다 한 재질이라야 네모난 조각이 보이지 않는다.
    outside = ((x < 0) | (x > WIDTH) | (y < 0) | (y > HEIGHT)) & ~land.water
    grassy = (land.level < 4.6) & (y > 22)
    for name in w:
        w[name][outside] = 0
    w["turf"][outside & grassy] = 1
    w["crag"][outside & ~grassy & (y >= 22)] = 1
    w["flags"][outside & (y < 22)] = 1
    land.side[land.level < 0.3] = "bank"
    land.side[(land.level < 2.2) & (land.level > 0.3)] = "cliff"


# ── 세우는 것 ──────────────────────────────────────────


def plank_bridge(land, x0, y0, x1, y1, height, rng):
    """강을 건너는 널다리: 널이 조금씩 어긋나고, 말뚝에 밧줄 난간이 걸렸다."""
    deck = land.rect(x0, y0, x1, y1)
    land.walk_over[deck], land.floor[deck], land.deck[deck] = height + 0.08, True, True
    at = y0 + 0.05
    while at < y1 - 0.1:
        deep = rng.uniform(0.26, 0.36)
        jut_left, jut_right, lift = rng.uniform(-0.12, 0.08), rng.uniform(-0.08, 0.12), rng.uniform(-0.02, 0.03)
        land.box("wood", x0 + jut_left, at, height - 0.06 + lift, x1 + jut_right, at + deep - 0.03, height + 0.08 + lift, shade=rng.uniform(0.84, 1.0))
        at += deep
    for rail in (x0 + 0.12, x1 - 0.12):
        land.beam("wood", (rail, y0, height - 0.18), (rail, y1, height - 0.18), 0.24, 0.24, 0.7)
        posts = np.linspace(y0 + 0.15, y1 - 0.15, 5)
        for post in posts:
            land.log("wood", (rail, post, RIVER - 0.3), (rail, post, height + 0.98), 0.13)
            land.log("wood", (rail, post, height + 0.86), (rail, post, height + 0.94), 0.165, shade=0.8)
        for a, b in zip(posts, posts[1:]):
            sag = [(rail, a + (b - a) * i / 6, height + 0.84 - 0.2 * (1 - (i / 3 - 1) ** 2)) for i in range(7)]
            for p, q in zip(sag, sag[1:]):
                land.beam("wood", p, q, 0.06, 0.06, 1.0)
        land.blocked[land.rect(rail - 0.25, y0, rail + 0.25, y1)] = True
    land.blocked[land.rect(x0 - 0.5, y0 - 0.1, x0 + 0.1, y1 + 0.1) | land.rect(x1 - 0.1, y0 - 0.1, x1 + 0.5, y1 + 0.1)] = True


def log_bridge(land, x0, y0, x1, y1, height, rng):
    """골짜기에 걸친 통나무 셋."""
    deck = land.rect(x0, y0, x1, y1)
    land.walk_over[deck], land.floor[deck], land.deck[deck] = height + 0.1, True, True
    count = 4
    step = (y1 - y0) / count
    for i in range(count):
        at = y0 + step * (i + 0.5)
        land.log("wood", (x0 - rng.uniform(0, 0.35), at + rng.uniform(-0.05, 0.05), height - 0.16), (x1 + rng.uniform(0, 0.35), at + rng.uniform(-0.05, 0.05), height - 0.14), step * 0.53,
                 shade=rng.uniform(0.86, 1.0))
    for tie in (x0 + 0.7, x1 - 0.7):
        land.beam("wood", (tie, y0 - 0.02, height + 0.12), (tie, y1 + 0.02, height + 0.12), 0.1, 0.06, 1.0)
    land.blocked[land.rect(x0, y0 - 0.3, x1, y0) | land.rect(x0, y1, x1, y1 + 0.3)] = True


def serpent_tail(land, way):
    """꼬리 끝은 풀밭에 묻힌 채 가늘어지고, 등은 두 사람이 걸을 만큼 넓다."""
    tip = hl.curve([(49.6, 56.9, 1.75), (50.6, 57.0, 1.95), (52.2, 56.1, 2.02), (54, 54, 2.0)], 0.25)
    end = [(55, 21.2, 9.96), (55, 20.8, 9.5), (55, 20.2, 8.6), (55, 19.4, 7.4)]
    line = np.array([*tip[:-1], *way, *end])
    total = len(line)
    first = len(tip) / total

    def half(share):
        return 0.12 + 1.76 * min(1.0, share / (first * 2.0)) ** 0.7

    kit.tail_tube(land, line, half)


def ramparts(land):
    """바깥 성벽: 밑단, 허리띠 돌, 총안, 둥근 탑."""
    gate, tail = (27.5, 37.5), (52.4, 57.6)
    for x0, x1 in ((-8, 27.4), (37.6, 72)):
        land.box("ashlar", x0, 22, 8.75, x1, 22.13, 8.98, faces="st")
        land.box("ashlar", x0, 22, 9.86, x1, 22.16, 10.02, faces="st")
    for x0, x1 in ((17, 27.4), (37.6, 48)):
        land.box("ashlar", x0, 22, 5.8, x1, 22.28, 6.55, faces="swet")
    merlons(land, -8, 72, 21.45, 22.0, WALL_TOP, skip=(gate, tail))
    for cx, foot in ((13.5, 7.0), (22.6, 6.0), (43.2, 6.0), (50.6, 6.6), (60.5, 6.6)):
        round_tower(land, cx, 21.9, 1.35, foot, 11.3)
    # 성벽 위 동쪽 길의 끝: 문이 난 작은 망루
    land.box("ashlar", 51.6, 15, WALL_TOP - 0.2, 54, 18, 13.2, top="flags")
    land.box("ashlar", 56, 15, WALL_TOP - 0.2, 58.4, 18, 13.2, top="flags")
    land.box("ashlar", 54, 15, 12.6, 56, 18, 13.2, top="flags")
    land.box("iron", 54, 17.6, WALL_TOP - 0.1, 56, 17.78, 12.6, faces="s", shade=0.1)
    land.box("ashlar", 53.8, 17.7, WALL_TOP - 0.1, 56.2, 18.3, WALL_TOP + 0.06, top="flags")     # 문턱
    land.arch("ashlar", 54, 56, 18, 15.6, 11.5, 12.6)
    merlons(land, 51.7, 58.4, 17.5, 18.05, 13.2, step=1.35)
    # 꼬리는 성벽 마루의 돌 밑으로 파고든다.
    land.box("ashlar", 52.5, 20.55, 9.9, 57.5, 22.06, 10.12, top="flags")
    land.blocked[land.rect(51, 14, 54, 18) | land.rect(56, 14, 59, 18)] = True


def gatehouse(land):
    """큰 성문: 앞으로 나온 문루와 둥근 탑 둘. 아치 밑으로 바깥마당이 이어진다."""
    front, back, top = 22.75, 16.5, 12.9
    for x0, x1 in ((28.2, 31), (34, 36.8)):
        land.box("ashlar", x0, back, 5.8, x1, front, top, top="flags", dark_foot=0.22)
        land.box("ashlar", x0, front, 5.8, x1, front + 0.2, 6.6, faces="swet")
    land.box("ashlar", 31, back, 9.7, 34, front, top, top="flags", faces="snt")
    land.arch("ashlar", 31, 34, front, back, 8.1, 9.7)
    land.box("ashlar", 28.2, front, 11.35, 36.8, front + 0.16, 11.62, faces="st")
    merlons(land, 28.4, 36.9, front - 0.55, front + 0.02, top, step=1.42)
    for cx in (28.0, 37.0):
        round_tower(land, cx, 22.5, 1.55, 6.0, 13.7)
    # 안쪽으로 열린 문짝, 올려 둔 쇠창살, 그 뒤의 어둠
    land.box("iron", 31, 16.7, 5.9, 34, 16.8, 9.7, faces="s", shade=0.1)
    for x0, x1 in ((31.02, 31.2), (33.8, 33.98)):
        land.box("wood", x0, 19.9, 6.02, x1, 21.5, 8.9, shade=0.8)
        for z in (6.7, 8.2):
            land.box("iron", x0 - 0.03, 19.85, z, x1 + 0.03, 21.53, z + 0.16)
    for i in range(7):
        bar = 31.24 + i * 0.42
        land.log("iron", (bar, 22.3, 8.25), (bar, 22.3, 9.75), 0.055, sides=6)
        land.spike("iron", bar, 22.3, 8.27, 0.075, -0.3, sides=4)
    for z in (8.62, 9.2):
        land.beam("iron", (31.05, 22.3, z), (33.95, 22.3, z), 0.1, 0.1)
    land.blocked[land.rect(26.2, 20.5, 31, 24.4) | land.rect(34, 20.5, 38.8, 24.4)] = True


def drain_mouth(land):
    """벼랑 샛길 끝의 하수구: 벼랑에 박힌 돌 아치. 버팀벽이 양쪽으로 낮아지고, 휘어진 쇠창살 사이로 한 사람이 지나간다."""
    for x0, x1 in ((6.1, 7), (9, 9.9)):
        land.box("ashlar", x0, 25.4, 2.8, x1, 27.2, 5.75, dark_foot=0.3)
    land.box("ashlar", 7, 25.4, 5.45, 9, 27.2, 5.75, faces="st")
    land.arch("ashlar", 7, 9, 27.2, 25, 4.35, 5.45)
    land.box("ashlar", 5.95, 25.4, 5.75, 10.05, 27.34, 6.0)
    for x0, x1, y1, top in ((5.2, 6.1, 27.5, 4.9), (9.9, 10.8, 27.5, 5.2), (4.4, 5.2, 27.75, 3.9), (10.8, 11.5, 27.7, 4.1)):
        land.box("ashlar", x0, 25.6, 2.8, x1, y1, top, dark_foot=0.3)
        land.box("ashlar", x0 - 0.05, 25.6, top, x1 + 0.05, y1 + 0.06, top + 0.12)
    land.box("iron", 7, 25.3, 2.9, 9, 25.35, 5.4, faces="s", shade=0.08)
    for bar, lean in ((7.16, 0.0), (7.42, -0.1), (8.62, 0.12), (8.86, 0.0)):
        land.log("iron", (bar, 27.05, 3.0), (bar + lean, 27.12, 4.0), 0.045, sides=6)
        land.log("iron", (bar + lean, 27.12, 4.0), (bar, 27.05, 5.0), 0.045, sides=6)
    land.beam("iron", (7.02, 27.05, 4.72), (8.98, 27.05, 4.72), 0.08, 0.08)
    land.blocked[land.rect(4.3, 25, 7, 27.9) | land.rect(9, 25, 11.6, 27.9)] = True


def ward_roofs(land):
    """성벽 위에서 내려다보이는 바깥마당의 지붕들과 안쪽 성벽."""
    floor = 5.0
    for x0, y0, x1, y1, eaves, ridge in ((38, 7, 47, 12.4, 7.6, 10.3), (60, 9.4, 69, 14.4, 7.5, 10.0), (47.6, -1.6, 52.4, 6, 8.2, 11.0), (63.5, -2.4, 73.5, 3.4, 7.8, 10.8), (24, 5, 33, 10, 7.6, 10.2),
                                         (8, 6, 17, 11.5, 7.6, 10.4), (55.4, 1.2, 60.6, 6.6, 7.2, 9.6)):
        land.gable("ashlar", "roof", x0, y0, x1, y1, floor - 0.2, eaves, ridge)
        land.box("ashlar", x1 - 1.7, (y0 + y1) / 2 - 1.2, eaves, x1 - 1.0, (y0 + y1) / 2 - 0.5, ridge + 0.9)
    land.box("ashlar", -8, -11.5, floor - 0.2, 78, -9.5, 15.5, dark_foot=0.2, top="flags")
    merlons(land, -8, 78, -10.1, -9.5, 15.5)
    for cx in (36, 54.5, 71):
        round_tower(land, cx, -9.2, 2.1, floor, 18)


# ── 맵 자료 ────────────────────────────────────────────

# drain과 tail은 막힌 윗줄까지 넣는다. 건너편 맵(지하, 바깥마당)이 생기기 전에는 문을 밀면 잠금 문구가 뜬다.
POINTS = {
    "arrive": [(32, 80)], "south": [(31, 83), (32, 83)], "gate": [(31, 18), (32, 18), (33, 18)], "fromGate": [(32, 24)],
    "drain": [(7, 25), (8, 25), (7, 24), (8, 24)], "tail": [(54, 18), (55, 18), (54, 17), (55, 17)], "fromTail": [(55, 19)],
    "fallenMap": [(34, 78)], "guard": [(30, 27), (34, 27), (43, 64), (27, 42)], "chest": [(3, 45), (53, 20), (18, 41)],
}
WARPS = [("south", "hillia", "north", "down"), ("gate", "castleYard", "fromRoad", "up"), ("tail", "castleYard", "fromTail", "up")]
# 아래로만 뛰어내리는 턱: (밟는 자리 x0, y0, x1, y1, 뛰는 쪽, 내려설 자리). 망루 터 → 서쪽 샛길, 돌뱀 꼬리 → 망루 터
LEDGES = [(11.3, 39.8, 12.3, 41.9, "left", 9.6), (50.6, 36.8, 51.7, 38.6, "left", 48.1)]


if __name__ == "__main__":
    road = build()
    kit.check(road, POINTS, LEDGES)
    if "check" not in sys.argv:
        road.build()
        road.save(FOLDER)
        kit.write_map(FOLDER, road, "castleRoad", "뱀성 가는 벼랑길", POINTS, WARPS, LEDGES, TREES, PROPS)
