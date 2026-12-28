// 검은 날개의 둘레에서 타는 검은 불길. 큰 것과 작은 것을 따로 구워 섞어 놓는다. 되풀이한다. 원점은 밑동.
import { TAU } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors, flame } from "./abyss-lib.js";

const PERIOD = 0.8;

export const meta = {
  name: "Abyss flame",
  desc: "A tongue of black fire with a burning rim; loops.",
  tags: ["demon", "fire", "loop"],
  size: [100, 96],
  origin: [50, 90],
  duration: PERIOD,
  loop: true,
  fps: 10,
  bg: "ground",
  options: { palette: PALETTE, w: 50, h: 82, seed: 2 },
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
      flame(p, C, { x: -w * 0.26, w: w * 0.62, h: h * 0.62, phase: phase + 0.4, seed: o.seed + 3, lean: -4 });
      flame(p, C, { x: w * 0.28, w: w * 0.56, h: h * 0.54, phase: phase + 0.75, seed: o.seed + 6, lean: 4 });
      flame(p, C, { x: 0, y: 1, w: w * 0.86, h, phase, seed: o.seed });
      // 떨어져 나와 오르는 불씨
      for (let i = 0; i < 4; i++) {
        const age = (phase + i * 0.27) % 1, x = ((i * 37) % 21) - 10 + Math.sin(age * TAU + i) * 4, y = -h * (0.45 + age * 0.55);
        p.rect(Math.round(x), Math.round(y), age < 0.5 ? 2 : 1, age < 0.5 ? 2 : 1, age < 0.4 ? C[6] : C[5]);
      }
      p.glow(0, -h * 0.3, w * 0.9, C[5], 0.2);
    },
  };
}
