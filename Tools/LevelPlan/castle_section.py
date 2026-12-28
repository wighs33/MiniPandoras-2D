"""뱀성을 옆에서 자른 그림: 아홉 맵이 위아래로 어떻게 놓이고 어디로 이어지는지.

사용: python Tools/LevelPlan/castle_section.py <프로젝트 루트>
  Docs/LevelDesign/snake_castle/section.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import plan as lp

# 맵마다 (이름, 왼쪽, 위, 오른쪽, 아래, 바탕색)
ROOMS = {
    "roof": ("꼭대기", 700, 60, 900, 140, (214, 224, 196)),
    "neck": ("뱀의 목", 720, 180, 880, 290, (196, 214, 178)),
    "vault": ("3층 보물고", 640, 330, 960, 440, (240, 226, 196)),
    "barracks": ("2층 병영", 640, 500, 960, 610, (240, 226, 196)),
    "hall": ("1층 비늘 홀", 640, 670, 960, 780, (240, 226, 196)),
    "yard": ("바깥마당", 180, 700, 540, 780, (222, 219, 212)),
    "under": ("성 밑 수로와 감옥", 300, 850, 960, 950, (200, 212, 218)),
    "road": ("벼랑길", 40, 860, 230, 950, (214, 226, 186)),
    "coil": ("뱀의 등", 1040, 330, 1200, 610, (196, 214, 178)),
}
WAY, BAR, DROP, LIFT, SHUT = "way", "bar", "drop", "lift", "shut"
# (종류, 꺾은선, 이름, 이름 자리)
LINES = [
    (SHUT, [(130, 860), (130, 740), (180, 740)], "큰 성문", (140, 800)),
    (SHUT, [(230, 905), (300, 905)], "하수구", (236, 912)),
    (BAR, [(70, 860), (70, 640), (240, 640), (240, 700)], "꼬리 문", (84, 606)),
    (SHUT, [(540, 740), (640, 740)], "탑 문", (562, 706)),
    (WAY, [(420, 780), (420, 850)], "우물", (430, 800)),
    (BAR, [(400, 700), (400, 560), (640, 560)], "성벽 다리", (450, 526)),
    (BAR, [(690, 780), (690, 850)], "부엌 계단", (586, 800)),
    (WAY, [(700, 670), (700, 610)], "하인 계단", (590, 626)),
    (BAR, [(800, 670), (800, 610)], "큰 계단", (810, 626)),
    (LIFT, [(920, 900), (920, 385)], "승강기", (930, 800)),
    (WAY, [(960, 580), (1040, 580)], "발코니", (968, 586)),
    (WAY, [(1040, 410), (960, 410)], "남쪽 문", (966, 416)),
    (WAY, [(960, 360), (1040, 360)], "서쪽 창", (966, 324)),
    (WAY, [(1120, 330), (1120, 235), (880, 235)], "목 어귀", (970, 200)),
    (WAY, [(800, 180), (800, 140)], "정수리", (810, 146)),
    (DROP, [(740, 440), (740, 500)], "바닥 구멍", (640, 454)),
    (DROP, [(1200, 560), (1250, 560), (1250, 1000), (20, 1000), (20, 670), (300, 670), (300, 700)], "벼랑 턱으로 뛰어내림", (1010, 966)),
]


def main(root):
    page = Image.new("RGB", (1290, 1180), lp.PAPER)
    draw = ImageDraw.Draw(page)
    # 산과 탑의 몸
    draw.polygon([(0, 1040), (0, 840), (240, 800), (560, 790), (980, 790), (1240, 860), (1290, 1040)], fill=(222, 212, 196))
    draw.polygon([(620, 790), (620, 320), (720, 300), (880, 300), (980, 320), (980, 790)], fill=(206, 200, 196))
    for kind, points, *_ in LINES:
        colour = lp.LINKS[kind][0]
        draw.line(points, fill=colour, width=7, joint="curve")
    for name, x0, y0, x1, y1, colour in ROOMS.values():
        draw.rounded_rectangle((x0, y0, x1, y1), 10, fill=colour, outline=lp.INK, width=3)
        face = lp.font(24, True)
        draw.text(((x0 + x1 - draw.textlength(name, font=face)) / 2, (y0 + y1) / 2 - 17), name, font=face, fill=lp.INK)
    draw.line([(920, 900), (920, 385)], fill=lp.LINKS[LIFT][0], width=7)
    for y in (900, 725, 555, 385):
        draw.rectangle((910, y - 10, 930, y + 10), fill=lp.LINKS[LIFT][0], outline="white", width=2)
    for kind, points, name, spot in LINES:
        colour = lp.LINKS[kind][0]
        for end, back in ((points[-1], points[-2]), (points[0], points[1])):
            if kind == DROP and end is points[0]:
                continue
            if kind == DROP:
                lp.arrow(draw, back, end, colour, 20)
            elif kind != LIFT:
                draw.ellipse((end[0] - 7, end[1] - 7, end[0] + 7, end[1] + 7), fill=colour, outline="white", width=2)
        draw.text(spot, name, font=lp.font(18, True), fill=colour, stroke_width=3, stroke_fill=lp.PAPER)
    x, y = 30, 1060
    for i, kind in enumerate((WAY, BAR, LIFT, DROP, SHUT)):
        cx, cy = x + i % 3 * 400, y + i // 3 * 40
        draw.line((cx, cy + 13, cx + 44, cy + 13), fill=lp.LINKS[kind][0], width=7)
        draw.text((cx + 56, cy), lp.LINKS[kind][1], font=lp.font(18), fill=lp.INK)
    draw.text((24, 16), "뱀성 · 옆에서 자른 그림", font=lp.font(32, True), fill=lp.INK)
    draw.text((24, 62), "안쪽 층과 바깥 뱀의 등을 번갈아 오른다", font=lp.font(20), fill=lp.INK)
    page.save(Path(root) / "Docs/LevelDesign/snake_castle/section.png")


if __name__ == "__main__":
    main(sys.argv[1])
