"""뱀성 계획(아홉 맵): 산길, 바깥마당, 지하, 탑 세 층, 뱀의 등, 뱀의 목, 꼭대기.

뼈대는 「돌뱀의 몸을 타고 오르는 길」이다. 뱀이 탑을 감고 있어서 탑 안(층)과 탑 밖(뱀의 등)을 번갈아 오른다.
먼저 구경한 마당과 지하가, 경보가 울린 뒤에는 달아나는 길이 된다.

사용: python Tools/LevelPlan/snake_castle_plan.py <프로젝트 루트>
  Docs/LevelDesign/snake_castle/<맵>.png   계획도
"""
import math
import sys
from pathlib import Path

import numpy as np

import plan as lp
from plan import Plan


def cliff_road():
    m = Plan("castle", "뱀성 가는 벼랑길", 64, 84, "같은 성문으로 오르는 길이 셋이다. 가운데 큰길은 빠르지만 병사가 지키고, 서쪽 벼랑 샛길은 하수구로 숨어들고, "
             "동쪽은 산 아래까지 늘어진 돌뱀 꼬리 위를 걷는다.")
    m.block(m.rect(0, 70, 64, 76), "water", -1)
    m.floor(m.poly([(3, 76), (61, 76), (61, 84), (3, 84)]), "grass", 0)
    m.floor(m.poly([(3, 62), (13, 60), (28, 62), (44, 62), (56, 60), (61, 64), (61, 70), (3, 70)]), "grass", 0)
    m.floor(m.poly([(15, 51), (30, 49), (46, 50), (57, 48), (59, 56), (50, 59), (38, 58), (26, 59), (15, 57)]), "grass", 2)
    m.floor(m.poly([(11, 38), (30, 37), (47, 36), (48, 45), (40, 47), (28, 46), (16, 47), (11, 43)]), "grass", 4)
    m.floor(m.poly([(17, 22), (48, 22), (48, 31), (42, 34), (22, 34), (17, 30)]), "cobble", 6)
    road, _ = m.along([(32, 84), (32, 67), (42, 64)], 3)
    m.floor(road & (m.kind == "grass"), "path", 0)
    for points, level in (([(42, 57), (36, 54), (21, 53)], 2), ([(21, 45), (28, 42), (38, 41)], 4), ([(38, 32), (34, 28), (33, 22)], 6)):
        road, _ = m.along(points, 3)
        m.floor(road & (m.level == level) & ~m.solid, "path", level)
    m.floor(m.rect(30, 69, 34, 77), "wood", 0)
    for y in range(70, 76):                                         # 징검다리: 돌이 좌우로 어긋난다
        m.floor(m.rect(8 + y % 2, y, 11 + y % 2, y + 1), "stone", 0)
    m.stairs(41, 56, 44, 63, "n", 0, 2)
    m.stairs(20, 44, 23, 52, "n", 2, 4)
    m.stairs(37, 31, 40, 38, "n", 4, 6)
    m.block(m.rect(8, 17, 60, 22), "wall", 10)
    m.floor(m.rect(31, 18, 34, 22), "cobble", 6)
    # 서쪽 벼랑 샛길
    west, _ = m.along([(7.5, 62), (7, 50), (6, 40), (8, 27)], 3)
    m.floor(west & (m.yy < 60), "path", 3)
    m.stairs(6, 53, 9, 61, "n", 0, 3)
    m.floor(m.rect(2, 44, 6, 48), "floor", 3)
    # 돌뱀 꼬리: 첫째 단에서 성벽 위까지 비탈로 이어진다
    m.ramp([(54, 54), (57, 47), (52, 39), (57, 31), (55, 21)], 3.4, 2, 10, "serpent")
    m.floor(m.rect(53, 18, 57, 22), "rampart", 10)
    # 폭포 골짜기가 첫째·둘째 단을 가른다. 통나무 하나로 건너거나 절벽 밑으로 돌아간다.
    m.block(m.along([(33, 36), (32, 41), (33, 47)], 2.2)[0] & (m.level == 4), "water", 3)
    m.block(m.along([(33, 48), (31, 53), (32, 60)], 2.2)[0] & (m.level == 2), "water", 1)
    m.block(m.along([(32, 61), (28, 65), (25, 70)], 2.0)[0] & (m.level == 0) & (m.yy >= 60), "water", -1)
    m.floor(m.rect(30, 39, 35, 41), "wood", 4)
    m.floor(m.rect(29, 56, 34, 58), "wood", 2)
    m.floor(m.rect(24, 66, 30, 68), "wood", 0)
    # 무너진 담: 큰길을 벗어나면 담 뒤로 숨어 지날 수 있다
    for x0, y0, x1, y1 in ((23, 53, 29, 54), (36, 52, 37, 57), (41, 51, 46, 52), (18, 39, 25, 40), (37, 42, 44, 43), (24, 30, 31, 31), (42, 26, 47, 27)):
        m.block(m.rect(x0, y0, x1, y1), "wall", 7)
    m.block(m.disc(32.5, 7, 7.5), "wall", 14)                       # 성벽 너머로 보이는 뱀 탑
    m.tree((6, 79), (12, 82), (18, 78), (24, 82), (41, 79), (47, 82), (53, 78), (58, 81), (5, 66), (15, 64), (20, 67), (51, 64), (58, 67),
           (17, 53), (26, 56), (36, 50), (46, 54), (50, 52), (14, 40), (22, 38), (46, 44), (20, 24), (45, 24))
    m.prop((36, 63), (38, 66), (45, 66), w=2)                       # 검문소 울짱
    m.prop((45, 63), w=3, h=2)                                       # 검문소 막사
    m.prop((38, 54), (47, 57), w=2)                                  # 부서진 수레
    m.prop((26, 38), (41, 38), w=2, h=2)                             # 망보는 천막
    m.prop((45, 40), (24, 44), w=2)                                  # 쇠뇌, 장작
    m.prop((28, 24), (36, 24), (28, 29), (36, 29))                   # 뱀 석상
    m.prop((20, 27), w=3, h=2)                                       # 버려진 공성추
    m.prop((36, 78), (38, 78), (22, 80), (44, 77))                   # 그루터기, 바위
    m.zone("A", "강가 풀밭", 3, 76, 61, 84)
    m.zone("B", "나무다리", 29, 69, 35, 77)
    m.zone("C", "징검다리", 7, 69, 13, 77)
    m.zone("D", "검문소", 22, 60, 48, 69)
    m.zone("E", "첫째 단 · 묵은 과수원", 14, 48, 50, 60)
    m.zone("F", "둘째 단 · 망보는 천막", 11, 36, 49, 48)
    m.zone("G", "셋째 단 · 뱀 석상 마당", 16, 21, 49, 35)
    m.zone("H", "벼랑 샛길과 굴", 1, 25, 11, 62)
    m.zone("I", "돌뱀 꼬리", 50, 18, 60, 57)
    m.zone("J", "뱀 탑(바라보이기만 한다)", 24, 0, 41, 15)
    m.exit("south", "way", "1", "시작의 숲", (31, 83), (32, 83))
    m.exit("gate", "shut", "2", "바깥마당(큰 성문)", (31, 18), (32, 18), (33, 18))
    m.exit("drain", "way", "3", "성 밑 수로(하수구)", (7, 27), (8, 27))
    m.exit("tail", "bar", "4", "동쪽 성벽 위", (54, 18), (55, 18))
    m.jump((11, 41), (8, 41))
    m.jump((51, 38), (47, 38))
    m.reward((3, 45), (54, 20), (18, 41))
    return m.finish()


