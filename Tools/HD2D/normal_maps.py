"""HD-2D 필드 그림의 노멀맵을 굽는다(2026-12-09 사용자 요청 「게임에 노멀맵 넣어서 반영」, 먼저 hillia 한 맵).

도트 그림은 밝기가 이미 칠해져 있어 지금은 해가 어디서 비춰도 그림 안의 명암이 그대로다. 노멀맵을 주면 바위·줄기·잎이
해 쪽으로 둥글게 밝아진다. 노멀맵은 손으로 그리지 않고 DeepBump(색 그림 한 장 → 노멀맵을 내는 ML 모델,
github.com/HugoTini/DeepBump, GPL-3.0, 커밋 fad19ba)로 만든다. 게임에는 만든 그림만 들어가고 DeepBump 코드는 들어가지 않는다.

맵 하나가 쓰는 그림(바닥, 바닥 장식, 그림 한 장으로 세운 것, 모형 아틀라스, 소품)과 맵들이 함께 쓰는 풀·활엽수 그림마다
옆에 <이름>_normal.png(RGB, OpenGL 방식: 초록 = 그림 위쪽)를 쓴다. 맵 폴더에 ground_normal.png가 있으면
맵 들여오기(Editor/WebGame/MapImporter)가 그 맵을 노멀맵 재질로 세운다. 맵 그림을 다시 그리면 이 도구도 다시 돌린다.

- 그림은 원래 크기 그대로 넣는다. 도트를 키워 넣으면 면이 오히려 평평해졌다(시험 장면 Scenes/Prototypes/HD2DTest_DeepBump).
- 투명한 곳은 검정으로 채워 넣고(어두운 바닥 위에 선 것처럼), 결과에서 알파가 반 미만인 곳은 평평한 노멀로 돌린다.
- 따로 떨어진 그림 조각(아틀라스의 칸, 모형 아틀라스의 물건 그림)은 서로 검은 띠를 두고 다시 늘어놓은 판에서 한 번에 잰다.
  아틀라스 그대로 재면 옆 칸의 그림이 경계의 노멀에 섞이고, 조각마다 따로 재면 조각마다 256칸 판을 몇 장씩 돌려 느리다.

사용(먼저 Tools/ThirdParty/DeepBump에 DeepBump를 받고 그 안 .venv에 numpy·onnxruntime·imageio·pillow를 설치한다):
  Tools/ThirdParty/DeepBump/.venv/Scripts/python Tools/HD2D/normal_maps.py hillia
"""
import argparse
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Assets/MiniPandoras/Art"
DEEPBUMP = ROOT / "Tools/ThirdParty/DeepBump"

# 맵들이 함께 쓰는 풀·활엽수 그림(Editor/WebGame/MapFoliageBuilder, World/FieldLawn).
SHARED = [
    "Foliage/Trees/broadleaf_trunk.png",
    "Foliage/Trees/sapling_trunk.png",
    "Foliage/Trees/leaves.png",
    "Foliage/Lawn/tufts.png",
    "Foliage/Lawn/clumps.png",
]
# 소품 그림 대신 줄기 그림과 잎 덩어리로 세우는 소품(MapFoliageBuilder.LeafyTrees). 그 그림은 SHARED에 있다.
LEAFY_TREES = {"tree", "oak", "maple", "sapling"}

FLAT = np.array([0.5, 0.5, 1.0], np.float32)
# 다시 늘어놓을 때 조각 사이에 두는 검은 띠(px). DeepBump 판(256px)의 절반쯤 떨어지면 옆 조각이 거의 섞이지 않는다.
GAP = 96


def normal_path(picture: Path) -> Path:
    return picture.with_name(picture.stem + "_normal.png")


def map_pictures(map_id: str) -> list[Path]:
    """맵 하나가 쓰는 그림. 새로 짠 맵(Tools/PixelGen/layout.py, 맵 폴더에 map.json)만 다룬다."""
    folder = ART / "PixelGen/Maps" / map_id
    layout = folder / "map.json"
    if not layout.exists():
        sys.exit(f"{layout}가 없다. 새로 짠 맵만 노멀맵을 굽는다.")

    data = json.loads(layout.read_text(encoding="utf-8"))
    pictures = [folder / "ground.png"]
    pictures += [folder / f"{decal['image']}.png" for decal in data["decals"]]
    # 모형이 있는 세운 것은 그림 한 장 대신 모형 아틀라스(models.png)를 쓴다.
    pictures += [folder / f"{upright['image']}.png" for upright in data["uprights"] if not upright.get("model")]
    if (folder / "models.png").exists():
        pictures.append(folder / "models.png")

    for prop in sorted({prop["id"] for prop in data["props"]} - LEAFY_TREES):
        pictures += prop_pictures(prop)

    pictures += [ART / path for path in SHARED]
    return list(dict.fromkeys(pictures))


