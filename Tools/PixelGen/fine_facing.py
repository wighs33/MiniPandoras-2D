"""돌벽·지붕·비늘 타일의 표면 방향(노멀맵). 빛은 게임이 계산하고, 여기서는 점마다 어디를 보는지만 굽는다.

굽는 일은 PixelCore(github.com/xikhar/pixelcore, MIT)가 한다. 받아 둔 폴더는 환경 변수 PIXELCORE로 바꾼다. 타일을 그린 함수가
알려 주는 골(줄눈, 비늘 사이) 쪽으로 돌 하나하나의 가장자리가 넘어가게 한다.
"""
import json
import os
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

import fine_tiles as ft

PIXELCORE = Path(os.environ.get("PIXELCORE", "E:/ArtTools/pixelcore"))
BAKER = Path(__file__).with_name("pixelcore_normals.mjs")
# 타일의 골
SEAMS = {
    "ashlar": lambda: ft.ashlar_and_seams()[1],
    "riser": lambda: ft.riser_and_seams()[1],
    "cliff": lambda: ft.cliff_and_seams()[1],
    "roof": lambda: ft.roof_and_seams()[1],
    "jade": lambda: ft.roof_and_seams(True)[1],
    "scales": lambda: ft.scales_and_seams()[1],
    "small_scales": lambda: ft.scales_and_seams(8, 16)[1],
    "worn_scales": lambda: ft.scales_and_seams(8, 16, True)[1],
}
# 타일마다 PixelCore reliefNormals의 설정: round 모서리 너비, bulge 배부른 높이, bumps 겉의 굴곡, tilt 기울기 두 단계.
FACING = {
    "ashlar": dict(round=5, bulge=2.6, bumps=[[0.03, 1.2]], tilt=[0.32, 0.62], seed=22),
    "riser": dict(round=4, bulge=2.0, bumps=[[0.03, 1.0]], tilt=[0.3, 0.55], seed=24),
    "cliff": dict(round=9, bulge=5.0, bumps=[[0.02, 3.5], [0.065, 1.2]], tilt=[0.35, 0.65], seed=21),
    "roof": dict(round=4, bulge=2.0, bumps=[], tilt=[0.3, 0.55], seed=31),
    "jade": dict(round=4, bulge=2.0, bumps=[], tilt=[0.3, 0.55], seed=31),
    "scales": dict(round=10, bulge=6.0, bumps=[], tilt=[0.35, 0.65], seed=27),
    "small_scales": dict(round=4, bulge=2.4, bumps=[], tilt=[0.35, 0.65], seed=27),
    "worn_scales": dict(round=4, bulge=1.4, bumps=[], tilt=[0.25, 0.45], seed=27),
}


@lru_cache(None)
def facing(name):
    """타일 그림의 노멀맵(RGB)."""
    mask = ~SEAMS[name]()
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / "mask.png", Path(folder) / "normal.png"
        Image.fromarray(np.repeat(mask[..., None] * np.uint8(255), 3, 2)).save(source)
        subprocess.run(["node", str(BAKER), str(PIXELCORE), str(source), str(target), json.dumps(FACING[name])], check=True)
        return np.asarray(Image.open(target).convert("RGB"))
