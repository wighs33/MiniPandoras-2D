"""높이에서 색과 노멀맵을 내는 흙바닥(2026-12-24, jamieYard와 town).

terrain.dirt는 순서 디더와 테두리 있는 얼룩으로 그려 넓은 흙이 무늬로 보였다. 여기서는 높이를 먼저 만들고 색을 거기서 낸다:
파인 곳은 어둡고 솟은 곳은 밝다. 한쪽에서 비추는 명암은 그림에 칠하지 않고 노멀맵으로 넘겨 게임의 해가 비추게 한다.
흙을 드러낸 만큼 잔디도 걷어야 하므로 풀 자리 지도(FieldLawn이 읽는다)도 함께 그린다.

맵 생성기는 어디가 얼마나 닳았는지만 정해 wear()에 넘긴다(jamie_yard.py, town.py의 paint_ground). wear()가 바닥 그림과 노멀맵을 돌려주고,
풀 자리 지도와 미니맵용 바닥을 MapLayout에 둔다.
"""
import numpy as np

import pixelgen as pg
import terrain

T = pg.TILE

# 어두운 쪽은 보랏빛 갈색, 밝은 쪽은 누런 흙빛으로 색상을 돌린다. 밝기만 바꾼 램프는 죽어 보인다.
SOIL = pg.hexes("#2b1f22", "#3b2a27", "#4e382d", "#634834", "#79593d", "#8e6b48", "#a37e56", "#b99468", "#ceab7e")
ROCK = pg.hexes("#37323a", "#4d4749", "#67605c", "#837a70", "#a09484", "#bdb09b", "#d6cab3")
STRAW = pg.hexes("#7d6136", "#a5854a", "#c9aa68")
DEAD_LEAF = pg.hexes("#4a2f22", "#6d4429", "#8d5b33")

# 풀 자리 지도의 한 화소가 덮는 칸(FieldLawn.Spacing)과, 포기 그림의 보통 밝기(MapFoliageBuilder.TuftMid). 두 값은 그쪽과 같아야 한다.
LAWN_SPACING = 0.17
TUFT_MID = np.array([0x72, 0x90, 0x35])
# 법선을 기울이는 세기. 해가 낮아(34°) 이보다 세면 흙이 구겨진 종이처럼 보인다.
SLOPE = 0.62
# 맵 둘레 받침(MapSkirtBuilder)은 바닥 그림의 가장자리 네 칸을 거울처럼 되풀이하고 풀 포기가 서지 않는다.
SKIRT_BAND = 4
# 덤불·바위·팻말처럼 바닥에 그려 넣은 것(terrain.draw_outdoor)
STAMPED = ("bush", "rock", "sign")


# ── 모양 ───────────────────────────────────────────────

def sample(grid, y, x):
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    ty, tx = pg.smooth(y - y0), pg.smooth(x - x0)
    y0, x0 = np.clip(y0, 0, grid.shape[0] - 2), np.clip(x0, 0, grid.shape[1] - 2)
    top = grid[y0, x0] * (1 - tx) + grid[y0, x0 + 1] * tx
    bottom = grid[y0 + 1, x0] * (1 - tx) + grid[y0 + 1, x0 + 1] * tx
    return top * (1 - ty) + bottom * ty


def crack_distance(h, w, cell, rng, warp):
    """흙덩이 사이 틈까지의 거리(점). 덩이 자리를 크게 흔들어 크기가 제각각이다."""
    rows, cols = h // cell + 5, w // cell + 5
    jitter = rng.uniform(-0.25, 1.25, (rows, cols, 2))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    yy, xx = yy + warp[0], xx + warp[1]
    gy, gx = np.floor(yy / cell).astype(int) + 2, np.floor(xx / cell).astype(int) + 2
    nearest, second = np.full((h, w), 1e9), np.full((h, w), 1e9)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            cy, cx = np.clip(gy + dy, 0, rows - 1), np.clip(gx + dx, 0, cols - 1)
            d = np.hypot(yy - (cy - 2 + jitter[cy, cx, 0]) * cell, xx - (cx - 2 + jitter[cy, cx, 1]) * cell)
            closer = d < nearest
            second = np.where(closer, nearest, np.minimum(second, d))
            nearest = np.where(closer, d, nearest)
    return (second - nearest) / 2


