"""벼랑길에 세우는 소품의 밑그림. 하나씩 그려 Aseprite에서 다듬은 뒤 게임에 넣는다.

사용: python Tools/PixelGen/castle_road_props.py <이름>     Docs/ArtUpgrade/PixelStudy/aseprite/props/<이름>_draft.png
"""
import math
import sys
from pathlib import Path

import numpy as np

from prop_forge import *  # noqa: F403

FOLDER = Path(__file__).resolve().parents[2] / "Docs/ArtUpgrade/PixelStudy/aseprite/props"


def stakes():
    """울짱: 끝을 깎은 통나무 일곱을 가로대 둘에 밧줄로 묶었다."""
    f = Forge(150, 110, yaw=-14, size=1.2)
    rng = np.random.default_rng(3)
    for y, z in ((24, -8), (50, -9)):
        f.rod((-62, y + 1, z), (62, y - 1, z), 3.4, 3.0, OLD_WOOD, seed=y)
    for i in range(7):
        x = -52 + i * 17.4 + rng.uniform(-1.5, 1.5)
        tall, thick, lean = rng.uniform(62, 78), rng.uniform(6.6, 8.0), rng.uniform(-2.5, 2.5)
        f.rod((x, -3, 0), (x + lean, tall, 3), thick, thick * 0.92, WOOD, seed=i * 3 + 1, caps=plain, bias=0.05)
        f.rod((x + lean, tall, 3), (x + lean * 1.2, tall + 15, 4), thick * 0.92, 0.7, WOOD, whittled, i * 3 + 2, caps=plain, bias=0.2)
        for y in (24, 50):
            wrap(f, (x + lean * y / tall, y, y / tall * 3), thick + 0.6, turns=2 + (i + y) % 2)
    return f.finish()


def whittled(u, v, seed):
    """칼로 깎은 면."""
    return 0.13 * (np.floor(v / 5 + noise(seed, np.floor(u / 7)) * 0.5) % 2) - 0.05


def wrap(f, centre, radius, turns=3, slant=2.4, ramp=ROPE):
    """통나무를 감은 밧줄. 앞쪽 반 바퀴만 그린다."""
    x, y, z = centre
    for k in range(turns):
        points = []
        for i in range(9):
            angle = math.pi * i / 8
            points.append((x - radius * math.cos(angle), y + (k - (turns - 1) / 2) * 3.1 + slant * (i / 8 - 0.5), z + radius * math.sin(angle)))
        f.count += 1
        thing = f.count
        for a, b in zip(points, points[1:]):
            tube(f, a, b, 1.15, ramp, thing, bias=0.12 - 0.05 * k)


def tube(f, a, b, radius, ramp, thing, bias=0.0, look=plain):
    before = f.count
    f.count = thing - 1
    f.rod(a, b, radius, ramp=ramp, look=look, sides=6, caps=plain, bias=bias)
    f.count = before


def tent():
    """병사의 천막: 가운데 기둥에서 내려온 줄무늬 천, 걷어 올린 문자락, 말뚝과 당김줄, 꼭대기의 뱀 깃발."""
    f = Forge(210, 200, yaw=-20, pitch=22, ground=22, size=1.75)
    sides, top, wall, wide, eave = 8, 112, 40, 60, 66

    def ring(s, radius, y):
        angle = 2 * math.pi * s + math.pi / 8
        return radius * math.cos(angle), y, radius * math.sin(angle)

    def roof(s, t):
        panel = s * sides % 1
        sag = 1 - 0.10 * math.sin(math.pi * panel) * t
        drop = 0.09 * math.sin(math.pi * t)
        return ring(s, (4 + (eave - 4) * t) * sag, top - (top - wall) * (t - drop * 1.2))

    def skirt(s, t):
        panel = s * sides % 1
        fold = 1 + 0.035 * math.sin(panel * math.pi * 6) * t - 0.07 * math.sin(math.pi * panel)
        return ring(s, (wide + 3 * t) * fold, wall * (1 - t))

    seam = lambda u, v, seed: woven(u, v, seed) + weave_seams(u / f.size, eave, sides)
    f.sheet(skirt, 6, 96, CLOTH_CREAM, seam, seed=4, thing=900, bias=-0.04, where=lambda s, t: not door(s, t))
    f.sheet(roof, 14, 96, CLOTH_CREAM, seam, seed=3, thing=901, bias=0.02, where=lambda s, t: t < 0.80 and t > 0.12)
    f.sheet(roof, 28, 96, CLOTH_WINE, seam, seed=3, thing=901, bias=0.08, where=lambda s, t: t > 0.80 or t < 0.12)
    # 문 안의 어둠과 젖혀 묶은 자락
    f.sheet(lambda s, t: ring(0.03 + 0.2 * s, wide - 9, 42 * (1 - t)), 4, 10, CLOTH_WINE, plain, bias=-0.42)

    def flap(s, t):
        gather = 1 - 0.75 * math.sin(math.pi * min(1, t * 1.15)) ** 2 if t < 0.87 else 0.72
        return ring(0.205 - 0.075 * s * gather, wide + 4 - 3 * abs(s - 0.5), 41 * (1 - t))
    f.sheet(flap, 12, 8, CLOTH_CREAM, lambda u, v, seed: 0.16 * np.sin(u * 0.9) + woven(u, v, seed), seed=6, bias=0.06)
    f.ball(ring(0.186, wide + 6, 20), (4, 2, 3), ROPE, bias=0.05)

    # 처마 자락
    def valance(s, t):
        tooth = abs((s * sides * 3) % 1 - 0.5) * 2
        return ring(s, (eave + 0.8) * (1 - 0.10 * math.sin(math.pi * (s * sides % 1))), wall + 1 - (11 - 7 * tooth) * t)
    f.sheet(valance, 2, 192, CLOTH_WINE, seed=8, bias=0.12)
    pole(f, 0, top - 6, 0, 20, 2.0)
    for angle in (0.36, 0.56, 0.88, 0.02):
        x, y, z = ring(angle, eave, wall + 1)
        ox, _, oz = ring(angle, eave + 24, 0)
        f.cord([(x, y, z), ((x + ox) / 2, y * 0.42, (z + oz) / 2), (ox, 2, oz)], 0.75, bias=0.1)
        f.rod((ox, -2, oz), (ox * 1.04, 8, oz * 1.04), 1.9, 1.5, WOOD, seed=5, bias=0.12)
    flag(f, 0, top + 13, 0, 32, 16)
    return f.finish()


