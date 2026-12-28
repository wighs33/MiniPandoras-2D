"""바깥마당에 세우는 소품의 밑그림. 하나씩 그려 Aseprite에서 다듬은 뒤 게임에 넣는다. 통·상자·바퀴처럼 벼랑길과 같은 부품은 castle_road_props에서 가져온다.

사용: python Tools/PixelGen/castle_yard_props.py <이름>     Docs/ArtUpgrade/PixelStudy/aseprite/props/<이름>_draft.png
"""
import math
import sys

import numpy as np

from castle_road_props import FOLDER, barrel, crate, lantern, shield, tube, wheel, wrap
from prop_forge import *  # noqa: F403


def bricks(wide, tall, gap=1):
    """돌 쌓기: u가 둘레, v가 높이. 줄마다 반 칸씩 어긋난다."""
    def look(u, v, seed):
        row = np.floor(v / tall)
        shift = u + wide * 0.5 * np.mod(row, 2) + 2.5 * noise(seed, row)
        block = np.floor(shift / wide)
        tone = rocky(u, v, seed) * 0.8 + 0.22 * (noise(seed + 3, block, row) - 0.5)
        up, along = v - row * tall, shift - block * wide
        tone = np.where((up < gap) | (along < gap), -0.34, np.where((up > tall - 1.6) | (along < gap + 1), tone + 0.09, tone))
        return tone
    return look


def shingles(wide, tall):
    """널기와: v는 용마루에서 내려온 길이."""
    def look(u, v, seed):
        row = np.floor(v / tall)
        shift = u + wide * 0.5 * np.mod(row, 2) + 3 * noise(seed, row)
        tile = np.floor(shift / wide)
        down, along = v - row * tall, shift - tile * wide
        tone = 0.26 * (noise(seed + 1, tile, row) - 0.5) + 0.5 * grain(v + 31 * tile, u, seed) - 0.05 + 0.10 * down / tall
        return np.where(along < 1, -0.32, np.where(down < 1.5, -0.26, np.where(down > tall - 1.3, tone + 0.12, tone)))
    return look


def ring(radius, angle, y=0.0):
    return radius * math.cos(angle), y, radius * math.sin(angle)


