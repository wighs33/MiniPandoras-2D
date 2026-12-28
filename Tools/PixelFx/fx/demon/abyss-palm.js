// 검은 손이 뻗어 나오는 곳: 시전자의 손바닥 앞에서 도는 검은 불의 소용돌이. 팔이 셋이라 1/3바퀴 돌면 같은 모습이어서 되풀이한다.
import { TAU, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./abyss-lib.js";

const PERIOD = 0.4, ARMS = 3;

export const meta = {
  name: "Abyss palm",
  desc: "A small whirl of black fire a hand reaches out of.",
  tags: ["demon", "whirl", "loop"],
  size: [72, 88],
  origin: [36, 44],
  duration: PERIOD,
  loop: true,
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
      const phase = t / PERIOD, spin = (phase * TAU) / ARMS;
      p.shade(-34, -42, 34, 42, (x, y, out) => {
        // 앞으로 뻗는 구멍이라 가로로 납작하다.
        const r = Math.hypot(x / 0.72, y) / 36, a = Math.atan2(y, x / 0.72);
        if (r > 1.1) return;
        const swirl = Math.cos(ARMS * (a - spin) + 7 * r), n = tileFbm(((a / TAU + 1) % 1) * 12 - phase * 4, r * 4, 12, 0, 5, 2), k = 1 - r + 0.32 * swirl * r + 0.22 * n * r;
        if (r < 0.34) out.c = r < 0.28 ? C[0] : C[5];
        else if (k > 0) out.c = k < 0.07 ? C[0] : k < 0.16 ? C[5] : k < 0.24 ? C[4] : swirl > 0.75 && r < 0.7 ? C[4] : swirl > 0.1 ? C[3] : swirl > -0.5 ? C[2] : C[1];
      });
      p.glow(0, 0, 44, C[4], 0.34);
    },
  };
}