def bailey():
    m = Plan("castleYard", "뱀성 바깥마당", 68, 60, "담 하나로 바깥마당과 안뜰이 나뉘고, 그 둘레를 성벽 위 길이 감싼다. 담을 지나는 길은 가운데 문, 마구간 뒤 무너진 틈, "
             "창고 안 셋이다. 우물로 내려가면 지하와 통한다.")
    m.floor(m.rect(9, 10, 59, 50), "cobble", 0)
    m.floor(m.rect(6, 7, 62, 53) & ~m.rect(9, 10, 59, 50), "rampart", 4)
    for x0, y0, x1, y1 in ((11, 15, 25, 28), (44, 16, 57, 28), (11, 40, 20, 48)):
        m.floor(m.rect(x0, y0, x1, y1), "grass", 0)
    m.block(m.disc(34, 8, 10.4), "wall", 14)
    m.floor(m.rect(32, 17, 36, 19), "cobble", 0)
    m.block(m.rect(9, 29, 59, 31), "wall", 3)                       # 안뜰을 나누는 담
    m.floor(m.rect(32, 29, 36, 31), "cobble", 0)
    m.floor(m.rect(11, 29, 14, 31), "path", 0)                      # 무너진 틈
    m.floor(m.rect(6, 23, 9, 29), "rock", 0)
    m.block(m.rect(6, 23, 9, 29), "rock", 0)                         # 성벽이 끊어진 곳
    m.stairs(9, 44, 14, 47, "w", 0, 4)
    m.stairs(54, 12, 59, 15, "e", 0, 4)
    m.block(m.rect(16, 32, 27, 36), "wall", 3)                       # 마구간
    m.block(m.rect(43, 28, 56, 37), "wall", 3)                       # 창고와 대장간
    m.floor(m.rect(45, 29, 48, 36), "floor", 0)
    m.floor(m.rect(45, 28, 47, 29), "floor", 0)
    m.floor(m.rect(46, 36, 48, 37), "floor", 0)
    m.block(m.disc(50.5, 22, 3.2), "water", -1)                      # 안뜰 못
    # 산울타리 정원: 울타리가 고리 모양 샛길을 만든다
    for x0, y0, x1, y1 in ((13, 17, 23, 18), (13, 18, 14, 26), (16, 20, 23, 21), (16, 21, 17, 24), (19, 23, 25, 24), (14, 26, 22, 27)):
        m.block(m.rect(x0, y0, x1, y1), "wall", 1)
    m.prop((28, 20), (39, 20), (28, 24), (39, 24), (30, 33), (37, 33))   # 뱀 석상, 화로
    m.prop((23, 40), w=2, h=2)                                       # 우물 돌담
    m.prop((38, 41), (41, 41), (44, 41), (38, 45), (41, 45))         # 연습용 허수아비
    m.prop((29, 45), w=3)                                            # 상인 수레
    m.prop((50, 39), (53, 39), (50, 42), w=2)                        # 모루, 숯더미
    m.prop((17, 37), (20, 37), (12, 36), (21, 47), (49, 47), w=2)    # 건초, 수레
    m.prop((57, 11), (26, 11), (56, 47), (10, 11))
    m.tree((18, 25), (47, 18), (55, 26), (15, 42), (18, 46))
    m.zone("A", "앞마당 · 장사꾼 자리", 25, 38, 37, 50)
    m.zone("B", "마구간과 뒷길", 10, 31, 25, 49)
    m.zone("C", "연무장", 37, 38, 48, 50)
    m.zone("D", "대장간과 창고", 43, 28, 59, 46)
    m.zone("E", "안뜰 · 뱀 석상 길", 26, 18, 42, 29)
    m.zone("F", "산울타리 정원", 10, 14, 26, 29)
    m.zone("G", "못가 정원", 43, 15, 58, 28)
    m.zone("H", "남쪽 성벽 위", 5, 49, 58, 54)
    m.zone("J", "동쪽 성벽 위 · 꼬리 문", 58, 6, 63, 54)
    m.zone("I", "서북 성벽 위", 5, 6, 26, 14)
    m.exit("gate", "shut", "1", "벼랑길(큰 성문)", (32, 49), (33, 49), (34, 49))
    m.exit("keep", "shut", "2", "1층 비늘 홀(탑 문)", (33, 18), (34, 18))
    m.exit("well", "way", "3", "성 밑 수로(우물 사다리)", (25, 42))
    m.exit("tail", "bar", "4", "돌뱀 꼬리(성벽 쪽에서 연다)", (61, 30), (61, 31))
    m.exit("bridge", "bar", "5", "2층 병영(탑 쪽에서 연다)", (23, 8), (23, 9))
    m.exit("landing", "drop", "6", "뱀의 등에서 떨어져 닿는 곳", (8, 12))
    m.exit("ladder", "bar", "7", "걷어차 내리는 사다리(위에서)", (7, 20))
    m.jump((20, 50), (22, 46))
    m.jump((59, 34), (57, 40))
    m.jump((8, 20), (10, 20))
    m.reward((10, 25), (58, 8), (15, 22), (46, 31), (7, 51))
    return m.finish()