def well():
    """우물: 돌을 쌓은 둥근 테에 돌뱀이 감겨 머리를 얹었다. 널지붕 밑의 굴대에서 밧줄이 어둠 속으로 내려간다."""
    f = Forge(190, 230, yaw=-20, pitch=28, ground=48)
    outer, inner, tall = 53, 40, 42
    turn = 2 * math.pi
    f.sheet(lambda s, t: ring(outer + 5, turn * s, 7 * (1 - t)), 2, 48, STONE, bricks(17, 9), seed=3, bias=-0.02)
    f.sheet(lambda s, t: ring(outer + 5 - 6 * t, turn * s, 7), 1, 48, STONE, rocky, seed=4, bias=0.02)
    f.sheet(lambda s, t: ring(outer, turn * s, 7 + (tall - 14) * (1 - t)), 4, 48, STONE, bricks(15, 9.5), seed=5, bias=-0.01)
    f.sheet(lambda s, t: ring(outer + 3, turn * s, tall - 7 + 7 * (1 - t)), 1, 48, STONE, bricks(21, 30), seed=6, bias=0.05)
    f.sheet(lambda s, t: ring(outer + 3 - (outer + 3 - inner) * t, turn * s, tall), 1, 48, STONE, lambda u, v, s: np.where(np.mod(u, 17) < 1, -0.3, rocky(u, v, s)), seed=7, bias=0.08)
    f.sheet(lambda s, t: ring(inner, turn * s, tall - 38 * t), 6, 48, STONE, lambda u, v, s: bricks(14, 9)(u, v, s) - 0.016 * v, seed=8, bias=-0.12)
    f.rod((0, 5, 0), (0, 6, 0), inner + 2, ramp=STONE, look=plain, caps=plain, bias=-0.9)
    # 기둥과 굴대
    for x in (-48, 48):
        f.rod((x, tall - 2, 0), (x, 134, 0), 4.4, 3.8, WOOD, seed=x % 7, bias=0.03)
        f.rod((x, tall + 40, 0), (x * 0.62, 132, 0), 2.6, ramp=WOOD, seed=8)
    f.rod((-60, 96, 0), (54, 96, 0), 3.0, ramp=OLD_WOOD, seed=9)
    f.rod((-20, 96, 0), (20, 96, 0), 7.2, ramp=ROPE, look=lambda u, v, s: np.where(np.mod(u, 3) < 1, -0.2, 0.05), seed=2, caps=rings)
    f.rod((-60, 96, 0), (-60, 82, 5), 2.0, ramp=IRON, look=forged)
    f.rod((-60, 82, 5), (-72, 82, 5), 2.0, ramp=WOOD, seed=3, bias=0.1)
    f.cord([(4, 96, 7), (4, 60, 7), (4, 5, 7)], 1.2, bias=0.12)
    # 널지붕
    ridge, eave, half, wide = 168, 128, 38, 70
    for sign in (-1, 1):
        f.quad([(-wide, ridge, 0), (wide, ridge, 0), (wide, eave, sign * half), (-wide, eave, sign * half)], OLD_WOOD, shingles(12, 11), seed=4 + sign, bias=0.04)
        f.quad([(-wide, eave - 3, sign * half), (wide, eave - 3, sign * half), (wide, eave, sign * half), (-wide, eave, sign * half)], OLD_WOOD, plain, bias=-0.1)
    for x in (-wide, wide):
        for sign in (-1, 1):
            f.quad([(x, ridge - 6, 0), (x, eave - 6, sign * half), (x, eave + 1, sign * half), (x, ridge + 1, 0)], WOOD, grain, seed=6, bias=0.08)
        f.surface([(x * 0.94, eave, -half + 4), (x * 0.94, eave, half - 4), (x * 0.94, ridge - 5, 0)], [(eave, -half), (eave, half), (ridge, 0)], [(0, 1, 2)], WOOD, planks(8), 7, -0.08)
    f.rod((-wide - 3, ridge + 1, 0), (wide + 3, ridge + 1, 0), 3.2, ramp=WOOD, seed=12, bias=0.08)
    rng = np.random.default_rng(4)
    for middle, down, spread, count in ((-46, 0.93, 15, 9), (38, 0.60, 10, 6), (-8, 0.30, 7, 4), (60, 0.95, 7, 5)):      # 기와 끝에 앉은 이끼
        for _ in range(count):
            x, t, r = middle + rng.normal(0, spread * 0.6), down + rng.normal(0, 0.035), rng.uniform(2.6, 4.8)
            t = min(t, 0.99)
            f.ball((x, ridge - (ridge - eave) * t, half * t), (r * 1.3, 1.5, r), MOSS, furry, seed=int(r * 9), bias=-0.12, rows=6, sides=10)
    # 감긴 돌뱀: 꼬리는 바닥에서 시작해 테 위에 머리를 얹는다
    steps = 150
    f.count += 1
    body = f.count
    way = []
    for i in range(steps + 1):
        share = i / steps
        angle = math.pi * (1.15 - 2.62 * share)
        rise, out = min(1, share / 0.84), max(0, share - 0.84) / 0.16
        lift = 6 + (tall + 1) * rise ** 1.15 - 13 * out ** 1.8
        reach = outer + 5.5 - 8 * max(0, rise - 0.85) / 0.15 + 21 * out ** 1.2
        way.append(np.array(ring(reach, angle, lift)))
    scale = lambda u, v, s: 0.0 * u
    for i, (a, b) in enumerate(zip(way, way[1:])):
        thick = 1.4 + 4.6 * min(1, i / 45)
        tube(f, a, b, thick, ft.SCALE, body, bias=0.05 - 0.12 * (i % 6 == 0), look=scale)
    head = way[-1]
    f.count = body
    ahead = (way[-1] - way[-6]) / np.linalg.norm(way[-1] - way[-6])
    side = np.cross(ahead, (0, 1.0, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, ahead)
    for at, reach, bias in ((3, 9.6, 0.08), (8, 9.2, 0.10), (13, 7.6, 0.12), (18, 5.6, 0.12)):
        f.count = body
        f.ball(head + ahead * at, (reach, reach * 0.66, reach), ft.SCALE, plain, bias=bias, rows=10, sides=16)
    for sign in (-1, 1):                                                        # 눈두덩과 그 밑의 파인 눈
        brow = head + ahead * 8 + up * 5.4 + side * sign * 5.6
        f.ball(brow, (3.8, 2.0, 3.0), ft.SCALE, plain, bias=0.2, rows=6, sides=10)
        f.ball(brow + ahead * 2.4 - up * 2.2 + side * sign * 1.0, (2.2, 1.7, 2.2), ft.SCALE, plain, bias=-0.7, rows=6, sides=10)
        f.ball(head + ahead * 21.6 + side * sign * 2.2 + up * 1.4, (0.9, 0.9, 0.9), ft.SCALE, plain, bias=-0.7, rows=4, sides=6)
    jaw = [head + ahead * at + side * reach - up * 1.2 for at, reach in [(6, 9.6), (13, 8.4), (18, 6.4), (22.6, 3.2), (24, 0), (22.6, -3.2), (18, -6.4), (13, -8.4), (6, -9.6)]]
    for a, b in zip(jaw, jaw[1:]):
        f.rod(a, b, 0.7, ramp=ft.SCALE, look=plain, sides=5, caps=plain, bias=-0.6)
    # 두레박
    barrel(f, -30, tall, 36, 0.52, lid=False)
    f.rod((-30, tall + 16, 36), (-30, tall + 16.6, 36), 4.4, ramp=STONE, look=plain, sides=16, caps=plain, bias=-0.3)
    f.cord([(-30 + 5.4 * math.cos(a), tall + 16 + 9 * math.sin(a), 36) for a in np.linspace(0, math.pi, 9)], 0.7, IRON, bias=0.1)
    return f.finish()


FRUIT = ft.hexes("#4a1626", "#7d2029", "#b13a2e", "#d8603a", "#f0a05c")
PEAR = ft.hexes("#27401f", "#44672a", "#6c9038", "#9bb54c", "#cdd67a")
GLASS = ft.hexes("#14263a", "#1f4660", "#2f7286", "#5aa7a6", "#a9dcc8")
CLAY = ft.hexes("#331c1f", "#5a2f2a", "#864a36", "#ad6b48", "#cc9164", "#e2b98a")


def basket(f, x, y, z, radius, tall, seed, fill, count=11):
    """엮은 바구니에 과일을 수북이 담았다."""
    weave = lambda u, v, s: 0.24 * ((np.floor(u / 2.6) + np.floor(v / 4)) % 2 - 0.5) - 0.02
    f.rod((x, y, z), (x, y + tall, z), radius * 0.82, radius, HAY, weave, seed, sides=18, caps=plain, bias=-0.08)
    f.rod((x, y + tall - 1.4, z), (x, y + tall + 0.8, z), radius + 1.2, ramp=ROPE, look=plain, sides=18, caps=plain, bias=0.06)
    rng = np.random.default_rng(seed)
    for i in range(count):
        a, r = i * 2.4, radius * 0.78 * math.sqrt(i / count)
        size = rng.uniform(4.6, 5.3)
        f.ball((x + r * math.cos(a), y + tall + 6.5 - 7.5 * (r / radius) ** 2, z + r * math.sin(a)), (size, size * 0.94, size), fill, plain, bias=rng.uniform(-0.02, 0.12), rows=8, sides=12)


def bottle(f, x, y, z, tall, radius, ramp, seed=0):
    f.rod((x, y, z), (x, y + tall * 0.55, z), radius, ramp=ramp, look=plain, sides=14, caps=plain, bias=0.02)
    f.rod((x, y + tall * 0.55, z), (x, y + tall * 0.72, z), radius, radius * 0.38, ramp, plain, sides=14, caps=plain, bias=0.12)
    f.rod((x, y + tall * 0.72, z), (x, y + tall * 0.92, z), radius * 0.38, ramp=ramp, look=plain, sides=10, caps=plain, bias=0.05)
    f.rod((x, y + tall * 0.90, z), (x, y + tall, z), radius * 0.46, ramp=WOOD, look=plain, sides=10, caps=plain, bias=0.15)


def stall():
    """떠돌이 상인의 좌판: 줄무늬 차양 밑에 과일 바구니, 물약, 옷감, 항아리를 늘어놓았다."""
    f = Forge(270, 230, yaw=-17, pitch=24, ground=42)
    w, d, top = 84, 26, 46
    # 뒤 기둥과 선반
    for x in (-w, w):
        f.rod((x, -1, -d - 4), (x, 158, -d - 4), 3.4, 3.0, WOOD, seed=3 + x % 5, bias=0.03)
        f.rod((x, -1, d + 2), (x, 133, d + 2), 3.4, 3.0, WOOD, seed=4 + x % 5, bias=0.03)
    f.box(-w, 57, -d - 10, w, 60, -d - 1, WOOD, seed=6, bias=0.05)
    for i, (x, tall, r, ramp) in enumerate(((-62, 20, 6, GLASS), (-46, 24, 5, FRUIT), (-31, 18, 6.5, PEAR), (-15, 23, 5, GLASS), (34, 19, 6, FRUIT), (50, 23, 5, GLASS), (65, 18, 6, HAY))):
        bottle(f, x, 60, -d - 5, tall, r, ramp)
    f.ball((10, 68, -d - 5), (8.5, 8, 7), CLAY, plain, bias=0.05)
    f.rod((10, 74, -d - 5), (10, 78, -d - 5), 5, 6, CLAY, plain, caps=plain, bias=0.05)
    # 좌판: 널 상판에 천을 덮고 앞에 널을 댔다
    f.box(-w - 2, 4, d - 3, w + 2, top - 3, d, WOOD, planks(12, nails=0), seed=5, run="x", bias=-0.03)
    for x in (-w - 1, -28, 28, w - 4):
        f.box(x, 0, d - 1, x + 5, top - 2, d + 2.4, WOOD, seed=int(x) % 9, run="y", bias=0.08)
    f.box(-w - 5, top - 3, -d, w + 5, top, d + 5, WOOD, planks(9), seed=8, bias=0.05)
    f.box(-w - 2, 4, -d, -w + 1, top - 3, d, WOOD, planks(12), seed=9, run="z")

    def runner(s, t):
        """상판에 깔고 앞으로 늘어뜨린 천."""
        x = -34 + 66 * s
        if t < 0.55:
            return x, top + 0.8, -d + 4 + (2 * d + 2) * t / 0.55
        fall = (t - 0.55) / 0.45
        return x + 1.2 * math.sin(s * 14) * fall, top + 0.8 - 27 * fall, d + 6 + 1.5 * math.sin(s * 14) * fall
    border = lambda s, t: t > 0.93 or s < 0.04 or s > 0.96
    f.sheet(runner, 24, 24, CLOTH_WINE, woven, seed=3, bias=0.10, thing=700, where=lambda s, t: not border(s, t))
    f.sheet(runner, 24, 24, HAY, plain, seed=3, bias=0.0, thing=700, where=border)
    basket(f, -64, top, 6, 15, 12, 3, FRUIT)
    basket(f, 62, top, 4, 15, 12, 5, PEAR)
    # 옷감 두루마리
    for i, (y, z, ramp) in enumerate(((4.6, -8, CLOTH_CREAM), (4.6, 2, GLASS), (13, -3, CLOTH_WINE))):
        swirl = lambda u, v, s: np.where(np.mod(np.hypot(u, v), 2.2) < 0.9, -0.25, 0.08)
        f.rod((-26, top + y, z), (8, top + y, z), 4.8, ramp=ramp, look=lambda u, v, s: 0.05 * np.sin(v * 1.3), seed=i, sides=14, caps=swirl, bias=0.08)
    bottle(f, 18, top + 1, 12, 20, 5, GLASS)
    bottle(f, 28, top + 1, 6, 16, 5.5, FRUIT)
    f.ball((22, top + 7, -10), (8, 7, 7), CLAY, plain, bias=0.05)
    f.rod((22, top + 12, -10), (22, top + 16, -10), 4.4, 5.6, CLAY, plain, caps=plain, bias=0.08)
    # 저울
    f.rod((-6, top + 0.8, 18), (-6, top + 2.4, 18), 5, ramp=IRON, look=forged, caps=plain, bias=0.1)
    f.rod((-6, top + 2, 18), (-6, top + 21, 18), 1.0, ramp=IRON, look=plain, caps=plain, bias=0.15)
    f.rod((-16, top + 20, 18), (4, top + 18, 18), 0.9, ramp=IRON, look=plain, caps=plain, bias=0.2)
    for x, y in ((-16, 9), (4, 7)):
        f.ball((x, top + y, 18), (5, 2.0, 5), HAY, plain, bias=-0.05, rows=6, sides=12)
        for dx in (-4, 4):
            f.rod((x, top + y + 11, 18), (x + dx, top + y + 1, 18), 0.5, ramp=IRON, look=plain, sides=4, caps=plain)
    # 줄무늬 차양과 물결 자락
    half, high, low, reach = w + 12, 164, 136, d + 20
    faded = lambda u, v, s: 0.35 * woven(u, v, s)
    stripe = lambda s: int(s * 11) % 2 == 0
    awning = lambda s, t: (-half + 2 * half * s, high - (high - low) * t - 5 * math.sin(math.pi * t) - 1.8 * math.sin(math.pi * (s * 4 % 1)) * t, -d - 8 + (reach + d + 8) * t)
    fringe = lambda s, t: (-half + 2 * half * s, awning(s, 1)[1] + 1.5 - 12 * t * math.sqrt(max(0.05, 1 - (2 * ((s * 11) % 1) - 1) ** 2)), reach + 0.8)
    for cloth, on in ((CLOTH_WINE, True), (CLOTH_CREAM, False)):
        f.sheet(awning, 18, 110, cloth, faded, seed=4, bias=0.06 if on else 0.0, thing=800, where=lambda s, t, on=on: stripe(s) == on)
        f.sheet(fringe, 3, 110, cloth, faded, seed=4, bias=0.06 if on else 0.02, thing=801, where=lambda s, t, on=on: stripe(s) == on)
    f.rod((-half, high, -d - 8), (half, high, -d - 8), 2.2, ramp=WOOD, seed=5, bias=0.08)
    # 매달린 등불과 말린 풀
    f.rod((-54, 132, d + 12), (-54, 114, d + 12), 0.7, ramp=IRON, look=plain, caps=plain)
    lantern(f, -54, 106, d + 12)
    for x in (46, 58):
        f.rod((x, 128, d + 10), (x, 116, d + 10), 0.9, ramp=ROPE, look=plain, caps=plain)
        f.rod((x, 117, d + 10), (x + 1, 101, d + 10), 1.4, 5.0, MOSS, straw, seed=x, caps=plain, bias=-0.05)
    # 앞에 놓인 상자와 자루
    crate(f, w + 19, 0, 10, 28, 24, 26, 5, turn=12)
    f.ball((w + 17, 30, 10), (10, 8, 9), HIDE, furry, 3, 0.14, lump=0.2)
    f.rod((w + 17, 36, 10), (w + 19, 42, 10), 2.6, 5.0, HIDE, lambda u, v, s: 0.16 * np.sin(v * 1.6), caps=plain, bias=0.12)
    return f.finish()


def tuft(f, centre, way, long, wide, seed, count=16, ramp=HAY):
    """삐져나온 짚 다발."""
    rng = np.random.default_rng(seed)
    way = np.array(way, float) / np.linalg.norm(way)
    for _ in range(count):
        lean = way + rng.normal(0, 0.28, 3)
        start = np.array(centre) + rng.normal(0, wide * 0.4, 3)
        f.rod(start, start + lean * long * rng.uniform(0.6, 1.1), 1.2, 0.5, ramp, plain, sides=5, caps=plain, bias=rng.uniform(-0.12, 0.22))


def dummy():
    """연습용 허수아비: 짚을 채운 자루 몸통에 낡은 가죽 갑옷, 나무 투구를 쓰고 팔에는 방패를 걸었다. 칼자국이 났다."""
    f = Forge(150, 160, yaw=-16, pitch=22, ground=22)
    f.box(-20, -1, -4, 20, 5, 4, WOOD, seed=3, bias=0.02)
    f.box(-4, -1, -20, 4, 5, 20, WOOD, seed=4, run="z", bias=0.02)
    for x in (-13, 13):
        f.rod((x, 4, 0), (x * 0.2, 24, 0), 2.2, ramp=WOOD, seed=5)
    f.rod((0, 2, 0), (0, 118, 0), 3.6, ramp=WOOD, seed=6)
    f.rod((-42, 82, 0), (42, 82, 0), 3.2, ramp=WOOD, seed=7, bias=0.05)
    burlap = lambda u, v, s: 0.09 * ((np.floor(u / 2) + np.floor(v / 2)) % 2 - 0.5) + 0.20 * (smooth(s, u / 8, v / 11) - 0.5)
    f.ball((0, 62, 0), (19, 29, 14), HIDE, burlap, 3, 0.14, lump=0.10)
    for sign in (-1, 1):                                                        # 짚을 넣어 묶은 팔
        f.rod((sign * 10, 82, 0), (sign * 34, 82, 0), 8.5, 6.2, HIDE, burlap, seed=4 + sign, bias=0.12, caps=plain)
        f.rod((sign * 32, 82, 0), (sign * 35, 82, 0), 6.8, ramp=ROPE, look=plain, caps=plain, bias=0.08)
        tuft(f, (sign * 36, 82, 0), (sign, -0.15, 0.1), 11, 6, 5 + sign)
    # 가죽 가슴받이와 어깨끈
    def plate(s, t):
        a = math.pi * (0.08 + 0.84 * s)
        wide = 0.70 + 0.32 * math.sin(math.pi * min(1, 0.12 + 0.72 * t))
        return 20.0 * wide * math.cos(a) * -1, 86 - 36 * t + 5 * abs(s - 0.5) * (1 - t), 15.0 * wide * math.sin(a) + 1.0
    scratch = lambda u, v, s: furry(u, v, s) * 0.8 - 0.35 * (np.abs(u - 14 - v * 0.7) < 0.8) - 0.35 * ((np.abs(u - 40 + v * 0.55) < 0.8) & (v > 8) & (v < 27))
    f.sheet(plate, 12, 24, OILED_HIDE, scratch, seed=5, bias=0.14)
    for t in (0.03, 0.97):
        f.cord([tuple(np.array(plate(s, t)) * (1.02, 1, 1.02)) for s in np.linspace(0, 1, 17)], 1.0, IRON, bias=0.1)
    for x in (-9, 9):                                                           # 어깨끈과 버클
        f.cord([(x * 1.15, 82, 11), (x * 1.1, 91, 7), (x, 93, 0)], 2.0, OILED_HIDE, bias=0.18)
        f.ball((x * 1.15, 82, 12.5), (2.2, 2.2, 1.4), IRON, plain, bias=0.2, rows=6, sides=10)
    f.rod((0, 41, 0), (0, 46, 0), 16.0, ramp=ROPE, look=lambda u, v, s: np.where(np.mod(u, 2.6) < 1, -0.2, 0.05), sides=20, caps=plain, bias=0.05)
    tuft(f, (0, 38, 4), (0, -1, 0.2), 14, 13, 9, 34)
    # 머리: 자루에 짚을 채우고 투구를 씌웠다
    f.rod((0, 90, 0), (0, 94, 0), 6.5, ramp=ROPE, look=plain, caps=plain, bias=0.08)
    f.ball((0, 107, 0), (13.5, 15, 13), HIDE, burlap, 6, 0.34, lump=0.06)
    stitch = [(-6, 107), (6, 107)]
    for x, y in stitch:                                                         # 꿰맨 ×자 눈
        for a, b in (((-2.2, -2.2), (2.2, 2.2)), ((-2.2, 2.2), (2.2, -2.2))):
            f.rod((x + a[0], y + a[1], 13.4), (x + b[0], y + b[1], 13.4), 0.7, ramp=HIDE, look=plain, sides=5, caps=plain, bias=-0.6)
    f.rod((-5, 99.5, 12.6), (6, 100.5, 12.4), 0.7, ramp=HIDE, look=plain, sides=5, caps=plain, bias=-0.6)

    def pot(s, t):
        a, lat = 2 * math.pi * s, math.pi / 2 * t
        return 14.6 * math.sin(lat) * math.cos(a), 115 + 11 * math.cos(lat), 14.2 * math.sin(lat) * math.sin(a)
    f.sheet(pot, 10, 28, IRON, lambda u, v, s: forged(u, v, s) - 0.3 * (np.abs(u - 40 - v) < 0.7), seed=3, bias=0.10)
    f.cord([(15 * math.cos(a), 115, 14.6 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)], 1.4, IRON, bias=0.12)
    shield(f, 38, 74, 10, 14)
    # 박힌 화살 둘
    for x, y, dx, dy in ((-8, 72, -10, 6), (5, 58, 8, 9)):
        f.rod((x, y, 15), (x + dx, y + dy, 34), 0.9, ramp=HAY, look=plain, sides=5, caps=plain, bias=0.1)
        for k in (-1, 1):
            f.quad([(x + dx, y + dy, 34), (x + dx * 0.8, y + dy * 0.8, 30), (x + dx * 0.8 + 1.5, y + dy * 0.8 + 3 * k, 30), (x + dx + 1.5, y + dy + 3 * k, 35)], CLOTH_CREAM, plain, bias=0.1)
    return f.finish()


def target():
    """과녁: 짚을 감아 만든 둥근 과녁을 삼각 다리에 세웠다. 화살이 꽂혔다."""
    f = Forge(140, 150, yaw=-20, pitch=22, ground=26)
    for x, z in ((-34, 10), (34, 10)):
        f.rod((x, -1, z), (x * 0.16, 112, -8), 3.2, 2.6, WOOD, seed=4 + x % 3, bias=0.03)
    f.rod((0, -1, -40), (0, 106, -9), 3.0, 2.4, WOOD, seed=6)
    f.rod((-28, 26, 8), (28, 26, 8), 2.6, ramp=WOOD, seed=7)
    middle, tilt = np.array((0, 64, 6)), -10
    with f.push(tuple(middle), (tilt, 0, 0)):
        rope = lambda u, v, s: np.where(np.mod(np.hypot(u, v), 4.2) < 1, -0.22, 0.10 * (noise(s, np.floor(np.arctan2(v, u) * 9), np.floor(np.hypot(u, v) / 4.2)) - 0.5) + 0.04)
        side = lambda u, v, s: np.where(np.mod(u, 4) < 1, -0.2, 0.0)
        f.rod((0, 0, -6), (0, 0, 6), 37, ramp=HAY, look=side, sides=40, caps=rope, bias=0.02)
        for radius, ramp, z in ((29, CLOTH_WINE, 6.5), (20, CLOTH_CREAM, 7.0), (11, CLOTH_WINE, 7.5), (4.2, HAY, 8.0)):
            f.rod((0, 0, 6), (0, 0, z), radius, ramp=ramp, look=plain, sides=36, caps=lambda u, v, s: 0.5 * rope(u, v, s) + 0.06, bias=0.06)
        for a in (0.6, 2.5, 3.9, 5.6):
            f.box(35 * math.cos(a) - 2.2, 35 * math.sin(a) - 2.2, -7, 35 * math.cos(a) + 2.2, 35 * math.sin(a) + 2.2, 7.2, WOOD, plain, bias=0.0)
        for x, y, dx, dy in ((-3, 5, -5, 5), (12, -9, 4, 6), (-17, -13, -7, 4), (5, 20, 3, 7)):
            f.rod((x, y, 7), (x + dx, y + dy, 33), 0.9, ramp=WOOD, look=plain, sides=5, caps=plain, bias=0.15)
            for k in (0, 1.6, 3.1):
                f.quad([(x + dx, y + dy, 33), (x + dx * 0.72, y + dy * 0.72, 26), (x + dx * 0.72 + 3.4 * math.cos(k + 1), y + dy * 0.72 + 3.4 * math.sin(k + 1), 26), (x + dx + 3.4 * math.cos(k + 1), y + dy + 3.4 * math.sin(k + 1), 34)],
                       CLOTH_CREAM, plain, bias=0.12)
    return f.finish()


def haystack():
    """건초더미: 말뚝 둘레에 짚을 쌓고 쇠스랑을 꽂았다."""
    f = Forge(170, 150, yaw=-14, pitch=24, ground=34)
    rng = np.random.default_rng(8)

    def heap(s, t):
        a = 2 * math.pi * s
        lump = 1 + 0.05 * math.sin(3 * a + 1) + 0.035 * math.sin(7 * a + 6 * t)
        reach = 52 * (math.sin(math.pi / 2 * min(1, t * 1.02)) ** 0.72) * (1 - 0.10 * max(0, t - 0.8) / 0.2) * lump
        return reach * math.cos(a), 86 * (1 - t) ** 0.86 + 2 * math.sin(5 * a), reach * 0.86 * math.sin(a)
    strands = lambda u, v, s: 0.62 * (smooth(s, u / 1.4 + 2.2 * np.sin(v / 11), v / 10) - 0.5) + 0.16 * (smooth(s + 1, u / 11, v / 13) - 0.5)
    f.rod((0, 70, 0), (0, 104, 0), 2.8, 2.2, WOOD, seed=4, bias=0.08)
    f.sheet(heap, 26, 64, HAY, strands, seed=5, bias=-0.04)
    for _ in range(46):                                                         # 겉에 늘어진 다발
        s, t = rng.uniform(0.02, 0.5), rng.uniform(0.12, 0.96)
        a, b = np.array(heap(s, t)), np.array(heap(s + rng.uniform(-0.02, 0.02), min(1, t + 0.10)))
        out = np.array((a[0], 14, a[2]))
        out = out / np.linalg.norm(out)
        f.rod(a + out * 1.2, b + out * rng.uniform(1.0, 4.5), 1.5, 0.7, HAY, plain, sides=5, caps=plain, bias=rng.uniform(-0.06, 0.22))
    for _ in range(34):                                                         # 바닥에 흩어진 짚
        a, r = rng.uniform(0, math.pi), rng.uniform(48, 70)
        x, z, turn = r * math.cos(a), r * 0.8 * math.sin(a), rng.uniform(0, math.pi)
        f.rod((x, 0.7, z), (x + 8 * math.cos(turn), 1.0, z + 6 * math.sin(turn)), 0.8, ramp=HAY, look=plain, sides=5, caps=plain, bias=rng.uniform(-0.05, 0.2))
    with f.push((26, 34, 34), (-24, 0, 17)):                                    # 쇠스랑
        f.rod((0, 10, 0), (0, 74, 0), 1.7, ramp=WOOD, seed=9, bias=0.14)
        f.rod((-9, 10, 0), (9, 10, 0), 1.3, ramp=IRON, look=forged, bias=0.12)
        for x in (-9, -3, 3, 9):
            f.rod((x, 10, 0), (x, -12, 0), 1.1, 0.6, IRON, forged, bias=0.12)
    return f.finish()


COAL = ft.hexes("#0e0d14", "#191820", "#282731", "#3b3b47", "#555762", "#7c818a")
WATER = ft.hexes("#1b2c40", "#27465c", "#3a6a7c", "#5c97a0", "#a6d0c8")


def trough():
    """구유: 통나무 속을 파내고 물을 채웠다. 옆에는 짚을 담은 여물통을 붙였다."""
    f = Forge(170, 100, yaw=-18, pitch=28, ground=32)
    for x in (-46, 46):                                                         # 받침
        for z in (-14, 14):
            f.rod((x - 5, -1, z * 1.25), (x + 5, 24, -z * 0.8), 3.0, ramp=WOOD, seed=int(x + z) % 7)
    half, depth, low, high = 62, 17, 11, 34
    f.box(-half, low, -depth, half, low + 4, depth, WOOD, planks(9), seed=2)
    for z0, z1 in ((-depth - 3, -depth), (depth, depth + 3)):
        f.box(-half, low, z0, half, high, z1, WOOD, planks(11.5), seed=5 + int(z0) % 3, bias=0.04)
    for x0, x1 in ((-half - 1, -half + 3), (-2, 2), (half - 3, half + 1)):
        f.box(x0, low, -depth - 1, x1, high - (1 if x0 == -2 else 0), depth + 1, WOOD, grain, seed=7, run="z", bias=0.05)
    f.box(-half + 3, 27, -depth, -2, 28.5, depth, WATER, lambda u, v, s: 0.35 * (smooth(s, u / 13, v / 3) - 0.45), seed=4, bias=0.02)
    rng = np.random.default_rng(3)
    f.ball((31, 29, 0), (27, 10, 15), HAY, straw, 6, 0.0, lump=0.14)
    for _ in range(26):
        x, z, a = rng.uniform(6, 56), rng.uniform(-12, 12), rng.uniform(0, math.pi)
        y = 35 + 3 * (1 - abs(x - 31) / 27)
        f.rod((x, y, z), (x + 8 * math.cos(a), y, z + 5 * abs(math.sin(a))), 0.9, ramp=HAY, look=plain, sides=5, caps=plain, bias=rng.uniform(0, 0.25))
    for x in (-50, -14, 14, 50):                                                # 쇠테
        f.box(x - 2, low - 1, depth + 2.6, x + 2, high + 0.6, depth + 3.8, IRON, forged, bias=0.05)
        f.ball((x, high - 5, depth + 4.2), (1.3, 1.3, 0.8), IRON, plain, bias=0.3, rows=5, sides=8)
    for _ in range(9):                                                          # 발치에 흘린 짚
        x, z, a = rng.uniform(0, 66), rng.uniform(24, 36), rng.uniform(0, math.pi)
        f.rod((x, 0.7, z), (x + 8 * math.cos(a), 1.0, z + 5 * math.sin(a)), 0.8, ramp=HAY, look=plain, sides=5, caps=plain, bias=0.1)
    return f.finish()


def forge():
    """화덕: 돌을 쌓은 불자리에 숯불이 벌겋고, 위에는 연기를 모으는 고깔, 옆에는 가죽 풀무가 붙었다."""
    f = Forge(210, 220, yaw=-22, pitch=24, ground=46)
    w, d, top = 46, 34, 48
    f.box(-w - 3, 0, -d - 3, w + 3, 8, d + 3, STONE, bricks(19, 9), seed=3, bias=0.0)
    f.box(-w, 8, -d, w, top - 5, d, STONE, bricks(16, 9), seed=5, bias=0.02)
    f.box(-w - 3, top - 5, -d - 3, w + 3, top, d + 3, STONE, bricks(23, 30), seed=7, bias=0.06)
    # 앞면의 재 구멍
    f.box(-14, 10, d - 1, 14, 28, d + 0.6, COAL, plain, bias=-0.4)
    f.rod((-14, 28, d - 0.6), (14, 28, d - 0.6), 3.6, ramp=STONE, look=lambda u, v, s: np.where(np.mod(u, 7) < 1, -0.3, 0.0), bias=0.05)
    f.ball((0, 11, d + 2), (12, 4, 4), COAL, rocky, 4, 0.05, lump=0.2)
    # 뒷벽과 고깔
    f.box(-w, top, -d - 2, w, 96, -d + 6, STONE, bricks(16, 9), seed=9, bias=0.0)
    for x in (-w + 5, w - 5):
        f.box(x - 5, top, -d + 6, x + 5, 92, -d + 24, STONE, bricks(12, 9), seed=11, bias=0.02)
    lower, upper = [(-w - 4, 92, -d - 4), (w + 4, 92, -d - 4), (w + 4, 92, 20), (-w - 4, 92, 20)], [(-14, 138, -d - 4), (14, 138, -d - 4), (14, 138, -8), (-14, 138, -8)]
    f.box(-w - 5, 88, -d - 5, w + 5, 93, 21, IRON, forged, bias=0.06)
    for i in range(4):
        j = (i + 1) % 4
        f.quad([upper[i], upper[j], lower[j], lower[i]], STONE, bricks(15, 9), seed=13 + i, bias=0.03)
    f.box(-15, 136, -d - 5, 15, 170, -7, STONE, bricks(13, 9), seed=17, bias=0.02)
    f.box(-18, 168, -d - 8, 18, 173, -4, STONE, rocky, seed=19, bias=0.08)
    # 숯불
    rng = np.random.default_rng(5)
    f.ball((0, top - 2, -2), (34, 9, 24), COAL, rocky, 3, -0.02, lump=0.15)
    f.ball((0, top + 2, 0), (23, 8, 16), EMBER, lambda u, v, s: 0.9 * (smooth(s, u / 4, v / 4) - 0.5), 4, 0.04)
    for i in range(30):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.04, 1))
        x, z = 32 * r * math.cos(a), -2 + 23 * r * math.sin(a)
        hot = r < 0.62 and i % 3
        f.stone((x, top + 7.5 - 6 * r * r, z), (4.6, 3.8, 4.4), i + 2, EMBER if hot else COAL, 8, 0.0, bias=0.10 if hot else 0.12)
    # 달군 쇠막대와 집게
    f.rod((26, top + 7, 34), (4, top + 9, 2), 1.7, ramp=IRON, look=forged, bias=0.1)
    f.rod((10, top + 8.5, 11), (3, top + 9.2, 1), 1.9, ramp=EMBER, look=plain, bias=0.55)
    # 풀무: 두 널 사이의 주름 가죽
    with f.push((-w - 32, 34, 4), (0, 0, 4)):
        for x in (-16, 14):
            for z in (-9, 9):
                f.rod((x, -36, z), (x, -5, z), 2.4, ramp=WOOD, seed=int(x + z) % 5)
        f.box(-22, -7, -12, 18, -3.5, 12, WOOD, planks(8), seed=3, bias=0.05)
        for k in range(4):
            y = -3 + k * 5.2
            f.box(-17 - k * 1.2 + (k % 2) * 2, y, -10 + (k % 2) * 1.6, 16, y + 4.6, 10 - (k % 2) * 1.6, HIDE, furry, seed=k + 2, bias=0.10 - 0.10 * (k % 2))
        with f.push((0, 19, 0), (0, 0, 6)):
            f.box(-26, -1, -12, 18, 2.5, 12, WOOD, planks(8), seed=4, bias=0.08)
            f.rod((-26, 1, 0), (-42, 5, 0), 2.0, ramp=WOOD, seed=6, bias=0.1)
        f.rod((17, 4, 0), (36, 6, 0), 5.0, 2.6, IRON, forged, bias=0.05)
    return f.finish()


