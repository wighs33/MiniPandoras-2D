"""점 하나가 1/64칸(1.6cm)인 땅·바위·돌벽 재질. 모두 가로세로로 이어 붙는다(2026-12-27, 입체 땅 highland.py가 쓴다).

그리는 순서는 soil.py와 같다: 높이를 먼저 만들고, 색은 높이에서 내고, 한쪽에서 비추는 명암은 노멀맵에 맡긴다.
서 있는 면(벼랑·돌벽)은 노멀맵 없이 쓰므로 돌 하나하나의 윗모서리를 밝게, 밑을 짙게 칠한다.
순서 디더와 테두리 있는 얼룩을 쓰지 않고, 외톨이 점은 둘레 색으로 메운다(Docs/ArtUpgrade/PixelStudy/RULES.md).

사용: python Tools/PixelGen/fine_tiles.py <그림을 볼 폴더>    재질을 한 장씩 저장해 눈으로 본다
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

DOTS = 64           # 한 칸의 점
SIZE = 1024         # 땅 재질 한 장(16칸)
FACE = 512          # 벼랑 면 한 장(8칸)


def hexes(*codes):
    return np.array([[int(code[i:i + 2], 16) for i in (1, 3, 5)] for code in codes], dtype=np.uint8)


# 어두운 쪽은 보라, 밝은 쪽은 노랑으로 색상을 돌린다.
SOIL = hexes("#2a1f24", "#3a2b2b", "#4c3931", "#5f4838", "#745a41", "#896d4c", "#9d8058", "#b19567", "#c7ae7c")
GRASS = hexes("#1f3020", "#2a3f22", "#365026", "#44632b", "#547631", "#678a39", "#7d9d45")
STONE = hexes("#2c2833", "#3d3842", "#514b50", "#67605f", "#7e766f", "#968d80", "#aea491", "#c6bca4", "#dcd3b9")
ROCK = hexes("#221f2c", "#322d3a", "#453f48", "#5a5254", "#716761", "#897d70", "#a19480", "#b9ac92", "#cfc3a5")
MOSS = hexes("#22331f", "#314825", "#445f2b", "#5a7733", "#74903f", "#90a951")
CASTLE = hexes("#262130", "#373041", "#4a4252", "#5f5561", "#766b70", "#8e837f", "#a69b8f", "#beb39f", "#d5cab0")
WATER = hexes("#0f2434", "#143142", "#1a4152", "#225363", "#2d6875", "#3e8089", "#59999b", "#82b6ad", "#b7d5c4", "#eef6e6")
WOOD = hexes("#261a1f", "#38261f", "#4d3626", "#64482f", "#7d5d3a", "#967348", "#ae8b59", "#c5a56f")
SCALE = hexes("#1f2530", "#2f3840", "#41504f", "#566962", "#6f8274", "#8b9b86", "#a8b498", "#c6cbab", "#dfdec0")
ROOF = hexes("#1d1c2e", "#2a2c42", "#3a3f58", "#4c546c", "#626c80", "#7d8794", "#9ba3a6")
JADE = hexes("#142c30", "#1c4040", "#27564f", "#36705f", "#4a8a70", "#69a586", "#93c3a0")
IRON = hexes("#17161f", "#24242f", "#353743", "#4a4e5a", "#646a73", "#868c8e")
RUST = hexes("#3a2220", "#5b3226", "#7f4a2e", "#a0673c")
STRAW = hexes("#6f5a35", "#94783f", "#b89a56")


# ── 이어 붙는 잡음 ─────────────────────────────────────

def field(shape, short, long, rng, stretch=(1, 1), roughness=1.0):
    """파장이 short~long 점인 이어 붙는 잡음을 0~1로 고르게 편다. stretch = (세로, 가로)는 결의 촘촘함이다. (1.5, 0.3)이면 가로로 긴 결이 된다."""
    h, w = shape if isinstance(shape, tuple) else (shape, shape)
    fy, fx = np.fft.fftfreq(h)[:, None] / stretch[0], np.fft.rfftfreq(w)[None, :] / stretch[1]
    f = np.hypot(fy, fx)
    f[0, 0] = 1
    gain = f ** -roughness * np.exp(-(1 / (f * long)) ** 4) * np.exp(-(f * short) ** 4)
    gain[0, 0] = 0
    spectrum = np.fft.rfft2(rng.standard_normal((h, w))) * gain
    value = np.fft.irfft2(spectrum, s=(h, w))
    return rank(value)


def rank(value):
    """값의 순위(0~1). 밝기 몫을 뜻대로 나눌 수 있다."""
    order = np.empty(value.size)
    order[np.argsort(value, axis=None, kind="stable")] = np.linspace(0, 1, value.size)
    return order.reshape(value.shape)


def cells(shape, tall, wide, rng, jitter=0.9, warp=None):
    """
    이어 붙는 돌 조각 무늬: 가장 가까운 씨앗까지의 거리 F1, 이웃 조각과의 틈까지 거리(점), 조각 번호, 씨앗에서 본 자리(dy, dx).
    tall·wide는 조각 하나의 보통 크기(점)다.
    """
    h, w = shape if isinstance(shape, tuple) else (shape, shape)
    rows, cols = max(2, round(h / tall)), max(2, round(w / wide))
    ch, cw = h / rows, w / cols
    seeds = rng.uniform(0.5 - jitter / 2, 0.5 + jitter / 2, (rows, cols, 2))
    # 줄마다 반 칸 어긋난다(벽돌처럼).
    seeds[1::2, :, 1] += 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    if warp is not None:
        yy, xx = yy + warp[0], xx + warp[1]
    gy, gx = np.floor(yy / ch).astype(int), np.floor(xx / cw).astype(int)
    near, second = np.full((h, w), 1e9), np.full((h, w), 1e9)
    own = np.zeros((h, w), int)
    oy, ox = np.zeros((h, w)), np.zeros((h, w))
    aspect = ch / cw
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            cy, cx = gy + dy, gx + dx
            sy = (cy + seeds[cy % rows, cx % cols, 0]) * ch
            sx = (cx + seeds[cy % rows, cx % cols, 1]) * cw
            ry, rx = yy - sy, (xx - sx) * aspect
            d = np.hypot(ry, rx)
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            near = np.where(closer, d, near)
            own = np.where(closer, (cy % rows) * cols + cx % cols, own)
            oy, ox = np.where(closer, ry, oy), np.where(closer, xx - sx, ox)
    return near, (second - near) / 2, own, oy, ox


def blur(value, radius):
    """이어 붙는 상자 흐림 두 번."""
    for _ in range(2):
        for axis in (0, 1):
            total = np.zeros_like(value)
            for step in range(-radius, radius + 1):
                total += np.roll(value, step, axis)
            value = total / (radius * 2 + 1)
    return value


def tidy(index, passes=2):
    """이웃 넷 가운데 저와 같은 단계가 하나도 없는 점을 둘레의 가운데 단계로 메운다."""
    for _ in range(passes):
        around = np.stack([np.roll(index, 1, 0), np.roll(index, -1, 0), np.roll(index, 1, 1), np.roll(index, -1, 1)])
        lonely = ~(around == index).any(axis=0)
        index = np.where(lonely, np.sort(around, axis=0)[1], index)
    return index


def steps(level, count):
    return tidy(np.clip(np.floor(level * count), 0, count - 1).astype(int))


def bevel(height, light=(-0.7, -0.7)):
    """높이를 왼쪽 위에서 비춘 밝기(−1~1 언저리)."""
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
    return light[0] * -gy * -1 * -1 + light[1] * -gx * -1 * -1


def normals(height, strength):
    """높이의 노멀맵(빨강 = 오른쪽, 초록 = 위쪽)."""
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2 * strength
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2 * strength
    n = np.dstack([-gx, gy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.round(n * 127.5 + 127.5).astype(np.uint8)


def pebbles(shape, density, rng, largest=8.0, where=None):
    """잔돌이 많고 굵은 돌은 드문 자갈. 돌려주는 값: 돌 높이(점, 돌이 아니면 0), 돌 번호(아니면 −1), 돌 안의 밝은 정도."""
    h, w = shape if isinstance(shape, tuple) else (shape, shape)
    dome, own, lit = np.zeros((h, w)), np.full((h, w), -1), np.zeros((h, w))
    count = int(h * w * density)
    ys, xs = rng.integers(0, h, count), rng.integers(0, w, count)
    radius = np.minimum(1.1 * (1 - rng.random(count)) ** -0.55, largest)
    for i in np.argsort(radius, kind="stable"):
        r = radius[i]
        if where is not None and rng.random() > where[ys[i], xs[i]]:
            continue
        reach = int(np.ceil(r * 1.3)) + 1
        dy, dx = np.mgrid[-reach:reach + 1, -reach:reach + 1].astype(float)
        turn, squash = rng.uniform(0, np.pi), rng.uniform(0.62, 0.95)
        u, v = dx * np.cos(turn) + dy * np.sin(turn), (-dx * np.sin(turn) + dy * np.cos(turn)) / squash
        angle = np.arctan2(v, u)
        d = np.hypot(u, v) / (r * (1 + 0.12 * np.sin(angle * 3 + rng.uniform(0, 6)) + 0.08 * np.sin(angle * 5 + rng.uniform(0, 6))))
        inside = d <= 1
        rows, cols = (ys[i] + np.arange(-reach, reach + 1)) % h, (xs[i] + np.arange(-reach, reach + 1)) % w
        at = np.ix_(rows, cols)
        shape_height = np.sqrt(np.clip(1 - d ** 2, 0, 1)) * r * 0.7 + 0.6
        dome[at] = np.where(inside, shape_height, dome[at])
        own[at] = np.where(inside, i, own[at])
        lit[at] = np.where(inside, np.clip(0.5 - (dy + dx * 0.7) / (r * 2.6), 0, 1), lit[at])
    return dome, own, lit


def random_of(own, rng, low=0.0, high=1.0):
    """조각 번호마다 정해진 난수."""
    table = rng.uniform(low, high, int(own.max()) + 2)
    return table[own]


# ── 바닥 ───────────────────────────────────────────────

@lru_cache(None)
def soil():
    """밟아 다져진 흙길. (그림, 높이)"""
    rng = np.random.default_rng(11)
    n = SIZE
    wide, mid, fine = field(n, 60, 320, rng), field(n, 14, 60, rng), field(n, 3, 9, rng)
    warp = (field(n, 26, 80, rng) - 0.5) * 7, (field(n, 26, 80, rng) - 0.5) * 7
    _, gap, clod, _, _ = cells(n, 17, 21, rng, 1.0, warp)
    dry = np.clip(field(n, 40, 200, rng) * 2.6 - 1.35, 0, 1)
    # 흙덩이 사이의 골은 군데군데 끊긴다. 이어지면 지렁이로 보인다.
    crack = np.clip(1.3 - gap, 0, 1) * dry * (field(n, 8, 26, rng) > 0.42)
    lump = np.clip(gap / 6, 0, 1) * (0.5 + 0.5 * random_of(clod, rng)) * (0.35 + 0.65 * dry)
    height = wide * 3.2 + mid * 2.6 + fine * 0.9 + lump * 1.7 - crack * 2.2
    dome, own, lit = pebbles(n, 0.0085, rng, 7.5, np.clip(field(n, 50, 220, rng) * 1.9 - 0.75, 0.06, 1))
    stone = own >= 0
    level = 0.30 + 0.24 * rank(height) + 0.13 * (mid - 0.5) + 0.16 * (random_of(clod, rng) - 0.5) * (0.35 + 0.65 * dry) + 0.09 * (fine - 0.5) - 0.17 * crack + 0.16 * (wide - 0.5)
    image = SOIL[steps(level + 0.12, len(SOIL))]
    tone = steps(0.26 + 0.34 * lit + 0.2 * random_of(own, rng), len(ROCK))
    dusty = (ROCK[tone].astype(int) * 3 + SOIL[np.clip(tone, 0, 8)].astype(int) * 2) // 5
    under = np.roll(stone, (1, 1), (0, 1)) & ~stone
    image = np.where(under[..., None], SOIL[2], image)
    image = np.where(stone[..., None], dusty, image).astype(np.uint8)
    return image, height + dome


@lru_cache(None)
def turf():
    """잔디 포기 밑에 깔리는 풀바닥. 포기가 덮으므로 짙고 잔잔하게. (그림, 높이)"""
    rng = np.random.default_rng(12)
    n = SIZE
    wide, mid = field(n, 90, 420, rng), field(n, 16, 60, rng)
    blade = field(n, 2, 7, rng, (0.6, 1.5))
    level = 0.30 + 0.24 * (wide - 0.5) + 0.2 * (mid - 0.5) + 0.42 * (blade - 0.5)
    image = GRASS[steps(level + 0.1, len(GRASS))]
    return image, wide * 2 + mid * 2.2 + blade * 1.2


@lru_cache(None)
def flags():
    """크기가 제각각인 판석. 틈에는 흙과 이끼가 낀다. (그림, 높이)"""
    rng = np.random.default_rng(13)
    n = SIZE
    warp = (field(n, 30, 120, rng) - 0.5) * 16, (field(n, 30, 120, rng) - 0.5) * 16
    _, gap, slab, oy, ox = cells(n, 54, 66, rng, 0.72, warp)
    rough = field(n, 5, 26, rng)
    grain = field(n, 2, 6, rng)
    edge = 2.4 + rough * 2.4
    solid = gap > edge
    tilt = (random_of(slab, rng, -1, 1) * oy + random_of(slab, rng, -1, 1) * ox) / 60
    worn = np.clip((gap - edge) / 7, 0, 1)
    height = np.where(solid, 4 + worn * 2.4 + tilt * 2 + rough * 1.1, 0.8 + rough * 1.4)
    crack = np.abs(field(n, 40, 160, rng) - 0.5) < 0.0045
    height = np.where(crack & solid, height - 1.6, height)
    level = 0.50 + 0.22 * (random_of(slab, rng) - 0.5) + 0.12 * (rough - 0.5) + 0.07 * (grain - 0.5) + 0.05 * tilt - 0.12 * (1 - worn)
    level = np.where(crack, level - 0.2, level)
    image = STONE[steps(level, len(STONE))]
    dirt = SOIL[steps(0.16 + 0.22 * rough, len(SOIL))]
    moss = MOSS[steps(0.2 + 0.5 * grain, len(MOSS))]
    green = field(n, 60, 260, rng) + (rough - 0.5) * 0.3 > 0.6
    image = np.where(solid[..., None], image, np.where(green[..., None], moss, dirt))
    # 이끼가 틈에서 돌 위로 조금 번진다.
    creep = solid & green & (gap < edge + 3 + 5 * grain) & (grain > 0.45)
    image = np.where(creep[..., None], moss, image)
    return image.astype(np.uint8), height


@lru_cache(None)
def crag():
    """걷지 않는 바위 윗면. (그림, 높이)"""
    rng = np.random.default_rng(14)
    n = SIZE
    warp = (field(n, 40, 150, rng) - 0.5) * 16, (field(n, 40, 150, rng) - 0.5) * 16
    _, gap, slab, oy, ox = cells(n, 62, 84, rng, 1.0, warp)
    rough, grain, wide = field(n, 8, 40, rng), field(n, 2, 7, rng), field(n, 80, 340, rng)
    tilt = (random_of(slab, rng, -1, 1) * oy + random_of(slab, rng, -1, 1) * ox) / 40
    crack = np.clip(2.2 - gap, 0, 1)
    height = tilt * 5 + rough * 4 + random_of(slab, rng) * 4 - crack * 4 + grain * 0.8
    level = 0.44 + 0.2 * (random_of(slab, rng) - 0.5) + 0.22 * (rough - 0.5) + 0.1 * (grain - 0.5) + 0.05 * np.clip(tilt, -1, 1) - 0.26 * crack
    image = ROCK[steps(level, len(ROCK))]
    mossy = wide + (rough - 0.5) * 0.5 + 0.12 * crack > 0.62
    image = np.where(mossy[..., None], MOSS[steps(0.14 + 0.5 * grain + 0.24 * (rough - 0.5), len(MOSS))], image)
    return image.astype(np.uint8), height + mossy * 1.5


@lru_cache(None)
def shingle():
    """물가 자갈밭. (그림, 높이)"""
    rng = np.random.default_rng(15)
    n = SIZE
    wide, rough = field(n, 60, 260, rng), field(n, 6, 30, rng)
    image = SOIL[steps(0.14 + 0.2 * rough + 0.12 * wide, len(SOIL))]
    dome, own, lit = pebbles(n, 0.045, rng, 9)
    stone = own >= 0
    hue = random_of(own, rng)
    tone = steps(np.clip(0.16 + 0.42 * lit + 0.22 * random_of(own, rng) + 0.08 * (wide - 0.5), 0, 0.99), len(ROCK))
    grey, warm = ROCK[tone], (ROCK[tone].astype(int) + SOIL[np.clip(tone, 0, 8)].astype(int)) // 2
    image = np.where(stone[..., None], np.where(hue[..., None] > 0.45, grey, warm), image)
    return image.astype(np.uint8), rough * 1.5 + dome


# ── 서 있는 면 ─────────────────────────────────────────

def cliff():
    return cliff_and_seams()[0]


@lru_cache(None)
def cliff_and_seams():
    """벼랑 면: 비스듬히 갈라진 넓적한 바위 켜. 윗모서리는 밝고 밑은 파여 어둡다. 0번 줄이 벼랑 꼭대기다."""
    rng = np.random.default_rng(21)
    n = (FACE, FACE * 2)
    warp = (field(n, 70, 260, rng) - 0.5) * 26, (field(n, 50, 160, rng) - 0.5) * 9
    _, gap, slab, oy, ox = cells(n, 40, 70, rng, 1.0, warp)
    rough, grain = field(n, 7, 30, rng, (0.8, 1.2)), field(n, 2, 6, rng)
    # 조각 안에서 위는 앞으로 나와 밝고 아래는 들어가 어둡다.
    down = np.clip(oy / 26, -1, 1)
    across = np.clip(ox / 40, -1, 1)
    facet = random_of(slab, rng, -1, 1)
    # 조각마다 두 면으로 꺾인다. 꺾인 자리는 곧은 줄이다.
    turn = np.sign(ox * 0.8 + oy * facet * 0.9 - random_of(slab, rng, -12, 12))
    level = 0.47 - 0.17 * down - 0.05 * across - 0.075 * turn + 0.08 * facet * across + 0.16 * (random_of(slab, rng) - 0.5) + 0.2 * (rough - 0.5) + 0.07 * (grain - 0.5)
    rim = (gap < 4.5) & (down < -0.1)
    level = np.where(rim, level + 0.13, level)
    level = np.where(gap < 1.2 + rough * 1.3, 0.09 + 0.1 * rough, level)
    split = np.abs(field(n, 30, 150, rng, (0.6, 1.5)) - 0.5) < 0.006
    level = np.where(split, level - 0.22, level)
    image = ROCK[steps(level, len(ROCK))]
    # 턱마다 이끼가 앉는다.
    ledge = (gap < 9 + 8 * rough) & (down < -0.25) & (field(n, 40, 170, rng) > 0.66)
    image = np.where(ledge[..., None], MOSS[steps(0.2 + 0.55 * grain + 0.1 * (rough - 0.5), len(MOSS))], image)
    return image.astype(np.uint8), gap < 1.2 + rough * 1.3


def courses(shape, rng, tall, wide):
    """돌벽의 켜: 줄마다 높이가 다르고, 줄 안의 돌도 너비가 제각각이다. 돌 가장자리까지의 거리와 번호, 돌 안 자리(0~1)를 돌려준다."""
    h, w = shape
    edges = [0]
    while edges[-1] < h - tall[0]:
        edges.append(edges[-1] + int(rng.integers(tall[0], tall[1] + 1)))
    edges[-1] = h
    gap, own = np.zeros((h, w)), np.zeros((h, w), int)
    fy, fx = np.zeros((h, w)), np.zeros((h, w))
    number = 0
    for y0, y1 in zip(edges, edges[1:]):
        start = int(rng.integers(0, wide[1]))
        cuts = [start]
        while cuts[-1] < start + w - wide[0]:
            cuts.append(cuts[-1] + int(rng.integers(wide[0], wide[1] + 1)))
        cuts[-1] = start + w
        for x0, x1 in zip(cuts, cuts[1:]):
            yy, xx = np.mgrid[y0:y1, x0:x1]
            at = (yy, xx % w)
            gap[at] = np.minimum(np.minimum(yy - y0, y1 - 1 - yy), np.minimum(xx - x0, x1 - 1 - xx))
            own[at] = number
            fy[at], fx[at] = (yy - y0) / (y1 - y0), (xx - x0) / (x1 - x0)
            number += 1
    return gap, own, fy, fx


def ashlar():
    return ashlar_and_seams()[0]


@lru_cache(None)
def ashlar_and_seams():
    """성벽 돌: 크기가 섞인 다듬은 돌. 모서리가 닳고, 물이 흘러내린 자국과 이끼가 있다."""
    rng = np.random.default_rng(22)
    n = (FACE, FACE * 2)
    gap, own, fy, fx = courses(n, rng, (24, 34), (34, 78))
    rough, grain, wide = field(n, 7, 28, rng), field(n, 2, 6, rng), field(n, 70, 300, rng)
    chip = gap - rough * 2.6
    level = 0.50 + 0.17 * (random_of(own, rng) - 0.5) + 0.12 * (rough - 0.5) + 0.05 * (grain - 0.5) + 0.12 * (wide - 0.5) - 0.07 * (fy - 0.5)
    level = np.where((gap < 4) & (fy < 0.5) & (chip > 0), level + 0.12, level)
    level = np.where((gap < 5) & (fy > 0.5) & (chip > 0), level - 0.1, level)
    level = np.where(chip <= 0.2, 0.12 + 0.08 * rough, level)
    stain = field(n, 14, 130, rng, (0.3, 1.8))
    level -= np.clip(stain * 3 - 2.35, 0, 1) * 0.13
    image = CASTLE[steps(level, len(CASTLE))]
    mossy = (chip <= 2.5) & (field(n, 40, 180, rng) + 0.3 * (rough - 0.5) > 0.79)
    image = np.where(mossy[..., None], MOSS[steps(0.12 + 0.5 * grain, len(MOSS))], image)
    return image.astype(np.uint8), chip <= 0.2


@lru_cache(None)
def bank():
    """강둑: 흙 켜에 돌과 뿌리가 박혔다."""
    rng = np.random.default_rng(23)
    n = (FACE, FACE * 2)
    rough, grain = field(n, 6, 30, rng), field(n, 2, 6, rng)
    band = field(n, 14, 60, rng, (1.6, 0.4))
    level = 0.30 + 0.24 * (band - 0.5) + 0.2 * (rough - 0.5) + 0.08 * (grain - 0.5)
    image = SOIL[steps(level, len(SOIL))]
    dome, own, lit = pebbles(n, 0.0042, rng, 14)
    stone = own >= 0
    under = np.roll(stone, (2, 1), (0, 1)) & ~stone
    image = np.where(under[..., None], SOIL[1], image)
    image = np.where(stone[..., None], ROCK[steps(0.2 + 0.5 * lit + 0.12 * (rough - 0.5), len(ROCK))], image)
    return image.astype(np.uint8)


def riser():
    return riser_and_seams()[0]


@lru_cache(None)
def riser_and_seams():
    """계단 턱: 긴 돌. 맨 윗줄은 닳아 밝다. 한 단의 높이가 낮아 위 몇 점만 보인다."""
    rng = np.random.default_rng(24)
    n = (FACE, FACE * 2)
    gap, own, fy, fx = courses(n, rng, (16, 16), (52, 110))
    rough, grain = field(n, 6, 24, rng), field(n, 2, 6, rng)
    level = 0.40 + 0.14 * (random_of(own, rng) - 0.5) + 0.12 * (rough - 0.5) + 0.05 * (grain - 0.5) - 0.12 * fy
    level = np.where(fy < 0.16, level + 0.2, level)
    seam = (gap < 1) & (fy > 0.1)
    return CASTLE[steps(np.where(seam, 0.1, level), len(CASTLE))].astype(np.uint8), seam


@lru_cache(None)
def fringe():
    """벼랑 끝에서 늘어진 풀 자락(오려 낸 그림). 0번 줄이 벼랑 꼭대기다."""
    rng = np.random.default_rng(25)
    h, w = 40, FACE * 2
    image = np.zeros((h, w, 4), np.uint8)
    drape = field((1, w), 14, 120, rng)[0]
    base = (5 + 12 * drape + 4 * field((1, w), 3, 12, rng)[0]).astype(int)
    yy = np.arange(h)[:, None]
    body = yy < base[None, :]
    tone = steps(np.clip(0.72 - yy / 34 + 0.3 * (field((h, w), 2, 7, rng, (0.6, 1.5)) - 0.5), 0, 0.99), len(GRASS))
    image[..., :3] = GRASS[tone]
    image[..., 3] = body * 255
    # 아래로 휘어 늘어진 풀잎
    for x in range(0, w, 3):
        x0, length, lean = x + rng.integers(-1, 2), int(rng.integers(5, 15) * (0.6 + drape[x])), rng.uniform(-0.5, 0.5)
        shade = int(rng.integers(2, 6))
        for i in range(length):
            y, px = base[x0 % w] - 3 + i, int(round(x0 + lean * i * i / 8)) % w
            if 0 <= y < h:
                color = GRASS[max(1, shade - i // 5)]
                image[y, px] = (*color, 255)
                if i < length * 0.55:
                    image[y, (px + 1) % w] = (*GRASS[max(0, shade - 1 - i // 5)], 255)
    return image


CLOUD = np.array([(196, 156, 146), (206, 168, 152), (222, 184, 164), (238, 204, 180), (250, 226, 200), (255, 242, 222)], float)


@lru_cache(None)
def cloud():
    """
    높은 데서 내려다볼 때 먼 땅을 덮는 구름 띠(오려 낸 그림, 가로로 이어진다). 크고 작은 덩이를 한 면으로 녹여 뭉게구름을 만든다.
    빛은 왼쪽 위에서 오고, 밑으로 갈수록 안개 빛(0번 색) 한 가지로 풀린다.
    """
    rng = np.random.default_rng(58)
    h, w = 320, 1024
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    along_x = np.arange(w) * 2 * np.pi / w
    swell = sum(weight * np.sin(along_x * times + turn) for times, weight, turn in ((2, 0.40, 0.6), (3, 0.34, 2.9), (5, 0.26, 4.4), (9, 0.14, 1.2)))
    top = 178 - 98 * np.clip(swell, -0.45, 1.05)                                  # 구름 윗선. 넓은 봉우리와 골이 고르지 않게 온다
    surface = np.where(yy > 232, 6.0, -1.0)
    puffs = [(rng.uniform(0, w), rng.uniform(0, 1) ** 1.5, rng.uniform(0.6, 1.25)) for _ in range(430)]
    for cx, depth, size in sorted(puffs, key=lambda puff: puff[1]):
        crest = top[int(cx) % w]
        cy = crest + depth * (262 - crest)
        radius = (12 + 40 * depth ** 0.6 * (0.35 + 0.65 * (262 - crest) / 190)) * size
        dx, dy = (xx - cx + w / 2) % w - w / 2, (yy - cy) * 1.12
        ball = radius ** 2 - dx ** 2 - dy ** 2
        surface = np.where(ball > 0, np.maximum(surface, np.sqrt(np.maximum(ball, 0)) + 10 * depth), surface)
    solid = surface > 0
    melted = np.maximum(surface, 0)
    for _ in range(5):                                                            # 덩이 사이 골을 메워 한 몸으로 녹인다
        melted = (melted + np.roll(melted, 1, 1) + np.roll(melted, -1, 1) + np.roll(melted, 1, 0) + np.roll(melted, -1, 0)) / 5
    slope_x, slope_y = (np.roll(melted, -2, 1) - np.roll(melted, 2, 1)) / 4, (np.roll(melted, -2, 0) - np.roll(melted, 2, 0)) / 4
    light = (slope_x * 0.45 + slope_y * 0.80 + 0.45) / np.sqrt(1 + slope_x ** 2 + slope_y ** 2)
    sink = np.clip((yy - 175) / 95, 0, 1)
    level = (0.36 + 0.52 * light) * (1 - sink) + 0.05 * (field((h, w), 7, 18, rng) - 0.5)
    image = np.zeros((h, w, 4), np.uint8)
    image[..., :3] = CLOUD[steps(np.clip(level, 0, 0.99), len(CLOUD))]
    hem = 296 + 16 * (field((1, w), 30, 110, rng)[0] - 0.5) + 5 * (field((1, w), 5, 18, rng)[0] - 0.5)
    image[..., 3] = (solid & (yy < hem)) * 255
    image[:2], image[-2:] = 0, 0
    return image


@lru_cache(None)
def wood():
    """널빤지: 가로로 긴 나무결. 널 하나가 12~18점이고 결을 따라 갈라졌다."""
    rng = np.random.default_rng(26)
    n = (FACE, FACE * 2)
    gap, own, fy, fx = courses(n, rng, (12, 18), (150, 420))
    grain = field(n, 2, 40, rng, (1.2, 0.12))
    fine = field(n, 2, 9, rng, (1.2, 0.3))
    level = 0.46 + 0.2 * (random_of(own, rng) - 0.5) + 0.34 * (grain - 0.5) + 0.1 * (fine - 0.5)
    level = np.where(fy < 0.13, level + 0.13, level)
    level = np.where(fy > 0.86, level - 0.2, level)
    level = np.where(gap < 1, 0.08, level)
    knot_y, knot_x = rng.integers(0, n[0], 60), rng.integers(0, n[1], 60)
    yy, xx = np.mgrid[0:n[0], 0:n[1]]
    for ky, kx in zip(knot_y, knot_x):
        d = np.hypot((yy - ky) * 1.5, xx - kx)
        level = np.where(d < 3.2, level - 0.24, level)
    return WOOD[steps(level, len(WOOD))].astype(np.uint8)


@lru_cache(None)
def scales(tall=32, wide=64, worn=False):
    return scales_and_seams(tall, wide, worn)[0]


@lru_cache(None)
def scales_and_seams(tall=32, wide=64, worn=False):
    """돌뱀의 등: 이엉처럼 겹친 큰 돌비늘. 0번 줄이 꼬리 끝 쪽이다. 비늘마다 가운데 줄이 서고 아래 모서리가 닳아 밝다."""
    rng = np.random.default_rng(27)
    h, w = FACE, FACE
    big = tall / 32
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    rough, grain, spread = field((h, w), 6, 30, rng), field((h, w), 2, 6, rng), field((h, w), 50, 220, rng)
    level, found = np.zeros((h, w)), np.zeros((h, w), bool)
    # 위 줄 비늘의 둥근 끝이 아래 줄의 앞머리를 덮는다.
    rows = np.floor(yy / tall).astype(int)
    for back in (1, 0):
        row = rows - back
        slide = (row % 2) * wide / 2
        column = np.floor((xx - slide) / wide)
        dy, dx = yy - row * tall, (xx - slide - (column + 0.5) * wide) / (wide / 2)
        tip = tall * (1.04 + 0.8 * (1 - np.abs(dx) ** 2.2))
        inside = (dy < tip) & ~found
        number = (row % (h // tall)) * 97 + (column % (w // wide))
        shift = (np.sin(number * 12.9898) * 43758.5453) % 1
        rim = (tip - dy) * np.where(np.abs(dx) > 0.75, 0.6, 1)
        tone = 0.43 + 0.2 * (shift - 0.5) + 0.16 * (rough - 0.5) + 0.05 * (grain - 0.5) + 0.1 * (dy / tall - 1) - 0.09 * dx
        tone = np.where((np.abs(dx) < 0.05) & (rim > 9 * big), tone + 0.1, tone)
        tone = np.where(rim < (4.5 + 2 * rough) * max(big, 0.6), tone + 0.18, tone)
        tone = np.where(rim < 1.6, 0.1, tone)
        level, found = np.where(inside, tone, level), found | inside
    seam = level <= 0.1
    shadow = np.roll(seam, 1, 0)
    for reach in range(2, 4 if big == 1 else 2):
        shadow |= np.roll(level <= 0.1, reach, 0)
    level = np.where(shadow & (level > 0.1), level - 0.17, level)
    if worn:                                    # 작은 석상: 비늘이 닳아 골이 얕다
        return SCALE[steps(np.where(level <= 0.1, 0.3, 0.52 + 0.55 * (level - 0.5)), len(SCALE))].astype(np.uint8), seam
    image = SCALE[steps(level, len(SCALE))]
    mossy = shadow & (spread > 0.6)
    image = np.where(mossy[..., None], MOSS[steps(0.2 + 0.5 * grain, len(MOSS))], image)
    return image.astype(np.uint8), seam


def roof(jade=False):
    return roof_and_seams(jade)[0]


@lru_cache(None)
def roof_and_seams(jade=False):
    """성의 지붕: 어긋나게 겹친 너와돌. 줄마다 아래 끝이 밝고 그 밑에 그늘이 진다. 몇 장은 깨지고 이끼가 앉았다. jade면 탑의 푸른 기와다."""
    ramp = JADE if jade else ROOF
    rng = np.random.default_rng(31)
    h, w = FACE, FACE
    tall, wide = 16, 32
    yy, xx = np.mgrid[0:h, 0:w]
    grain, damp = field((h, w), 2, 9, rng, (1.4, 0.7)), field((h, w), 30, 120, rng)
    row = yy // tall
    slide = (row % 2) * wide // 2 + rng.integers(-3, 4, h // tall)[row]
    column = ((xx + slide) // wide) % (w // wide)
    dx, dy = (xx + slide) % wide, yy % tall
    own = rng.random((h // tall, w // wide))[row, column]
    chipped = rng.integers(0, 3, (h // tall, w // wide))[row, column] * (rng.random((h // tall, w // wide))[row, column] < 0.3)
    bottom = tall - 1 - chipped
    tone = 0.36 + 0.24 * (own - 0.5) + 0.18 * (grain - 0.5) + 0.012 * dy
    tone = np.where(dy < 3, tone - 0.2 + 0.05 * dy, tone)
    tone = np.where(dy == bottom - 1, tone + 0.2, tone)
    tone = np.where(dy >= bottom, 0.05, tone)
    tone = np.where(dx == 0, 0.1, np.where(dx == 1, tone + 0.09, tone))
    image = ramp[steps(tone, len(ramp))]
    mossy = (damp > 0.66) & (dy > 1) & (dy < bottom - 2 + 3 * grain) & (grain > 0.3)
    return np.where(mossy[..., None], MOSS[steps(0.15 + 0.5 * grain, len(MOSS))], image).astype(np.uint8), (dy >= bottom) | (dx == 0)


@lru_cache(None)
def hedge():
    """다듬은 산울타리: 잔잎이 겹겹이 앉았다. 잎마다 왼쪽 위가 밝고, 잎 사이로 어두운 속이 보인다."""
    rng = np.random.default_rng(41)
    n = (FACE, FACE * 2)
    clump = field(n, 26, 90, rng)
    level = np.full(n, 0.10) + 0.14 * field(n, 3, 9, rng)
    for density, largest, tone in ((0.024, 7.0, 0.32), (0.024, 6.5, 0.47), (0.015, 5.5, 0.63)):
        dome, own, lit = pebbles(n, density, rng, largest)
        leaf = own >= 0
        shade = np.roll(leaf, (2, 1), (0, 1)) & ~leaf
        level = np.where(shade, level - 0.12, level)
        level = np.where(leaf, tone + 0.34 * (lit - 0.5) + 0.26 * (clump - 0.5), level)
    return GRASS[steps(level, len(GRASS))].astype(np.uint8)


@lru_cache(None)
def window():
    """불 켜진 아치 창(1칸 × 1칸 반): 돌 테두리와 문틀, 노란 유리 네 쪽. 둘레는 성벽 돌과 같은 그림이다."""
    h, w = 96, 64
    image = ashlar()[200:200 + h, 300:300 + w].copy()
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    def arch(half, spring, foot):
        return ((yy >= spring) & (yy < foot) & (np.abs(xx - w / 2) < half)) | ((yy < spring) & (np.hypot(xx - w / 2, yy - spring) < half))
    frame, hole, glass = arch(25, 31, 84), arch(17, 31, 80), arch(14, 31, 77)
    angle = np.arctan2(31 - yy, xx - w / 2)
    joint = np.where(yy < 31, np.abs(np.mod(angle / (np.pi / 7), 1) - 0.5) > 0.44, np.mod(yy, 13) < 1)
    tone = 0.66 + 0.10 * (field((h, w), 3, 11, rng) - 0.5) - 0.1 * (xx > w / 2 + 20) + 0.08 * (xx < w / 2 - 22)
    image[frame] = CASTLE[steps(np.where(joint, 0.3, tone), len(CASTLE))][frame]
    image[arch(26, 31, 84) & ~frame] = CASTLE[1]
    image[hole] = WOOD[1]
    amber = hexes("#6e3417", "#a65a1f", "#d98a2c", "#f3b647", "#ffdc7a", "#fff1b8")
    light = 0.56 + 0.4 * np.clip(1 - np.hypot((xx - w / 2) / 18, (yy - 50) / 34), 0, 1) - 0.18 * (yy < 24) + 0.08 * (field((h, w), 3, 9, rng) - 0.5)
    image[glass] = amber[steps(light, len(amber))][glass]
    bars = (np.abs(xx - w / 2) < 1.6) | (np.abs(yy - 34) < 1.5) | (np.abs(yy - 56) < 1.5)
    image[glass & bars] = WOOD[2]
    sill = (np.abs(xx - w / 2) < 29) & (yy >= 82) & (yy < 89)
    image[sill] = CASTLE[np.where(yy < 84, 7, np.where(yy < 87, 5, 2)).astype(int)][sill]
    return image.astype(np.uint8)


@lru_cache(None)
def eye():
    """돌뱀의 보석 눈(2칸 × 1칸): 호박색 돌에 세로로 선 눈동자."""
    h, w = 64, 128
    rng = np.random.default_rng(43)
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    x, y = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    lid = 0.86 * (1 - np.abs(x) ** 1.7)
    ramp = hexes("#3a1210", "#7a2412", "#b8441a", "#e47a24", "#f9b541", "#ffe184")
    facet = np.floor((x * 1.4 + y * 0.5) * 5) + np.floor((y * 1.3 - x * 0.6) * 4)
    tone = 0.9 - 0.62 * np.hypot(x * 1.05, y) + 0.12 * (np.mod(facet, 2) - 0.5) + 0.1 * (field((h, w), 3, 9, rng) - 0.5)
    image = ramp[steps(tone, len(ramp))].copy()
    image[np.abs(x) < 0.11 * (1 - np.abs(y)) + 0.015] = (22, 12, 18)
    image[np.abs(y) > lid] = SCALE[0]
    return image.astype(np.uint8)


@lru_cache(None)
def iron():
    """벼린 쇠: 망치 자국과 녹."""
    rng = np.random.default_rng(33)
    h, w = FACE, FACE * 2
    dent, rust = field((h, w), 4, 11, rng), field((h, w), 3, 30, rng)
    image = IRON[steps(0.36 + 0.5 * (dent - 0.5), len(IRON))]
    return np.where((rust > 0.74)[..., None], RUST[steps(0.3 + 0.6 * (dent - 0.3), len(RUST))], image).astype(np.uint8)


@lru_cache(None)
def belly():
    """돌뱀의 옆구리: 넓적한 배비늘 켜."""
    rng = np.random.default_rng(28)
    n = (FACE, FACE)
    yy, _ = np.mgrid[0:FACE, 0:FACE].astype(float)
    rough, grain = field(n, 6, 34, rng), field(n, 2, 6, rng)
    line = (yy + (field(n, 40, 160, rng) - 0.5) * 7) % 32
    level = 0.38 + 0.16 * (rough - 0.5) + 0.05 * (grain - 0.5) + 0.1 * (0.5 - line / 32)
    level = np.where(line < 3, level + 0.14, level)
    level = np.where(line > 30, 0.1, level)
    level -= np.clip(field(n, 14, 130, rng, (0.3, 1.8)) * 3 - 2.3, 0, 1) * 0.12
    return SCALE[steps(level, len(SCALE))].astype(np.uint8)


# ── 물 ─────────────────────────────────────────────────

@lru_cache(None)
def water_noise():
    """R 넓은 물결, G 잔물결, B 거품 자리, A 흘러내리는 물줄기."""
    rng = np.random.default_rng(31)
    n = FACE
    layers = [field(n, 22, 90, rng, (1.5, 0.75)), field(n, 9, 26, rng, (1.4, 0.8)), field(n, 7, 40, rng), field(n, 5, 60, rng, (0.25, 1.5))]
    return np.dstack([np.round(layer * 255).astype(np.uint8) for layer in layers])


def water_ramp():
    return WATER[None, :, :]


ALL = {"soil": lambda: soil()[0], "turf": lambda: turf()[0], "flags": lambda: flags()[0], "crag": lambda: crag()[0], "shingle": lambda: shingle()[0],
       "cliff": cliff, "ashlar": ashlar, "bank": bank, "riser": riser, "fringe": fringe, "cloud": cloud, "wood": wood, "scales": scales, "belly": belly}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, draw in ALL.items():
        Image.fromarray(draw()).save(out / f"{name}.png")
        print(name)