def footprints(h, w, trodden, rng):
    """다져진 길에 남은 발자국: 앞볼과 뒤꿈치가 얕게 눌린 자리. 오가는 방향(남북)에서 조금씩 틀어진다."""
    depth = np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    for _ in range(int(h * w / 1100)):
        y, x = int(rng.integers(8, h - 8)), int(rng.integers(6, w - 6))
        if rng.random() > trodden[y, x] * 0.85:
            continue
        turn, sign, press = rng.normal(0, 0.35), rng.choice([-1, 1]), rng.uniform(0.45, 1)
        part = (slice(y - 7, y + 8), slice(max(0, x - 6), x + 7))
        dy, dx = yy[part] - y, xx[part] - x
        u, v = dx * np.cos(turn) + dy * np.sin(turn), (-dx * np.sin(turn) + dy * np.cos(turn)) * sign
        ball, heel = np.hypot(u / 2.5, (v + 2) / 3.2), np.hypot(u / 1.9, (v - 3.6) / 1.9)
        depth[part] = np.maximum(depth[part], press * np.clip(1.6 - np.minimum(ball, heel) * 1.4, 0, 1))
    return depth


def scatter_rocks(height, trodden, edge, rng):
    """
    돌을 박는다(height를 고친다). 잔돌이 아주 많고 굵은 돌은 드물며, 밟지 않는 가장자리로 밀려나 모인다.
    돌려주는 값: 돌 밝기(0~1, 돌이 아니면 −1), 돌마다 흙빛이 도는 정도(0~1).
    """
    h, w = height.shape
    rock, dusty = np.full((h, w), -1.0), np.zeros((h, w))
    gather = np.clip(pg.fractal_noise(h, w, rng, ((22, 0.7), (8, 0.3))) * 1.7 - 0.62, 0, 1)
    chance = (0.12 + gather) * (0.35 + 0.9 * edge) * (1.15 - 0.75 * trodden)
    count = int(h * w / 20)
    ys, xs, roll = rng.integers(0, h, count), rng.integers(0, w, count), rng.random(count)
    radius = np.minimum(0.55 * (1 - rng.random(count)) ** -0.62, 5.2)
    # 굵은 돌을 나중에 놓아 잔돌에 깎이지 않게 한다.
    for i in np.argsort(radius, kind="stable"):
        y, x, r = ys[i], xs[i], radius[i]
        if roll[i] > chance[y, x]:
            continue
        if r < 0.85:
            height[y, x] += 1.1
            rock[y, x], dusty[y, x] = rng.uniform(0.35, 0.8), rng.random()
            continue
        turn, squash = rng.uniform(0, np.pi), rng.uniform(0.6, 0.95)
        reach = int(np.ceil(r)) + 2
        part = (slice(max(0, y - reach), min(h, y + reach + 1)), slice(max(0, x - reach), min(w, x + reach + 1)))
        dy, dx = np.mgrid[part].astype(float)
        dy, dx = dy - y, dx - x
        u, v = dx * np.cos(turn) + dy * np.sin(turn), (-dx * np.sin(turn) + dy * np.cos(turn)) / squash
        angle = np.arctan2(v, u)
        lumpy = 1 + 0.13 * np.sin(angle * 3 + rng.uniform(0, 6)) + 0.08 * np.sin(angle * 5 + rng.uniform(0, 6))
        d = np.hypot(u, v) / (r * lumpy)
        inside, ring = d <= 1, (d > 1) & (d < 1 + 1.3 / r)
        dome = np.sqrt(np.clip(1 - d ** 2, 0, 1))
        ground = height[part].mean()
        # 돌 둘레는 파여 있다. 그래야 흙에 박혀 보인다.
        height[part][ring] = np.minimum(height[part][ring], ground - 0.9)
        height[part][inside] = (ground + 0.5 + dome * min(r, 3.4) * 0.85)[inside]
        rock[part][inside] = np.clip(rng.uniform(0.32, 0.72) + (dome - 0.6) * 0.18, 0, 1)[inside]
        dusty[part][inside] = rng.random()
    return rock, dusty