def anvil():
    """모루: 쇠테를 두른 그루터기 위의 모루에 망치를 얹었다."""
    f = Forge(130, 110, yaw=-24, pitch=26, ground=28)
    f.rod((0, -2, 0), (0, 32, 0), 24, 21, WOOD, lambda u, v, s: grain(u * 2, v * 1.2, s) - 0.14 * (smooth(s, u / 30, v / 3.4) < 0.24), seed=4, sides=26, cap_ramp=HAY)
    for y in (5, 25):
        f.rod((0, y, 0), (0, y + 3.4, 0), 24.6 - y * 0.09, ramp=IRON, look=forged, sides=26, caps=plain, bias=0.02)
    f.box(-17, 32, -11, 17, 37, 11, IRON, forged, seed=3, bias=0.02)
    f.box(-10, 37, -7, 10, 47, 7, IRON, forged, seed=4, bias=-0.04)
    f.box(-19, 46, -9.5, 23, 58, 9.5, IRON, forged, seed=5, bias=0.08, top=(IRON, lambda u, v, s: 0.22 + forged(u, v, s)))
    f.count += 1
    horn = f.count
    way = [(-18, 52.6, 0), (-26, 53.4, 0), (-34, 54.6, 0), (-41, 56, 0), (-46, 57.4, 0)]
    for (a, b), (r0, r1) in zip(zip(way, way[1:]), ((8.2, 6.8), (6.8, 5.0), (5.0, 3.0), (3.0, 0.8))):
        f.count = horn - 1
        f.rod(a, b, r0, r1, IRON, forged, seed=5, sides=14, caps=plain, bias=0.12)
    f.box(17, 57.6, -2, 21, 58.6, 2, COAL, plain, bias=-0.3)
    with f.push((4, 60.5, 2), (0, 28, 0)):                                      # 망치
        f.rod((-2, 1.2, 0), (32, 1.2, 0), 1.8, ramp=WOOD, seed=8, bias=0.15)
        f.box(-8, -2, -8, 1, 5, 8, IRON, forged, seed=6, bias=0.12)
    with f.push((25, 12, 13), (12, 0, -12)):                                    # 기대 둔 집게
        for sign in (-1, 1):
            f.rod((sign * 5, -13, 0), (0, 10, sign * 0.8), 1.3, ramp=IRON, look=forged, bias=0.12)
            f.rod((0, 10, sign * 0.8), (sign * 3.4, 20, 0), 1.4, ramp=IRON, look=forged, bias=0.12)
            f.rod((sign * 3.4, 20, 0), (sign * 0.8, 26, 0), 1.2, ramp=IRON, look=forged, bias=0.12)
    return f.finish()


