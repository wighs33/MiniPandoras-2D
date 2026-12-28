// 땅에서 타는 불길 한 무더기. 큰 것과 작은 것을 따로 구워 섞어 놓는다. 되풀이한다. 원점은 밑동.
import { TAU } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, blaze, colors } from "./blaze-lib.js";

const PERIOD = 0.8;

export const meta = {
  name: "Blaze tongue",
  desc: "A tongue of fire, white-hot at the root; loops.",
  tags: ["fire", "loop"],
  size: [92, 100],
  origin: [46, 94],
  duration: PERIOD,
  loop: true,
  fps: 12.5,
  bg: "ground",
  options: { palette: PALETTE, w: 46, h: 84, seed: 1 },
};

export function create(o) {
  const C = colors(o), { w, h } = o;
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD;
      blaze(p, C, { x: -w * 0.3, w: w * 0.62, h: h * 0.6, phase: phase + 0.4, seed: o.seed + 3, lean: -5 });
      blaze(p, C, { x: w * 0.3, w: w * 0.58, h: h * 0.52, phase: phase + 0.75, seed: o.seed + 6, lean: 5 });
      blaze(p, C, { x: 0, y: 1, w: w * 0.88, h, phase, seed: o.seed });
      // 떨어져 나와 오르는 불씨
      for (let i = 0; i < 5; i++) {
        const age = (phase + i * 0.23) % 1, x = ((i * 37) % 25) - 12 + Math.sin(age * TAU + i) * 4, y = -h * (0.4 + age * 0.62);
        p.rect(Math.round(x), Math.round(y), age < 0.5 ? 2 : 1, age < 0.5 ? 2 : 1, age < 0.35 ? C[7] : age < 0.65 ? C[6] : C[4]);
      }
      p.glow(0, -h * 0.28, w * 1.05, C[4], 0.26);
    },
  };
}
