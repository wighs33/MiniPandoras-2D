"""세우는 소품의 밑그림(2026-12-27, 점 하나 1.6cm). 나무·쇠·천·돌로 된 물건을 입체로 짜 맞춰 비스듬히 본 도트로 옮긴다.

여기서 나온 그림은 밑그림이다. Aseprite로 옮겨 점을 다듬고 검사한 뒤에 게임에 넣는다(Docs/ArtUpgrade/PixelStudy/aseprite/props/).
자리는 점 단위로 (오른쪽 x, 위 y, 보는 쪽 z)이고 바닥이 y = 0이다. 빛은 왼쪽 위 앞에서 온다.
면마다 재질의 결(널의 이음, 나뭇결, 못, 천의 주름)을 면의 자리(u, v)로 그리고, 밝기를 재질의 색 단계로 끊는다.
"""
import math

import numpy as np
from PIL import Image

import fine_tiles as ft

LIGHT = np.array((-0.50, 0.72, 0.48))
LIGHT /= np.linalg.norm(LIGHT)
WOOD = ft.hexes("#1d1419", "#33211f", "#4b3126", "#66452f", "#835d3a", "#a0784a", "#bb965f", "#d4b67c")
OLD_WOOD = ft.hexes("#1f1a20", "#352c2f", "#4d413c", "#67584c", "#82715d", "#9d8b70", "#b8a786", "#d0c3a0")
IRON = ft.hexes("#15141d", "#262733", "#3a3d4a", "#535966", "#727984", "#969c9f", "#bfc2ba")
ROPE = ft.hexes("#33251f", "#5b442f", "#866a45", "#ae9262", "#cfb886")
HAY = ft.hexes("#3f2c1e", "#66481f", "#916c2b", "#ba923e", "#d8b75a", "#ecd886")
CLOTH_WINE = ft.hexes("#23121f", "#3c1a2c", "#5a2638", "#7a3444", "#984852", "#b56663")
CLOTH_CREAM = ft.hexes("#3a2f38", "#5d4f50", "#85736a", "#ab9983", "#cdbd9c", "#e6dabb")
THATCH = ft.hexes("#2b2320", "#493829", "#695237", "#876d47", "#a4895c", "#bfa778")       # 비바람에 바랜 짚
OILED_HIDE = ft.hexes("#1d191c", "#332a28", "#4a3d34", "#625143", "#7b6753", "#947e67")   # 기름 먹인 묵은 가죽
HIDE = ft.hexes("#22181c", "#3a2827", "#553a31", "#70503d", "#8c6a4e", "#a88663")
STONE = ft.STONE
ROCK = ft.ROCK
MOSS = ft.MOSS
EMBER = ft.hexes("#3a1420", "#7c2320", "#c4481f", "#f08a2c", "#ffd061")


def noise(seed, *values):
    """자리마다 정해진 난수(0~1)."""
    total = np.zeros(np.broadcast(*values).shape) + seed * 17.13
    for i, value in enumerate(values):
        total = total + np.floor(value) * (12.9898 + 65.17 * i)
    return (np.sin(total) * 43758.5453) % 1


def smooth(seed, u, v):
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a, b = noise(seed, iu, iv), noise(seed, iu + 1, iv)
    c, d = noise(seed, iu, iv + 1), noise(seed, iu + 1, iv + 1)
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


# ── 재질: (u, v, seed) → 밝기에 더할 값. u는 긴 쪽(점), v는 짧은 쪽(점) ──

def grain(u, v, seed):
    """나뭇결: 길게 이어지는 줄과 옹이."""
    lines = smooth(seed, u / 26, v / 1.7) - 0.5
    broad = smooth(seed + 3, u / 40, v / 5) - 0.5
    crack = smooth(seed + 7, u / 18, v / 1.0) > 0.86
    return 0.16 * lines + 0.12 * broad - 0.2 * crack


