"""뱀성 바깥마당(castleYard, 2026-12-27). 도면은 Tools/LevelPlan/snake_castle_plan.py의 bailey().

담 하나로 바깥마당과 안뜰이 나뉜다. 담을 지나는 길은 가운데 문, 마구간 뒤 무너진 틈, 지붕이 내려앉은 창고 안 셋이고, 그 둘레를 성벽 위 길이 감싼다.
카메라가 남쪽 위에서 보므로 남쪽 성벽은 낮게(2.2칸) 짓고 토막으로 세워, 주인공이 그 뒤에 서면 토막만 비친다. 동쪽 성벽은 계단을 올라 북쪽의 높은 성벽(4칸)에 이른다.

사용: python Tools/PixelGen/castle_yard.py            그림·메시를 굽는다(뒤이어 Unity에서 MapImporter.ImportMap("castleYard"))
      python Tools/PixelGen/castle_yard.py check      길만 검사한다
"""
import math
import sys

import numpy as np

import castle_kit as kit
import highland as hl
from castle_kit import broken_wall, cheeks, cut, gate_serpent, merlons, merlons_down, nearest_value, plates, round_tower, serpent_head, snake_statue

FOLDER = kit.MAPS / "castleYard"
WIDTH, HEIGHT = 68, 60
FLOOR = 2.0                 # 마당. 높이는 0 아래로 적지 못해 성문 앞 광장이 0 위에 오게 띄웠다
PLAZA = FLOOR - 1.8         # 성문 앞 광장(벼랑길 맵의 셋째 단)
LOW, HIGH = FLOOR + 2.2, FLOOR + 4.0       # 남·서쪽 성벽 위, 북·동쪽 성벽 위
TOWER = (34, 8)
LEDGE = 1.05

SOUTH = [(9, 16), (16, 23), (23, 29.2), (37.8, 45), (45, 52), (52, 59)]           # 남쪽 성벽 토막(성문은 따로)
DIVIDE = [(9, 11), (14, 19.5), (19.5, 25), (25, 30.7), (37.3, 43.4), (56, 59)]     # 안뜰을 나누는 담
HEDGES = [(13, 17, 23, 18), (13, 17.6, 14, 26), (16, 20, 23, 21), (16, 20.6, 17, 24), (19, 23, 25, 24), (13, 26, 22, 27)]
POND = (50.2, 21.8, 2.7)
STATUES = [(28.5, 20.9), (39.5, 20.9), (28.5, 25.4), (39.5, 25.4)]
OUTER_STATUES = [(29.5, 56.2), (37.5, 56.2), (29.5, 59.8), (37.5, 59.8)]          # 벼랑길 맵의 성문 앞 석상과 같은 자리
TREES = {
    "fine_oak": [(24, 15), (45, 17), (15, 42)],
    "fine_fruit": [(54, 25), (18, 45), (45, 26)],
    "fine_pine": [(1, 10), (3, 16), (1, 22), (3, 29), (1, 35), (3, 41), (1, 47), (64, 13), (66, 19), (64, 26), (66, 33), (64, 39), (66, 45), (13, 55), (9, 57), (54, 56), (57, 58)],
    "fine_bush": [(11, 13), (22, 12), (45, 13), (52, 16), (47, 26), (55, 21), (13, 47), (19, 41), (11, 32), (57, 27), (4, 13), (2, 26), (4, 34), (2, 44), (65, 16), (64, 22), (66, 29), (65, 42), (16, 57), (20, 58),
                  (48, 57), (51, 58)],
}
PROPS = [
    # 앞마당: 장사꾼 자리와 우물
    ("stall", 27.4, 44.0), ("supplies", 24.4, 45.6), ("cart", 25.6, 48.6), ("well", 24.0, 41.0), ("brazier", 30.2, 33.6), ("brazier", 37.8, 33.6), ("banner", 30.6, 47.6), ("banner", 36.4, 47.6),
    # 마구간과 뒷길
    ("haystack", 18.4, 38.4), ("trough", 21.8, 37.6), ("haystack", 26.4, 38.2), ("cart", 13.2, 35.4), ("supplies", 13.0, 38.0), ("haystack", 23.7, 47.2),
    # 연무장
    ("dummy", 39.4, 41.6), ("dummy", 42.4, 41.6), ("dummy", 45.4, 41.6), ("target", 40.6, 46.0), ("target", 44.0, 46.0), ("rack", 38.4, 39.0), ("rack", 47.4, 46.6),
    # 대장간
    ("forge", 53.4, 38.0), ("anvil", 50.8, 39.4), ("grindstone", 48.8, 42.6), ("coal", 56.2, 38.6), ("supplies", 53.6, 43.4), ("rack", 56.6, 43.0),
    # 안뜰
    ("brazier", 30.0, 21.6), ("brazier", 38.0, 21.6), ("banner", 26.4, 18.6), ("banner", 41.6, 18.6), ("slab", 11.0, 28.4), ("boulders", 13.2, 28.6), ("tent", 48.6, 14.6), ("supplies", 52.0, 14.2),
    # 창고 안
    ("supplies", 45.4, 34.6), ("supplies", 47.8, 30.4),
    # 성벽 위
    ("ballista", 41.4, 52.2), ("ballista", 14.4, 52.2), ("ballista", 52.4, 8.9), ("supplies", 57.6, 8.6),
    # 성문 앞 광장
    ("brazier", 31.4, 56.6), ("brazier", 35.6, 56.6), ("banner", 26.6, 56.2), ("banner", 40.5, 56.2), ("supplies", 44.0, 55.4), ("stakes", 42.6, 59.6), ("boulders", 23.4, 57.8),
]


