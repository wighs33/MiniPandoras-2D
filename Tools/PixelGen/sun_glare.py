"""해의 눈부심 그림 한 장(World.SunGlare, 1024x512). 검은 바탕에 빛만 그려 더해 쓴다. 모든 조각은 위쪽이 해에서 바깥으로 뻗는 쪽이다.

  왼쪽 절반        해와 별처럼 뻗는 빛살
  오른쪽 위        해를 두르는 고리 / 무지갯빛 점
  오른쪽 아래      맑은 점, 붉은 점 / 옅은 원판

사용: python Tools/PixelGen/sun_glare.py <프로젝트 루트>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

# 빛살: 위에서 시계 방향으로 잰 각도, 길이, 밑동의 폭, 세기. 줄 방향 앞뒤 둘이 길고 나머지는 들쭉날쭉하다.
RAYS = [
    (0, 0.95, 0.050, 1.0), (24, 0.46, 0.028, 0.6), (47, 0.62, 0.032, 0.7), (71, 0.40, 0.024, 0.5), (96, 0.55, 0.030, 0.65),
    (121, 0.42, 0.026, 0.5), (150, 0.60, 0.030, 0.7), (180, 0.90, 0.048, 1.0), (207, 0.50, 0.028, 0.6), (233, 0.64, 0.032, 0.7),
    (262, 0.44, 0.026, 0.55), (288, 0.56, 0.030, 0.6), (315, 0.40, 0.024, 0.5), (338, 0.58, 0.030, 0.65),
]
CREAM = np.array([1.0, 0.97, 0.86])
SKY = np.array([0.62, 0.93, 1.0])


def grid(size):
    at = (np.arange(size) + 0.5) / size * 2 - 1
    x, y = np.meshgrid(at, -at)
    return x, y, np.hypot(x, y)


def smooth(low, high, value):
    x = np.clip((value - low) / (high - low), 0, 1)
    return x * x * (3 - 2 * x)


def paint(amount, color):
    return amount[..., None] * np.asarray(color)


def star(size):
    x, y, r = grid(size)
    edge = 1 - smooth(0.7, 1, r)
    core = 1 - smooth(0.05, 0.15, r)
    rays = np.zeros_like(r)
    for degrees, length, width, strength in RAYS:
        angle = np.radians(degrees)
        along = x * np.sin(angle) + y * np.cos(angle)
        across = np.abs(x * np.cos(angle) - y * np.sin(angle))
        rest = np.clip(1 - along / length, 0, 1) * (along > 0)
        spread = width * (0.25 + 0.75 * rest)
        rays = np.maximum(rays, np.exp(-(across / spread) ** 2) * rest ** 1.6 * strength)
    glow = np.exp(-r * 6) * 0.95
    wide = np.exp(-r * 2.6) * 0.2
    return paint(np.clip(core + rays * 0.8 + glow, 0, 1) * edge, CREAM) + paint(wide * edge, SKY)


def ring(size):
    x, y, r = grid(size)
    # 고리는 안쪽이 푸르고 바깥이 따뜻하다. 한 바퀴가 고르지 않게, 줄이 지나는 앞뒤가 조금 더 밝다.
    around = 0.55 + 0.45 * np.abs(y / np.maximum(r, 1e-6)) ** 3
    bands = [(0.72, (0.3, 0.7, 1.0)), (0.78, (0.5, 1.0, 0.95)), (0.84, (1.0, 0.92, 0.75))]
    return sum(paint(np.exp(-((r - middle) / 0.06) ** 2) * around * 0.4, color) for middle, color in bands) * (1 - smooth(0.9, 1, r))[..., None]


def rainbow(size):
    x, y, r = grid(size)
    body = np.exp(-(r / 0.42) ** 2) * (1 - smooth(0.8, 1, r))
    bands = [(-0.4, (0.3, 0.55, 1.0)), (-0.12, (0.2, 1.0, 0.8)), (0.14, (1.0, 0.9, 0.45)), (0.42, (1.0, 0.4, 0.7))]
    return sum(paint(np.exp(-((y - middle) / 0.24) ** 2) * body, color) for middle, color in bands)


def spark(size):
    r = grid(size)[2]
    return paint((1 - smooth(0.05, 0.5, r)), CREAM) + paint(np.clip(1 - r, 0, 1) ** 2 * 0.5, SKY)


def ember(size):
    x, y, r = grid(size)
    body = np.clip(1 - r, 0, 1) ** 1.3
    return paint(body * smooth(-0.6, 0.5, y), (1.0, 0.42, 0.2)) + paint(body * smooth(0.4, -0.7, y) * 0.6, (0.3, 0.9, 1.0))


def veil(size):
    r = grid(size)[2]
    disc = 1 - smooth(0.7, 0.97, r)
    return paint(disc * (0.45 + 0.55 * r ** 4), (0.6, 1.0, 0.9))


def main():
    sheet = np.zeros((512, 1024, 3))
    for left, top, size, draw in (
        (0, 0, 512, star), (512, 0, 256, ring), (768, 0, 256, rainbow), (512, 384, 128, spark), (640, 384, 128, ember), (768, 256, 256, veil),
    ):
        sheet[top:top + size, left:left + size] = draw(size)
    path = Path(sys.argv[1]) / "Assets/MiniPandoras/Art/Sky/sun_glare.png"
    Image.fromarray((np.clip(sheet, 0, 1) * 255).round().astype(np.uint8), "RGB").save(path)
    print(path.name, "밝은 넓이", f"{(sheet.max(axis=2) > 0.1).mean():.2f}")


if __name__ == "__main__":
    main()
