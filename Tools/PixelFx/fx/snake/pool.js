// 뱀이 드나드는 그림자 웅덩이: 땅에 소용돌이치며 번졌다가 오므라든다. 원점은 한가운데이고 땅에 눕혀 그린다.
import { TAU, clamp, ease, seg, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./snake-lib.js";

const LIFE = 0.8;

export const meta = {
  name: "Snake pool",
  desc: "A pool of living shadow swirls open on the ground and closes again.",
  tags: ["snake", "ground", "one-shot"],
  size: [152, 96],
  origin: [76, 48],
  duration: LIFE,
  loop: false,
  fps: 20,
  bg: "ground",
  options: { palette: PALETTE },
};

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const wide = ease.outBack(clamp(t / 0.12), 1.4) * (1 - ease.inCubic(seg(t, 0.5, LIFE))), rx = 62 * wide;
      if (rx < 2) return;
      p.shade(-74, -46, 74, 46, (x, y, out) => {
        const dy = y / 0.6, d = Math.hypot(x, dy) / rx, a = Math.atan2(dy, x), n = tileFbm((a / TAU) * 6 + d * 2.4 - t * 3.2, d * 2.2, 6, 0, 3, 3);
        const k = 1 - d + n * 0.22;
        if (k < 0) return;
        out.c = k < 0.05 ? C[0] : k < 0.1 ? C[4] : n > 0.24 && d > 0.25 ? C[3] : n > 0.05 && d > 0.2 ? C[2] : d < 0.45 ? C[0] : C[1];
        out.a = k < 0.1 ? 0.9 : 1;
      });
    },
  };
}