def planks(wide, nails=0, gap=1):
    """너비 wide의 널이 나란하다. nails마다 못이 박혔다."""
    def look(u, v, seed):
        board = np.floor(v / wide)
        inside = v - board * wide
        tone = grain(u + 37 * board, v, seed) + 0.16 * (noise(seed + 1, board) - 0.5)
        tone = np.where(inside < gap, -0.42, np.where(inside < gap + 1, tone + 0.09, tone))
        if nails:
            along = np.mod(u - nails / 2, nails)
            tone = np.where((along < 2) & (np.abs(inside - wide / 2) < 1), -0.4, tone)
        return tone
    return look


def forged(u, v, seed):
    return 0.14 * (smooth(seed, u / 5, v / 4) - 0.5)


def woven(u, v, seed):
    """천: 넓은 주름과 이은 자리."""
    return 0.10 * (smooth(seed, u / 16, v / 22) - 0.5) + 0.05 * (smooth(seed + 2, u / 4, v / 9) - 0.5)


def furry(u, v, seed):
    return 0.2 * (smooth(seed, u / 3, v / 7) - 0.5) + 0.12 * (smooth(seed + 2, u / 14, v / 14) - 0.5)


def straw(u, v, seed):
    return 0.42 * (smooth(seed, u / 9, v / 1.3) - 0.5) + 0.1 * (smooth(seed + 1, u / 20, v / 8) - 0.5)


def rocky(u, v, seed):
    return 0.2 * (smooth(seed, u / 6, v / 5) - 0.5) + 0.08 * (smooth(seed + 1, u / 2, v / 2) - 0.5)


def rings(u, v, seed):
    """나이테: u, v는 마구리 가운데에서 잰 자리."""
    far = np.hypot(u, v * 1.02) + 1.2 * smooth(seed, u / 4, v / 4)
    return 0.16 + np.where(np.mod(far, 3.2) < 1.1, -0.17, 0.05)


def plain(u, v, seed):
    return np.zeros(np.broadcast(u, v).shape)


