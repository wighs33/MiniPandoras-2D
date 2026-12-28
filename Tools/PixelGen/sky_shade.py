"""땅을 지나가는 그늘 그림 두 장(World.SkyMoods). 흰 곳이 그늘이고 가로세로로 이어진다.

  clouds.png  뭉게구름이 띄엄띄엄 지나가는 그늘. 가장자리만 부드럽다.
  leaves.png  머리 위 나뭇잎 사이로 드는 빛. 햇빛이 드는 얼룩이 작고 둥글다.

사용: python Tools/PixelGen/sky_shade.py <프로젝트 루트>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 256


def noise(rng, cells):
    """이어지는 값 잡음: cells칸 격자의 난수를 부드럽게 잇는다."""
    grid = rng.random((cells, cells))
    at = np.arange(SIZE) * cells / SIZE
    low = at.astype(int)
    part = at - low
    part = part * part * (3 - 2 * part)
    high = (low + 1) % cells
    top = grid[np.ix_(low, low)] * (1 - part)[None, :] + grid[np.ix_(low, high)] * part[None, :]
    bottom = grid[np.ix_(high, low)] * (1 - part)[None, :] + grid[np.ix_(high, high)] * part[None, :]
    return top * (1 - part)[:, None] + bottom * part[:, None]


def layered(rng, cells, layers):
    total, weight, image = 0, 1, 0
    for _ in range(layers):
        image = image + noise(rng, cells) * weight
        total += weight
        weight *= 0.5
        cells *= 2
    return image / total


def smooth(image, low, high):
    x = np.clip((image - low) / (high - low), 0, 1)
    return x * x * (3 - 2 * x)


def clouds(rng):
    image = layered(rng, 3, 3)
    # 땅의 셋 가운데 하나쯤만 덮는다. 가장자리를 더 넓게 번지게 하면 그늘이 아니라 땅에 묻은 얼룩으로 보인다.
    edge = np.quantile(image, 0.66)
    return smooth(image, edge - 0.02, edge + 0.045)


def leaves(rng):
    """햇빛 얼룩: 크기가 제각각인 둥근 구멍을 흩뿌린다. 구멍은 무리를 지어 뚫린다."""
    crowd = layered(rng, 6, 2)
    open_sky = np.zeros((SIZE, SIZE))
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    placed = 0
    while placed < 135:
        cx, cy = rng.integers(0, SIZE, 2)
        if crowd[cy, cx] < rng.uniform(0.25, 0.7):
            continue
        radius = rng.uniform(4, 15)
        dx = (x - cx + SIZE / 2) % SIZE - SIZE / 2
        dy = (y - cy + SIZE / 2) % SIZE - SIZE / 2
        angle = rng.uniform(0, np.pi)
        across = dx * np.cos(angle) + dy * np.sin(angle)
        along = -dx * np.sin(angle) + dy * np.cos(angle)
        distance = np.hypot(across, along / rng.uniform(1.0, 1.7))
        open_sky = np.maximum(open_sky, 1 - smooth(distance, radius * 0.55, radius))
        placed += 1
    return 1 - open_sky


def main():
    folder = Path(sys.argv[1]) / "Assets/MiniPandoras/Art/Sky"
    folder.mkdir(parents=True, exist_ok=True)
    for name, draw, seed in (("clouds", clouds, 7), ("leaves", leaves, 11)):
        image = draw(np.random.default_rng(seed))
        Image.fromarray((image * 255).round().astype(np.uint8), "L").save(folder / f"{name}.png")
        print(name, "그늘", f"{image.mean():.2f}")


if __name__ == "__main__":
    main()