def build():
    land = hl.Highland(WIDTH, HEIGHT, (10, 13, 12, 7), seed=52)
    rng = np.random.default_rng(17)
    x, y = land.x, land.y

    # ── 성 밖: 바위턱 ──
    plaza = land.poly([(18, 50), (50, 50), (50, 60), (47, 72), (20, 72), (18, 60)], 0.8)
    west_height, east_height = np.interp(y, [0, 25, 50, 66], [4.6, 3.2, 2.2, 0.6]), np.interp(y, [0, 25, 50, 66], [4.2, 3.4, 2.0, 0.4])
    north_height = np.interp(x, [-10, 20, 48, 80], [6.2, 7.4, 7.2, 6.0])
    total, share = np.zeros_like(x), np.zeros_like(x)
    for mask, height in ((plaza, PLAZA), (x < 1, west_height), (x > 66.5, east_height), (y < 2, north_height)):
        near = 1 / (hl.distance_to(mask) / hl.SUB + 0.35) ** 2.4
        total += near * (nearest_value(mask, height) if np.ndim(height) else height)
        share += near
    level = plates(total / share, x + land.sway[0] * 0.8, y + land.sway[1] * 0.8, 2.7, 3.9, rng)
    land.level[:] = np.maximum(np.round((level - 0.35) / LEDGE) * LEDGE + 0.35, PLAZA)
    land.level[plaza] = PLAZA

    # ── 마당과 성벽 ──
    castle = land.rect(6, 7, 62, 53)
    land.level[castle], land.side[castle] = FLOOR, "ashlar"
    land.floor[land.rect(9, 10, 59, 50)] = True
    for x0, y0, x1, y1, height in ((6, 29, 9, 53, LOW), (59, 42, 62, 53, LOW), (6, 7, 9, 23, HIGH), (59, 7, 62, 36, HIGH), (6, 7, 62, 10, HIGH), (9, 38.5, 12, 41, LOW), (56, 10, 59, 13, HIGH)):
        wall = land.rect(x0, y0, x1, y1)
        land.level[wall], land.floor[wall] = height, True
    beyond = land.rect(-10, 50, 6, 53) | land.rect(62, 50, 80, 53)               # 성 양옆으로 뻗은 바깥 성벽
    land.level[beyond], land.side[beyond] = LOW, "ashlar"
    breach = land.rect(6, 23, 9, 29)
    rubble = np.round((0.75 + 0.55 * land.smooth_noise(rng, 1.3) + 0.5 * np.abs(y - 26) / 3) / 0.35) * 0.35
    land.level[breach], land.side[breach], land.floor[breach] = (FLOOR + np.maximum(rubble, 0.1))[breach], "cliff", False
    under_tower = land.disc(*TOWER, 10.0)
    land.level[under_tower], land.floor[under_tower] = FLOOR, False
    cx, cy, radius = POND
    cut(land, land.disc(cx, cy, radius), FLOOR - 0.55, (0.0, 0.0))

    paint_ground(land, plaza, breach, rng)

    # ── 오르내리는 곳 ──
    for x0, y0, x1, y1, low, high, sides in ((9, 41, 11.5, 45.5, FLOOR, LOW, "e"), (56.5, 13, 59, 20, FLOOR, HIGH, "w"), (59, 36, 62, 42, LOW, HIGH, "")):
        land.stair(x0, y0, x1, y1, low, high)
        cheeks(land, x0, y0, x1, y1, low, high, sides)
    land.stair(32, 50, 35, 53, PLAZA, FLOOR)                                    # 성문 안 계단. 그 위를 성벽 길이 지난다
    land.level[land.rect(32, 53, 35, 54)] = PLAZA
    south = land.rect(9, 50, 59, 53)
    land.walk_over[south], land.floor[south] = LOW, True

    south_wall(land)
    gatehouse(land)
    tail_gate(land)
    parapets(land)
    divide(land, rng)
    stable(land)
    storehouse(land)
    smithy(land)
    for number, hedge in enumerate(HEDGES):
        land.hedge(f"hedge@hedge{number}", *hedge, FLOOR - 0.05, 1.25, seed=number)
        land.blocked[land.rect(*hedge)] = True
        land.marks.append((land.rect(*hedge), (56, 82, 42)))
    pond_rim(land)
    snake_tower(land)
    for number, (sx, sy) in enumerate(STATUES + OUTER_STATUES):
        snake_statue(land, number, sx, sy, turn=1 if sx < 33 else -1, broken=number in (3, 6))
    kit.plant(land, TREES)
    kit.furnish(land, PROPS)
    land.finish()
    return land


def paint_ground(land, plaza, breach, rng):
    x, y, w = land.x, land.y, land.weights
    patch, wide = land.smooth_noise(rng, 2.6), land.smooth_noise(rng, 6.0)
    inside = land.rect(6, 7, 62, 53)

    def soft(x0, y0, x1, y1, fade=1.3):
        """네모 안에서 1, 테두리 밖으로 갈수록 0(잡음만큼 들쭉날쭉하다)."""
        reach = np.minimum.reduce([x - x0, x1 - x, y - y0, y1 - y]) + patch * 0.8
        return np.clip(reach / fade + 0.5, 0, 1)

    garden = np.maximum.reduce([soft(10.2, 14.4, 25.8, 28.4), soft(43.6, 15.2, 55.8, 28.2), soft(12.6, 39.4, 20.8, 49.4)])
    dirt = np.maximum.reduce([soft(37.2, 39.6, 48.2, 48.6), soft(47.6, 37.6, 58.6, 44.4) * 0.95, soft(12.6, 32.6, 28.4, 40.2) * 0.9, soft(10.4, 28.0, 14.6, 33.2), soft(44.4, 28.8, 48.6, 36.2) * 0.8])
    worn = np.clip(wide * 1.5 - 0.75 + patch * 0.35, 0, 0.7)                     # 판석이 벗겨진 곳
    wall_foot = np.clip(0.95 - hl.distance_to(land.level > FLOOR + 1.0) / hl.SUB / 1.3 + patch * 0.6, 0, 0.9)
    avenue = np.maximum(soft(31.4, 18, 36.6, 51, 0.8), soft(27, 18.4, 41, 22.6, 1.0))
    turf = np.where(inside, np.maximum(garden, wall_foot * 0.9) * (1 - avenue), 0)
    soil = np.where(inside, np.maximum(dirt, worn * 0.8) * (1 - turf) * (1 - avenue), 0)
    w["turf"][:], w["soil"][:], w["flags"][:] = turf, soil, np.where(inside, np.clip(1 - turf - soil, 0, 1), 0)
    raised = inside & (land.level > FLOOR + 1.5)
    for name in ("turf", "soil"):
        w[name][raised | breach] = 0
    w["flags"][raised], w["flags"][breach] = 1, 0
    w["crag"][breach] = 1

    outside = ~inside
    edge = hl.distance_to(~plaza) / hl.SUB
    eaten = np.clip(1.05 - edge / 2.2 + patch * 0.5, 0, 1) + np.clip(wide * 1.8 - 1.0, 0, 1)
    grassy = np.clip(wide * 1.4 + patch * 0.6 + np.interp(land.level, [0, 3, 7], [0.8, 0.5, -0.1]), 0, 1)
    w["turf"][outside] = np.where(plaza, np.clip(eaten, 0, 0.95), grassy)[outside]
    w["flags"][outside] = np.where(plaza, 1 - w["turf"], 0)[outside]
    w["crag"][outside] = np.where(plaza, 0, 1 - w["turf"])[outside]
    gate_way = land.rect(31, 53, 36, 58)
    w["flags"][gate_way], w["turf"][gate_way] = 1, 0
    wall = (y >= 50) & (y < 53) & outside
    for name in w:
        w[name][wall] = name == "flags"
    # 맵 밖 둘레는 칸마다 재질이 하나다.
    margin = ((x < 0) | (x > WIDTH) | (y < 0) | (y > HEIGHT)) & ~wall
    green = land.level < 3.6
    for name in w:
        w[name][margin] = 0
    w["turf"][margin & green & ~plaza] = 1
    w["crag"][margin & ~green & ~plaza] = 1
    w["flags"][margin & plaza] = 1


