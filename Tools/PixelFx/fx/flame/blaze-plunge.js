// 화염 낙하로 뛰어올랐다가 내리꽂히는 동안 몸 뒤에 이는 불. 앞 절반은 발밑에서 밀어 올리는 불, 뒤 절반은 머리 위로 길게 끌리는 불이다. 원점은 발.
import { ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, PALETTE, colors, comet } from "./blaze-lib.js";

const LIFE = 20 / 60;

export const meta = {
  name: "Blaze plunge",
  desc: "Fire that lifts the caster and then streams overhead while plunging.",
  tags: ["fire", "motion", "one-shot"],
  size: [176, 256],
  origin: [88, 208],
  duration: LIFE,
  loop: false,
  fps: 30,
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
      const rise = 1 - seg(t, LIFE * 0.35, LIFE * 0.6), fall = seg(t, LIFE * 0.42, LIFE * 0.8);
      if (rise > 0) {
        for (const [x, r, tail, k] of [[-11, 13, 44, 1], [12, 13, 40, 4], [0, 17, 62, 7]]) comet(p, C, { x, y: FOOT - 6, ax: 0, ay: -1, r: r * (0.6 + 0.4 * rise), tail: tail * rise + 8, phase: t * 3 + k * 0.2, seed: k, fade: 0.5 * (1 - rise) });
        p.glow(0, 0, 60 * rise, C[4], 0.4);
      }
      if (fall > 0) {
        // 몸보다 조금 넓게 싸고 위로 길게 끌린다.
        for (const [x, y, r, tail, k] of [[-30, -46, 21, 96, 2], [30, -50, 21, 88, 5], [-14, -42, 27, 128, 8], [15, -44, 27, 120, 11], [0, -36, 34, 158, 14]]) comet(p, C, { x: x * (0.75 + 0.25 * fall), y, ax: 0, ay: 1, r: r * (0.6 + 0.4 * fall), tail: tail * ease.outQuad(fall) + 10, phase: t * 3.4 + k * 0.17, seed: k, sway: 8 });
        p.glow(0, -60, 84, C[4], 0.42 * fall);
      }
    },
  };
}