def grindstone():
    """숫돌: 틀에 걸린 둥근 돌을 발판으로 돌린다. 물받이가 달렸고 칼 한 자루를 기대 놓았다."""
    f = Forge(130, 130, yaw=-32, pitch=24, ground=30)
    for z in (-13, 13):
        f.box(-34, 36, z - 2.6, 34, 42, z + 2.6, WOOD, seed=4 + z % 3, bias=0.05)
        for x in (-29, 29):
            f.rod((x * 1.16, -1, z * 1.2), (x, 38, z), 3.0, 2.8, WOOD, seed=int(x + z) % 7)
        f.rod((-31, 14, z * 1.12), (31, 14, z * 1.12), 2.0, ramp=WOOD, seed=9)
    f.box(-33, 34, -13, -29, 40, 13, WOOD, seed=6, run="z")
    f.box(29, 34, -13, 33, 40, 13, WOOD, seed=7, run="z")
    chip = lambda u, v, s: 0.13 * (smooth(s, u / 6, v / 5) - 0.5) - 0.10 * (np.mod(np.hypot(u, v), 9) < 1)
    f.rod((0, 46, -5.5), (0, 46, 5.5), 27, ramp=STONE, look=lambda u, v, s: 0.10 * (smooth(s, u / 2, v / 8) - 0.5) + 0.04, seed=3, sides=36, caps=chip, bias=0.04)
    f.rod((0, 46, -18), (0, 46, 20), 2.2, ramp=IRON, look=forged, bias=0.06)
    f.rod((0, 46, 5), (0, 46, 7), 6.0, ramp=IRON, look=forged, sides=16, caps=plain, bias=0.05)
    for z in (-13, 13):
        f.box(-4.5, 41, z - 3, 4.5, 50, z + 3, IRON, forged, seed=5, bias=0.0)
    f.rod((0, 46, 20), (9, 34, 20), 1.7, ramp=IRON, look=forged, bias=0.1)
    f.rod((9, 34, 20), (9, 34, 28), 1.9, ramp=WOOD, seed=3, bias=0.12)
    f.rod((9, 34, 22), (14, 7, 22), 0.9, ramp=ROPE, look=plain, bias=0.1)
    f.box(-16, 5, 18, 22, 7.5, 27, WOOD, planks(5), seed=8, bias=0.08)
    f.box(-20, 22, -9, 20, 25, 9, WOOD, planks(6), seed=11, bias=-0.05)
    with f.push((-32, 0, 22), (-16, 0, -14)):                                   # 기댄 칼
        blade = [(-2.6, 2, 0), (0, -4, 0), (2.6, 2, 0), (2.6, 38, 0), (-2.6, 38, 0)]
        f.surface(blade, [(p[1], p[0]) for p in blade], [(0, 1, 2), (0, 2, 3), (0, 3, 4)], IRON, lambda u, v, s: np.where(np.abs(v) < 0.8, -0.18, 0.06), 3, 0.24)
        f.box(-7, 38, -1.6, 7, 41, 1.6, HAY, plain, bias=0.0)
        f.rod((0, 41, 0), (0, 51, 0), 1.8, ramp=CLOTH_WINE, look=lambda u, v, s: np.where(np.mod(u, 2.6) < 1, -0.15, 0.05), bias=0.05)
        f.ball((0, 53, 0), (2.6, 2.6, 2.6), HAY, plain, bias=0.05, rows=6, sides=10)
    return f.finish()