# ── 성벽과 문 ──────────────────────────────────────────

def south_wall(land):
    """남쪽 성벽: 토막마다 따로 서서 뒤에 선 사람을 가리면 비친다. 위는 걷는 길이다."""
    for number, (x0, x1) in enumerate(SOUTH):
        tag = f"@south{number}"
        land.box("ashlar" + tag, x0, 50, PLAZA - 0.2, x1, 53, LOW, top="flags" + tag, faces="snt", dark_foot=0.25)
        land.box("ashlar" + tag, x0, 53, PLAZA - 0.2, x1, 53.28, PLAZA + 0.75, faces="st")
        land.box("ashlar" + tag, x0, 53, LOW - 1.24, x1, 53.13, LOW - 1.02, faces="st")
        land.box("ashlar" + tag, x0, 53, LOW - 0.14, x1, 53.16, LOW + 0.02, faces="st")
        merlons(land, x0 + 0.3, x1, 52.45, 53, LOW, tag=tag)
        for a, b in ((x0, min(x1, 19.6)), (max(x0, 22.4), x1)):                 # 안쪽 난간. 건초로 뛰어내리는 자리는 비운다
            if b > a:
                land.box("ashlar" + tag, a, 50, LOW, b, 50.26, LOW + 0.3)
                land.blocked[land.rect(a, 50, b, 50.3)] = True
    land.blocked[land.rect(9, 52.4, 59.6, 53)] = True
    land.marks.append((land.rect(9, 50, 59, 53), (186, 176, 158)))


def gatehouse(land):
    """큰 성문을 안쪽에서 본 모습. 앞면은 벼랑길 맵의 성문과 같고, 뒤로는 성벽 길이 지난다."""
    tag, front, back, top = "@gate", 53.75, 52.4, LOW + 2.9
    for x0, x1 in ((29.2, 32), (35, 37.8)):
        land.box("ashlar" + tag, x0, 50, PLAZA - 0.2, x1, back, LOW, top="flags" + tag, dark_foot=0.3)
        land.box("ashlar" + tag, x0, back, PLAZA - 0.2, x1, front, top, top="flags" + tag, dark_foot=0.22)
        land.box("ashlar" + tag, x0, front, PLAZA - 0.2, x1, front + 0.2, PLAZA + 0.6, faces="swet")
        land.box("ashlar" + tag, x0, 50, LOW, x1, 50.26, LOW + 0.3)
    land.box("ashlar" + tag, 32, 50, PLAZA + 3.7, 35, back, LOW, top="flags" + tag, faces="snt")
    land.box("ashlar" + tag, 32, 50, LOW, 35, 50.26, LOW + 0.3)
    land.box("ashlar" + tag, 32, back, PLAZA + 3.7, 35, front, top, top="flags" + tag, faces="snt")
    land.arch("ashlar" + tag, 32, 35, front, 50, PLAZA + 2.1, PLAZA + 3.7)
    land.box("ashlar" + tag, 29.2, front, LOW + 1.35, 37.8, front + 0.16, LOW + 1.62, faces="st")
    merlons(land, 29.4, 37.9, front - 0.55, front + 0.02, top, step=1.42, tag=tag)
    for cx in (29.0, 38.0):
        round_tower(land, cx, 53.5, 1.55, PLAZA, LOW + 3.7, tag)
    for x0, x1 in ((32.02, 32.2), (34.8, 34.98)):
        land.box("wood" + tag, x0, 50.9, PLAZA + 0.3, x1, 52.5, PLAZA + 2.9, shade=0.8)
        for z in (PLAZA + 0.9, PLAZA + 2.2):
            land.box("iron" + tag, x0 - 0.03, 50.85, z, x1 + 0.03, 52.53, z + 0.16)
    for i in range(7):
        bar = 32.24 + i * 0.42
        land.log("iron" + tag, (bar, 53.3, PLAZA + 2.25), (bar, 53.3, PLAZA + 3.75), 0.055, sides=6)
        land.spike("iron" + tag, bar, 53.3, PLAZA + 2.27, 0.075, -0.3, sides=4)
    for z in (PLAZA + 2.62, PLAZA + 3.2):
        land.beam("iron" + tag, (32.05, 53.3, z), (34.95, 53.3, z), 0.1, 0.1)
    gate_serpent(land, (1, 31, LOW - 10), tag)
    land.blocked[land.rect(29.2, 50, 37.8, 50.3) & ~land.rect(32, 49, 35, 50.01)] = True
    land.blocked[land.disc(29.0, 53.5, 1.75) | land.disc(38.0, 53.5, 1.75) | land.rect(29, 52.3, 38, 54)] = True