def underworks():
    m = Plan("castleUnder", "성 밑 수로와 감옥", 58, 42, "큰 물저장고를 가운데 두고 둘레길, 가로지르는 둑길, 감옥 벽 구멍으로 이어진 샛길이 얽힌다. 하수구·우물·부엌 밑 계단·승강기가 "
             "모두 여기로 모인다.")
    m.block(m.rect(14, 10, 36, 34), "water", -1)
    m.floor(m.rect(12, 8, 38, 36) & ~m.rect(15, 11, 35, 33), "stone", 0)
    m.floor(m.rect(24, 10, 26, 20) | m.rect(27, 21, 36, 23), "stone", 0)
    m.floor(m.disc(25, 22, 3.2), "stone", 0)
    m.block(m.rect(35, 26, 38, 29), "wall")                          # 무너진 둘레길: 둑길로 돌아가야 한다
    m.block(m.rect(17, 33, 20, 36), "wall")
    drain, _ = m.along([(0, 30), (7, 30), (7, 24), (13, 24)], 3)
    m.floor(drain & m.solid & (m.kind == "rock"), "stone", 0)
    m.floor(m.disc(7, 8, 4.6), "stone", 0)
    m.block(m.disc(6, 6.5, 2.0), "water", -1)
    m.floor(m.rect(9, 9, 13, 12), "stone", 0)
    m.floor(m.rect(36, 8, 56, 11), "floor", 0)                       # 감옥 복도
    for i in range(4):
        x = 38 + 4 * i
        m.floor(m.rect(x, 2, x + 3, 7), "floor", 0)
        m.floor(m.rect(x + 1, 7, x + 2, 8), "floor", 0)
    hole, _ = m.along([(39, 3.5), (30, 3.5), (21, 4), (21, 9)], 2)
    m.floor(hole & m.solid, "path", 0)
    m.floor(m.rect(41, 14, 51, 20), "floor", 0)                      # 간수방
    m.floor(m.rect(44, 11, 46, 14), "floor", 0)
    m.floor(m.rect(44, 23, 51, 30), "floor", 0)                      # 승강기 바닥
    m.floor(m.rect(46, 20, 48, 23), "floor", 0)
    m.floor(m.rect(37, 24, 45, 26), "floor", 0)
    m.floor(m.rect(53, 10, 56, 13), "floor", 0)
    m.stairs(53, 13, 56, 20, "s", 0, 3)
    m.floor(m.rect(53, 20, 56, 23), "floor", 3)
    m.floor(m.rect(22, 38, 46, 41), "stone", -1)                     # 잠긴 회랑
    m.stairs(27, 35, 30, 39, "n", -1, 0)
    m.floor(m.rect(44, 30, 46, 38), "stone", 0)
    m.stairs(44, 32, 46, 38, "n", -1, 0)
    m.prop((18, 14), (18, 20), (18, 27), (31, 14), (31, 27), (24, 28))
    m.prop((42, 15), (49, 18), (50, 24), (45, 28), (24, 39), (34, 39), (40, 39))
    m.prop((39, 3), (43, 2), (51, 3), (13, 30), (30, 8))
    m.zone("A", "하수구 어귀", 0, 22, 12, 32)
    m.zone("B", "큰 물저장고", 12, 8, 38, 36)
    m.zone("C", "우물 밑", 2, 3, 13, 13)
    m.zone("D", "감옥", 37, 1, 57, 11)
    m.zone("E", "간수방(승강기 손잡이)", 41, 13, 52, 21)
    m.zone("F", "승강기 바닥", 44, 22, 52, 31)
    m.zone("G", "잠긴 회랑(물을 빼면 열림)", 22, 36, 47, 42)
    m.zone("H", "숨은 계단", 52, 12, 57, 24)
    m.zone("I", "죄수가 판 굴", 20, 1, 37, 8)
    m.exit("drain", "shut", "1", "벼랑 샛길(하수구)", (0, 29), (0, 30))
    m.exit("well", "way", "2", "바깥마당(우물)", (8, 9))
    m.exit("hidden", "bar", "3", "1층 부엌(위에서 연다)", (54, 22), (53, 22))
    m.exit("lift", "lift", "4", "승강기", (47, 25), (48, 25))
    m.reward((52, 3), (45, 40), (22, 40), (25, 22))
    return m.finish()


