"""높낮이가 진짜로 있는 야외 맵의 땅(2026-12-27, 뱀성 가는 벼랑길부터).

한 칸을 가로세로 넷으로 나눈 격자에 높이를 적으면, 그 높이대로 윗면·벼랑·돌벽·계단·물을 메시로 짓고 바닥 그림을 칠한다.
옛 맵의 relief.py(바닥 그림을 일으키는 방식)와 달리 면마다 제 그림(fine_tiles.py)이 있어 옆면도 점 하나가 1/64칸이다.

  terrain.json      부분 목록(이름, 종류, 그림, 꼭짓점 수 …)      Editor/WebGame/MapTerrain.cs가 읽는다
  terrain.bin       부분마다 자리, 법선, uv, 색, 삼각형
  heights.bin       걷는 높이(칸의 1/64을 1로, 두 바이트)          GameMap.HeightAt이 읽는다
  ground.png        맵 안쪽 윗면(한 칸 64점), ground_slope.png 노멀맵, lawn.png 풀 자리, ground_minimap.png 미니맵 바닥

자리는 모두 (동쪽 x, 남쪽 y, 높이 z) 칸이고 맵 왼쪽 위가 (0, 0)이다. 맵 바깥 둘레(margin)도 같은 격자에서 짓는다.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import fine_tiles as ft
from fine_facing import FACING, facing

SUB = 4                 # 한 칸의 격자(충돌 칸과 같다)
DOTS = ft.DOTS
UNITS = 64              # heights.bin의 1칸
BLOCK = ft.SIZE         # 바닥 그림을 한 번에 칠하는 크기(16칸, 재질 한 장)
FACE_U, FACE_V = 1024 / DOTS, 512 / DOTS      # 벼랑 그림 한 장이 덮는 칸
LAWN_SPACING = 0.17     # FieldLawn.Spacing
HARD = ("ashlar", "riser", "wood", "roof", "iron")            # 모서리를 곧게 두는 옆면
CLIFF_DROP = 0.3        # 이보다 크게 떨어지면 걸어서 못 넘는다


# ── 메시 ───────────────────────────────────────────────

class Part:
    """그림 한 장을 쓰는 메시 한 덩어리."""

    def __init__(self, name, kind, picture, normal="", shadows=True):
        self.name, self.kind, self.picture, self.normal, self.shadows = name, kind, picture, normal, shadows
        self.places, self.normals, self.uvs, self.colors, self.triangles = [], [], [], [], []

    def add(self, places, normals, uvs, colors, triangles):
        """꼭짓점 묶음과 삼각형(묶음 안 번호)을 더한다."""
        start = len(self.places)
        self.places.extend(places)
        self.normals.extend(normals)
        self.uvs.extend(uvs)
        self.colors.extend(colors)
        self.triangles.extend(start + i for i in triangles)

    def quad(self, corners, normal, uvs, shades=(1, 1, 1, 1)):
        """네 모서리(둘레 순서)의 네모. shades는 모서리 밝기(0~1)."""
        normals = [normal] * 4 if np.ndim(normal[0]) == 0 else normal
        self.add(corners, normals, uvs, [grey(shade) for shade in shades], (0, 1, 2, 0, 2, 3))


def grey(shade):
    value = int(round(np.clip(shade, 0, 1) * 255))
    return value, value, value, 255


# ── 높이 격자 ──────────────────────────────────────────

class Highland:
    def __init__(self, width, height, margin, seed):
        """margin = (서, 북, 동, 남) 둘레 칸."""
        self.width, self.height, self.margin, self.seed = width, height, margin, seed
        west, north, east, south = margin
        rows, cols = (height + north + south) * SUB, (width + west + east) * SUB
        yy, xx = np.mgrid[0:rows, 0:cols]
        self.x, self.y = (xx + 0.5) / SUB - west, (yy + 0.5) / SUB - north
        rng = np.random.default_rng(seed)
        # 자연 지형의 테두리를 흔드는 잡음(칸)
        self.sway = [self.smooth_noise(rng, 5.0) * 0.8 + self.smooth_noise(rng, 1.6) * 0.32 for _ in range(2)]
        self.level = np.zeros((rows, cols))                 # 보이는 높이
        self.walk = None                                    # 걷는 높이(계단·다리에서만 다르다). finish에서 정한다
        self.walk_over = np.full((rows, cols), np.nan)
        self.deck = np.zeros((rows, cols), bool)      # 다리 널(미니맵에서 물보다 위에 그린다)
        self.side = np.full((rows, cols), "cliff", dtype=object)    # 이 칸이 높은 쪽일 때 옆면의 재질
        self.water = np.zeros((rows, cols), bool)
        self.flow = np.zeros((rows, cols, 2))
        self.floor = np.zeros((rows, cols), bool)
        self.blocked = np.zeros((rows, cols), bool)
        self.forced = np.zeros((rows, cols), bool)
        self.weights = {name: np.zeros((rows, cols)) for name in ("soil", "turf", "flags", "crag", "shingle")}
        self.stairs = []
        self.stands = []                        # 땅 위에 세운 상자(발밑 그늘에 쓴다)
        self.marks = []                               # 미니맵에 따로 칠할 자리와 색(세운 집과 담의 지붕)
        self.parts = {}

    # ── 자리 ──

    def smooth_noise(self, rng, scale):
        """scale칸마다 값이 바뀌는 부드러운 잡음(−1~1)."""
        rows, cols = self.x.shape
        grid = rng.uniform(-1, 1, (int(rows / SUB / scale) + 4, int(cols / SUB / scale) + 4))
        return bilinear(grid, (self.y + self.margin[1]) / scale + 0.5, (self.x + self.margin[0]) / scale + 0.5)

    def places(self, wild):
        """wild만큼 테두리를 흔든 자리."""
        return self.x + self.sway[0] * wild, self.y + self.sway[1] * wild

    def rect(self, x0, y0, x1, y1, wild=0.0):
        x, y = self.places(wild)
        return (x >= x0) & (x < x1) & (y >= y0) & (y < y1)

    def disc(self, cx, cy, radius, wild=0.0):
        x, y = self.places(wild)
        return np.hypot(x - cx, y - cy) <= radius

    def poly(self, points, wild=1.0):
        x, y = self.places(wild)
        inside = np.zeros(x.shape, bool)
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if ay != by:
                cross = (y < ay) != (y < by)
                inside ^= cross & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
        return inside

    def along(self, points, wild=0.0):
        """꺾은선까지의 거리와, 선을 따라 온 몫(0~1), 그 자리의 방향."""
        x, y = self.places(wild)
        return along(points, x, y)

    # ── 땅 ──

    def stair(self, x0, y0, x1, y1, low, high, tread=0.5, side="ashlar"):
        """북쪽으로 오르는 돌계단. 걷는 높이는 비탈이고, 보이는 것은 턱이 있는 단이다."""
        mask = self.rect(x0, y0, x1, y1)
        slope = low + (high - low) * (y1 - self.y) / (y1 - y0)
        count = round((y1 - y0) / tread)
        step = np.clip(np.floor((y1 - self.y) / tread), 0, count - 1)
        self.level[mask] = (low + (high - low) * (step + 0.75) / count)[mask]
        self.walk_over[mask] = slope[mask]
        self.side[mask] = "riser"
        self.floor[mask] = True
        self.water[mask] = False
        for weight in self.weights.values():
            weight[mask] = 0
        self.stairs.append((x0, y0, x1, y1, tread))

    def part(self, name, kind="face", picture=None, normal="", shadows=True):
        """그림마다 한 덩어리. 「ashlar@담1」처럼 @를 붙이면 땅과 따로 서서 인물을 가릴 때 비친다."""
        if name not in self.parts:
            picture = picture or name.split("@")[0]
            if kind == "face" and picture in FACING:
                normal = picture + FACING_SUFFIX
            self.parts[name] = Part(name, kind, picture, normal, shadows)
        return self.parts[name]

    def ground_at(self, x, y):
        """그 자리의 보이는 높이."""
        row = int(np.clip((y + self.margin[1]) * SUB, 0, self.level.shape[0] - 1))
        col = int(np.clip((x + self.margin[0]) * SUB, 0, self.level.shape[1] - 1))
        return self.level[row, col]

    # ── 도형 ──

    def box(self, name, x0, y0, z0, x1, y1, z1, top=None, shade=1.0, dark_foot=0.0, faces="swetn"):
        """곧은 상자. 옆면은 name, 윗면은 top 재질로 덮는다(같은 자리의 다른 상자와 그림이 이어진다). dark_foot은 밑동을 어둡게 하는 몫."""
        self.stands.append((x0, y0, z0, x1, y1, z1))
        side, foot = self.part(name), shade * (1 - dark_foot)
        shades = (foot, foot, shade, shade)
        if "s" in faces:
            side.quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), face_uvs(x0, x1, z0, z1), shades)
        if "n" in faces:
            side.quad([(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)], (0, -1, 0), face_uvs(x1, x0, z0, z1), shades)
        if "w" in faces:
            side.quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0), face_uvs(x0 - y1 + y0, x0, z0, z1), shades)
        if "e" in faces:
            side.quad([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], (1, 0, 0), face_uvs(x1, x1 + y1 - y0, z0, z1), shades)
        if "t" in faces:
            self.lid(top or name, [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], shade)

    def lid(self, top, corners, shade=1.0):
        """누운 면. 바닥 재질(flags …)이면 맵 바닥 그림과 이어지게, 옆면 재질이면 자리대로 입힌다."""
        tile = top.split("@")[0]
        flat = tile in GROUND_TILES
        part = self.part("lid_" + top, "face", GROUND_TILES[tile]) if flat else self.part(top)
        across, down = (BLOCK / DOTS, BLOCK / DOTS) if flat else (FACE_U, FACE_V)
        start = len(corners)
        uvs = [(x / across, 1 - y / down) for x, y, _ in corners]
        triangles = [i for k in range(1, start - 1) for i in (0, k, k + 1)]
        part.add(corners, [(0, 0, 1)] * start, uvs, [grey(shade)] * start, triangles)

    def tower(self, name, cx, cy, radius, z0, z1, top=None, sides=20, flare=0.0, shade=1.0, turn=0.0):
        """둥근 기둥이나 탑. flare만큼 위가 넓다. 윗면은 top 재질."""
        side = self.part(name)
        ring = [(math.cos(turn + 2 * math.pi * i / sides), math.sin(turn + 2 * math.pi * i / sides)) for i in range(sides + 1)]
        around = 2 * math.pi * radius
        for i in range(sides):
            (ax, ay), (bx, by) = ring[i], ring[i + 1]
            wide = radius + flare
            side.quad([(cx + ax * radius, cy + ay * radius, z0), (cx + bx * radius, cy + by * radius, z0), (cx + bx * wide, cy + by * wide, z1), (cx + ax * wide, cy + ay * wide, z1)],
                      [(ax, ay, 0), (bx, by, 0), (bx, by, 0), (ax, ay, 0)],
                      [(-(cx + around * i / sides) / FACE_U, z0 / FACE_V), (-(cx + around * (i + 1) / sides) / FACE_U, z0 / FACE_V),
                       (-(cx + around * (i + 1) / sides) / FACE_U, z1 / FACE_V), (-(cx + around * i / sides) / FACE_U, z1 / FACE_V)], (shade,) * 4)
        if top:
            self.lid(top, [(cx + x * (radius + flare), cy + y * (radius + flare), z1) for x, y in ring[:-1]], shade)

    def arch(self, name, x0, x1, front, back, spring, top, depth_shade=0.45, pieces=12):
        """벽을 뚫은 둥근 문의 위쪽: 아치 위의 벽 앞면과 아치 안쪽 면. 문 양옆은 벽이 맡는다."""
        part = self.part(name)
        middle, half = (x0 + x1) / 2, (x1 - x0) / 2
        curve = [(middle - half * math.cos(math.pi * i / pieces), spring + half * math.sin(math.pi * i / pieces)) for i in range(pieces + 1)]
        for (ax, az), (bx, bz) in zip(curve, curve[1:]):
            part.quad([(ax, front, az), (bx, front, bz), (bx, front, top), (ax, front, top)], (0, 1, 0),
                      [(ax / FACE_U, az / FACE_V), (bx / FACE_U, bz / FACE_V), (bx / FACE_U, top / FACE_V), (ax / FACE_U, top / FACE_V)])
            inward = (middle - (ax + bx) / 2, 0, spring - (az + bz) / 2)
            length = math.hypot(inward[0], inward[2])
            part.quad([(ax, front, az), (bx, front, bz), (bx, back, bz), (ax, back, az)], tuple(v / length for v in inward),
                      [(ax / FACE_U, 0), (bx / FACE_U, 0), (bx / FACE_U, (front - back) / FACE_V), (ax / FACE_U, (front - back) / FACE_V)],
                      (0.75, 0.75, depth_shade, depth_shade))

    def beam(self, name, start, end, wide, tall, shade=1.0):
        """두 점을 잇는 각목(다리 난간, 버팀목). 점은 각목의 가운데다."""
        part = self.part(name)
        a, b = np.array(start, float), np.array(end, float)
        ahead = (b - a) / np.linalg.norm(b - a)
        side = np.cross(ahead, (0, 0, 1.0))
        side = np.array((1.0, 0, 0)) if np.linalg.norm(side) < 1e-6 else side / np.linalg.norm(side)
        up = np.cross(side, ahead)
        length = np.linalg.norm(b - a)
        ring = [(-side * wide / 2 - up * tall / 2), (side * wide / 2 - up * tall / 2), (side * wide / 2 + up * tall / 2), (-side * wide / 2 + up * tall / 2)]
        for i in range(4):
            p, q = ring[i], ring[(i + 1) % 4]
            normal = (p + q) / np.linalg.norm(p + q)
            span = np.linalg.norm(q - p)
            start_u, start_v = (a[0] + a[2] * 1.7) % 7, (a[1] * 1.3 + i * 0.37) % 5
            part.quad([tuple(a + p), tuple(b + p), tuple(b + q), tuple(a + q)], tuple(normal),
                      [(start_u / FACE_U, start_v / FACE_V), ((start_u + length) / FACE_U, start_v / FACE_V), ((start_u + length) / FACE_U, (start_v + span) / FACE_V),
                       (start_u / FACE_U, (start_v + span) / FACE_V)], (shade,) * 4)
        for end_at, sign in ((a, -1), (b, 1)):
            part.quad([tuple(end_at + corner) for corner in ring], tuple(ahead * sign), [(0, 0), (wide / FACE_U, 0), (wide / FACE_U, tall / FACE_V), (0, tall / FACE_V)], (shade * 0.8,) * 4)

    def tube(self, name, line, half, profile, u0=0.0, shade=None):
        """
        휘어진 선(자리 N×3)을 따라 단면을 훑은 관. profile은 (옆으로, 아래로) 점 목록이고 half(선 위 몫)만큼 옆으로 늘린다.
        그림의 세로(v)가 선을 따라간다: 그림 아래쪽이 선의 앞머리다.
        """
        part = self.part(name)
        line, count = np.asarray(line, float), len(profile)
        ahead = np.gradient(line, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        side = np.stack([-ahead[:, 1], ahead[:, 0], np.zeros(len(line))], 1)
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        places = np.zeros((len(line), count, 3))
        for i, (across, down) in enumerate(profile):
            wide = np.array([half(s / gone[-1]) for s in gone])
            places[:, i] = line + side * (across * wide)[:, None]
            places[:, i, 2] += down
        along_line, around = np.gradient(places, axis=0), np.gradient(places, axis=1)
        normals = np.cross(around, along_line)
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
        # 바깥을 보게 한다: 단면 가운데에서 멀어지는 쪽
        inward = places.mean(axis=1, keepdims=True) - np.array([0, 0, 0.6]) - places
        normals = np.where((normals * inward).sum(axis=2, keepdims=True) > 0, -normals, normals)
        girth = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(profile), axis=0).T))]) * 1.7
        girth -= girth.mean()
        start = len(line) * 0
        uvs, colors, triangles = [], [], []
        for r in range(len(line)):
            for i in range(count):
                uvs.append((u0 + 0.5 + girth[i] / 8, gone[r] / 8))
                colors.append(grey(shade[i] if shade else 1))
        for r in range(len(line) - 1):
            for i in range(count - 1):
                a = start + r * count + i
                triangles += [a, a + 1, a + count + 1, a, a + count + 1, a + count]
        part.add([tuple(place) for place in places.reshape(-1, 3)], [tuple(n) for n in normals.reshape(-1, 3)], uvs, colors, triangles)

    def coil(self, name, line, reach, sides=12, up=(0, 0, 1), shade=1.0, under=0.62, climbs=False):
        """
        둥근 몸통(뱀의 몸과 머리). line은 몸 가운데(N×3), reach는 자리마다 (옆 반지름, 위 반지름, 아래 반지름)이다.
        그림의 가로가 몸 둘레를 정수 번 감고 세로가 몸을 따라간다. under는 배 쪽 밝기다.
        climbs면 위아래로 곧추서는 몸이다. 위쪽을 기준으로 옆을 잡으면 곧추선 곳에서 뒤틀리므로 앞 고리의 옆 방향만 이어받는다.
        """
        part = self.part(name)
        line, reach = np.asarray(line, float), np.asarray(reach, float)
        ahead = np.gradient(line, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        guide = np.array(up, float)
        side = []
        for way in ahead:                                       # 앞 고리의 옆 방향을 이어받아 몸이 뒤틀리지 않게 한다
            across = np.cross(way, guide)
            if side and (climbs or np.linalg.norm(across) < 0.25):
                across = side[-1] - way * np.dot(side[-1], way)
            across /= np.linalg.norm(across)
            if side and np.dot(across, side[-1]) < 0:
                across = -across
            side.append(across)
        side = np.array(side)
        over = np.cross(side, ahead)
        if not climbs:
            over = np.where((over @ guide)[:, None] < -0.2, -over, over)
        gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        round_trip = max(1, round(2 * math.pi * reach[:, 0].max() * 4)) / 4 / 8
        places, uvs, colors = [], [], []
        for i, (at, (wide, high, low)) in enumerate(zip(line, reach)):
            for k in range(sides + 1):
                angle = 2 * math.pi * k / sides - math.pi / 2
                rise = math.sin(angle)
                places.append(at + side[i] * wide * math.cos(angle) + over[i] * (high if rise > 0 else low) * rise)
                uvs.append((k / sides * round_trip, gone[i] / 8))
                colors.append(grey(shade * (under + (1 - under) * (rise * 0.5 + 0.5) ** 0.7)))
        grid = np.array(places).reshape(len(line), sides + 1, 3)
        ring = np.concatenate([grid[:, -2:-1], grid, grid[:, 1:2]], axis=1)
        normals = np.cross(ring[:, 2:] - ring[:, :-2], np.gradient(grid, axis=0))
        outward = grid - line[:, None]
        normals = np.where((normals * outward).sum(axis=2, keepdims=True) < 0, -normals, normals)
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
        triangles = []
        for i in range(len(line) - 1):
            for k in range(sides):
                a, b = i * (sides + 1) + k, (i + 1) * (sides + 1) + k
                triangles += [a, a + 1, b + 1, a, b + 1, b]
        part.add([tuple(p) for p in places], [tuple(n) for n in normals.reshape(-1, 3)], uvs, colors, triangles)

    def gable(self, wall, roof, x0, y0, x1, y1, z0, eaves, ridge, jut=0.35):
        """맞배지붕 집: 벽은 wall, 지붕은 roof 재질. 용마루는 긴 쪽을 따라간다."""
        self.box(wall, x0, y0, z0, x1, y1, eaves, faces="swen", dark_foot=0.3)
        sides, tiles = self.part(wall), self.part(roof)
        lengthwise = x1 - x0 >= y1 - y0
        middle = (y0 + y1) / 2 if lengthwise else (x0 + x1) / 2
        half = (y1 - y0) / 2 if lengthwise else (x1 - x0) / 2
        slope = (ridge - eaves) / half
        low = eaves - slope * jut
        run = math.hypot(half + jut, ridge - low)
        for sign in (1, -1):
            edge = middle + sign * (half + jut)
            if lengthwise:
                corners = [(x0 - jut, edge, low), (x1 + jut, edge, low), (x1 + jut, middle, ridge), (x0 - jut, middle, ridge)]
                normal, start, end = (0, sign * slope, 1), x0 - jut, x1 + jut
            else:
                corners = [(edge, y1 + jut, low), (edge, y0 - jut, low), (middle, y0 - jut, ridge), (middle, y1 + jut, ridge)]
                normal, start, end = (sign * slope, 0, 1), y0 - jut, y1 + jut
            size = math.hypot(slope, 1)
            tiles.quad(corners, tuple(v / size for v in normal), [(start / 8, 0), (end / 8, 0), (end / 8, run / 8), (start / 8, run / 8)], (0.8, 0.8, 1, 1))
            # 처마 밑의 두께
            under = [(x, y, z - 0.16) for x, y, z in corners[:2]] + corners[1::-1]
            sides.quad(under, (0, 1, 0) if lengthwise else (sign, 0, 0), face_uvs(start, end, low - 0.16, low), (0.45,) * 4)
        for end_at, sign in (((x0, x1)[0] if lengthwise else y0, -1), ((x0, x1)[1] if lengthwise else y1, 1)):
            if lengthwise:
                peak = [(end_at, y0, eaves), (end_at, y1, eaves), (end_at, middle, ridge - 0.05)]
                uvs = [(y0 / FACE_U, eaves / FACE_V), (y1 / FACE_U, eaves / FACE_V), (middle / FACE_U, ridge / FACE_V)]
            else:
                peak = [(x0, end_at, eaves), (x1, end_at, eaves), (middle, end_at, ridge - 0.05)]
                uvs = [(x0 / FACE_U, eaves / FACE_V), (x1 / FACE_U, eaves / FACE_V), (middle / FACE_U, ridge / FACE_V)]
            sides.add(peak, [(sign, 0, 0) if lengthwise else (0, sign, 0)] * 3, uvs, [grey(1)] * 3, (0, 1, 2))
        # 용마루 돌
        if lengthwise:
            self.beam(wall, (x0 - jut, middle, ridge), (x1 + jut, middle, ridge), 0.3, 0.22)
        else:
            self.beam(wall, (middle, y0 - jut, ridge), (middle, y1 + jut, ridge), 0.3, 0.22)

    def cone(self, name, cx, cy, radius, z0, z1, sides=24, jut=0.0, row=1.0):
        """둥근 탑의 고깔 지붕. row칸마다 고리를 나눠 너와의 크기가 위에서도 같다."""
        part, wide = self.part(name), radius + jut
        slant = math.hypot(wide, z1 - z0)
        count = max(1, round(slant / row))
        lean = np.array([z1 - z0, wide]) / slant
        ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides + 1)]
        for r in range(count):
            low, high = r / count, (r + 1) / count
            out, inside = wide * (1 - low), wide * (1 - high)
            bottom, top = z0 + (z1 - z0) * low, z0 + (z1 - z0) * high
            turn = max(1, round(2 * math.pi * (out + inside) / 2 / 8 * 4)) / 4          # 그림(8칸)이 둘레를 감는 바퀴
            for i in range(sides):
                (ax, ay), (bx, by) = ring[i], ring[i + 1]
                normals = [(ax * lean[0], ay * lean[0], lean[1]), (bx * lean[0], by * lean[0], lean[1])]
                part.quad([(cx + ax * out, cy + ay * out, bottom), (cx + bx * out, cy + by * out, bottom), (cx + bx * inside, cy + by * inside, top), (cx + ax * inside, cy + ay * inside, top)],
                          [normals[0], normals[1], normals[1], normals[0]],
                          [(-i / sides * turn, slant * low / 8), (-(i + 1) / sides * turn, slant * low / 8), (-(i + 1) / sides * turn, slant * high / 8), (-i / sides * turn, slant * high / 8)])

    def plate(self, name, middle, right, up, wide, tall, shade=1.0):
        """그림 한 장을 꼭 맞게 붙인 판(창문, 늘어뜨린 천, 눈). right와 up은 그림의 오른쪽과 위쪽이다."""
        middle, right, up = np.array(middle, float), np.array(right, float), np.array(up, float)
        right, up = right / np.linalg.norm(right) * wide / 2, up / np.linalg.norm(up) * tall / 2
        normal = np.cross(up, right)                                      # 남쪽이 +y인 왼손 좌표
        corners = [tuple(middle - right - up), tuple(middle + right - up), tuple(middle + right + up), tuple(middle - right + up)]
        self.part(name).quad(corners, tuple(normal / np.linalg.norm(normal)), [(0, 0), (1, 0), (1, 1), (0, 1)], (shade,) * 4)

    def hedge(self, name, x0, y0, x1, y1, z, tall, seed=0):
        """다듬은 산울타리: 위 모서리가 둥글고 잎 뭉치만큼 울퉁불퉁하다."""
        part, rng = self.part(name), np.random.default_rng(seed + 900)
        lengthwise = x1 - x0 >= y1 - y0
        start, end, middle, half = (x0, x1, (y0 + y1) / 2, (y1 - y0) / 2) if lengthwise else (y0, y1, (x0 + x1) / 2, (x1 - x0) / 2)
        profile = [(-0.96, 0.0), (-1.04, 0.3), (-1.0, 0.72), (-0.86, 0.94), (-0.45, 1.03), (0, 1.0), (0.45, 1.03), (0.86, 0.94), (1.0, 0.72), (1.04, 0.3), (0.96, 0.0)]
        inset = [0.0, 0.03, 0.16]
        stations = [start + d for d in inset] + list(np.arange(start + 0.5, end - 0.4, 0.34)) + [end - d for d in inset[::-1]]
        pinch = [0.80, 0.93, 1.0] + [1.0] * (len(stations) - 6) + [1.0, 0.93, 0.80]
        places = np.zeros((len(stations), len(profile), 3))
        for i, (at, close) in enumerate(zip(stations, pinch)):
            for k, (across, rise) in enumerate(profile):
                bump = rng.uniform(-0.05, 0.05, 3) * (0 if k in (0, len(profile) - 1) else 1)
                side = middle + across * half * close + bump[0]
                along_at = at + bump[1] * 0.6
                places[i, k] = (along_at, side, 0) if lengthwise else (side, along_at, 0)
                places[i, k, 2] = z + rise * tall * (0.5 + 0.5 * close) + bump[2]
        heart = places.mean(axis=1, keepdims=True) * np.array([1, 1, 0]) + np.array([0, 0, z + tall * 0.45])
        normals = np.cross(np.gradient(places, axis=1), np.gradient(places, axis=0))
        normals = np.where((normals * (places - heart)).sum(axis=2, keepdims=True) < 0, -normals, normals)
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-9)
        girth = np.concatenate([[0], np.cumsum(np.hypot(np.diff([p[0] * half for p in profile]), np.diff([p[1] * tall for p in profile])))])
        wide, uvs, colors, triangles = len(profile), [], [], []
        for i, at in enumerate(stations):
            for k in range(wide):
                uvs.append((at / FACE_U, girth[k] / FACE_V))
                colors.append(grey((0.55, 0.72, 0.9, 1, 1, 1, 1, 1, 0.9, 0.72, 0.55)[k]))
        for i in range(len(stations) - 1):
            for k in range(wide - 1):
                a = i * wide + k
                triangles += [a, a + 1, a + wide + 1, a, a + wide + 1, a + wide]
        part.add([tuple(p) for p in places.reshape(-1, 3)], [tuple(n) for n in normals.reshape(-1, 3)], uvs, colors, triangles)
        for row, sign in ((0, -1), (len(stations) - 1, 1)):                # 마구리
            face = (sign, 0, 0) if lengthwise else (0, sign, 0)
            part.add([tuple(p) for p in places[row]], [face] * wide, [((p[1] if lengthwise else p[0]) / FACE_U, (p[2] - z) / FACE_V) for p in places[row]],
                     [grey(shade) for shade in (0.55, 0.72, 0.9, 1, 1, 1, 1, 1, 0.9, 0.72, 0.55)], [i for k in range(1, wide - 1) for i in (0, k, k + 1)])

    def log(self, name, start, end, radius, sides=9, shade=1.0):
        """통나무(눕히거나 세운다)."""
        a, b = np.array(start, float), np.array(end, float)
        ahead = (b - a) / np.linalg.norm(b - a)
        side = np.cross(ahead, (0, 0, 1.0))
        side = np.array((1.0, 0, 0)) if np.linalg.norm(side) < 1e-6 else side / np.linalg.norm(side)
        up = np.cross(side, ahead)
        part, length = self.part(name), np.linalg.norm(b - a)
        ring = [side * math.cos(2 * math.pi * i / sides) + up * math.sin(2 * math.pi * i / sides) for i in range(sides + 1)]
        offset = (a[0] * 3.1 + a[1] * 1.7) % 6
        for i in range(sides):
            p, q = ring[i], ring[i + 1]
            v0, v1 = (offset + 2 * math.pi * radius * i / sides) / FACE_V, (offset + 2 * math.pi * radius * (i + 1) / sides) / FACE_V
            part.quad([tuple(a + p * radius), tuple(b + p * radius), tuple(b + q * radius), tuple(a + q * radius)], [tuple(p), tuple(p), tuple(q), tuple(q)],
                      [(offset / FACE_U, v0), ((offset + length) / FACE_U, v0), ((offset + length) / FACE_U, v1), (offset / FACE_U, v1)], (shade,) * 4)
        for end_at, sign in ((a, -1), (b, 1)):
            corners = [tuple(end_at + p * radius) for p in ring[:-1]]
            part.add(corners, [tuple(ahead * sign)] * sides, [(0.1 + p[0] * 0.01, 0.1 + p[2] * 0.02) for p in ring[:-1]], [grey(shade * 1.0)] * sides,
                     [i for k in range(1, sides - 1) for i in (0, k, k + 1)])

    def spike(self, name, x, y, z, radius, tall, lean=(0, 0), sides=5, shade=1.0):
        """뾰족한 돌(등지느러미, 말뚝 끝)."""
        part = self.part(name)
        ring = [(x + radius * math.cos(2 * math.pi * i / sides + 0.4), y + radius * math.sin(2 * math.pi * i / sides + 0.4)) for i in range(sides + 1)]
        tip = (x + lean[0], y + lean[1], z + tall)
        for i in range(sides):
            (ax, ay), (bx, by) = ring[i], ring[i + 1]
            nx, ny = (ax + bx) / 2 - x, (ay + by) / 2 - y
            size = math.hypot(nx, ny)
            part.add([(ax, ay, z), (bx, by, z), tip], [(nx / size * 0.9, ny / size * 0.9, 0.42)] * 3, [(ax / FACE_U, z / FACE_V), (bx / FACE_U, z / FACE_V), ((ax + bx) / 2 / FACE_U, (z + tall) / FACE_V)],
                     [grey(shade * 0.8), grey(shade * 0.8), grey(shade)], (0, 1, 2))

    # ── 충돌 ──

    def finish(self):
        """걷는 높이와 막힌 자리를 정한다. 크게 떨어지는 테두리는 위에서 1/4칸, 아래에서 반 칸을 막는다."""
        self.walk = np.where(np.isnan(self.walk_over), self.level, self.walk_over)
        solid = ~self.floor | self.blocked
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            beside = np.roll(self.walk, step, axis)
            falls, rises = self.walk - beside > CLIFF_DROP, beside - self.walk > CLIFF_DROP
            solid |= falls | rises
            solid |= np.roll(rises, step * -1, axis) & (np.abs(np.roll(self.walk, step * -1, axis) - self.walk) < CLIFF_DROP)
        self.solid = solid & ~self.forced
        west, north, _, _ = self.margin
        self.inner = np.s_[north * SUB:(north + self.height) * SUB, west * SUB:(west + self.width) * SUB]
        edge = np.zeros_like(solid)
        edge[self.inner] = True
        self.solid |= ~edge

    def reach(self, start, body=1):
        """start 칸에서 몸(격자 body칸 둘레)이 걸어 닿는 자리."""
        solid = self.solid[self.inner]
        thick = solid.copy()
        for dy in range(-body, body + 1):
            for dx in range(-body, body + 1):
                thick |= np.roll(solid, (dy, dx), (0, 1))
        seen = np.zeros_like(solid)
        row, col = int((start[1] + 0.5) * SUB), int((start[0] + 0.5) * SUB)
        frontier = np.zeros_like(solid)
        frontier[row, col] = True
        while frontier.any():
            seen |= frontier
            grown = np.zeros_like(solid)
            grown[1:] |= frontier[:-1]
            grown[:-1] |= frontier[1:]
            grown[:, 1:] |= frontier[:, :-1]
            grown[:, :-1] |= frontier[:, 1:]
            frontier = grown & ~seen & ~thick
        return seen

    # ── 지형 메시 ──

    def build(self):
        """격자에서 윗면·옆면·물·풀 자락을 짓는다."""
        self.shape_corners()
        self.build_top()
        self.build_sides()
        self.build_water()

    def shape_corners(self):
        """격자 모서리의 자리. 자연 벼랑의 테두리는 이웃 모서리의 가운데로 끌어 네모난 계단 티를 없앤다."""
        rows, cols = self.level.shape
        west, north, _, _ = self.margin
        cy, cx = np.mgrid[0:rows + 1, 0:cols + 1].astype(float)
        self.corner = np.dstack([cx / SUB - west, cy / SUB - north])
        level, hard = self.level, np.isin(self.side, HARD)
        # 세로 변: 왼쪽 칸과 오른쪽 칸 사이. 가로 변: 위 칸과 아래 칸 사이.
        upright = np.zeros((rows, cols + 1), bool)
        upright[:, 1:-1] = np.abs(level[:, 1:] - level[:, :-1]) > 1e-6
        flat = np.zeros((rows + 1, cols), bool)
        flat[1:-1] = np.abs(level[1:] - level[:-1]) > 1e-6
        upright_hard, flat_hard = np.zeros_like(upright), np.zeros_like(flat)
        upright_hard[:, 1:-1] = upright[:, 1:-1] & np.where(level[:, 1:] > level[:, :-1], hard[:, 1:], hard[:, :-1])
        flat_hard[1:-1] = flat[1:-1] & np.where(level[1:] > level[:-1], hard[1:], hard[:-1])
        links = np.zeros((rows + 1, cols + 1), int)
        rigid = np.zeros((rows + 1, cols + 1), bool)
        for edge, stiff, vertical in ((upright, upright_hard, True), (flat, flat_hard, False)):
            ends = (np.s_[:-1, :], np.s_[1:, :]) if vertical else (np.s_[:, :-1], np.s_[:, 1:])
            for end in ends:
                links[end] += edge
                rigid[end] |= stiff
        moving = (links >= 2) & ~rigid
        for strength in (0.75, 0.75, 0.6, 0.6):
            total = np.zeros_like(self.corner)
            total[:-1] += np.where(upright[..., None], self.corner[1:], 0)
            total[1:] += np.where(upright[..., None], self.corner[:-1], 0)
            total[:, :-1] += np.where(flat[..., None], self.corner[:, 1:], 0)
            total[:, 1:] += np.where(flat[..., None], self.corner[:, :-1], 0)
            middle = total / np.maximum(links, 1)[..., None]
            self.corner = np.where(moving[..., None], self.corner * (1 - strength) + middle * strength, self.corner)
        self.moved = moving
        self.upright, self.flat = upright, flat
        # 모서리에서 바깥(낮은 쪽)으로 나가는 방향과, 둘레에서 가장 높은 땅
        out = np.zeros_like(self.corner)
        across = np.zeros((rows, cols + 1))
        across[:, 1:-1] = np.sign(level[:, :-1] - level[:, 1:])          # +면 동쪽이 낮다
        down = np.zeros((rows + 1, cols))
        down[1:-1] = np.sign(level[:-1] - level[1:])                      # +면 남쪽이 낮다
        out[:-1, :, 0] += across
        out[1:, :, 0] += across
        out[:, :-1, 1] += down
        out[:, 1:, 1] += down
        length = np.linalg.norm(out, axis=2, keepdims=True)
        self.out = np.where(length > 0, out / np.maximum(length, 1e-9), 0)
        self.rigid = rigid
        padded = np.pad(level, 1, mode="edge")
        self.peak = np.maximum(np.maximum(padded[:-1, :-1], padded[1:, :-1]), np.maximum(padded[:-1, 1:], padded[1:, 1:]))
        rng = np.random.default_rng(self.seed + 5)
        self.waves = rng.uniform(-1, 1, (6, 3)) * np.array([2.6, 2.6, 3.4]), rng.uniform(0, 6.28, 6)

    def bulge(self, row, col, z):
        """자연 벼랑 면의 자리: 아래로 갈수록 벌어지고, 바위결대로 울퉁불퉁하다."""
        x, y = self.corner[row, col]
        if self.rigid[row, col]:
            return x, y, z
        below = self.peak[row, col] - z
        waves, phases = self.waves
        bump = sum(math.sin(w[0] * x + w[1] * y + w[2] * z + p) for w, p in zip(waves, phases)) / 6
        push = below * 0.09 + (0.12 + 0.34 * bump) * min(1.0, below / 0.5)
        push = max(push, 0)
        return x + self.out[row, col, 0] * push, y + self.out[row, col, 1] * push, z

    def build_top(self):
        rows, cols = self.level.shape
        west, north, _, _ = self.margin
        inner = self.part("top", "top", "ground", "ground_slope")
        whole = np.zeros((rows // SUB, cols // SUB), bool)
        for tr in range(rows // SUB):
            for tc in range(cols // SUB):
                cells = np.s_[tr * SUB:tr * SUB + SUB, tc * SUB:tc * SUB + SUB]
                block = self.level[cells]
                whole[tr, tc] = (block == block[0, 0]).all() and not self.water[cells].any() and not self.moved[tr * SUB:tr * SUB + SUB + 1, tc * SUB:tc * SUB + SUB + 1].any()
        for tr in range(rows // SUB):
            for tc in range(cols // SUB):
                inside = 0 <= tc - west < self.width and 0 <= tr - north < self.height
                r0, c0 = tr * SUB, tc * SUB
                if whole[tr, tc]:
                    part = inner if inside else self.margin_part(r0, c0)
                    loop = []
                    for side in range(4):
                        beside = (tr - 1, tc), (tr, tc + 1), (tr + 1, tc), (tr, tc - 1)
                        br, bc = beside[side]
                        fine = 0 <= br < whole.shape[0] and 0 <= bc < whole.shape[1] and not whole[br, bc]
                        for i in range(SUB if fine else 1):
                            loop.append(((r0, c0 + i), (r0 + i, c0 + SUB), (r0 + SUB, c0 + SUB - i), (r0 + SUB - i, c0))[side])
                    self.add_flat(part, loop, self.level[r0, c0], inside)
                    continue
                for r in range(r0, r0 + SUB):
                    for c in range(c0, c0 + SUB):
                        if not self.water[r, c]:
                            self.add_flat(inner if inside else self.margin_part(r, c), [(r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)], self.level[r, c], inside)

    def margin_part(self, row, col):
        """맵 바깥 윗면의 재질."""
        name = max(self.weights, key=lambda weight: self.weights[weight][row, col])
        return self.part("rim_" + name, "face", GROUND_TILES[name])

    def add_flat(self, part, loop, z, inside):
        places = [(*self.corner[r, c], z) for r, c in loop]
        if inside:
            uvs = [(x / self.width, 1 - y / self.height) for x, y, _ in places]
        else:
            uvs = [(x * DOTS / BLOCK, 1 - y * DOTS / BLOCK) for x, y, _ in places]
        triangles = [i for k in range(1, len(loop) - 1) for i in (0, k, k + 1)]
        part.add(places, [(0, 0, 1)] * len(loop), uvs, [(255, 255, 255, 255)] * len(loop), triangles)

    def edges(self):
        """높이가 갈리는 변: 시작 모서리 → (끝 모서리, 높은 칸, 낮은 칸). 낮은 쪽에서 볼 때 왼쪽에서 오른쪽으로 잇는다."""
        starts = {}
        rows, cols = self.level.shape
        for r, c in zip(*np.nonzero(self.flat)):
            north, south = (r - 1, c), (r, c)
            if self.level[north] > self.level[south]:
                starts.setdefault((r, c), []).append(((r, c + 1), north, south))
            else:
                starts.setdefault((r, c + 1), []).append(((r, c), south, north))
        for r, c in zip(*np.nonzero(self.upright)):
            left, right = (r, c - 1), (r, c)
            if self.level[left] > self.level[right]:
                starts.setdefault((r + 1, c), []).append(((r, c), left, right))
            else:
                starts.setdefault((r, c), []).append(((r + 1, c), right, left))
        return starts

    def build_sides(self):
        starts = self.edges()
        while starts:
            corner = next(iter(starts))
            # 고리가 아닌 줄은 앞이 없는 모서리부터 걸어야 그림이 끊기지 않지만, 끊긴 자리는 바위결에 묻힌다.
            distance = 0.0
            kind = None
            while corner in starts:
                choices = starts[corner]
                pick = next((i for i, (_, high, _) in enumerate(choices) if self.side[high] == kind), 0)
                end, high, low = choices.pop(pick)
                if not choices:
                    del starts[corner]
                kind = self.side[high]
                length = math.dist(self.corner[corner], self.corner[end])
                self.add_side(corner, end, high, low, distance, distance + length)
                distance += length
                corner = end

    def add_side(self, start, end, high, low, s0, s1):
        top, bottom = self.level[high], self.level[low]
        kind = self.side[high]
        if self.water[high]:
            self.add_fall(start, end, top, bottom, s0, s1, self.flow[high])
            # 물줄기는 앞으로 휘어 떨어지므로 옆에서 뒤가 비쳐 보인다. 젖은 바위를 한 겹 세워 막는다.
            (ax, ay), (bx, by) = self.corner[start], self.corner[end]
            self.part("cliff").quad([(ax, ay, bottom - 0.1), (bx, by, bottom - 0.1), (bx, by, top - 0.04), (ax, ay, top - 0.04)], (0.0, 0.96, 0.28),
                                    [(s0 / FACE_U, bottom / FACE_V), (s1 / FACE_U, bottom / FACE_V), (s1 / FACE_U, top / FACE_V), (s0 / FACE_U, top / FACE_V)], [0.45] * 4)
            return
        part = self.part(kind)
        soft = kind not in HARD
        if soft:
            zs = [bottom - 0.15] + [z / 2 for z in range(math.floor(bottom * 2) + 1, math.ceil(top * 2))] + [top]
        else:
            zs = [bottom, top] if top - bottom < 1.2 else [bottom, bottom + 0.8, top]
        a, b = self.corner[start], self.corner[end]
        # 낮은 쪽에서 볼 때 왼쪽에서 오른쪽이면 바깥은 (dy, −dx)가 아니라 (−dy, dx)다(남쪽이 +y).
        dx, dy = b - a
        size = max(math.hypot(dx, dy), 1e-6)
        flat_normal = (-dy / size, dx / size, 0.0)
        for z0, z1 in zip(zs, zs[1:]):
            if soft:
                corners = [self.bulge(*start, z0), self.bulge(*end, z0), self.bulge(*end, z1), self.bulge(*start, z1)]
                normals = [self.lean(at, flat_normal) for at in (start, end, end, start)]
            else:
                corners = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
                normals = flat_normal
            shades = [self.foot_shade(z, top, bottom) for z in (z0, z0, z1, z1)]
            if kind == "riser":
                v0, v1 = 1 - (top - z0) / FACE_V, 1.0
            else:
                v0, v1 = z0 / FACE_V, z1 / FACE_V
            across = (a[0], b[0]) if kind in HARD and abs(dy) < 1e-6 else (a[1], b[1]) if kind in HARD else (s0, s1)
            part.quad(corners, normals, [(across[0] / FACE_U, v0), (across[1] / FACE_U, v0), (across[1] / FACE_U, v1), (across[0] / FACE_U, v1)], shades)
        grassy = self.weights["turf"][high] > 0.45 and soft and top - bottom > 0.35
        # 자락은 군데군데 끊기고 길이가 달라진다.
        thick = sum(math.sin(a[0] * w + a[1] * v + p) for w, v, p in ((0.9, 0.5, 0.0), (2.1, -1.3, 1.7), (0.4, 1.9, 4.0))) / 3
        if grassy and thick > -0.35:
            fringe = self.part("fringe", "fringe", shadows=False)
            hang = min(40 / DOTS, top - bottom + 0.1)
            places = [self.nudge(self.bulge(*start, top - hang), start, 0.05), self.nudge(self.bulge(*end, top - hang), end, 0.05),
                      self.nudge((*a, top + 0.015), start, 0.05), self.nudge((*b, top + 0.015), end, 0.05)]
            fringe.quad([places[0], places[1], places[3], places[2]], [(0, 0.35, 0.94)] * 4,
                        [(s0 / FACE_U, 1 - hang * DOTS / 40), (s1 / FACE_U, 1 - hang * DOTS / 40), (s1 / FACE_U, 1), (s0 / FACE_U, 1)])

    def nudge(self, place, corner, reach):
        x, y, z = place
        return x + self.out[corner][0] * reach, y + self.out[corner][1] * reach, z

    def lean(self, corner, normal):
        """모서리의 바깥쪽과 변의 법선을 섞는다(바위가 각지되 이음매가 튀지 않게). 하늘도 조금 본다."""
        x, y = self.out[corner] * 0.6 + np.array(normal[:2]) * 0.4
        size = max(math.hypot(x, y), 1e-6)
        return x / size * 0.96, y / size * 0.96, 0.28

    def foot_shade(self, z, top, bottom):
        """벽 밑동은 그늘져 있다."""
        reach = min(1.4, max(0.3, (top - bottom) * 0.8))
        return 0.62 + 0.38 * min(1.0, max(0.0, z - bottom) / reach)

    def add_fall(self, start, end, top, bottom, s0, s1, flow):
        """물이 물로 떨어지는 자리. 흐르던 쪽으로 휘어 떨어진다."""
        ahead = np.asarray(flow) / max(np.linalg.norm(flow), 1e-6)
        part = self.part("fall", "water", "water_noise", "water_ramp", False)
        rows = max(2, int((top - bottom) / 0.35) + 1)
        for i in range(rows):
            z1, z0 = top - (top - bottom) * i / rows, top - (top - bottom) * (i + 1) / rows
            places, colors, uvs = [], [], []
            for corner, s, z in ((start, s0, z0), (end, s1, z0), (end, s1, z1), (start, s0, z1)):
                share = (top - z) / (top - bottom)
                x, y = self.corner[corner]
                # 떨어지며 앞으로 휜다.
                reach = 0.34 * math.sqrt(share)
                places.append((x + ahead[0] * reach, y + ahead[1] * reach, z))
                foam = max(1 - share * 5, (share - 0.62) / 0.38, 0)
                colors.append((int(foam * 255), 255, 128, 128))
                uvs.append((s, top - z))
            part.add(places, [(0, 0.6, 0.8)] * 4, uvs, colors, (0, 1, 2, 0, 2, 3))

    def build_water(self):
        if not self.water.any():
            return
        part = self.part("water", "water", "water_noise", "water_ramp", False)
        rows, cols = self.level.shape
        dry = ~self.water
        shore = np.clip(1 - distance_to(dry) / SUB / 0.9, 0, 1)
        padded = np.pad(shore, 1, mode="edge")
        corner_shore = np.maximum(np.maximum(padded[:-1, :-1], padded[1:, :-1]), np.maximum(padded[:-1, 1:], padded[1:, 1:]))
        for r, c in zip(*np.nonzero(self.water)):
            z = self.level[r, c]
            fx, fy = self.flow[r, c]
            places, colors, uvs = [], [], []
            for cr, cc in ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)):
                x, y = self.corner[cr, cc]
                places.append((x, y, z))
                uvs.append((x, y))
                colors.append((int(corner_shore[cr, cc] * 255), 0, int(128 + fx * 127), int(128 + fy * 127)))
            part.add(places, [(0, 0, 1)] * 4, uvs, colors, (0, 1, 2, 0, 2, 3))

    # ── 바닥 그림 ──

    def paint(self, folder):
        """맵 안쪽의 바닥 그림과 노멀맵. 재질의 몫(weights)과 재질의 높이로 점마다 어느 재질인지 고른다."""
        rng = np.random.default_rng(self.seed + 9)
        height_px, width_px = self.height * DOTS, self.width * DOTS
        picture = np.zeros((height_px, width_px, 3), np.uint8)
        slope = np.zeros((height_px // 2, width_px // 2, 3), np.uint8)
        tiles = {name: ft_tile(name) for name in self.weights}
        relief = {name: ft.rank(tile[1]) for name, tile in tiles.items()}
        bumps = {name: ft.normals(tile[1], NORMAL_STRENGTH[name]) for name, tile in tiles.items()}
        wander = [ft.field(BLOCK, 10, 60, rng) for _ in range(3)]
        occlusion = self.occlusion()
        west, north, _, _ = self.margin
        names = list(self.weights)
        for y0 in range(0, height_px, BLOCK):
            for x0 in range(0, width_px, BLOCK):
                h, w = min(BLOCK, height_px - y0), min(BLOCK, width_px - x0)
                yy = (np.arange(h) + y0 + 0.5) / DOTS * SUB + north * SUB - 0.5
                xx = (np.arange(w) + x0 + 0.5) / DOTS * SUB + west * SUB - 0.5
                noise = [layer[:h, :w] for layer in wander]
                scores = []
                for i, name in enumerate(names):
                    weight = grid_sample(self.weights[name], yy, xx)
                    scores.append(np.where(weight > 0.02, weight + 0.34 * (relief[name][:h, :w] - 0.5) + 0.42 * (noise[i % 3] - 0.5), -1))
                chosen = np.argmax(np.stack(scores), axis=0)
                colour, bump = np.zeros((h, w, 3), np.uint8), np.zeros((h, w, 3), np.uint8)
                for i, name in enumerate(names):
                    here = chosen == i
                    colour[here], bump[here] = tiles[name][0][:h, :w][here], bumps[name][:h, :w][here]
                # 풀은 흙보다 높다. 풀 가장자리의 오른쪽 아래에 그늘이 진다.
                tall = chosen == names.index("turf")
                cast = (shifted(tall, 2, 1) | shifted(tall, 1, 1) | shifted(tall, 3, 2)) & ~tall
                shade = np.where(cast, 0.72, 1.0)
                dark = grid_sample(occlusion, yy, xx) + (noise[0] - 0.5) * 0.22
                shade = shade * np.select([dark > 0.72, dark > 0.5, dark > 0.28], [0.55, 0.7, 0.85], 1.0)
                tint = 1 - (1 - shade[..., None]) * np.array([1.06, 1.0, 0.86])
                picture[y0:y0 + h, x0:x0 + w] = np.clip(colour * tint, 0, 255).astype(np.uint8)
                slope[y0 // 2:(y0 + h) // 2, x0 // 2:(x0 + w) // 2] = bump[::2, ::2]
        for stair in self.stairs:
            self.paint_stair(picture, slope, stair)
        self.picture = picture
        Image.fromarray(picture).save(folder / "ground.png")
        Image.fromarray(slope).save(folder / "ground_slope.png")

    def paint_stair(self, picture, slope, stair):
        """디딤판: 앞 모서리는 닳아 밝고, 뒤는 윗단의 그늘이 진다. 가운데가 많이 닳았다."""
        x0, y0, x1, y1, tread = stair
        rng = np.random.default_rng(int(x0 * 31 + y0))
        deep, wide = round(tread * DOTS), round((x1 - x0) * DOTS)
        for i in range(round((y1 - y0) / tread)):
            top = round(y0 * DOTS) + i * deep
            grain = ft.field((deep, wide), 2, 14, rng)
            across = np.linspace(-1, 1, wide)
            cuts = np.sort(rng.choice(np.arange(16, wide - 16), 2, replace=False)) if wide > 80 else []
            tone = 0.60 + 0.2 * (grain - 0.5) - 0.07 * np.abs(across)[None, :] + 0.05 * rng.uniform(-1, 1)
            tone[:9] -= np.linspace(0.3, 0.0, 9)[:, None]
            tone[-4:-1] += 0.13
            tone[-1] -= 0.1
            for cut in cuts:
                tone[:, cut] -= 0.28
            at = np.s_[top:top + deep, round(x0 * DOTS):round(x0 * DOTS) + wide]
            picture[at] = ft.CASTLE[ft.steps(tone, len(ft.CASTLE))]
        half = np.s_[round(y0 * DOTS / 2):round(y1 * DOTS / 2), round(x0 * DOTS / 2):round(x1 * DOTS / 2)]
        slope[half] = (128, 128, 255)

    def occlusion(self):
        """높은 벽 밑의 그늘진 정도(0~1). 서쪽과 북쪽 벽 밑이 더 짙다. 땅 위에 세운 담도 벽으로 친다(들보처럼 뜬 것과 기둥처럼 가는 것은 뺀다)."""
        dark = np.zeros_like(self.level)
        tall = self.level.copy()
        for x0, y0, z0, x1, y1, z1 in self.stands:
            under = self.rect(x0, y0, x1, y1)
            if min(x1 - x0, y1 - y0) >= 0.4 and under.any() and z0 <= self.level[under].max() + 0.1:
                tall[under] = np.maximum(tall[under], z1)
        reach = 5
        for dy in range(-reach, reach + 1):
            for dx in range(-reach, reach + 1):
                far = math.hypot(dx, dy)
                if 0 < far <= reach:
                    rise = np.roll(tall, (-dy, -dx), (0, 1)) - self.level
                    side = 1.0 if dy < 0 or dx < 0 else 0.7
                    dark = np.maximum(dark, np.clip(rise / 1.6, 0, 1) * (1 - (far - 1) / reach) * side)
        return dark

    def lawn(self, folder):
        """풀 자리 지도(RGBA, 한 화소 = 포기 간격 한 칸, 알파 = 풀인지, 색 = 포기를 물들일 색)."""
        rng = np.random.default_rng(self.seed + 3)
        cols, rows = math.ceil(self.width / LAWN_SPACING), math.ceil(self.height / LAWN_SPACING)
        y, x = np.mgrid[0:rows, 0:cols]
        west, north, _, _ = self.margin
        gy, gx = (y + 0.5) * LAWN_SPACING * SUB + north * SUB - 0.5, (x + 0.5) * LAWN_SPACING * SUB + west * SUB - 0.5
        turf = bilinear(self.weights["turf"], gy, gx, smooth=False)
        row, col = np.clip(gy.round().astype(int), 0, self.level.shape[0] - 1), np.clip(gx.round().astype(int), 0, self.level.shape[1] - 1)
        clump = 0.7 * noise_at(rng, rows, cols, 3) + 0.3 * rng.random((rows, cols))
        grow = (turf - 0.4) / 0.35 > clump
        # 벼랑 끝에 걸친 포기는 허공에 뜬다.
        near_edge = np.zeros_like(self.level, bool)
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near_edge |= np.abs(np.roll(self.level, step, axis) - self.level) > 0.1
        grow &= ~near_edge[row, col] & ~self.water[row, col] & np.isnan(self.walk_over[row, col])
        grow &= sum(np.roll(grow, step, axis).astype(int) for step in (1, -1) for axis in (0, 1)) >= 2
        age, patch = noise_at(rng, rows, cols, 22), noise_at(rng, rows, cols, 7)
        dry, damp = np.clip((age + 0.3 * patch - 0.72) * 3, 0, 1)[..., None], np.clip((0.55 - age - 0.2 * patch) * 3, 0, 1)[..., None]
        tint = np.array([0.80, 0.86, 0.74]) * (1 + dry * np.array([0.2, 0.06, -0.24]) + damp * np.array([-0.24, -0.12, 0.05]))
        worn = np.clip((0.8 - turf) * 1.6, 0, 1)[..., None]
        tint = tint * (1 + worn * np.array([0.1, -0.04, -0.2])) * (1 + (rng.random((rows, cols, 1)) - 0.5) * 0.14)
        Image.fromarray(np.dstack([np.clip(tint * 255, 0, 255), grow * 255]).astype(np.uint8)).save(folder / "lawn.png")

    def minimap(self, folder, tile=16):
        """미니맵 바닥: 색은 넓게 고르고, 높은 땅은 밝게, 벼랑은 짙은 줄로."""
        west, north, _, _ = self.margin
        colours = {"soil": (164, 130, 88), "turf": (94, 128, 62), "flags": (158, 148, 134), "crag": (96, 88, 90), "shingle": (134, 122, 106)}
        names = list(self.weights)
        best = np.argmax(np.stack([self.weights[name] for name in names]), axis=0)
        base = np.array([colours[name] for name in names], float)[best]
        base[~np.isnan(self.walk_over)] = (196, 182, 150)
        base *= (0.82 + np.clip(self.level, 0, 11) * 0.028)[..., None]
        base[self.water] = (64, 120, 140)
        base[self.deck] = (150, 110, 70)
        drop = np.zeros_like(self.level, bool)
        for axis in (0, 1):
            drop |= (np.roll(self.level, 1, axis) - self.level > 0.45) & np.isnan(self.walk_over)
        base[drop & ~self.water & ~self.deck] *= 0.5
        for mask, colour in self.marks:
            base[mask] = colour
        image = Image.fromarray(np.clip(base[self.inner], 0, 255).astype(np.uint8))
        image.resize((self.width * tile, self.height * tile), Image.NEAREST).save(folder / "ground_minimap.png")

    # ── 저장 ──

    def save(self, folder):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self.paint(folder)
        self.lawn(folder)
        self.minimap(folder)
        pictures = {part.picture for part in self.parts.values()} | {part.normal for part in self.parts.values() if part.normal}
        for name in pictures - {"ground", "ground_slope"}:
            Image.fromarray(TILE_PICTURES[name]()).save(folder / f"{name}.png")
        listing = []
        with open(folder / "terrain.bin", "wb") as out:
            # 첫 부분이 「Ground」다.
            for part in sorted(self.parts.values(), key=lambda p: p.name != "top"):
                for values, kind in ((part.places, "<f4"), (part.normals, "<f4"), (part.uvs, "<f4"), (part.colors, "u1"), (part.triangles, "<i4")):
                    out.write(np.asarray(values, dtype=kind).tobytes())
                listing.append({"name": part.name, "kind": part.kind, "picture": part.picture, "normal": part.normal, "shadows": part.shadows,
                                "vertices": len(part.places), "indices": len(part.triangles)})
        inner = self.walk[self.inner]
        np.clip(np.round(inner * UNITS), 0, 65535).astype("<u2").tofile(folder / "heights.bin")
        terrain = {"columns": inner.shape[1], "rows": inner.shape[0], "parts": listing}
        (folder / "terrain.json").write_text(json.dumps(terrain, indent=1), encoding="utf-8", newline="\n")
        print("triangles", {entry["name"]: entry["indices"] // 3 for entry in listing}, "sum", sum(entry["indices"] for entry in listing) // 3)

    def collision(self):
        return ["".join("1" if cell else "0" for cell in row) for row in self.solid[self.inner]]


# ── 도우미 ─────────────────────────────────────────────

def ft_tile(name):
    return {"soil": ft.soil, "turf": ft.turf, "flags": ft.flags, "crag": ft.crag, "shingle": ft.shingle}[name]()


GROUND_TILES = {name: "tile_" + name for name in ("soil", "turf", "flags", "crag", "shingle")}
NORMAL_STRENGTH = {"soil": 0.5, "turf": 0.3, "flags": 0.42, "crag": 0.4, "shingle": 0.42}
TILE_PICTURES = {"cliff": lambda: ft.cliff(), "ashlar": lambda: ft.ashlar(), "bank": lambda: ft.bank(), "riser": lambda: ft.riser(), "fringe": lambda: ft.fringe(),
                 "wood": lambda: ft.wood(), "scales": lambda: ft.scales(), "belly": lambda: ft.belly(), "water_noise": lambda: ft.water_noise(), "water_ramp": lambda: ft.water_ramp()}
TILE_PICTURES.update({"roof": lambda: ft.roof(), "iron": lambda: ft.iron(), "small_scales": lambda: ft.scales(8, 16), "worn_scales": lambda: ft.scales(8, 16, True)})
TILE_PICTURES.update({"jade": lambda: ft.roof(True), "hedge": lambda: ft.hedge(), "window": lambda: ft.window(), "eye": lambda: ft.eye(), "cloud": lambda: ft.cloud()})
TILE_PICTURES.update({picture: (lambda name=name: ft_tile(name)[0]) for name, picture in GROUND_TILES.items()})
FACING_SUFFIX = "_facing"
TILE_PICTURES.update({name + FACING_SUFFIX: (lambda name=name: facing(name)) for name in FACING})


def face_uvs(x0, x1, z0, z1):
    return [(x0 / FACE_U, z0 / FACE_V), (x1 / FACE_U, z0 / FACE_V), (x1 / FACE_U, z1 / FACE_V), (x0 / FACE_U, z1 / FACE_V)]


def bilinear(grid, y, x, smooth=True):
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    ty, tx = y - y0, x - x0
    if smooth:
        ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    rows, cols = grid.shape
    y0, x0, y1, x1 = np.clip(y0, 0, rows - 1), np.clip(x0, 0, cols - 1), np.clip(y0 + 1, 0, rows - 1), np.clip(x0 + 1, 0, cols - 1)
    return (grid[y0, x0] * (1 - tx) + grid[y0, x1] * tx) * (1 - ty) + (grid[y1, x0] * (1 - tx) + grid[y1, x1] * tx) * ty


def grid_sample(grid, yy, xx):
    """가로 세로가 따로 나뉜 자리의 겹선형 표본."""
    y0, x0 = np.floor(yy).astype(int), np.floor(xx).astype(int)
    ty, tx = (yy - y0)[:, None], (xx - x0)[None, :]
    rows, cols = grid.shape
    y0, x0, y1, x1 = np.clip(y0, 0, rows - 1), np.clip(x0, 0, cols - 1), np.clip(y0 + 1, 0, rows - 1), np.clip(x0 + 1, 0, cols - 1)
    top = grid[np.ix_(y0, x0)] * (1 - tx) + grid[np.ix_(y0, x1)] * tx
    bottom = grid[np.ix_(y1, x0)] * (1 - tx) + grid[np.ix_(y1, x1)] * tx
    return (top * (1 - ty) + bottom * ty).astype(np.float32)


def shifted(mask, down, right):
    """아래·오른쪽으로 옮긴 가림판. 밖에서 들어온 자리는 비운다."""
    out = np.zeros_like(mask)
    out[down:, right:] = mask[:-down, :-right]
    return out


def noise_at(rng, rows, cols, scale):
    grid = rng.random((int(rows / scale) + 3, int(cols / scale) + 3))
    y, x = np.mgrid[0:rows, 0:cols]
    return bilinear(grid, y / scale, x / scale)


def along(points, x, y):
    best = np.full(x.shape, np.inf)
    share, ax_, ay_ = np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape)
    total = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
    done = 0.0
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        if length < 1e-9:
            continue
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (length * length), 0, 1)
        d = np.hypot(x - ax - t * dx, y - ay - t * dy)
        closer = d < best
        best = np.where(closer, d, best)
        share = np.where(closer, (done + t * length) / total, share)
        ax_, ay_ = np.where(closer, dx / length, ax_), np.where(closer, dy / length, ay_)
        done += length
    return best, share, (ax_, ay_)


def curve(points, step=0.25):
    """점들을 지나는 매끈한 곡선(Catmull–Rom). 점은 몇 차원이든 된다."""
    points = [np.array(point, float) for point in points]
    ends = [points[0] * 2 - points[1]] + points + [points[-1] * 2 - points[-2]]
    out = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        count = max(1, round(np.linalg.norm(c[:2] - b[:2]) / step))
        for i in range(count):
            t = i / count
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [points[-1]])


def distance_to(mask):
    """mask가 참인 가장 가까운 격자까지의 거리(격자). 번지며 찾는다."""
    rows, cols = mask.shape
    yy, xx = np.mgrid[0:rows, 0:cols]
    ny, nx = np.where(mask, yy, -10 ** 6), np.where(mask, xx, -10 ** 6)
    best = np.where(mask, 0.0, np.inf)
    step = max(rows, cols) // 2
    while step >= 1:
        for dy in (-step, 0, step):
            for dx in (-step, 0, step):
                if dy or dx:
                    sy, sx = np.clip(yy + dy, 0, rows - 1), np.clip(xx + dx, 0, cols - 1)
                    cy, cx = ny[sy, sx], nx[sy, sx]
                    d = np.hypot(yy - cy, xx - cx)
                    closer = d < best
                    best, ny, nx = np.where(closer, d, best), np.where(closer, cy, ny), np.where(closer, cx, nx)
        step //= 2
    return best
