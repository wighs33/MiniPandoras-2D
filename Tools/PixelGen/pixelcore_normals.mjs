// 이어 붙는 타일의 표면 방향(노멀맵)을 PixelCore로 굽는다.
// PixelCore(github.com/xikhar/pixelcore, MIT)의 maskSurface·reliefNormals를 그대로 부른다. 받은 자리는 fine_facing.py가 넘긴다.
//   node pixelcore_normals.mjs <PixelCore 폴더> <마스크.png> <나갈 노멀맵.png> <설정 JSON>
// 마스크는 흰 점이 돌·비늘(덩어리), 검은 점이 줄눈이다. 덩어리마다 가장자리가 둥글게 넘어가고, 면은 8방향 × 두 기울기로 끊긴다.
// 나가는 그림: 빨강 = 오른쪽, 초록 = 위쪽(PixelCore는 아래쪽이라 뒤집는다), 파랑 = 앞.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [root, maskPath, outPath, json] = process.argv.slice(2);
const load = (path) => import(pathToFileURL(join(root, 'skills/pixelcore', path)).href);
const { decodePNG, encodePNG } = await load('scripts/lib/png.mjs');
const { PixelBuf } = await load('assets/engine/gfx/pixelbuf.js');
const { maskSurface } = await load('assets/engine/world/bake.js');
const { reliefNormals } = await load('assets/engine/paint/surface.js');

const { edge = 48, ...options } = JSON.parse(json);
const mask = decodePNG(readFileSync(maskPath));
// 타일이 이어지도록 둘레를 반대쪽 그림으로 넓혀 굽고 가운데만 쓴다.
const w = mask.width + edge * 2, h = mask.height + edge * 2;
const solid = new Uint8Array(w * h);
for (let y = 0; y < h; y++) {
  for (let x = 0; x < w; x++) {
    const sx = (x - edge + mask.width) % mask.width, sy = (y - edge + mask.height) % mask.height;
    solid[y * w + x] = mask.data[(sy * mask.width + sx) * 4] > 127 ? 1 : 0;
  }
}

const buffer = new PixelBuf(w, h);
for (let i = 0; i < w * h; i++) {
  buffer.aux.set([255, 0, 128, 128], i * 4);
}

const written = reliefNormals(buffer, maskSurface(solid, w, h, { edgeSolid: true }), options);
const data = new Uint8Array(mask.width * mask.height * 4);
for (let y = 0; y < mask.height; y++) {
  for (let x = 0; x < mask.width; x++) {
    const from = ((y + edge) * w + x + edge) * 4, to = (y * mask.width + x) * 4;
    const right = (buffer.aux[from + 2] - 128) / 127, up = (128 - buffer.aux[from + 3]) / 127;
    const front = Math.sqrt(Math.max(0, 1 - right * right - up * up));
    data.set([right, up, front].map((v) => Math.round(v * 127.5 + 127.5)), to);
    data[to + 3] = 255;
  }
}

writeFileSync(outPath, encodePNG({ width: mask.width, height: mask.height, data }));
console.log(`${outPath}: ${written}`);