CX, CY, R = 24, 23, 21


def round_floor(map_id, name, idea):
    m = Plan(map_id, name, 48, 46, idea)
    m.block(m.disc(CX, CY, R + 1.6), "wall", 5)
    m.floor(m.disc(CX, CY, R), "floor", 0)
    return m


def radial(m, angle, r0, r1, thick=1.0):
    a = math.radians(angle)
    mask, _ = m.along([(CX + r0 * math.cos(a), CY - r0 * math.sin(a)), (CX + r1 * math.cos(a), CY - r1 * math.sin(a))], thick)
    m.block(mask, "wall", 4)


def opening(m, angle, r, size=3):
    a = math.radians(angle)
    x, y = CX + r * math.cos(a), CY - r * math.sin(a)
    mask = (np.abs(m.xx + 0.5 - x) <= size / 2) & (np.abs(m.yy + 0.5 - y) <= size / 2) & m.disc(CX, CY, R)
    m.floor(mask, "floor", 0)


def scale_hall():
    m = round_floor("castleHall", "1층 · 비늘 홀", "돌뱀의 몸통이 탑 한가운데를 뚫고 올라간다. 그 둘레를 도는 홀과, 바깥을 도는 방 여섯이 문으로 이어진 이중 고리다.")
    m.block(m.ring(CX, CY, 10, 11.2), "wall", 4)
    for angle in (236, 304, 180, 128, 52, 0):
        radial(m, angle, 10.5, R + 1)
    for angle in (270, 154, 26, 90):                                # 홀에서 바깥 방으로 나가는 문
        opening(m, angle, 10.6, 3)
    for angle, r in ((236, 17), (304, 17), (180, 16), (128, 17), (0, 16)):   # 방에서 방으로
        opening(m, angle, r, 3)
    m.block(m.disc(CX, CY, 4.3), "serpent", 6)
    m.floor(m.rect(20, 33, 28, 44) & m.disc(CX, CY, R), "floor", 0)
    m.stairs(22, 3, 26, 9, "n", 0, 3)
    m.block(m.rect(22, 9, 26, 10), "wall", 4)                        # 경보가 울리면 떨어지는 쇠창살
    m.prop((17, 17), (30, 17), (17, 28), (30, 28))                   # 기둥
    m.prop((6, 17), (6, 19), (9, 14), (12, 12), w=2)                 # 부엌 화덕, 조리대
    m.prop((8, 29), (11, 33), (14, 36), w=3)                         # 식탁
    m.prop((40, 15), (35, 12), (31, 7), w=2)                         # 술통, 창고
    m.prop((33, 36), (36, 32), (39, 28), w=2)                        # 갑옷 진열대
    m.prop((21, 36), (26, 36), (21, 40), (26, 40))                   # 화로
    m.zone("A", "큰 문간", 19, 34, 29, 45)
    m.zone("B", "비늘 홀 · 돌뱀 몸통", 13, 12, 35, 34)
    m.zone("C", "부엌", 3, 9, 13, 23)
    m.zone("D", "하인들의 밥방", 4, 24, 17, 42)
    m.zone("E", "큰 계단(쇠창살)", 18, 2, 30, 12)
    m.zone("F", "술 창고와 하인 계단", 31, 5, 45, 22)
    m.zone("G", "무기 진열실과 승강기", 31, 24, 45, 42)
    m.exit("entrance", "shut", "1", "안뜰(탑 문)", (23, 43), (24, 43))
    m.exit("kitchen", "bar", "2", "성 밑 숨은 계단", (4, 21))
    m.exit("servant", "way", "3", "2층(하인 계단)", (39, 10))
    m.exit("lift", "lift", "4", "승강기", (43, 26))
    m.exit("grand", "bar", "5", "2층(큰 계단, 2층에서 올린다)", (23, 3), (24, 3))
    m.reward((11, 38), (41, 19), (38, 36))
    return m.finish()