def tail_gate(land):
    """돌뱀 꼬리 문: 꼬리가 성벽에 닿는 자리에 선 작은 문. 성벽 쪽에서 빗장을 연다. 꼬리는 바깥으로 휘어 내려간다."""
    tag, top = "@tail", LOW + 2.35
    for x0, x1 in ((58.7, 59.6), (61.4, 62.4)):
        land.box("ashlar" + tag, x0, 52.3, LOW - 0.1, x1, 53.12, top, dark_foot=0.2)
        land.box("ashlar" + tag, x0 - 0.08, 52.22, top, x1 + 0.08, 53.2, top + 0.14)
        land.spike("ashlar" + tag, (x0 + x1) / 2, 52.7, top + 0.14, 0.36, 0.5, sides=4)
    land.box("ashlar" + tag, 59.6, 52.3, LOW + 1.9, 61.4, 53.12, top, faces="snt")
    land.arch("ashlar" + tag, 59.6, 61.4, 53.12, 52.3, LOW + 1.0, LOW + 1.9)
    for x0, x1 in ((59.6, 60.48), (60.52, 61.4)):
        land.box("wood" + tag, x0, 52.62, LOW, x1, 52.78, LOW + 1.9, shade=0.85)
        for z in (LOW + 0.35, LOW + 1.2):
            land.box("iron" + tag, x0, 52.58, z, x1, 52.82, z + 0.13)
    land.beam("wood" + tag, (59.4, 52.45, LOW + 0.8), (61.6, 52.45, LOW + 0.8), 0.16, 0.2)
    land.blocked[land.rect(58.6, 52.2, 59.6, 53) | land.rect(61.4, 52.2, 62, 53)] = True
    way = hl.curve([(66.8, 70, LOW - 4.2), (65.0, 64.5, LOW - 2.7), (62.4, 59, LOW - 1.4), (60.7, 55, LOW - 0.35), (60.5, 53.0, LOW + 0.02), (60.5, 52.6, LOW - 0.3)], 0.25)
    kit.tail_tube(land, way, lambda share: 1.88)


def parapets(land):
    """동·서·북쪽 성벽의 총안과 안쪽 난간, 모퉁이 탑."""
    merlons(land, -10, 6.2, 52.45, 53, LOW)
    merlons(land, 63.0, 80, 52.45, 53, LOW)
    merlons_down(land, 6, 6.5, 29.8, 52.6, LOW)
    merlons_down(land, 6, 6.5, 7.8, 22.4, HIGH)
    merlons_down(land, 61.5, 62, 7.8, 36, HIGH)
    merlons_down(land, 61.5, 62, 42.2, 52.2, LOW)
    merlons(land, 6, 24, 7, 7.5, HIGH)
    merlons(land, 44.6, 62, 7, 7.5, HIGH)
    for i in range(4):                                                        # 동쪽 성벽 계단의 바깥 난간
        a = 36 + i * 1.5
        land.box("ashlar", 61.5, a, LOW - 0.2, 62, a + 1.5, LOW + (HIGH - LOW) * (42 - a) / 6 + 0.5)
    for x0, y0, x1, y1, z in ((8.74, 29, 9, 38.5, LOW), (8.74, 45.5, 9, 50, LOW), (8.74, 10, 9, 23, HIGH), (59, 20, 59.26, 33, HIGH), (59, 35, 59.26, 36, HIGH), (59, 42, 59.26, 50, LOW), (9, 9.74, 26, 10, HIGH), (42, 9.74, 56, 10, HIGH),
                              (11.76, 38.5, 12, 41, LOW), (9, 38.5, 12, 38.74, LOW), (56, 10, 56.24, 13, HIGH)):
        land.box("ashlar", x0, y0, z, x1, y1, z + 0.3)
        land.blocked[land.rect(x0 - 0.02, y0 - 0.02, x1 + 0.02, y1 + 0.02)] = True
    land.blocked[land.rect(6, 7, 6.6, 53) | land.rect(61.4, 7, 62, 52.2) | land.rect(6, 7, 62, 7.6) | land.rect(6, 52.4, 9, 53)] = True
    for cx, cy, radius, foot, top in ((4.4, 53.4, 1.9, 0.4, LOW + 2.4), (65.2, 52.2, 1.7, 0.4, LOW + 2.2), (4.2, 5.4, 2.2, 3.0, HIGH + 2.8), (64.0, 5.4, 2.2, 3.0, HIGH + 2.8)):
        round_tower(land, cx, cy, radius, foot, top)
        land.cone("jade", cx, cy, radius + 0.1, top, top + radius * 1.9, sides=18, jut=0.35)
    # 끊어진 성벽의 이 빠진 끝
    broken_wall(land, 90, 6.2, 28.6, 9, 29.2, np.random.default_rng(3))
    broken_wall(land, 91, 6.2, 22.8, 9, 23.4, np.random.default_rng(5))


def divide(land, rng):
    """안뜰을 나누는 담. 가운데에는 열린 문이 있고, 마구간 뒤는 무너져 틈이 났다."""
    for number, (x0, x1) in enumerate(DIVIDE):
        tag, top = f"@divide{number}", FLOOR + 2.4
        steps = [(x0, x1, top)]
        if x1 == 11:
            steps = [(9, 9.7, top), (9.7, 10.4, top - 0.75), (10.4, 11, top - 1.5)]
        if x0 == 14:
            steps = [(14, 14.7, top - 1.6), (14.7, 15.3, top - 0.7), (15.3, x1, top)]
        for a, b, high in steps:
            land.box("ashlar" + tag, a, 29.5, FLOOR - 0.2, b, 30.8, high, dark_foot=0.3)
            if high == top:
                land.box("ashlar" + tag, a, 29.4, high, b, 30.92, high + 0.16)
                land.box("ashlar" + tag, a, 30.8, FLOOR - 0.2, b, 30.98, FLOOR + 0.55, faces="st")
        for post in np.arange(x0 + 1.4, x1 - 0.6, 3.1):
            if min(high for a, b, high in steps if a <= post < b) == top:
                land.box("ashlar" + tag, post, 30.8, FLOOR - 0.2, post + 0.6, 31.14, top - 0.35, dark_foot=0.25)
        land.blocked[land.rect(x0, 29.4, x1, 31)] = True
        land.marks.append((land.rect(x0, 29.5, x1, 31), (118, 108, 108)))
    for number, (x0, x1) in enumerate(((30.7, 32.0), (36.0, 37.3))):
        tag, middle = f"@post{number}", (x0 + x1) / 2
        land.box("ashlar" + tag, x0, 29.2, FLOOR - 0.2, x1, 31.0, FLOOR + 3.0, dark_foot=0.3)
        land.box("ashlar" + tag, x0 - 0.12, 29.08, FLOOR - 0.2, x1 + 0.12, 31.12, FLOOR + 0.5)
        land.box("ashlar" + tag, x0 - 0.14, 29.06, FLOOR + 3.0, x1 + 0.14, 31.14, FLOOR + 3.22)
        rounds = [(middle + 0.42 * math.cos(a) * (1 - a / 26), 30.1 + 0.42 * math.sin(a) * (1 - a / 26), FLOOR + 3.36 + a * 0.05) for a in np.linspace(0, 9.5, 34)]
        land.coil("worn_scales" + tag, rounds, [(r, r, r) for r in np.interp(np.arange(34), [0, 14], [0.04, 0.19])], sides=8, under=0.5)
        serpent_head(land, "worn_scales" + tag, (middle, 30.0, FLOOR + 4.05), (0.15 - 0.3 * number, 1, -0.25), 0.5)
        hinge = 32.02 if number == 0 else 35.86
        land.box("wood" + tag, hinge, 27.5, FLOOR, hinge + 0.12, 29.3, FLOOR + 2.3, shade=0.9)
        for z in (FLOOR + 0.4, FLOOR + 1.7):
            land.box("iron" + tag, hinge - 0.03, 27.45, z, hinge + 0.15, 29.3, z + 0.15)
        land.blocked[land.rect(x0 - 0.1, 29.1, x1 + 0.1, 31.1) | land.rect(hinge - 0.1, 27.4, hinge + 0.2, 29.3)] = True