def soil(trodden, edge, rng):
    """
    흙 한 장. trodden(0~1)은 밟아 다져진 정도, edge(0~1)는 풀밭 가장자리에 가까운 정도(점 격자).
    돌려주는 값: 색 단계(SOIL의 칸, 실수), 높이(점), 돌 밝기, 돌의 흙빛(scatter_rocks).
    """
    h, w = trodden.shape
    wide = pg.fractal_noise(h, w, rng, ((70, 0.6), (26, 0.4))) - 0.5
    lumps = pg.fractal_noise(h, w, rng, ((11, 0.6), (6, 0.4))) - 0.5
    # 오가며 쓸린 결. 길게 이으면 빗으로 긁은 줄로 보여 짧게 끊고 휜다.
    bend = (pg.noise(h, w, 40, rng) - 0.5) * 12 + (pg.noise(h, w, 13, rng) - 0.5) * 12
    streaks = rng.random((h // 9 + 4, int((w + 80) / 3.2) + 4))
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    sweep = sample(streaks, yy / 9, (xx + bend + 20) / 3.2) - 0.5
    grain = rng.random((h, w)) - 0.5
    fine = pg.noise(h, w, 2, rng) - 0.5

    # 갈라진 틈은 마른 자리에만 끊겨 난다. 고르게 덮으면 타일 이음매로, 굵고 길면 지렁이로 보인다.
    warp = ((pg.noise(h, w, 9, rng) - 0.5) * 9, (pg.noise(h, w, 9, rng) - 0.5) * 9)
    big, small = crack_distance(h, w, 17, rng, warp), crack_distance(h, w, 8, rng, warp)
    dry = pg.fractal_noise(h, w, rng, ((34, 0.6), (12, 0.4)))
    broken = np.clip(pg.noise(h, w, 7, rng) * 2.4 - 0.7, 0, 1)
    crack = np.maximum(np.clip(1 - big / 0.8, 0, 1) * np.clip((dry - 0.56) * 7, 0, 1) * broken,
                       np.clip(1 - small / 0.8, 0, 1) * np.clip((dry - 0.62) * 9, 0, 1) * 0.6)

    height = wide * 5.0 + lumps * 4.2 * (1 - 0.35 * trodden) + fine * 0.55 + grain * 0.22
    height += sweep * (0.3 + 0.7 * trodden) * (0.35 + 1.3 * pg.noise(h, w, 19, rng))
    height -= trodden * 1.6 + crack * 1.1 + footprints(h, w, trodden, rng) * 1.1
    rock, dusty = scatter_rocks(height, trodden, edge, rng)

    hollow = np.clip((terrain.box_blur(height, 3) - height) / 2.2, -0.8, 1)
    pit = np.clip((terrain.box_blur(height, 9) - height) / 4.0, -0.8, 1)
    # 흙덩이의 명암은 색에도 넣는다. 노멀맵만 두면 해가 닿지 않는 그늘에서 결이 사라진다.
    tone = (4.75 - hollow * 1.7 - pit * 1.4 + wide * 3.4 + lumps * 2.0 + sweep * 0.5 + grain * 0.8
            + trodden * 0.7 - edge * 0.55 - crack * 1.3)
    return tone, height, rock, dusty


# ── 색 ────────────────────────────────────────────────

def shade(level):
    """색 단계(실수)를 흙 램프의 색으로. 디더로 섞지 않는다(격자 망점이 보인다)."""
    return SOIL[np.clip(np.round(level), 0, len(SOIL) - 1).astype(int)].astype(float)


def paint(tone, rock, dusty):
    """흙과 돌의 색(점 격자 RGB, 실수). 돌에 흙빛을 섞는다. 회색 그대로면 흙에서 떠 보인다."""
    image = shade(tone)
    level = np.clip(np.round(rock * (len(ROCK) - 1)), 0, len(ROCK) - 1).astype(int)
    share = (0.15 + 0.5 * dusty)[..., None]
    stone = rock >= 0
    image[stone] = (ROCK[level] * (1 - share) + shade(level + 2) * share)[stone]
    return image


def litter(image, height, chance, count, rng):
    """떨어진 지푸라기와 마른 잎. 흙 위에 얹혀 조금 솟는다(image와 height를 고친다)."""
    h, w = height.shape
    for _ in range(count):
        y, x = int(rng.integers(3, h - 3)), int(rng.integers(3, w - 3))
        if rng.random() > chance[y, x]:
            continue
        if rng.random() < 0.6:
            angle = rng.uniform(0, np.pi)
            for i in range(rng.integers(3, 7)):
                py, px = int(round(y + np.sin(angle) * i * 0.7)), int(round(x + np.cos(angle) * i))
                if 0 <= py < h and 0 <= px < w:
                    image[py, px] = STRAW[1 if i % 3 else 2]
                    height[py, px] += 0.8
        else:
            for dy, dx, color in ((0, 0, 2), (0, 1, 1), (1, 0, 1), (1, 1, 0)):
                image[y + dy, x + dx] = DEAD_LEAF[color]
                height[y + dy, x + dx] += 0.9


def normals(height, where):
    """높이에서 노멀맵(RGB, 빨강 = 그림 오른쪽, 초록 = 그림 위쪽). where 밖(풀밭·덤불)은 평평하다."""
    padded = np.pad(height, 1, mode="edge")
    right = -(padded[1:-1, 2:] - padded[1:-1, :-2]) / 2 * SLOPE * where
    up = (padded[2:, 1:-1] - padded[:-2, 1:-1]) / 2 * SLOPE * where
    normal = np.stack([right, up, np.ones_like(right)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return np.round((normal * 0.5 + 0.5) * 255).astype(np.uint8)


# ── 풀 자리 ────────────────────────────────────────────

def lawn_cells(field):
    """점 격자의 값을 풀 자리 지도의 화소마다 하나씩 뽑는다(MapFoliageBuilder.AddLawn과 같은 자리)."""
    h, w = field.shape[:2]
    y = ((np.arange(int(np.ceil(h / T / LAWN_SPACING))) + 0.5) * LAWN_SPACING * T).astype(int)
    x = ((np.arange(int(np.ceil(w / T / LAWN_SPACING))) + 0.5) * LAWN_SPACING * T).astype(int)
    return field[np.clip(y, 0, h - 1)][:, np.clip(x, 0, w - 1)]


def linear(color):
    c = np.asarray(color) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def is_grass(color):
    """풀빛인 점(MapFoliageBuilder.IsGrass와 같은 규칙)."""
    c = np.asarray(color) / 255
    high, low = c.max(-1), c.min(-1)
    span = np.maximum(high - low, 1e-9)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    hue = np.where(high == r, ((g - b) / span) % 6, np.where(high == g, (b - r) / span + 2, (r - g) / span + 4)) / 6
    return (hue > 0.17) & (hue < 0.42) & ((high - low) / np.maximum(high, 1e-9) > 0.3) & (high > 0.18)


def lawn_map(meadow, bareness, closed, rng):
    """
    풀 자리 지도(RGBA, 한 화소 = 포기 간격 한 칸, 알파 = 풀인지, 색 = 포기를 물들일 색).
    meadow는 흙을 드러내기 전의 풀밭 그림, bareness(0~1)는 흙이 드러난 정도, closed는 풀이 돋지 않는 자리(텃밭·집 밑)다.
    """
    pixels = lawn_cells(meadow)
    green = is_grass(pixels)
    rows, cols = green.shape
    bare = lawn_cells(bareness)
    # 가장자리 풀은 몇 포기씩 뭉쳐 성기어진다.
    clump = pg.noise(rows, cols, 3, rng) * 0.75 + rng.random((rows, cols)) * 0.25
    grow = clump > np.clip((bare - 0.16) / 0.42, 0, 1.01)
    thin = pg.fractal_noise(rows, cols, rng, ((6, 0.6), (2, 0.4)))
    grow &= rng.random((rows, cols)) > np.clip((thin - 0.5) * 1.2, 0, 0.35)
    # 이웃이 없는 포기는 밑동 그늘줄이 드러나 흙 위에 떠 보인다.
    grow &= sum(np.roll(grow, step, axis).astype(int) for step in (1, -1) for axis in (0, 1)) >= 2
    grow &= (green | (bare > 0.3)) & ~lawn_cells(closed)

    # 점 하나씩 뽑은 색은 포기마다 튄다. 둘레 풀색으로 고르고, 넓은 자리마다 마른 풀과 축축한 풀로 나눈다.
    tint = np.clip(linear(pixels) / linear(TUFT_MID), 0, 1) * green[..., None]
    around = np.maximum(terrain.box_blur(green, 2), 1e-3)
    tint = np.stack([terrain.box_blur(tint[..., k], 2) / around for k in range(3)], -1)
    age = pg.fractal_noise(rows, cols, rng, ((15, 0.6), (5, 0.4)))
    dry, damp = np.clip((age - 0.52) * 4, 0, 1)[..., None], np.clip((0.46 - age) * 4, 0, 1)[..., None]
    worn = np.clip((bare - 0.28) / 0.34 * 1.3, 0, 1)[..., None]
    tint *= 1 + dry * np.array([0.14, 0, -0.2]) + damp * np.array([-0.22, -0.1, 0.05])
    tint *= 1 + worn * np.array([0.08, -0.07, -0.2])
    tint *= 1 + (rng.random((rows, cols, 1)) - 0.5) * 0.16
    return np.dstack([np.clip(tint * 255, 0, 255), grow * 255]).astype(np.uint8)


# ── 맵에 흙 드러내기 ───────────────────────────────────

def distance_to(points, xx, yy):
    """꺾은선까지의 거리(칸)."""
    distance = np.full(xx.shape, np.inf)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        distance = np.minimum(distance, np.hypot(xx - ax - t * dx, yy - ay - t * dy))
    return distance


def without(kinds, *removed):
    """바닥 종류 격자에서 몇 가지를 풀밭으로 바꾼 것."""
    return np.where(np.isin(kinds, removed), "grass", kinds)


def wear(m, meadow, kinds, trodden, bare, closed, paved=None, cobble=None, tilled=None, through=None, bury=False):
    """
    풀밭 그림(meadow, 점 격자)에 닳은 흙을 드러낸다. 돌려주는 값: 바닥 그림, 노멀맵. 풀 자리 지도와 미니맵용 바닥은 m에 둔다.
    kinds: meadow를 그린 바닥 종류 격자.    trodden(0~1): 밟아 다져진 정도.    bare(0~1): 흙이 드러난 정도.    closed: 풀이 돋지 않는 자리.
    paved: 흙이 덮지 않는 바닥(돌길·물·다리).    cobble: 그 가운데 흙이 묻어 나오는 돌길.    tilled(0~1): 갈아 놓은 밭.
    through: 맵 밖으로 이어지는 흙길. 주면 가장자리 네 칸의 다른 흙은 바닥 대신 장식 그림에 그린다. 바닥에 그리면 둘레 받침이 되풀이해
    맵 밖 풀밭에 흙 얼룩이 생긴다.
    bury: 드러난 흙이 바닥에 그려 넣은 덤불을 덮는다.
    """
    h, w = meadow.shape[:2]
    nowhere = np.zeros((h, w), dtype=bool)
    paved = nowhere if paved is None else paved
    cobble = nowhere if cobble is None else cobble
    tilled = np.zeros((h, w)) if tilled is None else tilled
    rng = np.random.default_rng(2412)
    yy, xx = np.mgrid[0:h, 0:w] / T
    things = (terrain.draw_outdoor(without(kinds, *STAMPED).tolist(), seed=m.seed) != meadow).any(-1)

    bare = bare + (pg.fractal_noise(h, w, rng, ((26, 0.45), (9, 0.35), (4, 0.2))) - 0.5) * 0.75 * (1 - np.clip(tilled * 2, 0, 0.6))
    is_open = (bare > 0.5) & ~paved
    if bury:
        things &= ~is_open
    mix = np.clip((bare - 0.28) / 0.34, 0, 1)

    edge = np.clip(1 - terrain.distance_inside(is_open | cobble, 14) / 12, 0, 1)
    # 가꾼 밭에는 돌이 없다. edge가 이만큼 낮으면 돌이 놓일 확률이 0이다(scatter_rocks).
    edge = np.where(tilled > 0.15, -0.389, edge)
    tone, height, rock, dusty = soil(trodden, edge, np.random.default_rng(61))
    if tilled.any():
        # 괭이로 켠 골이 가로로 얕게 난다. 갈아엎은 흙은 젖어 어둡다.
        comb = np.sin((yy * T + (pg.noise(h, w, 15, np.random.default_rng(8)) - 0.5) * 7) * 2 * np.pi / 7)
        turned = np.clip(tilled * 2 - 0.6, 0, 1)
        tone += turned * (comb * 0.75 - 1.5)
        height += turned * comb
    earth = paint(tone - (1 - mix) * 1.6, rock, dusty)
    litter(earth, height, mix * 0.45 + 0.25, int(h * w / 90), np.random.default_rng(7))

    # 포기 사이로 보이는 풀밭 바닥은 흙이 비치는 짙은 초록이다. 밝은 풀빛이면 넓은 초록 한 장으로 보인다. 받침이 되풀이하는 띠는 그대로 둔다.
    inland = np.clip(np.minimum.reduce([xx, yy, m.width - xx, m.height - yy]) - SKIRT_BAND, 0, 1)
    ground = meadow * (1 - inland[..., None] * (1 - np.array([0.72, 0.7, 0.74])))
    speck, dots = pg.fractal_noise(h, w, rng, ((9, 0.5), (4, 0.5))), rng.random((h, w))
    roots = (speck + (dots - 0.5) * 0.3) < 0.38 * inland
    ground[roots] = shade(np.minimum(tone - 3.2, 4))[roots]
    crumbly = (mix + (speck - 0.5) * 0.9 + (dots - 0.5) * 0.25) > 0.42
    is_soil = np.where(inland > 0, crumbly, is_open) & ~things & ~paved
    if through is not None:
        band = (inland == 0) & ~through
        # 조각은 바닥보다 조금 떠 있다. 바닥의 흙과 맞대기만 하면 비스듬히 볼 때 그 틈으로 풀빛이 새므로, 같은 흙을 두 점 겹친다.
        lapped = pg.neighbours(pg.neighbours(band) | band) | band
        put_patches(m, crumbly & (mix > 0) & lapped & ~things & ~paved, earth, normals(height, lapped))
        is_soil &= ~band
    ground[is_soil] = earth[is_soil]
    kept = things | paved
    ground[kept] = meadow[kept]
    if cobble.any():
        is_soil |= spill(ground, meadow, earth, is_open, cobble & ~things, dots)

    # 미니맵에는 풀 포기가 서지 않는다. 포기 밑의 짙은 바닥 대신 풀밭 그림을 보인다.
    m.minimap_ground = np.where((is_open & ~things)[..., None], earth, meadow).astype(np.uint8)
    m.lawn = lawn_map(meadow, bare, closed | paved, np.random.default_rng(99))
    return ground.astype(np.uint8), normals(height, is_soil)


def spill(ground, meadow, earth, is_open, cobble, dots):
    """돌길로 묻어 나온 흙(ground를 고친다): 돌 틈부터 메우다가 길에서 멀어지면 끊기고, 가까운 돌은 흙먼지로 누렇다. 돌려주는 값: 흙이 덮은 점."""
    h, w = cobble.shape
    near = terrain.box_blur(terrain.box_blur(is_open.astype(float), 12), 8) * cobble
    gap = (meadow == pg.STONE[1]).all(-1)
    clump = pg.fractal_noise(h, w, np.random.default_rng(5), ((13, 0.6), (5, 0.4))) - 0.5
    reached = cobble & (near > 0.015)
    dust = np.round(np.clip(near * 1.7 + clump * 0.7, 0, 0.6) * 5) / 5 * reached * 0.75
    ground[:] = ground * (1 - dust[..., None]) + SOIL[5] * dust[..., None]
    covered = reached & (near * 2 + clump * 1.5 + (dots - 0.5) * 0.15 > np.where(gap, 0.2, 0.66))
    ground[covered] = earth[covered]
    return covered


def put_patches(m, where, earth, normal):
    """where의 흙을 떨어진 덩어리마다 장식 그림(soil_0 …)과 그 노멀맵으로 맵에 놓는다. 집터 그림과 겹치는 점은 비운다(같은 높이라 깜빡인다)."""
    where = where.copy()
    for decal in m.decals:
        picture, left, top = m.images[decal["image"]], decal["left"] // pg.SCALE, decal["top"] // pg.SCALE
        under = where[max(top, 0):top + picture.shape[0], max(left, 0):left + picture.shape[1]]
        under &= picture[max(-top, 0):, max(-left, 0):, 3][:under.shape[0], :under.shape[1]] == 0
    h, w = where.shape
    waiting = {(int(y), int(x)) for y, x in zip(*np.nonzero(where.reshape(h // T, T, w // T, T).any(axis=(1, 3))))}
    count = 0
    while waiting:
        group, frontier = set(), [min(waiting)]
        while frontier:
            y, x = frontier.pop()
            if (y, x) in waiting:
                waiting.remove((y, x))
                group.add((y, x))
                frontier += [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        rows, cols = [y for y, _ in group], [x for _, x in group]
        part = (slice(min(rows) * T, (max(rows) + 1) * T), slice(min(cols) * T, (max(cols) + 1) * T))
        picture = np.dstack([earth[part], where[part] * 255]).astype(np.uint8)
        m.decal(f"soil_{count}", picture, part[1].start, part[0].start)
        m.images[f"soil_{count}_normal"] = np.dstack([normal[part], np.full(where[part].shape, 255, np.uint8)])
        count += 1


def bare_plot(plot, wall):
    """집터 그림에서 흙을 걷어 맵의 흙이 비치게 한다(다른 무늬의 네모가 남지 않게). 디딤돌·꽃밭·벽 앞 자갈만 남긴다. wall은 벽 아래 줄(점)이다."""
    def painted(*colors):
        return (plot[..., None, :3] == np.array(colors)).all(-1).any(-1)

    stones = painted(*pg.STONE[2:])
    # 흙에 흩은 잔돌은 한두 점이고, 디딤돌과 꽃밭 테두리 돌은 뭉쳐 있다.
    laid = stones & (terrain.box_blur(stones, 1) > 0.55)
    rows = np.arange(plot.shape[0])[:, None]
    laid |= stones & (rows >= wall) & (rows < wall + 14)
    plot[(painted(*pg.DIRT[1:], pg.GRASS[1], pg.GRASS[4]) | stones) & ~laid, 3] = 0