def barracks():
    m = round_floor("castleBarracks", "2층 · 병영", "가운데 긴 밥상 방을 두고 침상 방·무기고·대장 방이 벌집처럼 붙었다. 침상 뒤 좁은 틈으로 숨어 지나거나, 긴 방을 가로질러 싸운다.")
    m.block(m.rect(17, 3, 18, 41) | m.rect(30, 3, 31, 41), "wall", 4)
    m.block(m.rect(3, 15, 17, 16) | m.rect(3, 29, 17, 30) | m.rect(31, 14, 45, 15) | m.rect(31, 27, 45, 28), "wall", 4)
    m.block(m.rect(18, 10, 30, 11) | m.rect(18, 35, 30, 36), "wall", 4)
    for x0, y0, x1, y1 in ((23, 10, 25, 11), (19, 35, 21, 36), (27, 35, 29, 36), (17, 12, 18, 14), (17, 21, 18, 24), (17, 32, 18, 34), (30, 12, 31, 14), (30, 19, 31, 21),
                           (30, 31, 31, 33), (6, 15, 8, 16), (5, 29, 8, 30), (13, 29, 15, 30), (39, 14, 42, 15), (36, 27, 38, 28)):
        m.floor(m.rect(x0, y0, x1, y1), "floor", 0)
    m.stairs(22, 3, 26, 7, "s", -2, 0)
    for y in (18, 21, 24, 27):                                      # 침상: 벽과 침상 사이가 숨어 지나는 틈이다
        m.prop((6, y), w=3)
        m.prop((11, y), w=3)
    for y in (32, 35):
        m.prop((9, y), w=3)
    m.prop((8, 11), (12, 9), (12, 12), w=2)
    m.prop((21, 13), (21, 24), w=2, h=8)                             # 긴 밥상 두 줄
    m.prop((26, 13), (26, 24), w=2, h=8)
    m.prop((33, 11), (36, 11), (34, 7), w=2)                         # 무기 시렁
    m.prop((34, 17), (34, 23), w=3)
    m.prop((34, 31), w=4, h=2)                                       # 대장 책상
    m.prop((33, 36), (39, 34), w=2)
    m.zone("A", "큰 계단 위", 18, 2, 30, 11)
    m.zone("B", "긴 밥상 방", 18, 11, 30, 35)
    m.zone("C", "빨래방", 5, 6, 17, 15)
    m.zone("D", "큰 침상 방", 3, 16, 17, 29)
    m.zone("E", "작은 침상 방", 5, 30, 17, 41)
    m.zone("F", "무기고", 31, 5, 44, 14)
    m.zone("G", "승강기 방", 31, 15, 45, 27)
    m.zone("H", "경비대장 방", 31, 28, 43, 41)
    m.zone("I", "남쪽 발코니", 18, 36, 30, 45)
    m.exit("grand", "bar", "1", "1층(큰 계단, 쇠창살 손잡이)", (23, 3), (24, 3))
    m.exit("servant", "way", "2", "1층(하인 계단)", (39, 10))
    m.exit("lift", "lift", "3", "승강기", (43, 21))
    m.exit("bridge", "bar", "4", "서북 성벽 위(빗장)", (3, 22), (3, 23))
    m.exit("balcony", "way", "5", "뱀의 등", (23, 43), (24, 43))
    m.exit("fall", "drop", "6", "3층 바닥 구멍에서 떨어지는 곳", (24, 22))
    m.reward((9, 8), (32, 8), (38, 36), (4, 26))
    return m.finish()


