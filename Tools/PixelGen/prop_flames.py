"""소품 위에서 타는 불꽃: 모양 여덟이 이어져 도는 그림을 가로로 늘어놓은 밑그림을 만든다.

python prop_flames.py            Docs/ArtUpgrade/PixelStudy/aseprite/props/<이름>_flame_draft.png
혀 여러 갈래가 서로 다른 때에 솟았다가 끊어져 올라간다. 색은 네 단(붉은 가장자리 → 주황 → 노랑 → 흰 속)이고 번짐이나 반투명은 없다.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "Docs/ArtUpgrade/PixelStudy/aseprite/props"
SHAPES = 8
COLORS = [(0x9c, 0x2a, 0x1c), (0xe0, 0x5a, 0x1c), (0xf7, 0x9a, 0x2a), (0xfd, 0xd2, 0x5e), (0xff, 0xf3, 0xc4)]
# 이름: (폭, 높이, 혀들[(가운데 x, 밑 y, 반폭, 키, 때)])
FIRES = {
    "campfire": (80, 97, [(40, 74, 7.5, 21, 0.0), (32, 73, 5.5, 23, 0.36), (48, 73, 5.5, 25, 0.68), (27, 72, 3.2, 12, 0.15), (53, 72, 3.2, 13, 0.5)]),
    "brazier": (48, 137, [(24, 56, 10.0, 39, 0.0), (14.5, 55, 6.3, 26, 0.4), (33.5, 55, 6.3, 29, 0.72), (19, 58, 5.6, 20, 0.2), (29, 58, 5.6, 21, 0.55)]),
}


def frame(wide, tall, tongues, t):
    y, x = np.mgrid[0:tall, 0:wide] + 0.5
    heat = np.zeros((tall, wide))
    for cx, foot, half, height, phase in tongues:
        beat = 2 * np.pi * (t + phase)
        reach = height * (0.80 + 0.20 * np.sin(beat))
        up = np.clip((foot - y) / reach, -0.4, 1.2)
        lean = np.sin(beat + up * 3.4) * (0.6 + 3.0 * np.clip(up, 0, 1)) * half / 7
        width = half * np.where(up < 0, np.sqrt(np.clip(1 - (up / 0.16) ** 2, 0, 1)), np.clip(1 - up, 0, 1) ** 0.72 * (1 + 0.28 * np.sin(np.pi * np.clip(up * 1.5, 0, 1))))
        heat = np.maximum(heat, np.where(width > 0.35, (1 - np.abs(x - cx - lean) / np.maximum(width, 0.01)) * (1.12 - 0.62 * np.clip(up, 0, 1)), 0))
        # 끊어져 올라가는 불티
        rise = (t + phase) % 1
        sx, sy = cx + 3.2 * np.sin(beat * 1.0 + 1), foot - height * (0.92 + 0.42 * rise)
        size = 1.7 * (1 - rise)
        if size > 0.5:
            heat = np.maximum(heat, np.where(np.abs(x - sx) / size + np.abs(y - sy) / (size * 1.6) < 1, 0.3, 0))
    picture = np.zeros((tall, wide, 4), np.uint8)
    for least, color in zip((0.02, 0.17, 0.36, 0.58, 0.82), COLORS):
        picture[heat > least] = (*color, 255)
    return picture


if __name__ == "__main__":
    for name, (wide, tall, tongues) in FIRES.items():
        strip = np.concatenate([frame(wide, tall, tongues, i / SHAPES) for i in range(SHAPES)], axis=1)
        Image.fromarray(strip).save(OUT / f"{name}_flame_draft.png")
        print(name, strip.shape)