class Forge:
    def __init__(self, width, height, yaw=-24.0, pitch=24.0, ground=6, size=1.0):
        """width × height 점. 물건의 가운데가 그림 가운데, 바닥(z = 0)이 아래에서 ground 점 위다.
        size는 물건을 키우는 배율이다. 점을 늘이는 것이 아니라 더 많은 점으로 다시 그리므로 널·결·못은 굵어지지 않고 촘촘해진다."""
        width, height = round(width * size), round(height * size)
        self.width, self.height, self.ground, self.size = width, height, ground * size, size
        yaw, pitch = math.radians(yaw), math.radians(pitch)
        turn = np.array([[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]])
        tip = np.array([[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]])
        self.view = tip @ turn
        self.light = self.view.T @ LIGHT                       # 화면에서 늘 왼쪽 위 앞
        self.depth = np.full((height, width), -1e9)
        self.tone = np.zeros((height, width))
        self.normal = np.zeros((height, width, 3))
        self.ramp = np.full((height, width), -1)
        self.thing = np.full((height, width), -1)
        self.flat = np.zeros((height, width), bool)
        self.ramps, self.count = [], 0
        self.contrast = 1.0                                     # 바위처럼 면이 또렷해야 하는 것은 높인다
        self.stack = [np.diag([size, size, size, 1.0])]

    # ── 자리 옮기기 ──

    def push(self, move=(0, 0, 0), turn=(0, 0, 0)):
        """이 뒤에 놓는 것을 옮기고 돌린다(도, x축·y축·z축 차례)."""
        ax, ay, az = (math.radians(a) for a in turn)
        rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
        ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
        rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
        matrix = np.eye(4)
        matrix[:3, :3], matrix[:3, 3] = rz @ ry @ rx, move
        self.stack.append(self.stack[-1] @ matrix)
        return self

    def pop(self):
        self.stack.pop()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.pop()

    # ── 그리기 ──

    def number(self, ramp):
        for i, known in enumerate(self.ramps):
            if known is ramp:
                return i
        self.ramps.append(ramp)
        return len(self.ramps) - 1

    def surface(self, places, uvs, triangles, ramp, look, seed=0, bias=0.0, normals=None, thing=None, flat=False):
        """삼각형들을 깊이 판에 찍는다. 앞뒤 구분 없이 보이는 쪽이 바깥이다."""
        if thing is None:
            self.count += 1
            thing = self.count
        matrix = self.stack[-1]
        world = np.asarray(places, float) @ matrix[:3, :3].T + matrix[:3, 3]
        seen = world @ self.view.T
        sx, sy = seen[:, 0] + self.width / 2, self.height - self.ground - seen[:, 1]
        uvs = np.asarray(uvs, float) * self.size
        if normals is not None:
            normals = np.asarray(normals, float) @ matrix[:3, :3].T
        colour = self.number(ramp)
        for a, b, c in triangles:
            x0, x1 = int(max(0, math.floor(min(sx[a], sx[b], sx[c])))), int(min(self.width, math.ceil(max(sx[a], sx[b], sx[c])) + 1))
            y0, y1 = int(max(0, math.floor(min(sy[a], sy[b], sy[c])))), int(min(self.height, math.ceil(max(sy[a], sy[b], sy[c])) + 1))
            area = (sx[b] - sx[a]) * (sy[c] - sy[a]) - (sx[c] - sx[a]) * (sy[b] - sy[a])
            if x0 >= x1 or y0 >= y1 or abs(area) < 1e-6:
                continue
            px, py = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            wb = ((px - sx[a]) * (sy[c] - sy[a]) - (sx[c] - sx[a]) * (py - sy[a])) / area
            wc = ((sx[b] - sx[a]) * (py - sy[a]) - (px - sx[a]) * (sy[b] - sy[a])) / area
            wa = 1 - wb - wc
            z = wa * seen[a, 2] + wb * seen[b, 2] + wc * seen[c, 2]
            at = np.s_[y0:y1, x0:x1]
            here = (wa >= -1e-6) & (wb >= -1e-6) & (wc >= -1e-6) & (z > self.depth[at])
            if not here.any():
                continue
            if normals is None:
                n = np.cross(world[b] - world[a], world[c] - world[a])
                n = np.broadcast_to(n / max(np.linalg.norm(n), 1e-9), (*px.shape, 3))
            else:
                n = wa[..., None] * normals[a] + wb[..., None] * normals[b] + wc[..., None] * normals[c]
                n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
            n = np.where((n @ self.view[2])[..., None] < 0, -n, n)
            u = wa * uvs[a, 0] + wb * uvs[b, 0] + wc * uvs[c, 0]
            v = wa * uvs[a, 1] + wb * uvs[b, 1] + wc * uvs[c, 1]
            facing = n @ self.light
            tone = 0.36 + 0.42 * np.clip(facing, 0, 1) - 0.09 * np.clip(-facing, 0, 1)
            tone = 0.56 + (tone - 0.56) * self.contrast + look(u, v, seed) + bias
            for plane, value in ((self.depth, z), (self.tone, tone), (self.normal, n)):
                plane[at][here] = value[here]
            self.ramp[at][here], self.thing[at][here], self.flat[at][here] = colour, thing, flat

    def quad(self, corners, ramp, look, seed=0, bias=0.0, uv=None, thing=None):
        """네 모서리(둘레 차례). u는 첫 변을 따라간다."""
        a, b, c, d = (np.array(p, float) for p in corners)
        long, short = np.linalg.norm(b - a), np.linalg.norm(d - a)
        uvs = uv or [(0, 0), (long, 0), (long, short), (0, short)]
        self.surface([a, b, c, d], uvs, [(0, 1, 2), (0, 2, 3)], ramp, look, seed, bias, thing=thing)

    def box(self, x0, y0, z0, x1, y1, z1, ramp, look=grain, seed=0, run="x", bias=0.0, top=None):
        """곧은 상자. run은 결이 흐르는 축이다. top = (색, 결)로 윗면만 달리 칠한다."""
        self.count += 1
        thing = self.count
        p = lambda x, y, z: (x, y, z)
        faces = {
            "front": (p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1), "x", "y"), "back": (p(x0, y0, z0), p(x1, y0, z0), p(x1, y1, z0), p(x0, y1, z0), "x", "y"),
            "left": (p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1), p(x0, y1, z0), "z", "y"), "right": (p(x1, y0, z0), p(x1, y0, z1), p(x1, y1, z1), p(x1, y1, z0), "z", "y"),
            "top": (p(x0, y1, z1), p(x1, y1, z1), p(x1, y1, z0), p(x0, y1, z0), "x", "z"), "bottom": (p(x0, y0, z1), p(x1, y0, z1), p(x1, y0, z0), p(x0, y0, z0), "x", "z"),
        }
        axis = {"x": 0, "y": 1, "z": 2}
        for i, (name, (a, b, c, d, along, across)) in enumerate(faces.items()):
            uvs = []
            for corner in (a, b, c, d):
                first, second = corner[axis[along]], corner[axis[across]]
                uvs.append((first, second) if run == along else (second, first) if run == across else (first * 0.25, second))
            colour, texture = top if top and name == "top" else (ramp, look)
            self.surface([a, b, c, d], uvs, [(0, 1, 2), (0, 2, 3)], colour, texture, seed + i, bias, thing=thing)

    def rod(self, start, end, r0, r1=None, ramp=WOOD, look=grain, seed=0, sides=12, caps=rings, bias=0.0, cap_ramp=None):
        """통나무나 막대. 마구리에는 나이테가 있다."""
        self.count += 1
        thing = self.count
        r1 = r0 if r1 is None else r1
        a, b = np.array(start, float), np.array(end, float)
        ahead = (b - a) / np.linalg.norm(b - a)
        side = np.cross(ahead, (0, 0, 1.0) if abs(ahead[2]) < 0.9 else (0, 1.0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(side, ahead)
        length = np.linalg.norm(b - a)
        places, uvs, normals = [], [], []
        for i in range(sides + 1):
            angle = 2 * math.pi * i / sides
            out = side * math.cos(angle) + up * math.sin(angle)
            for at, radius, gone in ((a, r0, 0), (b, r1, length)):
                places.append(at + out * radius)
                uvs.append((gone, angle * max(r0, r1)))
                normals.append(out)
        triangles = [t for i in range(sides) for t in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))]
        self.surface(places, uvs, triangles, ramp, look, seed, bias, normals, thing)
        for at, radius, way in ((a, r0, -ahead), (b, r1, ahead)):
            if radius > 0.6:
                ring = [at + (side * math.cos(2 * math.pi * i / sides) + up * math.sin(2 * math.pi * i / sides)) * radius for i in range(sides)]
                flat = [(math.cos(2 * math.pi * i / sides) * radius, math.sin(2 * math.pi * i / sides) * radius) for i in range(sides)]
                self.surface([at] + ring, [(0, 0)] + flat, [(0, i + 1, (i + 1) % sides + 1) for i in range(sides)], ramp if cap_ramp is None else cap_ramp, caps, seed + 5, bias, [way] * (sides + 1), thing)

    def ball(self, centre, reach, ramp, look=plain, seed=0, bias=0.0, rows=10, sides=16, lump=0.0):
        """둥근 것. reach = (가로, 세로, 깊이) 반지름. lump만큼 울퉁불퉁하다."""
        rng = np.random.default_rng(seed)
        knobs = rng.normal(size=(7, 3))
        knobs /= np.linalg.norm(knobs, axis=1, keepdims=True)
        heights = rng.uniform(-1, 1, 7)
        places, uvs, normals = [], [], []
        for r in range(rows + 1):
            for s in range(sides + 1):
                lat, lon = math.pi * (r / rows - 0.5), 2 * math.pi * s / sides
                way = np.array((math.cos(lat) * math.cos(lon), math.sin(lat), math.cos(lat) * math.sin(lon)))
                swell = 1 + lump * float((heights * np.clip(knobs @ way, 0, 1) ** 3).sum())
                places.append(np.array(centre) + way * np.array(reach) * swell)
                uvs.append((lon * reach[0], lat * reach[1]))
                normals.append(way / np.array(reach))
        normals = [n / np.linalg.norm(n) for n in normals]
        wide = sides + 1
        triangles = [t for r in range(rows) for s in range(sides) for t in ((r * wide + s, r * wide + s + 1, (r + 1) * wide + s + 1), (r * wide + s, (r + 1) * wide + s + 1, (r + 1) * wide + s))]
        self.surface(places, uvs, triangles, ramp, look, seed, bias, normals)

    def sheet(self, shape, rows, cols, ramp, look=woven, seed=0, bias=0.0, thing=None, where=None):
        """천이나 가죽: shape(s, t) → 자리, s와 t는 0~1. where(s, t)가 거짓인 조각은 뺀다."""
        grid = np.array([[shape(c / cols, r / rows) for c in range(cols + 1)] for r in range(rows + 1)], float)
        across, down = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
        normals = np.cross(across, down)
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
        lengths_u = np.linalg.norm(np.diff(grid, axis=1), axis=2).mean(axis=0).cumsum()
        lengths_v = np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(axis=1).cumsum()
        us, vs = np.concatenate([[0], lengths_u]), np.concatenate([[0], lengths_v])
        uvs = [(us[c], vs[r]) for r in range(rows + 1) for c in range(cols + 1)]
        wide = cols + 1
        triangles = [t for r in range(rows) for c in range(cols) if where is None or where((c + 0.5) / cols, (r + 0.5) / rows)
                     for t in ((r * wide + c, r * wide + c + 1, (r + 1) * wide + c + 1), (r * wide + c, (r + 1) * wide + c + 1, (r + 1) * wide + c))]
        self.surface(grid.reshape(-1, 3), uvs, triangles, ramp, look, seed, bias, normals.reshape(-1, 3), thing)

    def cord(self, points, radius=1.0, ramp=ROPE, seed=0, bias=0.0):
        """늘어진 밧줄."""
        for a, b in zip(points, points[1:]):
            self.rod(a, b, radius, ramp=ramp, look=lambda u, v, s: np.where(np.mod(u + v, 3) < 1, -0.18, 0.06), seed=seed, sides=6, caps=plain, bias=bias)

    def stone(self, centre, reach, seed, ramp=ROCK, facets=16, moss=0.4, bias=0.0):
        """모난 바위: 여러 평면으로 깎은 덩어리. 위에 이끼가 앉는다."""
        rng = np.random.default_rng(seed)
        ways = rng.normal(size=(facets, 3))
        ways[:, 1] = np.abs(ways[:, 1]) * 0.9
        ways /= np.linalg.norm(ways, axis=1, keepdims=True)
        ways = np.concatenate([ways, [[0, 1, 0.05], [1, 0.1, 0], [-1, 0.1, 0], [0, 0.1, 1], [0, 0.1, -1], [0, -1, 0]]])
        cut = np.concatenate([rng.uniform(0.62, 0.95, facets), [0.88, 0.95, 0.95, 0.95, 0.95, 0.45]])
        rows, sides = 60, 96
        self.contrast = 1.55
        places, normals = [], []
        for r in range(rows + 1):
            for s in range(sides + 1):
                lat, lon = math.pi * (r / rows - 0.5), 2 * math.pi * s / sides
                way = np.array((math.cos(lat) * math.cos(lon), math.sin(lat), math.cos(lat) * math.sin(lon)))
                facing = ways @ way
                far = np.where(facing > 1e-3, cut / np.maximum(facing, 1e-3), 9)
                pick = int(np.argmin(far))
                places.append(np.array(centre) + way * far[pick] * np.array(reach))
                n = ways[pick] / np.array(reach)
                normals.append(n / np.linalg.norm(n))
        wide = sides + 1
        self.count += 1
        thing = self.count
        uvs = [(p[0] + p[2] * 0.6, p[1] + p[2] * 0.4) for p in places]
        plain_faces, mossy = [], []
        for r in range(rows):
            for s in range(sides):
                a, b, c, d = r * wide + s, r * wide + s + 1, (r + 1) * wide + s + 1, (r + 1) * wide + s
                damp = 0.6 * float(smooth(seed + 5, np.array(uvs[a][0] / 9.0), np.array(uvs[a][1] / 9.0))) + 0.4 * float(noise(seed, np.array(uvs[a][0] / 2.5), np.array(uvs[a][1] / 2.5)))
                (mossy if normals[a][1] > 0.45 and damp < moss else plain_faces).extend([(a, b, c), (a, c, d)])
        self.surface(places, uvs, plain_faces, ramp, rocky, seed, bias, normals, thing)
        self.surface(places, uvs, mossy, MOSS, furry, seed, bias - 0.05, normals, thing)
        self.contrast = 1.0

    # ── 마무리 ──

    def finish(self, contact=True):
        """밝기를 재질의 색 단계로 끊고, 모서리에 빛을 얹고, 겹친 자리에 그늘과 외곽선을 넣는다."""
        solid = self.ramp >= 0
        tone = self.tone.copy()
        depth = np.where(solid, self.depth, -1e9)

        def moved(plane, dy, dx, fill):
            out = np.full_like(plane, fill)
            h, w = plane.shape[:2]
            out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = plane[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
            return out

        # 왼쪽 위에 앞으로 나온 것이 있으면 그 그늘에 든다.
        for reach, drop in ((1, 0.13), (2, 0.10), (3, 0.07), (4, 0.04)):
            for dy, dx in ((reach, 0), (reach, reach), (0, reach)):
                ahead = moved(depth, dy, dx, -1e9) - depth
                other = moved(self.thing, dy, dx, -1) != self.thing
                tone -= np.where(solid & other & (ahead > 2.5) & (ahead < 60), drop * (0.6 if dy == 0 else 1), 0)
        # 면이 꺾이는 위·왼쪽 모서리는 닳아 밝다.
        for dy, dx in ((1, 0), (0, 1)):
            above, same = moved(self.normal, dy, dx, 0.0), moved(self.thing, dy, dx, -1) == self.thing
            bend = (above * self.normal).sum(axis=2) < 0.82
            lit = (self.normal @ self.light) - (above @ self.light)
            tone += np.where(solid & same & bend & (lit < 0) & (np.abs(moved(depth, dy, dx, -1e9) - depth) < 4), 0.13, 0)
        if contact:
            yy = np.arange(self.height)[:, None]
            foot = self.height - self.ground
            tone -= np.clip((yy - foot + 7) / 7, 0, 1) * 0.13
        image = np.zeros((self.height, self.width, 4), np.uint8)
        steps = np.zeros_like(self.ramp)
        for i, ramp in enumerate(self.ramps):
            here = self.ramp == i
            steps[here] = np.clip(np.floor(tone[here] * len(ramp)), 0, len(ramp) - 1)
        steps = settle(steps, self.ramp, self.thing)
        # 겹친 것 사이의 줄: 뒤쪽 한 점이 재질의 가장 어두운 색
        line = np.zeros_like(solid)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            line |= solid & (moved(depth, dy, dx, -1e9) - depth > 2.2) & (moved(self.thing, dy, dx, -1) != self.thing)
        edge = np.zeros_like(solid)
        bright = np.zeros_like(solid)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            beside = solid & ~moved(solid, dy, dx, False)
            edge |= beside
            if dy == 1 or dx == 1:
                bright |= beside
        steps = np.where(line, 0, steps)
        steps = np.where(edge, np.where(bright & (steps >= 3), 1, 0), steps)
        for i, ramp in enumerate(self.ramps):
            here = self.ramp == i
            image[here, :3] = ramp[steps[here]]
        image[solid, 3] = 255
        return Image.fromarray(image)


def settle(steps, ramp, thing, passes=2):
    """홀로 선 점을 이웃의 단계로 모은다(덩어리로 읽히게)."""
    for _ in range(passes):
        around = []
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            near = np.roll(steps, (dy, dx), (0, 1))
            around.append(np.where((np.roll(ramp, (dy, dx), (0, 1)) == ramp) & (np.roll(thing, (dy, dx), (0, 1)) == thing), near, -9))
        around = np.stack(around)
        alone = ~(around == steps).any(axis=0) & (around > -9).any(axis=0)
        closest = np.take_along_axis(around, np.argmin(np.where(around > -9, np.abs(around - steps), 99), axis=0)[None], 0)[0]
        steps = np.where(alone, closest, steps)
    return steps


def crop(image, pad=0):
    box = image.getbbox()
    return image.crop((box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad))
