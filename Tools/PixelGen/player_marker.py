"""조종하는 인물의 머리 위에 뜨는 역삼각형(2026-12-28 사용자 요청 「플레이어 표시로 캐릭터 위에 역삼각형」).

미니맵의 주인공 표시(ui_kit.py의 minimap_player)와 같은 금빛 세모를 뒤집은 것이다. 같은 모양과 색이라 미니맵과 필드에서 같은 사람으로 읽힌다.
필드에 서는 그림이라 UI가 아니라 인물과 같은 점(1.6cm, PPU 64)으로 그린다.

  Assets/MiniPandoras/Art/PixelGen/UI/Hud/player_marker.png

사용: python Tools/PixelGen/player_marker.py <프로젝트 루트>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROWS = (15, 15, 13, 11, 9, 9, 7, 5, 3, 1)     # 줄마다의 점 수(외곽선 빼고). 머리보다 조금 좁다
OUTLINE = (8, 20, 33, 255)
# 필드의 색 보정과 번짐을 거치면 밝고 옅어진다. 화면에서 지침의 등불색(#f7d4ad, #deaf76)으로 보이도록 그만큼 진하게 칠한다.
LIGHT = (246, 184, 84, 255)
DARK = (206, 132, 48, 255)
SHINE = (255, 222, 150, 255)


def triangle():
    body = np.zeros((len(ROWS) + 2, ROWS[0] + 2), bool)
    for row, dots in enumerate(ROWS):
        left = 1 + (ROWS[0] - dots) // 2
        body[1 + row, left:left + dots] = True

    around = np.zeros_like(body)
    around[1:] |= body[:-1]
    around[:-1] |= body[1:]
    around[:, 1:] |= body[:, :-1]
    around[:, :-1] |= body[:, 1:]

    picture = np.zeros((*body.shape, 4), np.uint8)
    picture[around & ~body] = OUTLINE
    # 해가 왼쪽 위에서 드는 것처럼 왼쪽 면이 밝고 오른쪽 면이 어둡다. 윗변 왼쪽에 빛이 걸린다.
    column = np.arange(body.shape[1])[None, :]
    middle = body.shape[1] // 2
    picture[body & (column <= middle)] = LIGHT
    picture[body & (column > middle)] = DARK
    picture[1, 1:middle + 1] = SHINE
    return picture


def main():
    out = Path(sys.argv[1]) / "Assets/MiniPandoras/Art/PixelGen/UI/Hud/player_marker.png"
    Image.fromarray(triangle(), "RGBA").save(out)
    print(out)


if __name__ == "__main__":
    main()