def serpent_back():
    m = Plan("castleCoil", "뱀의 등", 66, 46, "탑을 감은 돌뱀의 등을 밟고 밖으로 오른다. 앞면에 세 줄로 걸린 똬리가 한 화면에 층층이 보인다. 비늘이 깨진 곳은 탑 안 쪽방으로 비켜 가고, "
             "위에서는 아래 똬리로 뛰어내릴 수 있다.", outside="pit")
    m.block(m.rect(9, 0, 57, 33), "wall", 12)

    def coil(x0, x1, y, level, wave):
        xs = np.linspace(x0, x1, 13)
        points = [(x, y + wave * math.sin((x - x0) / 7.5)) for x in xs]
        mask, _ = m.along(points, 4.4)
        m.floor(mask, "serpent", level)

    coil(9, 53, 36.5, 0, 1.0)
    coil(11, 54, 23.5, 4, 1.0)
    coil(11, 53, 9.5, 8, 0.9)
    m.ramp([(54, 36.5), (59, 34.5), (61, 30), (59, 25.5), (54, 23.8)], 4.2, 0, 4, "serpent")
    m.ramp([(11, 23.5), (6, 21.5), (4, 16.5), (6, 11.5), (11, 9.5)], 4.2, 4, 8, "serpent")
    m.block(m.rect(1, 14, 9, 17), "pit", 0)                          # 무너진 서쪽 등
    m.block(m.rect(27, 33, 30, 41), "pit", 0)
    m.block(m.rect(37, 20, 40, 28), "pit", 0)
    m.floor(m.rect(23, 29, 34, 33), "floor", 0)                      # 쪽방 하나
    m.floor(m.rect(24, 33, 26, 36) | m.rect(31, 33, 33, 36), "floor", 0)
    m.floor(m.rect(33, 15, 44, 19), "floor", 4)                      # 쪽방 둘
    m.floor(m.rect(34, 19, 36, 23) | m.rect(41, 19, 43, 23), "floor", 4)
    m.floor(m.rect(12, 32, 15, 36), "floor", 0)
    m.floor(m.rect(20, 19, 23, 23), "floor", 4)
    m.floor(m.rect(12, 5, 15, 9), "floor", 8)
    m.floor(m.rect(49, 5, 52, 9), "floor", 8)
    m.prop((29, 30), (37, 16), (40, 15))
    m.prop((44, 9), (30, 10))                                        # 새 둥지
    m.zone("A", "아래 똬리", 7, 33, 56, 41)
    m.zone("B", "감아 오르는 동쪽 등", 56, 23, 65, 39)
    m.zone("C", "가운데 똬리", 10, 20, 56, 28)
    m.zone("D", "무너진 서쪽 등", 1, 8, 10, 26)
    m.zone("E", "위 똬리", 10, 6, 55, 14)
    m.zone("F", "쪽방 · 망루지기", 22, 28, 35, 33)
    m.zone("G", "쪽방 · 비둘기장", 32, 14, 45, 19)
    m.exit("start", "way", "1", "2층 발코니", (13, 32))
    m.exit("mid", "way", "2", "3층 남쪽 문", (21, 19))
    m.exit("window", "way", "3", "3층 서쪽 창", (13, 5))
    m.exit("neck", "way", "4", "뱀의 목", (50, 5))
    m.exit("ledge", "drop", "5", "서북 성벽 위로 뛰어내림", (8, 38))
    m.jump((46, 11), (46, 22))
    m.jump((47, 25), (47, 35))
    m.jump((8, 19), (8, 34))
    m.reward((42, 16), (24, 30), (6, 19))
    return m.finish()


