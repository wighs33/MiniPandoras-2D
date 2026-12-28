// 가시 숲의 한가운데: 두 손으로 친 땅에서 금이 사방으로 뻗고 달아올랐다가 식는다. 땅에 눕혀 그리므로 세로를 0.6으로 눌러 둔다.
import { Rng, TAU, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors, fissure } from "./abyss-lib.js";

const SQUASH = 0.6;
// 치켜든 손이 땅에 닿을 때까지(모션 spikeForest의 첫 장) 기다린다.
const STRIKE = 0.1;

export const meta = {
  name: "Abyss crack",
  desc: "Glowing cracks race out over the ground from one point and cool down.",
  tags: ["demon", "ground", "one-shot"],
  size: [360, 220],
  origin: [180, 110],
  duration: 0.9 + STRIKE,
  loop: false,
  fps: 20,
  bg: "ground",
  options: { palette: PALETTE, seed: 9 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), lines = [];
  for (let i = 0; i < 9; i++) {
    let a = (i / 9) * TAU + R.range(-0.16, 0.16), x = 0, y = 0;
    const line = [[0, 0]], n = 9;
    for (let j = 0; j < n; j++) {
      a += R.range(-0.5, 0.5) - (a - (i / 9) * TAU) * 0.3;
      const d = R.range(13, 21);
      x += Math.cos(a) * d;
      y += Math.sin(a) * d;
      line.push([x, y * SQUASH]);
      if (j > 1 && R.chance(0.34)) {
        const b = a + R.sign() * R.range(0.7, 1.1), fork = [[x, y * SQUASH]];
        let fx = x, fy = y;
        for (let k = 0; k < 3; k++) {
          fx += Math.cos(b + R.range(-0.3, 0.3)) * 10;
          fy += Math.sin(b + R.range(-0.3, 0.3)) * 10;
          fork.push([fx, fy * SQUASH]);
        }
        lines.push({ line: fork, from: (j / n) * 0.2, to: (j / n) * 0.2 + 0.08, width: 1.5 * (1 - j / n) });
      }
    }
    lines.push({ line, from: 0, to: 0.2, width: 2.8 });
  }
  let t = -STRIKE;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      if (t < 0) return;
      const heat = 1 - seg(t, 0.2, 0.7);
      p.fade = 1 - ease.inQuad(seg(t, 0.55, 0.9));
      for (const l of lines) {
        const grow = ease.outQuad(seg(t, l.from - 0.02, l.to));
        if (grow > 0) fissure(p, C, l.line, grow, heat, l.width);
      }
      p.fade = 1;
      p.glow(0, 0, 110, C[5], 0.5 * heat * (1 - seg(t, 0.4, 0.9)));
      for (const l of lines) for (const [x, y] of l.line) p.glow(x, y, 12, C[5], 0.16 * heat * (t > l.from ? 1 : 0));
    },
  };
}