def coal():
    """숯더미: 낮은 널 울 안에 숯을 쌓고 삽을 꽂았다."""
    f = Forge(150, 110, yaw=-20, pitch=28, ground=34)
    rng = np.random.default_rng(12)
    f.box(-46, 0, -28, 46, 30, -24, WOOD, planks(10), seed=3, bias=-0.02)
    f.box(-46, 0, -28, -42, 24, 26, WOOD, planks(8), seed=4, run="z", bias=0.0)
    f.box(42, 0, -28, 46, 24, 26, WOOD, planks(8), seed=5, run="z", bias=0.02)
    f.box(-46, 0, 24, 46, 10, 28, WOOD, planks(10), seed=6, bias=0.05)
    for x in (-44, 44):
        for z in (-26, 26):
            f.box(x - 3.4, -1, z - 3.4, x + 3.4, 33 if z < 0 else 26, z + 3.4, WOOD, seed=int(x + z) % 5, run="y", bias=0.08)
    f.box(-42, 0, -24, 42, 3, 24, COAL, rocky, seed=9, bias=-0.15)
    f.ball((0, 14, -3), (40, 15, 22), COAL, rocky, 5, -0.1)
    for i in range(110):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0, 1))
        x, z = 38 * r * math.cos(a), -3 + 24 * r * math.sin(a)
        y = 5 + 24 * math.sqrt(max(0, 1 - r * r * 0.96))
        size = rng.uniform(3.4, 6.0)
        f.stone((x, y, z), (size, size * 0.8, size * 0.9), i + 40, COAL, 8, 0.0, bias=rng.uniform(-0.04, 0.10))
    for x, z, s in ((-30, 37, 4.2), (-20, 41, 3.2), (12, 36, 4.6), (34, 39, 3.6), (52, 30, 4.0)):
        f.stone((x, 2, z), (s, s * 0.8, s), int(s * 7) + 3, COAL, 8, 0.0, bias=0.05)
    with f.push((16, 26, 10), (-14, 0, -16)):                                   # 삽
        f.rod((0, -2, 0), (0, 46, 0), 1.8, ramp=WOOD, seed=7, bias=0.14)
        f.rod((-6, 46, 0), (6, 46, 0), 1.8, ramp=WOOD, seed=8, bias=0.14)
        f.sheet(lambda s, t: (-7.5 + 15 * s, 4 - 18 * t, 2.4 * math.cos((s - 0.5) * 3)), 6, 8, IRON, forged, seed=4, bias=0.14)
    return f.finish()


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:]:
        image = crop(globals()[name]())
        image.save(FOLDER / f"{name}_draft.png")
        colours = len(np.unique(np.asarray(image)[..., :3].reshape(-1, 3), axis=0))
        print(name, image.size, f"{image.size[0] / 64:.2f} × {image.size[1] / 64:.2f}m", "색", colours)


if __name__ == "__main__":
    main()