# ── 집 ─────────────────────────────────────────────────

def stable(land):
    """마구간: 돌집 앞쪽에 칸 셋이 뚫렸고, 반쪽 문 너머로 어둠과 짚이 보인다."""
    tag = "@stable"
    land.gable("ashlar" + tag, "roof" + tag, 16, 32, 27, 36, FLOOR - 0.2, FLOOR + 2.5, FLOOR + 4.5)
    for i in range(3):
        x0 = 16.9 + i * 3.3
        land.box("iron" + tag, x0, 36.0, FLOOR, x0 + 2.4, 36.02, FLOOR + 1.95, faces="s", shade=0.1)
        for post in (x0 - 0.12, x0 + 2.4):
            land.box("wood" + tag, post, 35.95, FLOOR - 0.1, post + 0.14, 36.14, FLOOR + 2.1)
        land.box("wood" + tag, x0 - 0.2, 35.95, FLOOR + 1.95, x0 + 2.62, 36.18, FLOOR + 2.14)
        open_door = i == 1
        if open_door:
            land.box("wood" + tag, x0 - 0.05, 36.05, FLOOR + 0.06, x0 + 0.06, 37.1, FLOOR + 1.0, shade=0.9)
        else:
            land.box("wood" + tag, x0, 36.03, FLOOR + 0.06, x0 + 2.4, 36.12, FLOOR + 1.0, shade=0.92)
            land.beam("wood" + tag, (x0 + 0.1, 36.15, FLOOR + 0.16), (x0 + 2.3, 36.15, FLOOR + 0.9), 0.05, 0.12)
    land.box("ashlar" + tag, 24.6, 33.2, FLOOR + 3, 25.4, 34.0, FLOOR + 5.3)
    land.blocked[land.rect(15.8, 31.9, 27.2, 36.25) | land.rect(20, 36, 20.4, 37.2)] = True
    land.marks.append((land.rect(16, 32, 27, 36), (92, 100, 122)))


def storehouse(land):
    """지붕이 내려앉은 창고: 북쪽 문과 남쪽 문이 엇갈려, 안을 지나면 안뜰로 이어진다. 벽은 이가 빠졌고 들보만 걸려 있다."""
    tag = "@store"
    rng = np.random.default_rng(23)

    def ragged(x0, y0, x1, y1, tall, name):
        """윗줄이 들쭉날쭉한 벽."""
        lengthwise = x1 - x0 >= y1 - y0
        at, end = (x0, x1) if lengthwise else (y0, y1)
        while at < end - 0.02:
            long = min(rng.uniform(0.5, 0.95), end - at)
            high = FLOOR + tall + rng.choice([-0.4, 0.0, 0.0, 0.3])
            piece = (at, y0, at + long, y1) if lengthwise else (x0, at, x1, at + long)
            land.box("ashlar" + name, piece[0], piece[1], FLOOR - 0.2, piece[2], piece[3], high, dark_foot=0.3)
            at += long
        land.blocked[land.rect(x0 - 0.05, y0 - 0.05, x1 + 0.05, y1 + 0.05)] = True
        land.marks.append((land.rect(x0, y0, x1, y1), (118, 108, 108)))

    ragged(43.4, 28.2, 44.2, 37.0, 2.0, tag + "west")
    ragged(44.2, 28.2, 45.0, 29.0, 2.1, tag + "north")
    ragged(47.0, 28.2, 48.6, 29.0, 2.1, tag + "north")
    ragged(44.2, 36.2, 46.0, 37.0, 1.5, tag + "south")
    ragged(48.0, 36.2, 48.6, 37.0, 1.5, tag + "south")
    for door, y0 in ((45.0, 28.2), (46.0, 36.2)):                               # 문설주
        name = tag + ("north" if y0 < 30 else "south")
        for post in (door - 0.02, door + 1.88):
            land.box("wood" + name, post, y0 - 0.06, FLOOR - 0.1, post + 0.14, y0 + 0.86, FLOOR + 2.2)
        land.box("wood" + name, door - 0.15, y0 - 0.1, FLOOR + 2.2, door + 2.15, y0 + 0.9, FLOOR + 2.4)
    for i, (y0, sag) in enumerate(((30.6, 0.0), (32.6, -0.7), (34.7, 0.1))):    # 들보. 하나는 한쪽이 떨어졌다
        land.log(f"wood{tag}beam{i}", (43.7, y0, FLOOR + 2.15), (48.8, y0 + 0.15, FLOOR + 2.2 + sag), 0.13)