def coiled_vault():
    m = round_floor("castleVault", "3층 · 보물고", "보물장이 똬리처럼 감긴 미로다. 남쪽 문에서 서쪽 창까지 곧장은 쇠창살에 막혀, 안쪽 고리를 한 바퀴 돌아야 한다.")
    m.block(m.ring(CX, CY, 13, 14.2), "wall", 4)
    m.block(m.ring(CX, CY, 6.6, 7.8), "wall", 4)
    radial(m, 226, 13.5, R + 1)                                     # 남서쪽 쇠창살(안에서 연다)
    radial(m, 60, 13.5, R + 1)
    radial(m, 118, 13.5, R + 1)
    radial(m, 200, 7.5, 13.5)
    opening(m, 10, 13.5, 3)
    opening(m, 165, 13.5, 3)
    opening(m, 262, 7.2, 3)
    m.block(m.disc(CX, CY, 1.6), "pit", 0)
    m.floor(m.rect(23, 24, 25, 25), "floor", 0)
    for angle in (20, 45, 75, 100, 130, 235, 275, 300, 330, 350):
        a = math.radians(angle)
        m.prop((int(CX + 10.4 * math.cos(a)), int(CY - 10.4 * math.sin(a))))
    for angle in (250, 290, 318, 342, 30, 150, 176, 206):
        a = math.radians(angle)
        m.prop((int(CX + 18.6 * math.cos(a)), int(CY - 18.6 * math.sin(a))), w=2)
    m.zone("A", "남쪽 문간", 17, 37, 31, 44)
    m.zone("B", "동쪽 바깥 고리 · 거울장", 36, 10, 45, 37)
    m.zone("C", "안쪽 고리 · 보물장", 11, 10, 37, 36)
    m.zone("D", "가운데 단 · 뚫린 바닥", 17, 16, 31, 30)
    m.zone("E", "서쪽 창가", 3, 12, 11, 36)
    m.zone("F", "숨은 방", 15, 2, 33, 10)
    m.exit("south", "way", "1", "뱀의 등 · 가운데", (23, 43), (24, 43))
    m.exit("window", "way", "2", "뱀의 등 · 위", (3, 22), (3, 23))
    m.exit("lift", "lift", "3", "승강기", (43, 21), (43, 22))
    m.exit("hole", "drop", "4", "2층으로 뛰어내림", (23, 24), (24, 24))
    m.exit("cage", "bar", "5", "쇠창살(서쪽에서 연다)", (9, 33))
    m.exit("cageSouth", "bar", "5", "쇠창살 건너편", (12, 36))
    m.exit("shelf", "bar", "6", "돌아가는 보물장(숨은 방)", (23, 9), (24, 9))
    m.reward((24, 5), (20, 5), (28, 5), (28, 20), (39, 14))
    return m.finish()