def weave_seams(u, eave, sides):
    """천 조각을 이은 줄."""
    wide = 2 * math.pi * eave * 0.62 / sides
    return np.where(np.mod(u + 2, wide) < 1.1, -0.2, 0.0)


def door(s, t):
    return 0.045 < s < 0.205


def pole(f, x, y, z, tall, radius):
    f.rod((x, y, z), (x, y + tall, z), radius, radius * 0.8, WOOD, seed=9)
    f.ball((x, y + tall + 1, z), (2.6, 2.8, 2.6), HAY, bias=0.05)


def flag(f, x, y, z, long, tall, ramp=CLOTH_WINE):
    """바람에 날리는 제비꼬리 깃발."""
    shape = lambda s, t: (x + 1 + long * s, y - tall * t * (1 - 0.35 * s) - 2.2 * math.sin(s * 6) - 3 * s, z + 3 * math.sin(s * 6.5))
    f.sheet(shape, 4, 16, ramp, seed=2, bias=0.1, where=lambda s, t: abs(t - 0.5) * 2 > (s - 0.72) / 0.28)


def barracks():
    """막사: 통나무 기둥에 널벽을 두르고 짚을 인 오두막. 문에는 가죽 발, 옆에는 등불과 방패."""
    f = Forge(270, 250, yaw=-24, pitch=24, ground=46, size=1.9)
    w, d, wall, ridge, jut = 72, 46, 66, 114, 9
    board = planks(9, nails=0)
    # 벽: 앞벽의 문 자리는 비운다
    for x0, x1 in ((-w, -20), (16, w)):
        f.box(x0, 0, d - 4, x1, wall, d, WOOD, lambda u, v, s: board(u, v, s), seed=2, run="y", bias=-0.02)
    f.box(-20, 53, d - 4, 16, wall, d, WOOD, board, seed=5, run="x", bias=-0.02)
    f.box(-w, 0, -d, -w + 4, wall, d, WOOD, board, seed=3, run="y")
    f.box(w - 4, 0, -d, w, wall, d, WOOD, board, seed=4, run="y")
    f.box(-20, 0, d - 22, 16, 55, d - 20, WOOD, plain, bias=-0.5)
    for x in (-w, w):                                       # 박공벽
        f.surface([(x, wall, -d), (x, wall, d), (x, ridge - 3, 0)], [(wall, -d), (wall, d), (ridge, 0)], [(0, 1, 2)], WOOD, board, 6)
    for x, z in ((-w, d), (w, d), (-w, -d), (w, -d), (-20, d + 1), (16, d + 1)):
        f.rod((x, -2, z), (x, wall - 7, z), 4.2, 3.8, OLD_WOOD, seed=int(x + z) % 7, bias=0.02)
    f.rod((-w - 6, wall - 12, d + 1), (w + 6, wall - 12, d + 1), 3.2, ramp=OLD_WOOD, seed=8)
    # 짚 지붕: 세 겹
    slope = (ridge - wall) / d
    for sign in (1, -1):
        for layer in range(4):
            t0, t1 = layer / 4, (layer + 1) / 4 + 0.05
            lift = 5.5 - layer * 0.3
            shape = lambda s, t, t0=t0, t1=t1, lift=lift, sign=sign: roof_place(s, t0 + (t1 - t0) * t, w, d, wall, ridge, jut, lift + 2.5 * t, sign)
            f.sheet(shape, 4, 30, THATCH, lambda u, v, seed: straw(v, u, seed), seed=layer + 3, bias=-0.04 + 0.1 * (sign < 0))
            ragged = lambda s, t, t1=t1, lift=lift, sign=sign: fringe_place(s, t, t1, w, d, wall, ridge, jut, lift, sign)
            f.sheet(ragged, 2, 120, THATCH, lambda u, v, seed: straw(v, u, seed), seed=layer + 9, bias=-0.12)
    f.rod((-w - jut, ridge + 5, 0), (w + jut, ridge + 5, 0), 5, ramp=THATCH, look=straw, seed=4, caps=plain, bias=0.05)
    for x in range(-w - 4, w + 8, 22):
        f.rod((x - 5, ridge - 8, 14), (x + 4, ridge + 13, -4), 1.7, ramp=WOOD, seed=x % 5, bias=0.1)
        f.rod((x - 5, ridge - 8, -14), (x + 4, ridge + 13, 4), 1.7, ramp=WOOD, seed=x % 7, bias=0.1)
    # 가죽 발과 뱀 방패, 등불
    f.sheet(lambda s, t: (-18 + 18 * s, 53 - 46 * t - 2 * math.sin(s * 9), d - 1 + 3 * math.sin(s * 9)), 8, 16, HIDE, furry, seed=7, bias=0.02)
    shield(f, 50, 34, d + 2)
    f.rod((26, 50, d), (26, 50, d + 12), 1.4, ramp=IRON)
    lantern(f, 26, 40, d + 11)
    # 발치의 장작더미
    for row, count in ((0, 5), (1, 4), (2, 3)):
        for i in range(count):
            f.rod((-w + 8 + i * 9 + row * 4.5, 4 + row * 7.6, d + 4), (-w + 8 + i * 9 + row * 4.5, 4 + row * 7.6, d + 20), 4.4, ramp=WOOD, seed=row * 7 + i, cap_ramp=HAY)
    return f.finish()