def smithy(land):
    """대장간: 굴뚝이 선 돌집 앞에 널지붕을 내달았다. 화덕과 모루는 그 앞에 나와 있다."""
    tag = "@smithy"
    land.gable("ashlar" + tag, "roof" + tag, 48.6, 28.2, 56, 33.2, FLOOR - 0.2, FLOOR + 2.6, FLOOR + 4.8)
    land.box("ashlar" + tag, 53.0, 29.4, FLOOR + 3, 54.4, 30.8, FLOOR + 6.4, dark_foot=0.2)
    land.box("ashlar" + tag, 52.85, 29.25, FLOOR + 6.4, 54.55, 30.95, FLOOR + 6.62)
    land.box("iron" + tag, 53.25, 29.65, FLOOR + 6.62, 54.15, 30.55, FLOOR + 6.64, faces="t", shade=0.1)
    # 내단 지붕: 널을 얹었다
    part = land.part("wood" + tag)
    y0, y1, high, low = 33.0, 36.4, FLOOR + 2.75, FLOOR + 2.0
    slope = (high - low) / (y1 - y0)
    size = math.hypot(slope, 1)
    planks = np.arange(48.5, 56.2, 0.62)
    rng = np.random.default_rng(31)
    for a in planks:
        lift, jut = rng.uniform(0, 0.05), rng.uniform(-0.12, 0.16)
        corners = [(a, y1 + jut, low + lift), (a + 0.58, y1 + jut, low + lift), (a + 0.58, y0, high + lift), (a, y0, high + lift)]
        run = math.hypot(y1 + jut - y0, high - low)
        u = rng.uniform(0, 8)
        part.quad(corners, (0, slope / size, 1 / size), [(u / hl.FACE_U, a / hl.FACE_V), (u / hl.FACE_U, (a + 0.58) / hl.FACE_V), ((u + run) / hl.FACE_U, (a + 0.58) / hl.FACE_V), ((u + run) / hl.FACE_U, a / hl.FACE_V)],
                  (rng.uniform(0.8, 1.0),) * 4)
        part.quad([(a, y1 + jut, low + lift - 0.09), (a + 0.58, y1 + jut, low + lift - 0.09), (a + 0.58, y1 + jut, low + lift), (a, y1 + jut, low + lift)], (0, 1, 0), hl.face_uvs(a, a + 0.58, 0, 0.09), (0.6,) * 4)
    land.beam("wood" + tag, (48.4, 36.1, low - 0.1), (56.3, 36.1, low - 0.1), 0.16, 0.18, 0.9)
    for post in (48.7, 52.3, 55.9):
        land.log("wood" + tag, (post, 36.1, FLOOR - 0.1), (post, 36.1, low - 0.1), 0.13)
        land.blocked[land.rect(post - 0.25, 35.9, post + 0.25, 36.4)] = True
    for x0, x1 in ((49.2, 51.6), (52.6, 55.4)):                                  # 처마 밑의 안쪽 벽: 문과 연장 선반
        land.box("wood" + tag, x0, 33.2, FLOOR + 0.02, x1, 33.26, FLOOR + 1.9, faces="s", shade=0.55)
    land.box("wood" + tag, 52.6, 33.2, FLOOR + 0.9, 55.4, 33.9, FLOOR + 1.0, shade=0.8)
    land.blocked[land.rect(48.6, 28.2, 56.05, 34.0)] = True
    land.marks.append((land.rect(48.6, 28.2, 56, 33.2), (92, 100, 122)))
    land.marks.append((land.rect(48.6, 33.2, 56, 36.4), (126, 96, 66)))


# ── 안뜰 ───────────────────────────────────────────────

def pond_rim(land):
    """못: 낮은 돌 테두리를 두르고, 가운데 물에서 돌뱀이 몸을 휘어 올렸다."""
    cx, cy, radius = POND
    part, count = land.part("ashlar"), 40
    inner, outer, top = radius - 0.08, radius + 0.42, FLOOR + 0.42
    ring = [(math.cos(2 * math.pi * i / count), math.sin(2 * math.pi * i / count)) for i in range(count + 1)]
    for i in range(count):
        (ax, ay), (bx, by) = ring[i], ring[i + 1]
        a, b = 2 * math.pi * outer * i / count, 2 * math.pi * outer * (i + 1) / count
        place = lambda r, x, y, z: (cx + r * x, cy + r * y, z)
        part.quad([place(outer, ax, ay, FLOOR - 0.1), place(outer, bx, by, FLOOR - 0.1), place(outer, bx, by, top), place(outer, ax, ay, top)], [(ax, ay, 0), (bx, by, 0), (bx, by, 0), (ax, ay, 0)], hl.face_uvs(-a, -b, 0, top - FLOOR + 0.1),
                  (0.75, 0.75, 1, 1))
        part.quad([place(outer, ax, ay, top), place(outer, bx, by, top), place(inner, bx, by, top), place(inner, ax, ay, top)], (0, 0, 1), hl.face_uvs(-a, -b, 0.04, 0.5))
        part.quad([place(inner, ax, ay, FLOOR - 0.8), place(inner, bx, by, FLOOR - 0.8), place(inner, bx, by, top), place(inner, ax, ay, top)], [(-ax, -ay, 0), (-bx, -by, 0), (-bx, -by, 0), (-ax, -ay, 0)],
                  hl.face_uvs(-a, -b, 1.0, 2.2), (0.5, 0.5, 0.9, 0.9))
    land.blocked[land.disc(cx, cy, outer + 0.1)] = True
    name, water = "worn_scales@pond", FLOOR - 0.55
    for arch, thick in (([(-1.5, 0.5, -0.4), (-1.3, 0.35, 0.35), (-0.75, 0.15, 0.75), (-0.25, 0.05, 0.3), (-0.05, 0.0, -0.4)], 0.24), ([(1.45, -0.2, -0.4), (1.3, -0.15, 0.1), (1.0, -0.1, 0.35), (0.75, -0.05, 0.05), (0.65, 0, -0.4)], 0.15)):
        way = hl.curve([(cx + a, cy + b, water + c) for a, b, c in arch], 0.12)
        land.coil(name, way, [(thick, thick, thick)] * len(way), sides=10, under=0.5, climbs=True)
    neck = hl.curve([(cx - 1.6, cy + 0.9, water - 0.4), (cx - 1.75, cy + 0.95, water + 0.5), (cx - 1.7, cy + 1.0, water + 1.25), (cx - 1.5, cy + 1.05, water + 1.7)], 0.1)
    land.coil(name, neck, [(0.23, 0.2, 0.2)] * len(neck), sides=10, under=0.6, climbs=True)
    serpent_head(land, name, (cx - 1.52, cy + 1.0, water + 1.72), (0.5, 1, -0.1), 0.42)