def serpent_neck():
    m = Plan("castleNeck", "뱀의 목", 30, 54, "돌뱀의 목 속이다. 갈비뼈처럼 휜 아치 아래 두 줄 길이 번갈아 끊겨, 가운데 구덩이를 세 번 건너며 오른다.")
    m.block(m.rect(4, 2, 26, 52), "wall", 9)
    m.floor(m.rect(6, 4, 24, 50), "stone", 0)
    grade = np.clip((46 - m.yy) / 40, 0, 1) * 6
    m.floor(m.rect(6, 4, 24, 50), "serpent", grade)
    m.block(m.rect(12, 11, 18, 44), "pit", 0)
    for y in (38, 27, 16):
        m.floor(m.rect(12, y, 18, y + 2), "serpent", grade)
    m.block(m.rect(6, 32, 12, 34) | m.rect(18, 21, 24, 23) | m.rect(18, 42, 24, 44) | m.rect(6, 12, 12, 14), "wall", 6)
    for y in (46, 35, 29, 24, 18, 9):                               # 갈비뼈 아치 밑동
        m.prop((6, y), (23, y))
    m.zone("A", "목 아래 · 숨 고르는 자리", 6, 44, 24, 50)
    m.zone("B", "왼쪽 갈비길", 6, 11, 12, 44)
    m.zone("C", "오른쪽 갈비길", 18, 11, 24, 44)
    m.zone("D", "뼈다리 셋", 12, 15, 18, 41)
    m.zone("E", "정수리 밑 · 마지막 문", 6, 4, 24, 11)
    m.exit("south", "way", "1", "뱀의 등 · 위", (14, 49), (15, 49))
    m.exit("north", "way", "2", "꼭대기 돌뱀 머리", (14, 4), (15, 4))
    m.reward((22, 24), (7, 15))
    return m.finish()


def crown():
    """꼭대기는 지금 맵(돌뱀 머리 조각)을 그대로 쓴다. 길 검사에만 넣는다."""
    m = Plan("castleRoof", "꼭대기 · 돌뱀 머리", 30, 30, "")
    m.floor(m.rect(8, 6, 22, 24), "stone", 0)
    m.exit("arrive", "way", "1", "뱀의 목", (14, 6))
    return m.finish()


# (맵, 출구, 맵, 출구, 되돌아올 수 있는지, 이름)
LINKS = [
    ("castle", "gate", "castleYard", "gate", True, "큰 성문"),
    ("castle", "drain", "castleUnder", "drain", True, "하수구"),
    ("castle", "tail", "castleYard", "tail", True, "꼬리 문"),
    ("castleYard", "keep", "castleHall", "entrance", True, "탑 문"),
    ("castleYard", "well", "castleUnder", "well", True, "우물"),
    ("castleYard", "bridge", "castleBarracks", "bridge", True, "성벽 다리"),
    ("castleHall", "kitchen", "castleUnder", "hidden", True, "부엌 계단"),
    ("castleHall", "servant", "castleBarracks", "servant", True, "하인 계단"),
    ("castleHall", "grand", "castleBarracks", "grand", True, "큰 계단"),
    ("castleUnder", "lift", "castleHall", "lift", True, "승강기 1"),
    ("castleUnder", "lift", "castleBarracks", "lift", True, "승강기 2"),
    ("castleUnder", "lift", "castleVault", "lift", True, "승강기 3"),
    ("castleBarracks", "balcony", "castleCoil", "start", True, "발코니"),
    ("castleCoil", "mid", "castleVault", "south", True, "남쪽 문"),
    ("castleVault", "window", "castleCoil", "window", True, "서쪽 창"),
    ("castleVault", "cage", "castleVault", "cageSouth", True, "쇠창살"),
    ("castleVault", "hole", "castleBarracks", "fall", False, "바닥 구멍"),
    ("castleCoil", "neck", "castleNeck", "south", True, "목 어귀"),
    ("castleCoil", "ledge", "castleYard", "landing", False, "벼랑 턱"),
    ("castleNeck", "north", "castleRoof", "arrive", True, "정수리"),
]


def build():
    return {m.id: m for m in (cliff_road(), bailey(), underworks(), scale_hall(), barracks(), serpent_back(), coiled_vault(), serpent_neck(), crown())}


if __name__ == "__main__":
    out = Path(sys.argv[1]) / "Docs/LevelDesign/snake_castle"
    out.mkdir(parents=True, exist_ok=True)
    for m in build().values():
        if m.zones:
            lp.sheet(m).save(out / f"{m.id}.png")
            print(m.id, m.width, m.height, "걷는 칸", int((~m.solid).sum()))