def roof_place(s, t, w, d, wall, ridge, jut, lift, sign):
    along = -w - jut + 2 * (w + jut) * s
    z = (d + jut) * t
    y = ridge - (ridge - wall) / d * z + lift - 2.0 * math.sin(math.pi * s)
    return along, y, sign * z


def fringe_place(s, t, at, w, d, wall, ridge, jut, lift, sign):
    x, y, z = roof_place(s, at, w, d, wall, ridge, jut, lift + 2.5, sign)
    tooth = 2.5 + 3.5 * float(noise(5, np.array(s * 60), np.array(at * 9)))
    return x, y - tooth * t, z + 0.4 * t * sign


def shield(f, x, y, z, radius=13):
    """둥근 나무 방패: 쇠테와 똬리 튼 뱀 무늬."""
    with f.push((x, y, z), (-8, 0, 0)):
        f.rod((0, 0, 0), (0, 0, 2.5), radius, ramp=CLOTH_WINE, look=plain, sides=24, caps=lambda u, v, s: planks(6)(u, v, s) * 0.5 + 0.12)
        points = [(radius * math.cos(a), radius * math.sin(a), 2.5) for a in np.linspace(0, 2 * math.pi, 25)]
        for a, b in zip(points, points[1:]):
            f.rod(a, b, 1.5, ramp=IRON, look=forged, sides=6, caps=plain, bias=0.12)
        coil = [((8.5 - a * 0.95) * math.cos(a), (8.5 - a * 0.95) * math.sin(a), 3.2) for a in np.linspace(0, 6.6, 20)]
        for a, b in zip(coil, coil[1:]):
            f.rod(a, b, 1.1, ramp=HAY, look=plain, sides=6, caps=plain, bias=0.25)


def lantern(f, x, y, z):
    f.box(x - 3.6, y - 5, z - 3.6, x + 3.6, y + 4, z + 3.6, EMBER, plain, bias=0.55)
    for px in (-3.8, 3.8):
        for pz in (-3.8, 3.8):
            f.rod((x + px, y - 5.5, z + pz), (x + px, y + 5, z + pz), 0.8, ramp=IRON, look=plain, sides=5)
    f.box(x - 4.8, y - 6.5, z - 4.8, x + 4.8, y - 5, z + 4.8, IRON, forged)
    f.rod((x, y + 4, z), (x, y + 9, z), 5.8, 1.0, IRON, forged, caps=plain, bias=0.1)