def on_tower(angle, out, z):
    """탑 둘레의 자리. angle은 남쪽에서 동쪽으로 잰 각(도)이다."""
    turn = math.radians(angle)
    return TOWER[0] + out * math.sin(turn), TOWER[1] + out * math.cos(turn), z


def snake_tower(land):
    """
    돌뱀이 감고 오른 탑. 마당에서는 아래쪽만 보이고, 올려다보는 장면(Chapter2.LookUpAtTheTower)에서 카메라가 꼭대기까지 오른다.
    몸은 정문 왼쪽 땅에서 시작해 서쪽으로 돌아 세 바퀴 반을 감고, 동쪽에서 지붕을 넘어 정문 쪽을 내려다본다.
    """
    cx, cy = TOWER
    body = [(9.3, 1.3, 9.2), (8.95, 9.75, 17.2), (8.6, 17.75, 23.6)]              # 반지름, 아래, 위(마당에서 잰 높이)
    land.tower("ashlar", cx, cy, 10.2, FLOOR - 0.3, FLOOR + 0.9, top="ashlar", sides=44)
    land.tower("ashlar", cx, cy, 9.85, FLOOR + 0.9, FLOOR + 1.3, top="ashlar", sides=44)
    for radius, low, high in body:
        land.tower("ashlar", cx, cy, radius, FLOOR + low, FLOOR + high, sides=44)
        land.tower("ashlar", cx, cy, radius, FLOOR + high, FLOOR + high + 0.2, flare=0.3, sides=44)
        land.tower("ashlar", cx, cy, radius + 0.3, FLOOR + high + 0.2, FLOOR + high + 0.55, top="ashlar", sides=44)
    land.cone("jade", cx, cy, 9.0, FLOOR + 24.1, FLOOR + 32.6, sides=36, jut=0.7)
    for angle, z in ((-25, 3.6), (25, 3.6), (-52, 3.9), (52, 3.9), (-16, 11.6), (20, 11.9), (52, 11.2), (-52, 12.2), (-20, 19.0), (14, 19.4), (48, 18.6), (-50, 19.6)):
        radius = next(r for r, low, high in body if low <= z < high)
        right = (math.cos(math.radians(angle)), -math.sin(math.radians(angle)), 0)
        land.plate("window", on_tower(angle, radius + 0.05, FLOOR + z), right, (0, 0, 1), 1.0, 1.5)
    clouds(land)
    porch(land)
    wing_door(land)

    # ── 몸 ──
    line, thick = [], []
    for angle in np.arange(-33, -1351, -4.0):
        gone = -33 - angle
        girth = 1.22 * min(1.0, 0.06 + gone / 130) ** 0.75
        z = np.interp(angle, [-1350, -1080, -720, -360, -310, -200, -110, -33], [27.6, 21.6, 14.4, 7.3, 6.1, 3.3, 1.35, 0.1])
        wall = 10.2 if z - girth < 0.9 else 9.85 if z - girth < 1.3 else next((r for r, low, high in body if z < high + 0.55), 9.7)
        line.append(on_tower(angle, wall + girth * 0.86, FLOOR + max(z, girth * 0.8)))
        thick.append(girth)
    neck = hl.curve([line[-1], (cx + 10.0, cy - 3.6, FLOOR + 31.0), (cx + 6.8, cy - 5.0, FLOOR + 34.6), (cx + 3.0, cy - 3.6, FLOOR + 36.6), (cx + 0.6, cy - 0.6, FLOOR + 36.9), (cx, cy + 1.4, FLOOR + 36.4)], 0.5)
    for i, at in enumerate(neck[1:]):
        line.append(tuple(at))
        thick.append(1.22 + 0.5 * i / len(neck))
    line = np.array(line)
    for _ in range(3):                                                          # 벽 두께가 바뀌는 데서 꺾이지 않게 고른다
        line[1:-1] = (line[:-2] + line[1:-1] * 2 + line[2:]) / 4
    land.coil("scales", line, [(r, r, r) for r in thick], sides=16, under=0.5, climbs=True)
    way, size, at = np.array((0, 1, -0.42)), 4.3, np.array((cx, cy + 0.6, FLOOR + 36.8))
    serpent_head(land, "scales", tuple(at), tuple(way), size)
    way = way / np.linalg.norm(way)
    over = np.cross((1.0, 0, 0), way) * np.array((1, 1, 1))
    over = over if over[2] > 0 else -over
    for sign in (-1, 1):
        spot = at + (way * 1.06 + np.array((sign, 0, 0)) * 0.60 + over * 0.47) * size
        right = np.array((0.80, -sign * 0.55, sign * -0.10))
        land.plate("eye", tuple(spot), tuple(right), tuple(over * 0.8 - way * 0.6), 1.7, 0.85)
    ground = [(px, py) for (px, py, pz), r in zip(line, thick) if pz - r < FLOOR + 1.6]
    for px, py in ground[::3]:
        land.blocked[land.disc(px, py, 1.3)] = True
    land.blocked[land.disc(cx, cy, 10.45) & ~land.rect(32.6, 18.35, 35.4, 20)] = True
    # 올려다보는 카메라가 따라갈 높이(걷지 못하는 탑 안쪽)
    land.walk_over[land.disc(34.5, 12.5, 2.5)] = FLOOR + 32.0
    land.marks.append((land.disc(cx, cy, 10.2), (74, 124, 108)))


def clouds(land):
    """
    탑 꼭대기를 올려다보는 장면에서만 보이는 구름 띠. 맵이 끝나는 줄을 덮는다.
    마당과 성벽 위를 걷는 카메라의 시선보다 높은 데 두어, 걸을 때는 보이지 않는다.
    """
    part = land.part("cloud", "fringe", shadows=False)
    x0, x1 = -45, 115
    for y, z, slide in ((-9.0, 9.0, 0.0), (-5.0, 10.0, 0.37), (-1.0, 11.6, 0.71), (2.2, 13.2, 0.18)):
        u0, u1 = x0 / 16 + slide, x1 / 16 + slide
        part.quad([(x0, y, z), (x1, y, z), (x1, y, z + 5), (x0, y, z + 5)], (0, 0, 1), [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])


