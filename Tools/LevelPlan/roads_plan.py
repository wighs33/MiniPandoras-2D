"""뱀성 밖 맵 서른하나의 길 모양 계획. 출구의 방향은 지금 맵과 같게 두고, 길만 맵마다 다른 생각으로 다시 짠다.

사용: python Tools/LevelPlan/roads_plan.py <프로젝트 루트>
  Docs/LevelDesign/roads/<지역>.png   지역마다 길 모양 모음
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import plan as lp
from plan import Plan, flood

ROADS = []


def road(region, ways=2):
    """ways: 두 출구(또는 출구와 목적지) 사이에 있어야 하는 서로 다른 길의 수."""
    def keep(make):
        ROADS.append((region, ways, make))
        return make
    return keep


def trail(m, points, width, kind="path", level=0.0):
    m.floor(m.along(points, width)[0], kind, level)


def polar(cx, cy, r, angle):
    a = math.radians(angle)
    return cx + r * math.cos(a), cy - r * math.sin(a)


def arc(cx, cy, r, start, end, steps=24, squash=1.0):
    return [(cx + r * math.cos(math.radians(a)), cy - r * squash * math.sin(math.radians(a))) for a in np.linspace(start, end, steps)]


# ── 힐리아 동부 ──

@road("hilliaEast")
def hillia():
    m = Plan("hillia", "시작의 숲", 48, 52, "나이테 길. 큰 그루터기를 둘러싼 뿌리 고리를 안팎으로 드나들며 돈다. 서쪽 통나무가 지름길이다.")
    c = (24, 26)
    m.floor(m.disc(*c, 21.5), "grass")
    m.block(m.ring(*c, 10.4, 12.6), "wall")
    for angle in (178, 18):
        m.block(m.along([polar(*c, 12, angle), polar(*c, 23, angle)], 2.4)[0], "wall")
    for angle in (330, 118):
        m.floor(m.along([polar(*c, 9, angle), polar(*c, 14, angle)], 3)[0], "path")
    m.floor(m.rect(4, 22, 7, 29), "wood")
    m.block(m.disc(*c, 5.2), "wall")
    trail(m, [(24, 52), (24, 42)] + arc(*c, 16.5, 270, 330, 8), 2.4)
    trail(m, arc(*c, 7.8, -30, 118, 14), 2.4)
    trail(m, arc(*c, 16.5, 118, 90, 5) + [(24, 0)], 2.4)
    m.reward((9, 14), (41, 23))
    m.exit("south", "way", "남", "벼랑 다리", (24, 51), (25, 51))
    m.exit("north", "way", "북", "뱀성 가는 벼랑길", (24, 0), (25, 0))
    return m


@road("hilliaEast")
def cliffBridge():
    m = Plan("cliffBridge", "벼랑 다리", 54, 44, "위아래 두 길. 출렁다리로 곧장 건너거나, 골짜기로 내려가 징검돌을 밟고 다시 오른다.")
    m.floor(m.poly([(4, 0), (21, 0), (20, 24), (4, 26)]), "grass", 4)
    m.floor(m.poly([(34, 8), (50, 10), (50, 26), (33, 25)]), "grass", 4)
    m.floor(m.poly([(3, 32), (50, 32), (50, 42), (3, 42)]), "grass", 0)
    m.block(m.along([(27, 0), (26, 20), (29, 44)], 7)[0], "water", -1)
    m.floor(m.rect(19, 14, 36, 17), "wood", 4)
    m.stairs(7, 24, 10, 34, "n", 0, 4)
    m.stairs(44, 25, 47, 34, "n", 0, 4)
    for x in range(23, 33, 2):
        m.floor(m.rect(x, 36 + x // 2 % 2, x + 2, 38 + x // 2 % 2), "stone")
    m.floor(m.rect(49, 34, 54, 38), "path")
    m.reward((38, 11), (14, 40), (21, 39))
    m.exit("north", "way", "북", "시작의 숲", (12, 0), (13, 0))
    m.exit("east", "way", "동", "힐리아 마을", (53, 35), (53, 36))
    return m


@road("hilliaEast")
def town():
    m = Plan("town", "힐리아 마을", 66, 50, "우물 광장에서 골목이 바퀴살처럼 뻗고, 집 뒤를 도는 고리 골목이 살과 살을 잇는다.")
    c = (33, 26)
    ends = [(56, 0), (66, 26), (52, 46), (16, 46), (0, 24), (16, 6)]
    m.floor(m.rect(3, 4, 63, 47), "grass")
    streets = m.along(arc(*c, 17, 0, 360, 48), 2.6)[0] | m.disc(*c, 6)
    for end in ends:
        streets |= m.along([c, end], 3)[0]
    for r, count, w, h in ((11.5, 9, 6, 5), (23, 17, 6, 4)):
        for k in range(count):
            x, y = polar(*c, r, k * 360 / count + 14)
            m.block(m.rect(int(x - w / 2), int(y - h / 2), int(x + w / 2), int(y + h / 2)) & ~streets, "wall")
    m.floor(streets, "cobble")
    m.prop((32, 25), w=2, h=2)
    m.reward((8, 43), (58, 8), (30, 45))
    m.exit("north", "way", "북", "아지트 가는 숲길", (55, 0), (56, 0))
    m.exit("east", "way", "동", "힐리아 외곽", (65, 25), (65, 26))
    m.exit("west", "way", "서", "벼랑 다리", (0, 23), (0, 24))
    return m


@road("hilliaEast")
def outskirts():
    m = Plan("outskirts", "힐리아 외곽", 60, 36, "논두렁 격자. 곧은 두렁은 군데군데 끊겨서, 물꼬 널판과 방앗간 뒤를 찾아 꺾어 간다.")
    m.block(m.rect(3, 3, 57, 33), "water", -1)
    for y in (4, 11, 18, 25, 31):
        m.floor(m.rect(3, y, 57, y + 2), "path")
    for x in (3, 13, 24, 35, 46, 55):
        m.floor(m.rect(x, 4, x + 2, 33), "path")
    for x0, y0, x1, y1 in ((8, 18, 11, 20), (28, 18, 31, 20), (40, 11, 43, 13), (50, 18, 53, 20), (24, 14, 26, 16), (35, 21, 37, 23), (13, 21, 15, 23), (18, 4, 21, 6),
                           (46, 27, 48, 30), (29, 25, 32, 27)):
        m.block(m.rect(x0, y0, x1, y1), "water", -1)
    m.block(m.rect(37, 20, 46, 25), "wall")
    m.floor(m.rect(16, 13, 18, 18) | m.rect(50, 13, 52, 18), "wood")
    m.floor(m.rect(0, 18, 4, 20) | m.rect(56, 11, 60, 13) | m.rect(24, 0, 26, 5) | m.rect(35, 32, 37, 36), "path")
    m.reward((20, 11), (55, 31), (3, 4))
    m.exit("west", "way", "서", "힐리아 마을", (0, 18), (0, 19))
    m.exit("east", "way", "동", "서쪽 부두 길", (59, 11), (59, 12))
    m.exit("north", "way", "북", "아지트 가는 숲길", (24, 0), (25, 0))
    m.exit("south", "way", "남", "뱀열차 정류장", (35, 35), (36, 35))
    return m


@road("hilliaEast")
def port():
    m = Plan("port", "서쪽 부두", 48, 44, "빗살 부두와 배다리. 짐에 막힌 잔교는 묶인 배의 갑판을 건너 옆 잔교로 넘어간다.", outside="water")
    m.floor(m.rect(2, 4, 46, 14), "cobble")
    m.floor(m.rect(23, 0, 26, 5), "path")
    for x in (4, 16, 28, 40):
        m.floor(m.rect(x, 13, x + 4, 41), "wood")
    m.block(m.rect(16, 25, 20, 28) | m.rect(4, 18, 8, 21), "wall")
    for x0, y0 in ((9, 20), (9, 32), (21, 18), (33, 30), (21, 34)):
        m.floor(m.rect(x0, y0, x0 + 6, y0 + 5), "floor", 0.4)
        m.floor(m.rect(x0 - 2, y0 + 2, x0 + 8, y0 + 3), "wood", 0.2)
    m.block(m.rect(6, 5, 13, 9) | m.rect(32, 5, 42, 9), "wall")
    m.reward((41, 39), (29, 39), (17, 30))
    m.exit("north", "way", "북", "힐리아 외곽", (23, 0), (24, 0))
    m.exit("gate", "way", "문", "레비아탄의 바다", (5, 40), (6, 40))
    return m


@road("hilliaEast")
def trainStop():
    m = Plan("trainStop", "뱀열차 정류장", 50, 28, "선로를 사이에 둔 두 승강장. 육교로 넘거나 선로 끝을 돌아 건너편으로 간다.")
    m.floor(m.rect(3, 15, 47, 24), "cobble")
    m.floor(m.rect(6, 3, 47, 8), "floor", 1)
    m.block(m.rect(9, 8, 50, 14), "pit", -1)
    m.floor(m.rect(3, 6, 8, 16), "path")
    m.stairs(6, 5, 9, 8, "e", 0, 1)
    m.floor(m.rect(3, 3, 6, 8), "path")
    m.block(m.rect(6, 3, 9, 5), "wall")
    m.floor(m.rect(29, 6, 32, 16), "wood", 3)
    m.stairs(24, 14, 29, 17, "e", 0, 3)
    m.stairs(32, 5, 37, 8, "w", 1, 3)
    m.block(m.rect(29, 17, 32, 18), "wall")
    m.block(m.rect(12, 18, 21, 22), "wall")
    m.floor(m.rect(0, 18, 4, 21), "path")
    m.reward((44, 4), (45, 22))
    m.exit("west", "way", "서", "힐리아 외곽", (0, 19), (0, 20))
    m.exit("train", "way", "뱀", "뱀열차", (42, 7), (43, 7))
    return m


@road("hilliaEast")
def hideoutPath():
    m = Plan("hideoutPath", "아지트 가는 숲길", 66, 42, "버려진 수로. 물길 위를 걷다가 무너진 곳에서 숲으로 내려가고, 다시 수로로 오른다.")
    m.floor(m.poly([(4, 10), (30, 6), (62, 12), (63, 38), (30, 39), (5, 38)]), "grass")
    for x, y, r in ((12, 18, 3), (22, 31, 4), (33, 15, 3), (41, 32, 3.4), (54, 19, 3.4), (9, 28, 2.6), (30, 24, 2.4)):
        m.block(m.disc(x, y, r), "wall")
    trail(m, [(58, 36), (48, 25), (38, 21)], 3, "stone", 3)
    trail(m, [(30, 18.5), (18, 13), (12, 8)], 3, "stone", 3)
    m.stairs(35, 20, 40, 23, "e", 0, 3)
    m.stairs(28, 17, 33, 20, "w", 0, 3)
    m.stairs(56, 34, 59, 41, "n", 0, 3)
    m.floor(m.rect(10, 3, 14, 9), "stone", 3)
    m.floor(m.rect(50, 36, 60, 42), "path")
    m.stairs(4, 9, 11, 12, "e", 0, 3)
    trail(m, [(12, 42), (14, 35), (15, 24), (5, 20), (5, 12)], 2.6)
    trail(m, [(50, 40), (34, 36), (28, 28), (15, 24)], 2.6)
    m.reward((60, 17), (36, 8), (24, 25))
    m.exit("south", "way", "남", "힐리아 외곽", (52, 41), (53, 41))
    m.exit("southwest", "way", "서", "힐리아 마을", (11, 41), (12, 41))
    m.exit("door", "way", "문", "뉴웨이브 아지트", (11, 3), (12, 3))
    return m


@road("hilliaEast")
def forest():
    m = Plan("forest", "아지트 뒤 숲", 46, 38, "헤매는 숲. 다섯 빈터가 둥글게 이어져 제자리로 돌아오고, 한 갈래만 가운데로 든다.")
    c = (23, 18)
    spots = [polar(*c, 14.5, 270 + k * 72) for k in range(5)]
    for k, spot in enumerate(spots):
        nxt = spots[(k + 1) % 5]
        middle = polar(*c, 16 if k % 2 else 9.5, 270 + k * 72 + 36)
        trail(m, [spot, middle, nxt], 2.4)
        m.floor(m.disc(*spot, 4), "grass")
    m.floor(m.disc(*c, 3.6), "grass")
    trail(m, [c, (28, 13), spots[2]], 2.2)
    trail(m, [spots[0], (23, 38)], 3)
    m.reward((23, 18), (int(spots[3][0]), int(spots[3][1])))
    m.exit("south", "way", "남", "뉴웨이브 아지트", (22, 37), (23, 37))
    m.exit("heart", "way", "속", "숲 한가운데", (22, 17))
    return m


# ── 동쪽 산과 바다 ──

@road("hilliaMountains")
def hobbitTrail():
    m = Plan("hobbitTrail", "호빗 소굴 가는 산길", 50, 36, "언덕 집 지붕길. 아랫길은 문 앞을 구불구불 돌고, 지붕 위로 오르면 굴뚝 사이로 질러간다.")
    trail(m, [(0, 27), (10, 27), (14, 31), (24, 31), (28, 26), (38, 27), (44, 20), (41, 10), (42, 4)], 3.4)
    trail(m, [(24, 31), (25, 36)], 3)
    for x, y in ((11, 20), (24, 17), (36, 14)):
        m.floor(m.disc(x, y, 4.4), "grass", 2)
        m.prop((x, y - 1))
    m.floor(m.rect(14, 18, 21, 20) | m.rect(27, 15, 33, 17), "wood", 2)
    m.stairs(8, 22, 11, 27, "n", 0, 2)
    m.stairs(38, 11, 42, 14, "w", 0, 2)
    m.stairs(24, 19, 27, 27, "n", 0, 2)
    m.reward((9, 17), (45, 19))
    m.exit("west", "way", "서", "뱀열차 종착역", (0, 26), (0, 27))
    m.exit("south", "way", "남", "선착장 가는 산길", (24, 35), (25, 35))
    m.exit("cave", "way", "굴", "호빗 소굴", (41, 4), (42, 4))
    return m


@road("hilliaMountains")
def hobbitCave():
    m = Plan("hobbitCave", "호빗 소굴", 46, 36, "개미굴. 부엌·창고·잠방·버섯밭·보물방이 굴로 이어지고, 벽장 뒤에 좁은 샛굴이 있다.")
    rooms = {"문": (23, 29, 4.4), "부엌": (10, 23, 4.6), "잠방": (36, 22, 4.6), "버섯밭": (22, 15, 5), "창고": (8, 9, 4), "보물방": (37, 8, 4.4)}
    for a, b, bend in (("문", "부엌", (16, 31)), ("문", "잠방", (31, 30)), ("부엌", "버섯밭", (15, 19)), ("잠방", "보물방", (42, 14)), ("버섯밭", "보물방", (30, 11)), ("부엌", "창고", (6, 16)),
                       ("창고", "버섯밭", (16, 7))):
        trail(m, [rooms[a][:2], bend, rooms[b][:2]], 2.2)
    for x, y, r in rooms.values():
        m.floor(m.disc(x, y, r), "floor")
    trail(m, [(23, 29), (23, 36)], 2.6)
    m.prop((22, 14), (9, 22), (36, 21))
    m.reward((38, 6), (7, 7))
    m.exit("south", "way", "남", "산길", (22, 35), (23, 35))
    m.exit("hoard", "way", "속", "보물방", (36, 8))
    return m


@road("hilliaMountains", 1)
def caveRoad():
    m = Plan("caveRoad", "선착장 가는 산길", 40, 46, "바느질 길. 벼랑 턱과 산속 굴을 번갈아 꿰며 내려간다. 굴 안 갈림에서 밖을 내다보는 턱이 나온다.")
    m.block(m.rect(26, 0, 40, 46), "pit", -4)
    trail(m, [(20, 0), (22, 6), (27, 9)], 3.2, "path", 6)
    m.ramp([(27, 9), (28, 16), (24, 19)], 3.2, 6, 4, "path")
    m.floor(m.disc(13, 18, 6), "floor", 4)
    trail(m, [(24, 19), (13, 18)], 2.6, "floor", 4)
    m.ramp([(11, 22), (9, 28), (14, 31)], 2.8, 4, 2, "floor")
    trail(m, [(14, 31), (26, 28), (29, 32)], 3, "path", 2)
    trail(m, [(16, 22), (22, 25), (22, 29)], 2, "stairs", 3)
    m.level[m.along([(16, 22), (22, 25), (22, 29)], 2)[0]] = np.clip(4 - (m.yy - 21) * 0.28, 2, 4)[m.along([(16, 22), (22, 25), (22, 29)], 2)[0]]
    m.ramp([(29, 32), (27, 39), (20, 41)], 3, 2, 0, "path")
    trail(m, [(20, 41), (18, 46)], 3)
    m.reward((9, 16), (29, 15))
    m.exit("north", "way", "북", "호빗 소굴 산길", (20, 0), (19, 0))
    m.exit("south", "way", "남", "동쪽 선착장", (17, 45), (18, 45))
    return m


@road("hilliaMountains")
def eastPort():
    m = Plan("eastPort", "동쪽 선착장", 58, 44, "운하와 다리 넷. 물길이 시장 섬을 감싸고, 네 다리가 모두 다른 동네로 이어진다.")
    m.floor(m.rect(3, 4, 54, 40), "cobble")
    m.block(m.rect(17, 12, 43, 32) & ~m.rect(21, 16, 39, 28), "water", -1)
    m.block(m.rect(43, 20, 58, 23), "water", -1)
    m.block(m.rect(0, 24, 17, 27), "water", -1)
    for x0, y0, x1, y1 in ((28, 11, 31, 17), (28, 27, 31, 33), (16, 18, 22, 21), (38, 25, 44, 28), (8, 23, 10, 28), (49, 19, 51, 24)):
        m.floor(m.rect(x0, y0, x1, y1), "wood")
    for x0, y0, x1, y1 in ((5, 6, 13, 11), (17, 5, 26, 9), (35, 5, 43, 9), (47, 7, 53, 14), (4, 30, 11, 35), (16, 35, 26, 39), (47, 27, 53, 32), (24, 18, 27, 21), (33, 22, 37, 25)):
        m.block(m.rect(x0, y0, x1, y1), "wall")
    m.floor(m.rect(29, 0, 32, 5), "path")
    m.floor(m.rect(38, 39, 42, 44), "wood")
    m.reward((52, 16), (13, 37), (22, 26))
    m.exit("north", "way", "북", "산길", (30, 0), (31, 0))
    m.exit("ship", "way", "배", "사막으로 가는 배", (39, 43), (40, 43))
    return m


@road("hilliaMountains")
def leviathanCoast():
    m = Plan("leviathanCoast", "레비아탄의 바다", 50, 36, "썰물 길. 드러난 바위를 밟고 활처럼 돌거나, 난파선 뱃속을 지나 소굴 입구로 간다.", outside="water")
    trail(m, [(7, 0), (8, 8)], 3.4, "stone")
    m.floor(m.disc(9, 10, 5), "stone")
    for x, y, r in ((9, 17, 2.4), (11, 22, 2.6), (15, 27, 2.6), (20, 30, 2.4), (25, 31, 2.6), (30, 30, 2.4), (34, 27, 2.6)):
        m.floor(m.disc(x, y, r), "stone")
    m.floor(m.poly([(16, 9), (32, 12), (36, 17), (31, 20), (15, 16)]), "wood", 0.4)
    m.block(m.rect(20, 13, 27, 14), "wall")
    trail(m, [(12, 11), (17, 12.5)], 2, "wood", 0.2)
    trail(m, [(33, 17), (38, 20)], 2.2, "wood", 0.2)
    m.floor(m.disc(39, 22, 5), "stone")
    trail(m, [(39, 22), (43, 14)], 3, "stone")
    m.reward((24, 15), (25, 31))
    m.exit("back", "way", "문", "서쪽 부두", (7, 0), (6, 0))
    m.exit("den", "way", "굴", "레비아탄의 소굴", (43, 13), (42, 13))
    return m


@road("hilliaMountains", 1)
def leviathanDen():
    m = Plan("leviathanDen", "레비아탄의 소굴", 38, 34, "소용돌이. 물속으로 감겨 내려가는 한 줄기 턱을 따라 돌고, 가운데에서 싸운다.", outside="rock")
    c = (19, 16)
    m.block(m.disc(*c, 15), "water", -5)
    spiral = [(19, 34), (19, 29)] + [(c[0] + r * math.cos(math.radians(a)), c[1] - r * math.sin(math.radians(a))) for a, r in zip(np.linspace(270, 700, 40), np.linspace(13, 7, 40))]
    m.ramp(spiral, 2.6, 0, -4, "stone")
    m.floor(m.disc(*c, 5.4), "stone", -4)
    m.reward((19, 15))
    m.exit("south", "way", "남", "레비아탄의 바다", (18, 33), (19, 33))
    m.exit("pit", "way", "속", "소용돌이 바닥", (19, 16))
    return m


# ── 힐리아 서부 ──

@road("hilliaWest")
def westSands():
    m = Plan("westSands", "사막 항구", 50, 36, "천막 그늘 골목. 햇볕 드는 큰길과 천막 밑 좁은 그늘길이 엇갈리는 시장이다.")
    m.floor(m.poly([(6, 6), (46, 4), (47, 30), (24, 33), (6, 31)]), "path")
    for x0, y0, x1, y1 in ((9, 9, 15, 13), (18, 8, 22, 15), (30, 8, 37, 11), (40, 8, 44, 14), (9, 17, 13, 24), (17, 19, 24, 22), (30, 14, 33, 21), (37, 18, 44, 21), (11, 27, 18, 30), (22, 26, 27, 30),
                           (31, 25, 37, 28)):
        m.block(m.rect(x0, y0, x1, y1), "wall")
    m.floor(m.rect(0, 14, 7, 18), "wood")
    m.floor(m.rect(25, 0, 28, 7), "path")
    m.floor(m.rect(46, 14, 50, 17), "path")
    m.reward((15, 24), (43, 26))
    m.exit("ship", "way", "배", "배가 닿는 곳", (0, 15), (0, 16))
    m.exit("north", "way", "북", "드래곤 고원 길", (25, 0), (26, 0))
    m.exit("east", "way", "동", "모래바람 들판", (49, 15), (49, 16))
    return m


@road("hilliaWest")
def dragonRoad():
    m = Plan("dragonRoad", "드래곤 고원 가는 길", 40, 48, "협곡 갈지자. 벽을 타고 세 번 꺾어 오르거나, 거대한 등뼈 다리로 골을 가로지른다.")
    trail(m, [(20, 48), (20, 42), (32, 40)], 3.4, "path", 0)
    m.ramp([(32, 40), (33, 32), (8, 29)], 3.4, 0, 3, "path")
    m.ramp([(8, 29), (7, 20), (32, 17)], 3.4, 3, 6, "path")
    m.ramp([(32, 17), (32, 9), (20, 7)], 3.4, 6, 8, "path")
    trail(m, [(20, 7), (20, 0)], 3.4, "path", 8)
    m.ramp([(20, 42), (19, 36), (20.5, 32)], 2.2, 0, 1.5, "serpent")
    m.floor(m.along([(17, 30), (16, 25), (18, 20)], 2)[0] & m.solid, "stairs", 3.4)
    slope = m.along([(17, 30), (16, 25), (18, 20)], 2)[0] & (m.kind == "stairs")
    m.level[slope] = (2 + (30 - m.yy) * 0.28)[slope]
    m.reward((7, 24), (32, 13))
    m.exit("south", "way", "남", "사막 항구", (19, 47), (20, 47))
    m.exit("north", "way", "북", "드래곤 고원", (19, 0), (20, 0))
    return m


@road("hilliaWest", 1)
def dragonPlateau():
    m = Plan("dragonPlateau", "드래곤 고원", 50, 42, "층층 대지. 고리 모양 단을 반 바퀴씩 돌아 다음 단의 비탈을 찾는다. 꼭대기에서는 어느 단으로든 뛰어내린다.")
    c = (25, 19)
    m.floor(m.disc(*c, 18), "path", 0)
    m.floor(m.disc(*c, 12.4), "path", 3)
    m.floor(m.disc(*c, 6.6), "path", 6)
    m.stairs(8, 17, 14, 20, "e", 0, 3)
    m.stairs(30, 18, 36, 21, "w", 3, 6)
    m.floor(m.rect(23, 35, 27, 42), "path")
    m.block(m.along([polar(*c, 13, 240), polar(*c, 19, 240)], 2)[0], "wall")
    m.block(m.along([polar(*c, 7, 60), polar(*c, 12, 60)], 2)[0], "wall")
    m.jump((25, 25), (25, 28))
    m.jump((25, 31), (25, 33))
    m.reward((25, 3), (25, 9), (40, 26))
    m.exit("south", "way", "남", "드래곤 고원 길", (24, 41), (25, 41))
    m.exit("nest", "way", "위", "꼭대기 단", (25, 18))
    return m


@road("hilliaWest")
def duneField():
    m = Plan("duneField", "모래바람 들판", 60, 42, "초승달 모래언덕. 등성이는 바람을 맞는 지름길, 골은 돌아가는 그늘길. 고래뼈 굴이 둘을 잇는다.")
    m.floor(m.poly([(3, 12), (24, 4), (56, 8), (57, 34), (30, 39), (4, 33)]), "path", 0)
    for x, y, r in ((17, 21, 9), (34, 26, 9), (46, 16, 8)):
        m.block(m.disc(x, y, r) & ~m.disc(x + 4.5, y + 3.5, r - 0.5), "rock", 2)
        ridge = arc(x, y, r - 1.6, 60, 210, 14)
        m.floor(m.along(ridge, 2)[0], "path", 0.4)
    m.block(m.rect(24, 10, 34, 11) | m.rect(24, 14, 34, 15), "wall")
    m.floor(m.rect(0, 18, 5, 21) | m.rect(55, 22, 60, 25), "path")
    m.prop((26, 12), (32, 12), (8, 28), (52, 30))
    m.reward((21, 23), (38, 29), (49, 18))
    m.exit("west", "way", "서", "사막 항구", (0, 19), (0, 20))
    m.exit("east", "way", "동", "바닷바람 해안길", (59, 23), (59, 24))
    return m


@road("hilliaWest")
def coastRoad():
    m = Plan("coastRoad", "바닷바람 해안길", 62, 34, "절벽 위와 모래밭 두 줄. 바다굴과 벼랑 계단이 위아래를 세 번 묶는다.")
    m.floor(m.poly([(6, 5), (58, 4), (58, 11), (6, 12)]), "grass", 4)
    m.floor(m.poly([(0, 22), (60, 20), (60, 28), (2, 30)]), "path", 0)
    m.block(m.rect(0, 30, 62, 34), "water", -1)
    m.block(m.rect(27, 3, 31, 13), "pit", 0)
    m.block(m.rect(43, 19, 47, 31), "water", -1)
    m.stairs(8, 11, 11, 23, "n", 0, 4)
    m.stairs(22, 11, 25, 23, "n", 0, 4)
    m.stairs(35, 11, 38, 23, "n", 0, 4)
    m.stairs(52, 11, 55, 22, "n", 0, 4)
    m.floor(m.rect(37, 0, 41, 6), "path", 4)
    m.reward((14, 8), (57, 25), (31, 27))
    m.exit("west", "way", "서", "모래바람 들판", (0, 24), (0, 25))
    m.exit("north", "way", "북", "갈림 해안", (38, 0), (39, 0))
    return m


@road("hilliaWest")
def coastFork():
    m = Plan("coastFork", "갈림 해안", 50, 42, "부챗살 세 갈래. 물가·바윗길·풀숲길이 한 점에서 갈라지고, 중간에 서로 건너뛰는 샛길이 있다.")
    hub = (21, 34)
    trail(m, [(20, 42), hub], 3.4)
    m.floor(m.disc(*hub, 4.4), "grass")
    trail(m, [hub, (11, 26), (13, 17), (13, 10)], 3.2, "stone")
    trail(m, [hub, (24, 24), (22, 14), (31, 6), (33, 0)], 3.2)
    trail(m, [hub, (36, 31), (42, 20), (38, 9), (33, 4)], 3.2, "grass")
    trail(m, [(12, 21), (23, 19)], 2.2, "wood")
    trail(m, [(24, 24), (40, 23)], 2.2, "wood")
    for x, y in ((11, 26), (42, 20), (23, 18)):
        m.floor(m.disc(x, y, 3.2), "grass")
    m.reward((44, 19), (8, 27))
    m.exit("south", "way", "남", "해안길", (20, 41), (19, 41))
    m.exit("cave", "way", "굴", "철갑 동굴", (12, 9), (13, 9))
    m.exit("north", "way", "북", "페어리가든 길", (32, 0), (33, 0))
    return m


@road("hilliaWest")
def ironCave():
    m = Plan("ironCave", "철갑 동굴", 46, 40, "광차 8자. 선로 두 고리가 가운데에서 만난다. 광차를 밀면 막힌 갱도가 뚫린다.")
    for y in (28, 12):
        m.floor(m.along([(23 + 14 * math.cos(math.radians(a)), y - 7.5 * math.sin(math.radians(a))) for a in range(0, 361, 10)], 3.2)[0], "floor")
    m.floor(m.rect(20, 17, 27, 23), "floor")
    trail(m, [(23, 40), (23, 35)], 3, "floor")
    trail(m, [(26, 5), (26, 0)], 3, "floor")
    trail(m, [(9, 28), (4, 22), (9, 12)], 2, "path")
    m.prop((22, 27), (22, 11))
    m.reward((4, 21), (36, 12))
    m.exit("south", "way", "남", "갈림 해안", (22, 39), (23, 39))
    m.exit("north", "way", "북", "철갑 동굴 깊은 곳", (25, 0), (26, 0))
    return m


@road("hilliaWest", 1)
def ironDepths():
    m = Plan("ironDepths", "철갑 동굴 깊은 곳", 44, 40, "나선 채굴장. 벽을 따라 도는 비탈로 구덩이 바닥까지 내려간다. 승강대로 단숨에 되돌아온다.")
    c = (22, 18)
    m.block(m.disc(*c, 17), "pit", -8)
    m.floor(m.rect(18, 32, 23, 35), "path", 0)
    turn = [(22, 40), (22, 34)] + [(c[0] + r * math.cos(math.radians(a)), c[1] - r * math.sin(math.radians(a))) for a, r in zip(np.linspace(270, 640, 40), np.linspace(15, 7.2, 40))]
    m.ramp(turn, 2.8, 0, -6, "path")
    m.floor(m.disc(*c, 6.4), "floor", -6)
    m.reward((22, 13), (36, 18))
    m.exit("south", "way", "남", "철갑 동굴", (21, 39), (22, 39))
    m.exit("floor", "way", "속", "채굴장 바닥", (22, 16))
    m.exit("liftTop", "lift", "승", "승강대 위", (19, 33))
    m.exit("liftBottom", "lift", "승", "승강대 아래", (22, 21))
    return m


# ── 페어리가든 ──

@road("fairyGarden")
def fairyRoad():
    m = Plan("fairyRoad", "페어리가든 가는 길", 38, 50, "덩굴 사다리 S자. 언덕을 크게 돌아 오르거나, 덩굴을 타고 층을 질러 오른다.")
    trail(m, [(12, 50), (12, 44), (30, 40)], 3.4, "grass", 0)
    m.ramp([(30, 40), (32, 33), (8, 29)], 3.4, 0, 2, "grass")
    m.ramp([(8, 29), (6, 22), (30, 17)], 3.4, 2, 4, "grass")
    m.ramp([(30, 17), (31, 10), (20, 6)], 3.4, 4, 6, "grass")
    trail(m, [(20, 6), (19, 0)], 3.4, "grass", 6)
    for x, y0, y1, low, high in ((17, 31, 42, 0, 1.4), (14, 21, 29, 1.9, 3.2)):
        m.stairs(x, y0, x + 2, y1, "n", low, high)
    m.reward((7, 25), (31, 36))
    m.exit("south", "way", "남", "갈림 해안", (11, 49), (12, 49))
    m.exit("north", "way", "북", "꽃잎 들판", (18, 0), (19, 0))
    return m


@road("fairyGarden")
def petalMeadow():
    m = Plan("petalMeadow", "꽃잎 들판", 58, 46, "꽃잎 여섯. 가운데 꽃술에서 꽃잎 모양 고리 길이 여섯 번 피어난다.")
    c = (30, 21)
    for k in range(6):
        a = 30 + k * 60
        points = [c]
        for t in np.linspace(0, 1, 14):
            r = 19 * math.sin(math.pi * t)
            points.append(polar(c[0], c[1], r, a + (t - 0.5) * 58))
        points.append(c)
        m.floor(m.along([(x, c[1] + (y - c[1]) * 0.92) for x, y in points], 2.3)[0], "grass")
    m.floor(m.disc(*c, 5.4), "path")
    trail(m, [(10, 46), (12, 36), (17, 30)], 3)
    trail(m, [(46, 21), (58, 20)], 3)
    trail(m, [polar(*c, 17, 5), polar(*c, 17, -5)], 3, "grass")
    trail(m, [(47, 13), (48, 28)], 2.4, "grass")
    m.prop((30, 20))
    m.reward((30, 4), (13, 12), (30, 38))
    m.exit("south", "way", "남", "페어리가든 길", (9, 45), (10, 45))
    m.exit("east", "way", "동", "반딧불 냇가", (57, 19), (57, 20))
    return m


@road("fairyGarden")
def fireflyBrook():
    m = Plan("fireflyBrook", "반딧불 냇가", 58, 38, "땋은 개울. 물길 셋이 엮였다 풀리고, 떠다니는 연잎으로 물길 사이를 옮겨 탄다.", outside="water")
    waves = [[(x, 19 + 11 * math.sin(x / 9 + phase)) for x in range(4, 56, 2)] for phase in (0, 2.09, 4.19)]
    for wave in waves:
        trail(m, wave, 2.8, "grass")
    trail(m, [(0, 19), (5, 20)], 3)
    trail(m, [(53, 19), (58, 19)], 3)
    trail(m, [(4, 8), (4, 32)], 3, "grass")
    trail(m, [(54, 8), (54, 32)], 3, "grass")
    for x, y in ((14, 18), (28, 18), (42, 19)):
        m.floor(m.disc(x, y, 1.6), "stone")
    m.reward((29, 29), (28, 8))
    m.exit("west", "way", "서", "꽃잎 들판", (0, 18), (0, 19))
    m.exit("east", "way", "동", "달빛 버섯 숲", (57, 18), (57, 19))
    return m


@road("fairyGarden")
def glowWood():
    m = Plan("glowWood", "달빛 버섯 숲", 50, 44, "켜진 버섯만 길. 버섯을 건드리면 다음 버섯이 켜진다. 어둠 속으로는 한 걸음도 못 간다.")
    glow = {"a": (6, 30), "b": (15, 36), "c": (14, 23), "d": (26, 30), "e": (24, 16), "f": (37, 34), "g": (38, 21), "h": (13, 11), "i": (33, 8), "j": (44, 12)}
    for pair in ("ab", "ac", "bd", "cd", "ce", "df", "dg", "eg", "fg", "ch", "he", "ei", "gj", "ji"):
        trail(m, [glow[pair[0]], glow[pair[1]]], 2, "path")
    for x, y in glow.values():
        m.floor(m.disc(x, y, 3.3), "grass")
    trail(m, [(0, 30), glow["a"]], 3)
    trail(m, [glow["i"], (33, 0)], 3)
    m.reward((38, 34), (12, 10), (45, 11))
    m.exit("west", "way", "서", "반딧불 냇가", (0, 29), (0, 30))
    m.exit("north", "way", "북", "요정 마을", (32, 0), (33, 0))
    return m


@road("fairyGarden")
def fairyGarden():
    m = Plan("fairyGarden", "요정 마을", 48, 44, "겹겹 꽃밭. 세 겹 둥근 골목의 문이 서로 어긋나서, 들어갈수록 빙글 돌게 된다.")
    c = (25, 22)
    m.floor(m.disc(*c, 19), "grass")
    for r0, r1, doors in ((14, 15.4, (35, 160, 275)), (8.4, 9.8, (90, 220, 330))):
        m.block(m.ring(*c, r0, r1), "wall")
        for angle in doors:
            m.floor(m.along([polar(*c, r0 - 1.5, angle), polar(*c, r1 + 1.5, angle)], 3)[0], "path")
    m.prop((24, 21), w=2, h=2)
    trail(m, [(0, 10), (10, 12)], 3)
    trail(m, [(28, 0), (28, 5)], 3)
    trail(m, [(20, 44), (21, 39)], 3)
    m.reward((25, 26), (41, 22))
    m.exit("treeGate", "way", "서", "거대고목", (0, 9), (0, 10))
    m.exit("north", "way", "북", "요정의 샘", (27, 0), (28, 0))
    m.exit("south", "way", "남", "달빛 버섯 숲", (19, 43), (20, 43))
    return m


@road("fairyGarden")
def fairySpring():
    m = Plan("fairySpring", "요정의 샘", 40, 40, "폭포 뒤 길. 못가를 돌아 바위 계단으로 오르거나, 폭포 뒤 굴로 빠져 반대편 기슭에 닿는다.")
    m.floor(m.disc(20, 24, 14), "grass", 0)
    m.block(m.disc(20, 23, 7.4), "water", -1)
    m.floor(m.poly([(6, 2), (34, 2), (33, 9), (7, 9)]), "grass", 4)
    m.block(m.rect(17, 0, 24, 17), "water", 2)
    m.floor(m.rect(17, 3, 24, 5), "wood", 4)
    m.floor(m.rect(12, 12, 29, 14), "floor", 0)
    m.stairs(30, 8, 33, 19, "n", 0, 4)
    m.stairs(7, 8, 10, 19, "n", 0, 4)
    trail(m, [(20, 40), (20, 36)], 3)
    m.floor(m.rect(26, 0, 29, 3), "path", 4)
    for x, y in ((14, 24), (18, 26), (22, 24), (25, 26)):
        m.floor(m.rect(x, y, x + 3, y + 2), "stone")
    m.reward((20, 12), (8, 4))
    m.exit("south", "way", "남", "요정 마을", (19, 39), (20, 39))
    m.exit("north", "way", "북", "아이로스 길", (27, 0), (28, 0))
    return m


@road("fairyGarden")
def airosRoad():
    m = Plan("airosRoad", "아이로스 가는 길", 38, 50, "부서진 하늘 계단. 떠 있는 돌판이 두 갈래로 흩어져, 무너진 쪽을 피해 갈아타며 오른다.", outside="pit")
    m.floor(m.disc(19, 43, 5), "grass", 0)
    trail(m, [(19, 50), (19, 43)], 3)
    left = [(12, 37), (8, 30), (13, 23), (8, 16), (14, 9)]
    right = [(26, 37), (30, 30), (25, 23), (30, 16), (24, 9)]
    for side in (left, right):
        points = [(19, 41)] + side + [(19, 5)]
        m.floor(m.along(points, 1.8)[0], "stone", (43 - m.yy).clip(0) * 0.2)
        for x, y in side:
            m.floor(m.disc(x, y, 2.8), "stone", (43 - m.yy).clip(0) * 0.2)
    m.floor(m.rect(12, 22, 26, 24), "wood", (43 - m.yy).clip(0) * 0.2)
    m.floor(m.disc(19, 5, 4), "grass", (43 - m.yy).clip(0) * 0.2)
    m.reward((7, 16), (31, 30))
    m.exit("south", "way", "남", "요정의 샘", (18, 49), (19, 49))
    m.exit("top", "way", "위", "아이로스 앞", (19, 3))
    return m


@road("fairyGarden")
def giantTree():
    m = Plan("giantTree", "고목 등반로", 48, 60, "나선과 가지 고리. 줄기를 감아 오르다 굵은 가지로 나가면, 가지끼리 이어진 바깥 길이 있다.", outside="pit")
    m.block(m.rect(17, 0, 31, 60), "wall", 20)
    rise = (58 - m.yy).clip(0) * 0.2
    points = [(24, 60), (24, 56), (13, 52), (13, 46), (35, 40), (35, 34), (13, 28), (13, 22), (35, 16), (35, 10), (24, 5), (24, 0)]
    m.floor(m.along(points, 3)[0], "wood", rise)
    for side in ([(13, 49), (4, 44), (5, 34), (13, 25)], [(35, 37), (44, 32), (43, 20), (35, 13)]):
        m.floor(m.along(side, 2)[0], "wood", rise)
        for x, y in side[1:3]:
            m.floor(m.disc(x, y, 3), "grass", rise)
    m.reward((4, 34), (43, 20))
    m.exit("down", "way", "밑", "고목 4층", (23, 59), (24, 59))
    m.exit("up", "way", "위", "거대고목 꼭대기", (23, 0), (24, 0))
    return m


@road("fairyGarden")
def hiddenGarden():
    m = Plan("hiddenGarden", "판도라의 정원", 42, 36, "거울 정원. 좌우가 똑같은 산울타리 길인데, 한쪽만 다른 데가 있어 그곳이 문이 된다.")
    m.floor(m.rect(3, 3, 39, 33), "grass")
    for x0, y0, x1, y1 in ((7, 7, 9, 21), (7, 25, 9, 30), (9, 7, 17, 9), (12, 12, 14, 26), (14, 24, 18, 26), (17, 12, 18, 20), (9, 28, 15, 30)):
        m.block(m.rect(x0, y0, x1, y1), "wall")
        m.block(m.rect(42 - x1, y0, 42 - x0, y1), "wall")
    m.floor(m.rect(28, 17, 30, 20), "path")
    m.block(m.disc(21, 16, 2.4), "water", -1)
    trail(m, [(21, 36), (21, 30)], 3)
    m.reward((21, 5), (10, 18))
    m.exit("south", "way", "남", "들어온 곳", (20, 35), (21, 35))
    m.exit("heart", "way", "속", "못가", (21, 11))
    return m


# ── 검사와 그림 ──

def check(m, ways):
    """출구끼리 모두 닿는지, 첫 두 출구 사이에 길이 ways 갈래 있는지."""
    names = list(m.exits)
    maps = {m.id: m}
    cells = {n: (m.id, *m.exits[n][3][0]) for n in names}
    steps, before = flood(maps, [], [cells[names[0]]])
    problems = [n for n in names if cells[n] not in steps]
    if problems:
        return None, None, problems
    alone, lengths = 0, []
    for name in names[1:]:
        lengths.append(steps[cells[name]])
        path, at = [], cells[name]
        while at:
            path.append(at)
            at = before[at]
        middle = path[len(path) // 5:-(len(path) // 5) or None]
        blocked = 0
        for _, bx, by in middle[::3]:                              # 가운데 토막 어디를 막아도 돌아갈 수 있는 몫
            around, _ = flood(maps, [], [cells[names[0]]], (), lambda mm, x, y: math.hypot(x - bx, y - by) <= 2.2)
            blocked += cells[name] in around
        alone = max(alone, blocked / max(1, len(middle[::3])))
    lost = [r for r in m.rewards if (m.id, *r) not in steps]
    return lengths, alone, [f"보상 {r}" for r in lost]


TITLES = {"hilliaEast": "힐리아 동부", "hilliaMountains": "동쪽 산과 바다", "hilliaWest": "힐리아 서부", "fairyGarden": "페어리가든"}


def card(m, cell, width, height):
    page = Image.new("RGB", (width, height), lp.PAPER)
    picture = lp.draw_plan(m, cell)
    page.paste(picture, ((width - picture.width) // 2, 118))
    draw = ImageDraw.Draw(page)
    draw.text((14, 6), m.name, font=lp.font(25, True), fill=lp.INK)
    y = 42
    for line in lp.wrap(draw, m.idea, lp.font(16), width - 26):
        draw.text((14, y), line, font=lp.font(16), fill=lp.INK)
        y += 23
    return page


def main(root):
    out = Path(root) / "Docs/LevelDesign/roads"
    out.mkdir(parents=True, exist_ok=True)
    regions = {}
    for region, ways, make in ROADS:
        m = make().finish()
        lengths, share, problems = check(m, ways)
        print(f"{m.id:15} {m.width}x{m.height} 걸음 {lengths} 돌아갈 수 있는 몫 {share if share is None else round(share, 2)} {problems or ''}")
        regions.setdefault(region, []).append(m)
    for region, maps in regions.items():
        cell, columns = 10, 3
        width = max(m.width for m in maps) * cell + 28
        rows = [maps[i:i + columns] for i in range(0, len(maps), columns)]
        heights = [max(m.height for m in row) * cell + 146 for row in rows]
        page = Image.new("RGB", (width * columns, sum(heights) + 70), lp.PAPER)
        ImageDraw.Draw(page).text((16, 14), TITLES[region], font=lp.font(36, True), fill=lp.INK)
        y = 70
        for row, height in zip(rows, heights):
            for i, m in enumerate(row):
                page.paste(card(m, cell, width, height), (i * width, y))
            y += height
        page.save(out / f"{region}.png")


if __name__ == "__main__":
    main(sys.argv[1])
