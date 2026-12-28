"""힐리아 마을(town)을 새로 짠다(일자 마을이 아니라 커도 된다, 집은 따로 디자인한 소품으로).

마을은 64×46칸이다. 서쪽 어귀에서 흙길이 들어와 돌길이 되고, 가운데 광장(분수, 북쪽에 모험가 길드)을 지나
개울 다리를 건너 동쪽 출구로 나간다. 다리 건너에서 흙길이 북쪽 숲(마을 끝 숲길)으로 갈라진다.
광장 서쪽은 앞뒤 두 줄 주택가, 길 남쪽은 농가와 텃밭이다.

지점 이름은 웹게임 마을과 같다(arrive, east, forest, forestArrive, npc). guildDoor·guildArrive는 모험가 길드 문이다. 3장 인물 자리는 지점으로 옮겼다
(townWoman, elder, kid, guard 칸들). 순찰병의 자리와 길은 GUARD_ROUTES와 함께 고치고, town_guards.py로 지나갈 틈을 확인한다.

사용: python Tools/PixelGen/town.py <프로젝트 루트>
  Assets/MiniPandoras/Art/PixelGen/Maps/town/…       맵 데이터와 그림(layout.py)
  Docs/ArtUpgrade/PixelGen/town_preview.png         Unity에서 보이는 모습 미리보기(축소)
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

import forest
import houses
import pixelgen as pg
import soil
import terrain
from layout import MapLayout

DESIGNS = {design.name: design for design in houses.CATALOG}

# 3장 순찰병: (자리, 길). 길은 Chapter3.cs의 GuardRoutes와 같아야 한다.
GUARDS = (
    ((10, 21), "D7 U7"),
    ((26, 21), "R8 D6 L8 U6"),
    ((16, 34), "R20 L20"),
    ((44, 21), "D13 U13"),
    ((53, 23), "R3 L3"),
    ((56, 11), "R1 D1 L1 U1"),
)

# 흙길: (꺾은선, 너비). 맵 밖으로 이어지는 둘은 둘레 받침에서도 이어져 보인다.
WAYS_OUT = (([(-1, 25), (9, 25)], 3), ([(55, 23), (55, 15), (56, 8), (56, -1)], 2.4))
LANES = (([(15, 24), (15, 11)], 2), ([(2, 11.6), (24, 11.6)], 2), ([(2, 34.6), (41, 34.6)], 2), ([(30, 30), (30, 35)], 2), ([(57, 23), (57, 34)], 2))
# 사람이 다녀 저절로 난 샛길(우물, 텃밭 문, 북동쪽 집 문 앞): (꺾은선, 너비, 드러난 정도)
TRAILS = (([(16, 13.4), (18.2, 14.6)], 1.1, 0.85), ([(8.7, 35), (8.8, 37.4)], 1.4, 0.85), ([(60, 15.6), (57.6, 16.8), (55.6, 17.6)], 1.1, 0.8))
# 닳은 자리(우물 둘레, 통과 상자 곁): (가운데 x, y, 반너비 x, y, 드러난 정도)
WORN = ((19, 14.5, 1.5, 0.8, 0.95), (16.6, 22.3, 0.9, 1.0, 0.8), (7.0, 28.2, 1.5, 0.8, 0.8), (3.4, 33.4, 0.9, 0.6, 0.75))
# 텃밭: (왼쪽, 위, 오른쪽, 아래) 칸. 고랑과 작물 줄이 번갈아 놓인다.
FIELD = (4, 38, 13, 42)


def design(base, **changes):
    """견본 집(houses.CATALOG)을 바탕으로 이름·색 등을 바꾼 설계."""
    return replace(DESIGNS[base], **changes)


def build():
    # 맵은 맑은 낮이다. 비와 밤은 쫓기는 장면에서 이야기가 켠다(Chapter3.RainyNightOverTheTown).
    town = MapLayout("town", "힐리아 마을", 64, 46, theme="town", music="town", seed=41)

    # ── 바닥: 길, 광장, 개울, 다리 ──
    for line, width in WAYS_OUT + LANES:
        town.line("path", line, width)
    town.line("cobble", [(8, 25), (14, 24.6), (24, 24.6)], 3)
    town.disc("cobble", 30, 25, 5.6)
    main_east = [(35, 24.5), (44, 23.5), (52, 23), (64, 22)]
    town.line("cobble", main_east, 3)
    stream = [(49, -1), (50, 7), (48, 14), (49, 20), (49, 27), (47, 34), (48, 40), (47, 47)]
    town.line("water", stream, 3.2)
    town.line("bridge", main_east, 3, only=("water",))
    # 모험가 길드 뒤 연못과 남쪽 풀밭 연못
    for cx, cy, radius in ((39.5, 6.5, 2.8), (42, 7.4, 1.9), (30.5, 40, 2.8), (33, 40.6, 1.9)):
        town.disc("water", cx, cy, radius)
    # 텃밭: 흙 고랑과 작물 줄
    left, top, right, bottom = FIELD
    for row in range(top, bottom):
        town.rect("path" if row % 2 == 0 else "tallgrass", left, row, right, row + 1)
    town.stamp("flowers", (24, 30), (25, 30), (24, 31), (35, 30), (36, 31), (36, 30), (9, 29), (10, 29), (40, 28), (41, 29),
               (60, 26), (61, 26), (53, 18), (52, 12), (44, 30), (45, 31), (37, 5), (37, 6), (43, 7), (42, 4), (28, 40),
               (34, 41), (33, 38), (29, 38))
    town.stamp("bush", (2, 20), (13, 15), (23, 16), (44, 17), (51, 31), (62, 31), (26, 38), (39, 37), (3, 30))
    town.stamp("rock", (45, 12), (51, 24), (46, 36), (61, 11), (18, 29), (38, 8), (34, 39))
    town.stamp("sign", (5, 23), (53, 21))

    # ── 집 ──
    # 북서 뒷줄(뒷골목을 마주 본다)
    town.house(design("cottage_red", lit=True), 6, 11)
    town.house(design("cottage_thatch", door_at=0.3), 12, 11)
    town.house(design("stone_house", lit=True), 19.5, 11)
    # 큰길 북쪽 앞줄
    town.house(design("townhouse", lit=True), 6, 21)
    town.house(design("narrow_house"), 11.5, 21)
    town.house(design("bakery", lit=True), 20, 21)
    town.house(design("adventurers_guild"), 30, 19)
    town.house(design("inn"), 42, 21)
    # 큰길 남쪽(남쪽 골목을 마주 본다)
    town.house(design("farmhouse"), 8, 33)
    town.house(design("longhouse", lit=True), 20, 33)
    town.house(design("stone_house", name="stone_cottage", roof_material="clay", shutters="green", dormers=0, chimney_at=0.8,
                      seed=31), 37, 33)
    # 개울 건너
    town.house(design("cottage_thatch", name="thatch_east", roof_material="moss", walls="timber", shutters="red", ivy=False,
                      seed=33), 60, 15)
    town.house(design("narrow_house", name="narrow_east", roof_material="slate", walls="stone", shutters="green", lit=True,
                      seed=35), 58, 33)

    # ── 광장, 우물, 물건 ──
    town.fountain(28, 23, 4)
    town.thing("well", 19, 14)
    for kind, x, y in (("barrel", 16, 21), ("crate", 16, 22), ("crate", 6, 27), ("barrel", 7, 27), ("crate", 6, 28),
                       ("barrel", 37, 22), ("crate", 46, 22), ("barrel", 25, 21), ("crate", 3, 33)):
        town.thing(kind, x, y)
    field = [(3, y) for y in range(37, 43)] + [(13, y) for y in range(37, 43)] + [(x, 36) for x in range(3, 14) if x not in (8, 9)] \
        + [(x, 42) for x in range(4, 13)]
    town.fence(field)
    for x, y in ((11, 27), (20, 26), (25, 29), (35, 29), (40, 26), (53, 25), (58, 20), (24, 20), (36, 20)):
        town.lamp(x, y)

    # ── 나무: 테두리 숲과 마을 안 몇 그루. 자리는 길·집과 맞물려 있어 그대로 두고 종류만 무리대로 섞는다(forest.mixed) ──
    border = [(x, 1 + x % 2) for x in range(1, 63, 3) if not 53 <= x <= 58]
    border += [(x, 45 - x % 2) for x in range(2, 63, 3) if not 2 <= x <= 15 and not 26 <= x <= 36]
    border += [(1, y) for y in range(4, 43, 3) if not 21 <= y <= 28]
    border += [(62, y) for y in range(4, 43, 3) if not 19 <= y <= 25]
    rng = np.random.default_rng(42)
    forest.mixed(town, border, rng)
    inside = [(44, 10), (52, 9), (60, 8), (14, 30), (26, 32), (42, 31), (52, 30), (53, 37), (60, 39), (20, 40), (41, 40),
              (61, 28), (45, 17), (23, 14), (2, 15), (9, 15), (51, 15), (27, 5), (32, 3), (34, 7), (45, 4), (24, 7)]
    forest.mixed(town, inside, rng, mixes=(forest.BIRCHES, forest.BROADLEAF, forest.BROADLEAF))
    town.border()

    # ── 이야기 지점과 포탈 ──
    town.point("arrive", (2, 25))
    town.point("east", (63, 21), (63, 22), (63, 23))
    town.point("eastArrive", (61, 22))
    town.point("west", (0, 24), (0, 25), (0, 26))
    town.point("forest", (54, 0), (55, 0))
    town.point("forestArrive", (55, 3))
    town.point("npc", (27, 28))
    town.point("townWoman", (19, 23))
    town.point("elder", (33, 28))
    town.point("kid", (12, 23))
    town.point("guard", *(cell for cell, _ in GUARDS))
    town.point("guildDoor", (29, 18), (30, 18))
    town.point("guildArrive", (30, 19))
    town.warp("forest", "hideoutPath", "westArrive", "up")
    town.warp("east", "outskirts", "enter", "right")
    town.warp("west", "cliffBridge", "eastArrive", "left")
    town.warp("guildDoor", "adventurersGuild", "enter", "up")
    town.paint_ground = lambda: paint_ground(town)
    return town


def paint_ground(town):
    """풀밭과 돌길을 그리고 흙길·집 앞마당·샛길에 닳은 흙을 드러낸다(soil.wear)."""
    under = terrain.ground_under(town.kinds)
    stone = paved_through(under)
    kinds = np.where(stone & (town.kinds == "path"), "cobble", soil.without(town.kinds, "path"))
    meadow = terrain.draw_outdoor(kinds.tolist(), seed=town.seed)
    h, w = meadow.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w] / pg.TILE

    # draw_outdoor가 돌길과 물의 가장자리를 흔든 잡음과 같은 것
    wobble = terrain.edge_wobble(h, w, np.random.default_rng(town.seed))
    cobble = terrain.region(stone, wobble, 0.2)
    # 물가의 젖은 둑까지 한 점 넉넉히
    wet = terrain.region(np.isin(under, ("water", "bridge")), wobble, 0.5)
    for _ in range(3):
        wet = pg.neighbours(wet) | wet

    bare, trodden = np.zeros((h, w)), np.zeros((h, w))
    through = np.zeros((h, w), dtype=bool)
    for line, width in WAYS_OUT + LANES:
        walk = soil.distance_to(line, xx, yy)
        bare = np.maximum(bare, np.exp(-(walk / (width / 2 + 0.25)) ** 4))
        trodden = np.maximum(trodden, np.exp(-(walk / (width * 0.35)) ** 2))
        if (line, width) in WAYS_OUT:
            through |= walk < width
    for line, width, strength in TRAILS:
        walk = soil.distance_to(line, xx, yy)
        bare = np.maximum(bare, strength * np.exp(-(walk / (width / 2)) ** 4))
        trodden = np.maximum(trodden, 0.8 * np.exp(-(walk / (width * 0.4)) ** 2))
    for cx, cy, rx, ry, strength in WORN:
        bare = np.maximum(bare, strength * np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) ** 1.5))
    left, top, right, bottom = FIELD
    furrows = np.zeros(town.kinds.shape, dtype=bool)
    furrows[top:bottom, left:right] = town.kinds[top:bottom, left:right] == "path"
    tilled = terrain.cell_field(furrows)
    bare = np.maximum(bare, tilled * 1.1)

    closed = np.zeros((h, w), dtype=bool)
    for design, cx, gy in town.homes:
        name = design.name + "_plot"
        plot, decal = town.images[name], next(d for d in town.decals if d["image"] == name)
        x0, y0 = decal["left"] // pg.SCALE, decal["top"] // pg.SCALE
        if design.plot != "dirt":
            # 돌을 깐 앞뜰은 그림 그대로 두고 풀만 걷는다.
            closed[y0:y0 + plot.shape[0], x0:x0 + plot.shape[1]] |= plot[..., 3] > 0
            continue
        half = design.columns / 2
        yard = 0.95 * np.exp(-(np.abs(xx - cx) / (half + 0.45)) ** 6 - ((yy - gy - 0.15) / 1.0) ** 4)
        bare = np.maximum(bare, yard)
        trodden = np.maximum(trodden, 0.5 * yard * np.exp(-((xx - cx) / 1.6) ** 2))
        closed |= (np.abs(xx - cx) < half + 0.3) & (yy > y0 / pg.TILE + 0.2) & (yy < gy + 0.62)
        soil.bare_plot(plot, gy * pg.TILE - y0)

    ground, town.ground_normals = soil.wear(town, meadow, kinds, trodden, bare, closed, paved=cobble | wet, cobble=cobble & ~wet,
                                            tilled=tilled, through=through)
    return ground


def paved_through(under):
    """돌길 칸. 흙길이 돌길을 끊고 지나가던 칸(양옆 다섯 칸 안에 돌길이 있는 칸)도 돌길로 잇는다. 흙길은 돌길 가에서 끝난다."""
    stone = under == "cobble"
    left, right = (np.any([np.roll(stone, side * k, 1) for k in range(1, 6)], axis=0) for side in (1, -1))
    return stone | (under == "path") & left & right


def main(project):
    town = build()
    for start, route in GUARDS:
        if not town.route_is_clear(start, route):
            print(f"순찰 길 {route}({start})이 막힌 칸을 지난다")
    print(town.publish(project))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