def porch(land):
    """탑의 정문: 앞으로 나온 돌 현관에 두 짝 문. 박공에 돌뱀 머리가 앉았다."""
    front, back = 19.3, 17.0
    for x0, x1 in ((30.4, 32.6), (35.4, 37.6)):
        land.box("ashlar", x0, back, FLOOR - 0.2, x1, front, FLOOR + 4.3, dark_foot=0.3)
        land.box("ashlar", x0 - 0.1, back, FLOOR - 0.2, x1 + 0.1, front + 0.16, FLOOR + 0.55)
        middle = (x0 + x1) / 2
        land.tower("ashlar", middle, front + 0.34, 0.5, FLOOR - 0.1, FLOOR + 0.5, top="ashlar", sides=12)
        land.tower("ashlar", middle, front + 0.34, 0.36, FLOOR + 0.5, FLOOR + 3.6, sides=12)
        land.tower("ashlar", middle, front + 0.34, 0.36, FLOOR + 3.6, FLOOR + 3.95, flare=0.18, top="ashlar", sides=12)
        ring = [(middle + 0.46 * math.cos(a), front + 0.34 + 0.46 * math.sin(a), FLOOR + 0.7 + a * 0.17) for a in np.linspace(1.2, 16.5, 90)]
        land.coil("small_scales", ring, [(r, r, r) for r in np.interp(np.arange(90), [0, 30], [0.03, 0.13])], sides=8, under=0.6, climbs=True)
    land.box("ashlar", 32.6, back, FLOOR + 3.62, 35.4, front, FLOOR + 4.3, faces="snt")
    land.arch("ashlar", 32.6, 35.4, front, 18.2, FLOOR + 2.2, FLOOR + 3.62)
    land.box("ashlar", 30.2, back, FLOOR + 4.3, 37.8, front + 0.62, FLOOR + 4.55)
    side, tiles = land.part("ashlar"), land.part("jade")
    eaves, ridge = FLOOR + 4.55, FLOOR + 6.0
    side.add([(30.4, front + 0.4, eaves), (37.6, front + 0.4, eaves), (34, front + 0.4, ridge)], [(0, 1, 0)] * 3, [(30.4 / hl.FACE_U, eaves / hl.FACE_V), (37.6 / hl.FACE_U, eaves / hl.FACE_V), (34 / hl.FACE_U, ridge / hl.FACE_V)],
             [(255,) * 4] * 3, (0, 1, 2))
    for sign in (-1, 1):
        slope = (ridge - eaves) / 3.6
        size = math.hypot(slope, 1)
        edge, low = 34 + sign * 4.05, eaves - 0.45 * slope
        run = math.hypot(4.05, ridge - low)
        tiles.quad([(edge, front + 0.8, low), (edge, back - 1.5, low), (34, back - 1.5, ridge), (34, front + 0.8, ridge)], (sign * slope / size, 0, 1 / size), [(0, 0), (4.6 / 8, 0), (4.6 / 8, run / 8), (0, run / 8)], (0.85, 0.85, 1, 1))
        side.quad([(edge, front + 0.8, low - 0.18), (34, front + 0.8, ridge - 0.18), (34, front + 0.8, ridge), (edge, front + 0.8, low)], (0, 1, 0), hl.face_uvs(0, run, 0, 0.18), (0.7,) * 4)
    serpent_head(land, "small_scales", (34, front + 0.3, FLOOR + 5.0), (0, 1, -0.3), 0.55)
    for x0, x1 in ((32.6, 33.97), (34.03, 35.4)):
        land.box("wood", x0, 18.2, FLOOR, x1, 18.32, FLOOR + 3.62, faces="s", shade=0.92)
        for z in (FLOOR + 0.5, FLOOR + 1.5, FLOOR + 2.5):
            land.box("iron", x0, 18.32, z, x1, 18.36, z + 0.17, faces="st")
        knob = 33.75 if x0 < 33 else 34.25
        land.box("iron", knob - 0.09, 18.36, FLOOR + 1.12, knob + 0.09, 18.44, FLOOR + 1.36)
    land.blocked[land.rect(30.1, 16, 32.6, 20.2) | land.rect(35.4, 16, 37.9, 20.2)] = True
    door = land.rect(32.6, 18.35, 35.4, 20)
    land.floor[door], land.level[door] = True, FLOOR


def wing_door(land):
    """성벽 위 서쪽 끝, 탑 2층으로 드는 작은 문(탑 쪽에서 열린다). 2층을 지을 때 잇는다."""
    for x0, side in ((24.6, "s"), (43.0, "s")):
        land.box("ashlar", x0, 7.4, HIGH - 0.1, x0 + 0.9, 9.8, HIGH + 2.6, top="ashlar")
    land.box("wood", 24.5, 7.9, HIGH, 24.6, 9.3, HIGH + 2.0, faces="w", shade=0.9)


# ── 맵 자료 ────────────────────────────────────────────

# well은 우물 돌담 칸이다. 지하(castleUnder)가 생기기 전에는 밀면 잠금 문구가 뜬다.
POINTS = {
    "fromRoad": [(33, 45)], "gate": [(32, 49), (33, 49), (34, 49)], "keep": [(33, 18), (34, 18)], "fromKeep": [(33, 22)],
    "tail": [(59, 52), (60, 52), (61, 52)], "fromTail": [(60, 50)], "well": [(23, 39), (24, 39), (23, 40), (24, 40)],
    "guard": [(31, 21), (36, 21)], "npc": [(29, 43), (42, 23)], "courtyard": [(33, 28)], "side": [(10, 28), (57, 28)], "towerTop": [(34, 12)],
    "chest": [(18, 22), (46, 8), (10, 25), (46, 31), (7, 50)],
}
WARPS = [("gate", "castleRoad", "fromGate", "down"), ("tail", "castleRoad", "fromTail", "down"), ("keep", "castleHall", "entrance", "up")]
# 남쪽 성벽 → 건초 옆, 동쪽 성벽 → 대장간 옆
LEDGES = [(19.7, 50.1, 22.3, 51.1, "up", 47.6), (59.1, 33.1, 60.1, 34.9, "left", 57.5)]


if __name__ == "__main__":
    yard = build()
    kit.check(yard, POINTS, LEDGES, "fromRoad")
    if "check" not in sys.argv:
        yard.build()
        yard.save(FOLDER)
        kit.write_map(FOLDER, yard, "castleYard", "뱀성 바깥마당", POINTS, WARPS, LEDGES, TREES, PROPS)