def wheel(f, radius, thick=5.0, spokes=8, seed=0, gone=()):
    """바퀴: 가운데가 원점이고 굴대가 z축이다."""
    ring = [(radius * math.cos(a), radius * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 25)]
    f.count += 1
    rim = f.count
    for i, (a, b) in enumerate(zip(ring, ring[1:])):
        if i in gone:
            continue
        a, b = np.array(a), np.array(b)
        mid = (a + b) / 2
        out = mid / np.linalg.norm(mid)
        for r0, r1, ramp, bias in ((-4.5, 0, WOOD, 0.06), (0, 1.4, IRON, 0.06)):
            p = [a + out * r0, b + out * r0, b + out * r1, a + out * r1]
            for z in (thick / 2, -thick / 2):
                f.quad([(*c[:2], z) for c in p], ramp, grain if ramp is WOOD else forged, seed + i // 6, bias, thing=rim)
            f.quad([(*p[3][:2], thick / 2), (*p[2][:2], thick / 2), (*p[2][:2], -thick / 2), (*p[3][:2], -thick / 2)], ramp, forged, seed, bias, thing=rim)
            f.quad([(*p[0][:2], thick / 2), (*p[1][:2], thick / 2), (*p[1][:2], -thick / 2), (*p[0][:2], -thick / 2)], ramp, plain, seed, bias - 0.1, thing=rim)
    for k in range(spokes):
        angle = 2 * math.pi * (k + 0.3) / spokes
        if int(angle / (2 * math.pi) * 24) in gone:
            f.rod((0, 0, 0), (radius * 0.55 * math.cos(angle), radius * 0.55 * math.sin(angle), 0), 1.9, 1.2, WOOD, seed=seed + k)
        else:
            f.rod((0, 0, 0), ((radius - 3) * math.cos(angle), (radius - 3) * math.sin(angle), 0), 1.9, 1.7, WOOD, seed=seed + k)
    f.rod((0, 0, -thick * 0.8), (0, 0, thick * 0.9), 4.8, ramp=WOOD, seed=seed + 20)
    f.rod((0, 0, thick * 0.9), (0, 0, thick * 0.9 + 1.5), 2.2, ramp=IRON, look=forged, caps=plain)


def cart():
    """부서진 수레: 한쪽 바퀴가 빠져 주저앉았고, 짚더미와 통이 쏟아졌다."""
    f = Forge(230, 170, yaw=-28, pitch=26, ground=40, size=1.2)
    with f.push((0, 24, 0), (0, 0, -13)):
        for z in (-24, 24):
            f.box(-52, -3, z - 2.5, 88 if z > 0 else 80, 3, z + 2.5, WOOD, seed=3 + z)
        f.box(-52, 3, -27, 46, 6, 27, WOOD, planks(9, nails=0), seed=4, run="z", bias=0.02)
        for x in (-50, -18, 14, 44):
            for z in (-26, 26):
                f.rod((x, 0, z), (x + (3 if z > 0 else 0), 30, z * 1.1), 2.1, ramp=WOOD, seed=int(x) % 5, bias=0.06)
        for z in (-28.5, 28.5):
            f.box(-54, 10, z - 1.3, 47, 17, z + 1.3, WOOD, seed=9)
            f.box(-54, 21, z - 1.3, 18 if z > 0 else 47, 28, z + 1.3, WOOD, seed=11, bias=0.04)
        f.box(-55, 8, -27, -52.5, 28, 27, WOOD, planks(7), seed=6, run="z")
        f.ball((-14, 13, 0), (34, 17, 21), HAY, straw, 5, 0.02, lump=0.16)
        f.ball((-32, 18, 3), (17, 14, 17), HAY, straw, 7, 0.04, lump=0.2)
        f.rod((-10, 0, -34), (-10, 0, 34), 3, ramp=OLD_WOOD)
    with f.push((-12, 24, 35)):
        wheel(f, 25, seed=2)
    with f.push((74, 5, 40), (-74, 14, 0)):                 # 빠져 누운 바퀴
        wheel(f, 23, seed=5, gone=(3, 4, 5, 6))
    with f.push((46, 9, 46), (0, 36, 90)):
        barrel(f, 0, -11, 0, 0.82)
    rng = np.random.default_rng(6)
    for _ in range(26):
        x, z = rng.uniform(16, 92), rng.uniform(20, 58)
        angle = rng.uniform(0, math.pi)
        f.rod((x, 0.8, z), (x + 9 * math.cos(angle), 1.2, z + 6 * math.sin(angle)), 0.7, ramp=HAY, look=plain, sides=5, caps=plain, bias=0.2)
    return f.finish()


def barrel(f, x, y, z, size=1.0, ramp=WOOD, lid=True):
    """배가 부른 나무 통."""
    heights = np.linspace(0, 32, 9)
    reach = [(9.5 + 2.8 * math.sin(math.pi * h / 32)) * size for h in heights]
    for h0, h1, r0, r1 in zip(heights, heights[1:], reach, reach[1:]):
        f.count = max(f.count, 0)
    f.count += 1
    thing = f.count
    stave = lambda u, v, s: np.where(np.mod(v, 5.2) < 1, -0.24, 0.16 * (noise(s, np.floor(v / 5.2)) - 0.5) + 0.5 * grain(u, v, s))
    places, uvs, normals, sides = [], [], [], 20
    for h, r in zip(heights, reach):
        for i in range(sides + 1):
            a = 2 * math.pi * i / sides
            places.append((x + r * math.cos(a), y + h * size, z + r * math.sin(a)))
            uvs.append((h, a * 11.5 * size))
            normals.append((math.cos(a), 0.25 * (h - 16) / 16, math.sin(a)))
    wide = sides + 1
    triangles = [t for r in range(8) for i in range(sides) for t in ((r * wide + i, r * wide + i + 1, (r + 1) * wide + i + 1), (r * wide + i, (r + 1) * wide + i + 1, (r + 1) * wide + i))]
    f.surface(places, uvs, triangles, ramp, stave, 3, 0.04, normals, thing)
    for h in (3.5, 9.5, 22.5, 28.5):
        r = (9.5 + 2.8 * math.sin(math.pi * h / 32)) * size + 0.7
        f.rod((x, y + (h - 1.2) * size, z), (x, y + (h + 1.2) * size, z), r, ramp=IRON, look=forged, sides=20, caps=plain, bias=0.05)
    if lid:
        f.rod((x, y + 30 * size, z), (x, y + 31.5 * size, z), 8.8 * size, ramp=ramp, look=plain, sides=20, caps=lambda u, v, s: planks(5)(u, v, s) + 0.02)


def ballista():
    """쇠뇌: 바퀴 달린 틀에 얹은 큰 활. 화살 하나가 걸려 있고 옆에 화살통이 섰다."""
    f = Forge(230, 190, yaw=-34, pitch=26, ground=42, size=1.6)
    for x in (-22, 22):
        with f.push((x + (7 if x > 0 else -7), 17, 2), (0, 90, 0)):
            wheel(f, 17, seed=3 + x, spokes=6)
        f.box(x - 3.5, 12, -42, x + 3.5, 20, 40, WOOD, seed=5 + x, run="z", bias=0.02)
    for z in (-36, 0, 34):
        f.box(-24, 13, z - 3.5, 24, 19, z + 3.5, WOOD, seed=7 + z)
    f.rod((-34, 17, 2), (34, 17, 2), 2.6, ramp=IRON, look=forged)
    for x in (-14, 14):                                     # 받침 다리
        f.rod((x, 18, -10), (x * 0.45, 50, 2), 3.4, 3.0, WOOD, seed=12)
        f.rod((x, 18, 22), (x * 0.45, 46, 6), 3.0, 2.6, WOOD, seed=13)
    with f.push((0, 50, 4), (-11, 0, 0)):
        f.box(-5.5, -4, -46, 5.5, 4, 52, WOOD, seed=15, run="z", bias=0.05)
        f.box(-1.4, 4, -44, 1.4, 5.2, 50, IRON, plain, bias=-0.25)
        f.box(-9, -6, 30, 9, 7, 40, IRON, forged, bias=0.04)
        arm = [(x, 1.5, 38 - (abs(x) / 62) ** 1.8 * 26) for x in np.linspace(-62, 62, 21)]
        for i, (a, b) in enumerate(zip(arm, arm[1:])):
            out = abs(i - 9.5) / 10
            f.rod(a, b, 3.9 - 2.0 * out, ramp=OLD_WOOD if 3 < i < 16 else IRON, look=grain if 3 < i < 16 else forged, seed=4, sides=8, caps=plain, bias=0.05)
        for x in (-30, -18, 18, 30):
            z = 38 - (abs(x) / 62) ** 1.8 * 26
            f.rod((x - 1.8, 1.5, z), (x + 1.8, 1.5, z), 4.2, ramp=ROPE, look=plain, sides=10, caps=plain, bias=0.08)
        nock = (0, 5.6, -20)
        for tip in (arm[0], arm[-1]):
            f.rod(tip, nock, 0.8, ramp=ROPE, look=plain, sides=6, caps=plain, bias=0.25)
        f.rod((0, 6.6, -24), (0, 6.6, 56), 1.7, ramp=HAY, look=grain, seed=3, bias=0.0)
        f.rod((0, 6.6, 56), (0, 6.6, 68), 4.2, 0.4, IRON, forged, caps=plain, bias=0.16, sides=8)
        for angle in (90, 210, 330):
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            f.quad([(c * 1.5, 6.6 + s * 1.5, -24), (c * 6, 6.6 + s * 6, -27), (c * 6, 6.6 + s * 6, -14), (c * 1.5, 6.6 + s * 1.5, -8)], CLOTH_WINE, plain, bias=0.15)
        f.rod((-11, -1, -40), (11, -1, -40), 3.0, ramp=WOOD, seed=2)
        for x in (-11, 11):
            f.rod((x, -9, -40), (x, 9, -40), 1.3, ramp=IRON, look=forged)
    # 화살통
    bx, bz = -62, 30
    barrel(f, bx, 0, bz, 0.86, lid=False)
    for i, (dx, dz, tall) in enumerate(((-4, -2, 58), (3, -4, 64), (0, 3, 55), (5, 3, 60), (-3, 5, 62))):
        f.rod((bx + dx, 6, bz + dz), (bx + dx * 1.9, tall - 8, bz + dz * 1.7), 1.1, ramp=HAY, look=plain, sides=6, caps=plain)
        f.rod((bx + dx * 1.9, tall - 8, bz + dz * 1.7), (bx + dx * 2.05, tall, bz + dz * 1.8), 2.6, 0.3, IRON, plain, caps=plain, bias=0.14, sides=6)
    return f.finish()


def ram():
    """공성추: 가죽을 덮은 지붕 밑에 뱀 머리 모양 쇠를 씌운 통나무가 사슬로 매달렸다. 바퀴 하나는 부서졌다."""
    f = Forge(290, 230, yaw=-32, pitch=25, ground=52, size=1.25)
    long, half, post, ridge = 70, 34, 66, 96
    for z in (-half, half):
        f.box(-long, 16, z - 4, long, 25, z + 4, WOOD, seed=3 + z)
        for x in (-long + 8, 0, long - 8):
            f.box(x - 4, 25, z - 3.5, x + 4, post, z + 3.5, WOOD, seed=int(x) % 6 + 2, run="y", bias=0.02)
        f.box(-long - 4, post, z - 4, long + 4, post + 7, z + 4, WOOD, seed=9 + z, bias=0.03)
        f.rod((-long + 12, 27, z), (-6, post - 2, z), 2.8, ramp=WOOD, seed=6)
        f.rod((long - 12, 27, z), (6, post - 2, z), 2.8, ramp=WOOD, seed=7)
    for x in (-long + 6, long - 6):
        f.box(x - 4, 16, -half, x + 4, 23, half, WOOD, seed=4, run="z")
        for z in (-half, half):
            f.rod((x, post + 6, z), (x, ridge + 2, 0), 3.2, ramp=WOOD, seed=5)
    f.rod((-long - 14, ridge + 3, 0), (long + 14, ridge + 3, 0), 3.8, ramp=WOOD, seed=8, bias=0.05)
    # 가죽 지붕: 여러 장을 겹쳐 못으로 박았다
    for sign in (-1, 1):
        for i in range(4):
            x0 = -long - 10 + i * (2 * long + 20) / 4 - 3
            x1 = x0 + (2 * long + 20) / 4 + 7

            def hide(s, t, x0=x0, x1=x1, i=i, sign=sign):
                torn = (3.5 * math.sin(s * 9 + i * 2) + 4 * float(noise(i + 3, np.array(s * 8), np.array(0.0)))) * t
                return x0 + (x1 - x0) * s, ridge + 10 + i % 2 - (ridge - post + 4 - torn) * t - 1.6 * math.sin(math.pi * s) * t, sign * (half + 12) * t
            f.sheet(hide, 10, 12, OILED_HIDE, furry, seed=i * 5 + 2 + sign, bias=0.05 + 0.05 * (i % 2))
            for s in (0.12, 0.88):
                x, y, z = hide(s, 0.93)
                f.ball((x, y + 0.6, z), (1.5, 1.5, 1.5), IRON, bias=0.2, rows=5, sides=8)
    # 매달린 통나무와 뱀 머리 쇠
    f.rod((-64, 40, 0), (72, 40, 0), 9.5, ramp=WOOD, seed=20, bias=0.03, sides=18)
    for x in (-52, -20, 22, 54):
        f.rod((x - 2.5, 40, 0), (x + 2.5, 40, 0), 10.4, ramp=IRON, look=forged, sides=18, caps=plain, bias=0.05)
    for x in (-36, 38):
        for z in (-1, 1):
            links = [(x, 48 + i * 6.5, z * (9 - i * 0.7)) for i in range(8)]
            for i, (a, b) in enumerate(zip(links, links[1:])):
                f.rod(a, b, 1.7 if i % 2 else 1.1, ramp=IRON, look=plain, sides=6, caps=plain, bias=0.12)
    f.rod((70, 40, 0), (80, 40, 0), 10.5, 12, IRON, forged, seed=3, sides=16, caps=plain, bias=0.02)
    f.count += 1
    skull = f.count
    for at, reach in (((86, 40, 0), (13, 12.5, 17)), ((99, 39.5, 0), (14, 9.5, 12)), ((109, 38.5, 0), (9, 7.5, 9))):
        f.count = skull - 1
        f.ball(at, reach, IRON, forged, 5, 0.1)
    for z in (-1, 1):
        f.rod((80, 49, z * 12), (101, 46, z * 7.5), 3.4, 2.0, IRON, forged, seed=6, bias=0.2, sides=8)
        f.ball((94, 42.5, z * 13), (3.4, 2.2, 1.6), EMBER, plain, bias=0.35, rows=6, sides=8)
        jaw = [(84, 35, z * 16.6), (94, 34, z * 13.4), (104, 34, z * 10), (114, 35.5, z * 6)]
        for a, b in zip(jaw, jaw[1:]):
            f.rod(a, b, 0.9, ramp=IRON, look=plain, sides=6, caps=plain, bias=-0.6)
    for x, gone in ((-48, ()), (48, (2, 3, 4, 5, 6))):
        with f.push((x, 19, half + 9)):
            wheel(f, 20, seed=x % 7, gone=gone)
    return f.finish()


def campfire():
    """모닥불 자리: 돌을 두른 재 위에 장작을 세우고 솥을 걸었다. 불꽃은 게임이 붙인다."""
    f = Forge(150, 130, yaw=-12, pitch=30, ground=36)
    f.ball((0, -3, 0), (30, 6, 30), ft.hexes("#17131a", "#26202a", "#3a3238", "#544a4a", "#716560"), rocky, 4, -0.12)
    for i in range(11):
        a = 2 * math.pi * i / 11 + 0.2
        f.stone((33 * math.cos(a), 3, 33 * math.sin(a)), (8.5 + 2 * math.sin(i * 5), 7.5 + 1.6 * math.sin(i * 3), 7.5), i + 3, STONE, 9, 0.0, bias=-0.02)
    for i, a in enumerate((0.3, 1.35, 2.5, 3.7, 4.9)):
        f.rod((21 * math.cos(a), 1, 21 * math.sin(a)), (-4 * math.cos(a), 20, -4 * math.sin(a)), 3.9, 3.0, WOOD, seed=i + 2, cap_ramp=EMBER, caps=lambda u, v, s: rings(u, v, s) * 0.4 + 0.15)
    f.ball((0, 5, 0), (11, 4, 11), EMBER, rocky, 5, 0.12)
    top = (0, 78, 0)
    for a in (0.5, 2.6, 4.7):
        f.rod((40 * math.cos(a), -1, 40 * math.sin(a)), (top[0] - 5 * math.cos(a), top[1] + 7, top[2] - 5 * math.sin(a)), 2.1, 1.7, OLD_WOOD, seed=int(a * 3), bias=0.04)
    f.ball((0, 80, 0), (4.6, 3.6, 4.6), ROPE, lambda u, v, s: np.where(np.mod(v + u * 0.3, 2.6) < 1, -0.2, 0.04), bias=0.05)
    f.rod((0, 75, 0), (0, 52, 0), 0.9, ramp=IRON, look=plain, sides=6, caps=plain, bias=0.1)
    f.ball((0, 36, 0), (15, 12, 15), IRON, forged, 3, 0.02)
    f.rod((0, 43, 0), (0, 46, 0), 14.6, 15.4, IRON, forged, sides=20, caps=plain, bias=0.08)
    f.rod((0, 45.4, 0), (0, 46.3, 0), 12.4, ramp=HAY, look=plain, sides=20, caps=plain, bias=-0.12)
    handle = [(15 * math.cos(a), 45 + 9 * math.sin(a), 0) for a in np.linspace(0, math.pi, 13)]
    f.cord(handle, 0.9, IRON, bias=0.1)
    return f.finish()


def stump():
    """그루터기: 도끼가 박혔고 뿌리가 뻗었다. 옆구리에 버섯이 돋았다."""
    f = Forge(120, 110, yaw=-16, pitch=30, ground=30)
    for i, a in enumerate((0.2, 1.1, 2.1, 3.0, 4.2, 5.3)):
        way = np.array((math.cos(a), 0, math.sin(a)))
        f.rod(way * 10 + (0, 11, 0), way * 35 + (0, -1, 0), 8, 2.2, WOOD, seed=i + 3, caps=plain, bias=-0.02)
    f.rod((0, -3, 0), (0, 27, 0), 22, 19.5, WOOD, lambda u, v, s: grain(u * 2.2, v * 1.2, s) - 0.16 * (smooth(s, u / 30, v / 3.4) < 0.24), seed=4, sides=26, cap_ramp=HAY)
    for x, y, z, r in ((-17, 14, 14, 6), (-13, 8, 18, 5), (-19, 21, 9, 4)):
        f.ball((x, y, z), (r, r * 0.42, r), CLOTH_CREAM, plain, bias=0.1, rows=6, sides=12)
    f.ball((8, 27, -6), (11, 2.6, 8), MOSS, furry, 6, 0.05)
    with f.push((5, 27, 5), (0, 24, -34)):
        f.rod((0, 2, 0), (0, 52, 0), 1.9, 2.2, WOOD, seed=11, bias=0.12)
        f.surface([(-3, 0, 1.6), (3, 0, 1.6), (12, -7, 0), (12, 13, 0), (3, 9, 1.6), (-3, 9, 1.6)], [(0, 0), (6, 0), (15, -7), (15, 13), (6, 9), (0, 9)], [(0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)], IRON, forged, 5, 0.16)
        f.box(-4, 0, -1.7, 3, 9, 1.7, IRON, forged, bias=0.06)
    return f.finish()


def boulders():
    """이끼 앉은 바위 셋."""
    f = Forge(150, 110, yaw=0, pitch=26, ground=28, size=1.6)
    f.stone((-14, 14, -6), (33, 34, 24), 12, moss=0.55, facets=18)
    f.stone((26, 8, 6), (22, 20, 18), 5, moss=0.45, facets=14)
    f.stone((-40, 4, 16), (12, 11, 10), 9, moss=0.4, facets=11)
    return f.finish()


def slab():
    """비스듬히 솟은 바위 하나."""
    f = Forge(110, 120, yaw=0, pitch=24, ground=22, size=1.6)
    with f.push((0, 20, 0), (0, 0, 13)):
        f.stone((0, 6, 0), (24, 44, 20), 21, moss=0.5, facets=15)
    f.stone((22, 4, 12), (13, 11, 11), 6, moss=0.5, facets=11)
    return f.finish()


def supplies():
    """보급품: 통 둘, 상자 둘, 자루 하나, 기대 놓은 방패."""
    f = Forge(170, 130, yaw=-26, pitch=27, ground=34, size=1.15)
    crate(f, -28, 0, -10, 32, 30, 28, 3)
    crate(f, -24, 30, -9, 24, 21, 21, 7, turn=17)
    barrel(f, 14, 0, -12, 1.1)
    barrel(f, 40, 0, 6, 0.95)
    burlap = lambda u, v, s: 0.10 * ((np.floor(u / 2) + np.floor(v / 2)) % 2 - 0.5) + 0.22 * (smooth(s, u / 7, v / 11) - 0.5) - 0.2 * (np.abs(u - 26 - 3 * np.sin(v / 4)) < 0.6)
    f.ball((-4, 11, 26), (15, 13, 11), HIDE, burlap, 3, 0.10, lump=0.22)
    f.rod((-3, 20, 26), (0, 29, 26), 3.6, 7.0, HIDE, lambda u, v, s: 0.16 * np.sin(v * 1.6), caps=plain, bias=0.10)
    f.rod((-3, 21.5, 26), (-2.5, 23.5, 26), 5.0, ramp=ROPE, look=plain, caps=plain, bias=0.1)
    shield(f, 27, 13, 24, 12)
    return f.finish()


def crate(f, x, y, z, w, h, d, seed, turn=0):
    with f.push((x, y, z), (0, turn, 0)):
        f.box(-w / 2, 0, -d / 2, w / 2, h, d / 2, WOOD, planks(6.2), seed=seed, bias=0.03)
        for sx in (-1, 1):
            for sz in (-1, 1):
                px, pz = sx * (w / 2 - 1.4), sz * (d / 2 - 1.4)
                f.box(px - 2.4, -0.5, pz - 2.4, px + 2.4, h + 0.6, pz + 2.4, WOOD, seed=seed + 3, run="y", bias=0.09)
        for level in (1.6, h - 1.6):
            f.box(-w / 2, level - 2, d / 2 - 1, w / 2, level + 2, d / 2 + 1.2, WOOD, seed=seed + 5, bias=0.1)
            f.box(w / 2 - 1, level - 2, -d / 2, w / 2 + 1.2, level + 2, d / 2, WOOD, seed=seed + 6, run="z", bias=0.06)
        f.rod((-w / 2 + 3, 4, d / 2 + 0.6), (w / 2 - 3, h - 4, d / 2 + 0.6), 1.9, ramp=WOOD, seed=seed + 8, sides=4, caps=plain, bias=0.1)


def rack():
    """무기 걸이: 창 넷과 도끼창 하나, 투구 하나."""
    f = Forge(150, 160, yaw=-14, pitch=22, ground=22)
    for x in (-44, 44):
        f.rod((x, -1, 9), (x, 58, 0), 3.2, 2.8, WOOD, seed=4 + x)
        f.rod((x, -1, -12), (x, 58, 0), 3.0, 2.6, WOOD, seed=5 + x)
    f.rod((-52, 55, 0), (52, 55, 0), 3.2, ramp=WOOD, seed=2, bias=0.04)
    f.rod((-48, 16, 7), (48, 16, 7), 2.6, ramp=WOOD, seed=3)
    for i, x in enumerate((-32, -14, 4, 24)):
        lean = (-1) ** i * 2
        f.rod((x, 0, 13), (x + lean, 104 - i % 2 * 7, -4), 1.7, ramp=OLD_WOOD if i % 2 else WOOD, seed=i, caps=plain, bias=0.1)
        tip = np.array((x + lean, 104 - i % 2 * 7, -4))
        if i == 2:
            f.surface([tip + (-1, -8, 1), tip + (-12, -13, 1), tip + (-13, 4, 1), tip + (-1, 3, 1)], [(0, 0), (11, -5), (12, 11), (0, 11)], [(0, 1, 2), (0, 2, 3)], IRON, forged, 3, 0.2)
        f.rod(tip, tip + (0, 5, -0.5), 1.9, 4.1, IRON, forged, caps=plain, bias=0.16, sides=4)
        f.rod(tip + (0, 5, -0.5), tip + (0, 19, -2), 4.1, 0.3, IRON, forged, caps=plain, bias=0.2, sides=4)
        f.sheet(lambda s, t, tip=tip: (tip[0] + (s - 0.5) * (4 + 5 * t), tip[1] - 3 - 9 * t, tip[2] + 2 + math.sin(s * 9)), 4, 8, CLOTH_WINE, plain, bias=0.1)
    # 투구
    f.ball((41, 63, 1), (9, 10.5, 9.5), IRON, forged, 7, 0.1)
    f.rod((41, 58, 1), (41, 60.5, 1), 10.2, ramp=IRON, look=forged, sides=18, caps=plain, bias=0.12)
    f.box(39.7, 52, 9.6, 42.3, 62, 11.6, IRON, forged, bias=0.16)
    return f.finish()


def banner():
    """뱀성의 깃대: 세로로 긴 깃발에 똬리 튼 뱀. 아랫자락이 찢어졌다."""
    f = Forge(110, 230, yaw=-10, pitch=20, ground=14)
    f.stone((0, 3, 0), (15, 9, 13), 6, STONE, 11, 0.4)
    f.rod((0, 0, 0), (0, 186, 0), 2.6, 2.1, WOOD, seed=3, caps=plain, bias=0.05)
    f.rod((-24, 172, 2.5), (24, 172, 2.5), 2.0, ramp=WOOD, seed=4, bias=0.08)
    f.rod((0, 186, 0), (0, 198, 0), 4.2, 0.4, IRON, forged, caps=plain, bias=0.2, sides=6)
    for x in (-24, 24):
        f.ball((x, 172, 2.5), (3, 3, 3), HAY, bias=0.05, rows=6, sides=10)
    wave = lambda s, t: (-21 + 42 * s + 2.4 * math.sin(t * 5) * t, 169 - 104 * t, 5 + 3.4 * math.sin(s * 7 + t * 5) * (0.4 + t))
    torn = lambda s, t: t < 0.80 + 0.13 * abs(math.sin(s * 8.3)) + 0.07 * math.sin(s * 23)
    trim = lambda s, t: s < 0.09 or s > 0.91 or t < 0.045
    f.sheet(wave, 52, 22, CLOTH_WINE, woven, seed=5, bias=0.1, thing=500, where=lambda s, t: torn(s, t) and not trim(s, t))
    f.sheet(wave, 52, 22, HAY, plain, seed=6, bias=-0.06, thing=500, where=lambda s, t: torn(s, t) and trim(s, t))
    # 똬리 튼 뱀 무늬: 몸이 아래에서 두 번 휘고 머리가 위로 선다
    path = [(0.30, 0.66), (0.62, 0.68), (0.72, 0.60), (0.50, 0.54), (0.28, 0.50), (0.32, 0.41), (0.56, 0.38), (0.68, 0.32), (0.58, 0.245), (0.46, 0.215)]
    way = []
    for (ax, ay), (bx, by), (cx, cy), (dx, dy) in zip([path[0]] + path, path, path[1:], path[2:] + [path[-1]]):
        for k in range(6):
            u = k / 6
            blend = lambda p, q, r, s: 0.5 * (2 * q + (r - p) * u + (2 * p - 5 * q + 4 * r - s) * u * u + (3 * q - p - 3 * r + s) * u ** 3)
            way.append((blend(ax, bx, cx, dx), blend(ay, by, cy, dy)))
    spot = lambda s, t: np.array(wave(s, t)) + (0, 0, 1.4)
    f.count += 1
    thing = f.count
    for i, ((s0, t0), (s1, t1)) in enumerate(zip(way, way[1:])):
        tube(f, spot(s0, t0), spot(s1, t1), 1.2 + 2.0 * min(1, i / 16), HAY, thing, bias=0.02)
    f.ball(spot(0.42, 0.20), (6.4, 4.4, 1.6), HAY, plain, bias=0.06, rows=8, sides=14)
    f.ball(spot(0.40, 0.193) + (0, 0, 1.7), (1.1, 1.1, 0.8), CLOTH_WINE, plain, bias=-0.5, rows=5, sides=8)
    return f.finish()


def brazier():
    """돌뱀이 받친 화로: 불꽃은 게임이 붙인다."""
    f = Forge(90, 120, yaw=-18, pitch=24, ground=20, size=1.25)
    f.box(-14, 0, -14, 14, 7, 14, STONE, rocky, seed=3, bias=0.02)
    f.box(-10.5, 7, -10.5, 10.5, 12, 10.5, STONE, rocky, seed=5, bias=0.04)
    f.rod((0, 12, 0), (0, 52, 0), 3.0, ramp=IRON, look=forged, seed=2, sides=10)
    coil = [((7.2 - 2 * i / 60) * math.cos(i * 0.34), 13 + i * 0.62, (7.2 - 2 * i / 60) * math.sin(i * 0.34)) for i in range(61)]
    f.count += 1
    thing = f.count
    green = ft.SCALE
    for i, (a, b) in enumerate(zip(coil, coil[1:])):
        tube(f, a, b, 1.4 + 2.1 * min(1, i / 14), green, thing, bias=0.0, look=lambda u, v, s: 0.0 * u)
    f.rod((0, 50, 0), (0, 63, 0), 7, 18, IRON, forged, seed=4, sides=20, caps=plain, bias=0.06)
    f.rod((0, 63, 0), (0, 66.5, 0), 19, ramp=IRON, look=forged, sides=20, caps=plain, bias=0.14)
    f.rod((0, 66, 0), (0, 67.2, 0), 16.4, ramp=EMBER, look=rocky, sides=20, caps=rocky, bias=-0.1)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        f.rod((17.5 * math.cos(a), 65, 17.5 * math.sin(a)), (20 * math.cos(a), 75, 20 * math.sin(a)), 1.8, 0.4, IRON, plain, caps=plain, bias=0.14, sides=6)
    for x, z, s in ((-6, 3, 1), (6, 4, 2), (0, -5, 3), (1, 7, 4)):
        f.stone((x, 68, z), (6, 5, 5), s, EMBER, 8, 0.0, bias=0.02)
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
