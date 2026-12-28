// 땅을 기는 뱀 그림자의 마디 하나. 게임이 지나온 길을 따라 여러 개를 이어 그려 몸을 만들어서, 어느 쪽으로 기어도 점이 흐트러지지 않는다.
// 장마다 굵기가 다르다(움직임이 아니다): 앞 여덟 장이 꼬리에서 몸통까지, 뒤 여덟 장은 같은 굵기의 어두운 무늬 마디다.
// edge는 뒤에 먼저 까는 테두리와 땅 그림자다. 원점은 마디가 땅에 닿는 곳.
import { TAU } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./snake-lib.js";

const SIZES = 8, FPS = 10;

export const meta = {
  name: "Shadow snake body",
  desc: "One joint of a crawling shadow snake in eight thicknesses, plain then banded.",
  tags: ["snake", "body", "loop"],
  size: [64, 56],
  origin: [32, 42],
  duration: (SIZES * 2) / FPS,
  loop: true,
  fps: FPS,
  bg: "ground",
  options: { palette: PALETTE, edge: false },
};

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const index = Math.round(t * FPS) % (SIZES * 2), r = 4 + (index % SIZES) * 2, banded = index >= SIZES, y = -r * 0.72;
      if (o.edge) {
        p.ellipse(0, 1, r + 5, r * 0.5 + 3, C[0], 0.5);
        p.ellipse(0, y, r + 1.6, r * 0.88 + 1.6, C[0]);
        return;
      }
      p.shade(-r - 1, y - r - 1, r + 1, y + r + 1, (px, py, out) => {
        const nx = px / r, ny = (py - y) / (r * 0.88), d = Math.hypot(nx, ny);
        if (d > 1) return;
        const a = Math.atan2(ny, nx), seam = Math.abs(d - 0.62) < 0.09 && Math.sin((a / TAU) * 9 * TAU) > -0.2;
        const k = -nx * 0.42 - ny * 0.9 - (banded ? 0.5 : 0) - (seam ? 0.3 : 0);
        out.c = k > 0.76 ? C[5] : k > 0.42 ? C[4] : k > 0 ? C[3] : k > -0.5 ? C[2] : C[1];
      });
    },
  };
}
