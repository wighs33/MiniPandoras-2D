"""웹게임 인물 그림에서 옆 칸 그림이 딸려 온 조각을 지운다.

웹게임은 큰 시트를 칸으로 잘라 쓰는데, 몇 장은 아랫줄 그림의 귀 끝이나 머리 윗선이 칸 끝에 함께 잘려 들어왔다.
인물에 외곽선을 두른 뒤로 눈에 띄어 지운다(2026-12-28). 웹게임에서 인물을 다시 뽑으면 되살아나므로 그때 다시 돌린다.
숨쉬는 그림(Art/Breathing)도 같은 그림에서 구운 것이라 함께 지운다.

몸에서 떨어진 점이 모두 찌꺼기는 아니다. giantHobbit의 먼지와 돌조각은 그린 것이라 인물을 골라 적는다.

    python Tools/WebGame/clean_strays.py [--dry-run]
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parents[2] / "Assets/MiniPandoras/Art"
FOLDERS = ("WebGame/Characters", "Breathing")
CHARACTERS = ("apiaCursed", "dielChild", "divineEmotion", "divineIntellect", "rangBeast", "sandWolf", "wolf")

# 셰이더가 그리는 점(알파 절반 이상)만 덩어리로 보고, 몸에서 이만큼 떨어져야 찌꺼기다.
SOLID = 128
FAR = 6
# 찌꺼기 가장자리의 옅은 점까지 지우는 폭
FRINGE = 4


def clumps(solid):
    """이어진 점의 덩어리를 큰 것부터 돌려준다. 첫 덩어리가 몸이다."""
    height, width = solid.shape
    left = solid.copy()
    found = []
    for start in zip(*np.where(solid)):
        if not left[start]:
            continue
        left[start] = False
        stack, dots = [start], []
        while stack:
            y, x = stack.pop()
            dots.append((y, x))
            for ny in range(max(0, y - 1), min(height, y + 2)):
                for nx in range(max(0, x - 1), min(width, x + 2)):
                    if left[ny, nx]:
                        left[ny, nx] = False
                        stack.append((ny, nx))
        found.append(np.array(dots))
    return sorted(found, key=len, reverse=True)


def distance(dots, others):
    return np.sqrt(((dots[:, None] - others[None]) ** 2).sum(-1)).min()


def clean(path, dry_run):
    picture = np.array(Image.open(path).convert("RGBA"))
    body, *rest = clumps(picture[..., 3] >= SOLID)
    strays = [dots for dots in rest if distance(dots, body) >= FAR]
    if not strays:
        return 0

    for dots in strays:
        top, left = np.maximum(dots.min(0) - FRINGE, 0)
        bottom, right = dots.max(0) + FRINGE + 1
        picture[top:bottom, left:right] = 0
    if len(clumps(picture[..., 3] >= SOLID)[0]) != len(body):
        raise SystemExit(f"{path}: 몸까지 지워진다")
    if not dry_run:
        Image.fromarray(picture).save(path)
    return sum(len(dots) for dots in strays)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="지우지 않고 자리만 센다")
    args = parser.parse_args()

    for folder in FOLDERS:
        for character in CHARACTERS:
            for path in sorted((ART / folder / character).glob("*.png")):
                if path.stem == "portrait":
                    continue
                dots = clean(path, args.dry_run)
                if dots:
                    print(f"{path.relative_to(ART).as_posix()}: {dots}점")


if __name__ == "__main__":
    main()