def prop_pictures(prop: str) -> list[Path]:
    """소품의 벌마다 그림. 다시 그린 소품(PixelGen/Props)이 있으면 그것을, 없으면 웹게임 소품을 쓴다(맵 들여오기와 같다)."""
    for folder in (ART / "PixelGen/Props", ART / "WebGame/Props"):
        variants = sorted(folder.glob(f"{prop}_[0-9]*.png")) or sorted(folder.glob(f"{prop}.png"))
        variants = [path for path in variants if not path.stem.endswith("_normal")]
        if variants:
            return variants
    sys.exit(f"소품 그림이 없다: {prop}")


class DeepBump:
    def __init__(self):
        sys.path.insert(0, str(DEEPBUMP))
        import module_color_to_normals

        self.module = module_color_to_normals

    def infer(self, rgb: np.ndarray) -> np.ndarray:
        """H×W×3(0~1) → H×W×3 노멀(0~1)."""
        chw = np.transpose(rgb, (2, 0, 1)).astype(np.float32)
        normals = self.module.apply(chw, "LARGE", None)
        return np.transpose(normals, (1, 2, 0)).astype(np.float32)


def islands(mask: np.ndarray) -> list[np.ndarray]:
    """붙어 있는(대각선 포함) 칠한 점끼리 묶은 조각들. 조각마다 (줄, 칸) 점 목록."""
    height, width = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    found = []
    for start in zip(*np.nonzero(mask)):
        if seen[start]:
            continue
        seen[start] = True
        points = []
        queue = deque([start])
        while queue:
            y, x = queue.popleft()
            points.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < height and 0 <= nx < width and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        queue.append((ny, nx))
        found.append(np.array(points))
    return found


def spread_out(rgb: np.ndarray, pieces: list[np.ndarray]):
    """조각들을 GAP 띠를 두고 줄줄이 늘어놓은 판과, 조각마다 판 위 자리(위, 왼쪽)."""
    boxes = [(points[:, 0].min(), points[:, 1].min(), np.ptp(points[:, 0]) + 1, np.ptp(points[:, 1]) + 1) for points in pieces]
    row_width = max(1024, max(box[3] for box in boxes) + 2 * GAP)
    places = []
    x, y, row_height = GAP, GAP, 0
    for _, _, height, width in boxes:
        if x + width + GAP > row_width:
            x, y, row_height = GAP, y + row_height + GAP, 0
        places.append((y, x))
        x += width + GAP
        row_height = max(row_height, height)

    board = np.zeros((y + row_height + GAP, row_width, 3), np.float32)
    for points, (top, left, _, _), (y, x) in zip(pieces, boxes, places):
        board[points[:, 0] - top + y, points[:, 1] - left + x] = rgb[points[:, 0], points[:, 1]]
    return board, boxes, places


def normal_map(deepbump: DeepBump, picture: Path) -> np.ndarray:
    rgba = np.asarray(Image.open(picture).convert("RGBA")).astype(np.float32) / 255.0
    alpha = rgba[..., 3]
    rgb = rgba[..., :3] * alpha[..., None]
    if alpha.min() >= 1.0:
        normals = deepbump.infer(rgb)
    else:
        pieces = islands(alpha > 0)
        board, boxes, places = spread_out(rgb, pieces)
        measured = deepbump.infer(board)
        normals = np.tile(FLAT, alpha.shape + (1,))
        for points, (top, left, _, _), (y, x) in zip(pieces, boxes, places):
            normals[points[:, 0], points[:, 1]] = measured[points[:, 0] - top + y, points[:, 1] - left + x]
    normals[alpha < 0.5] = FLAT
    return normals


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("maps", nargs="+", help="맵 id(Art/PixelGen/Maps의 폴더 이름)")
    args = parser.parse_args()

    deepbump = DeepBump()
    pictures = list(dict.fromkeys(picture for map_id in args.maps for picture in map_pictures(map_id)))
    for i, picture in enumerate(pictures, 1):
        normals = normal_map(deepbump, picture)
        out = normal_path(picture)
        Image.fromarray((np.clip(normals, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(out)
        print(f"[{i}/{len(pictures)}] {out.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
