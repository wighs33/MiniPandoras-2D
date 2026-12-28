// 라의 심판: 모래 기둥이 땅을 찢고 소용돌이치며 치솟았다가 터져 쏟아진다. 원점은 솟은 자리.
import { Lights, Rng, TAU, clamp, ease, seg, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, Grains, PALETTE, colors, dust, sandTone } from "./sand-lib.js";

const LIFE = 1.3, RISE = 0.22, BLAST = 0.72, TALL = 392;

export const meta = {
  name: "Sand pillar",
  desc: "A spinning column of sand tears out of the ground, then bursts and rains down.",
  tags: ["sand", "pillar", "one-shot"],
  size: [320, 464],
  origin: [160, 432],
  duration: LIFE,
  loop: false,
  fps: 20,
  bg: "ground",
  options: { palette: PALETTE, seed: 9 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), grains = new Grains(R, C, FOOT + 8), lights = new Lights();
  for (let i = 0; i < 90; i++) grains.add(R.range(-40, 40), FOOT, R.range(-260, 260), -R.range(90, 460), R.range(0.4, 0.9), { delay: R.range(0, 0.16) });
  for (let i = 0; i < 260; i++) grains.add(R.range(-44, 44), -R.range(10, TALL), R.range(-250, 250), R.range(-150, 60), R.range(0.3, 0.58), { delay: BLAST + R.range(0, 0.1), g: 520 });
  lights.add(0, -60, 150, C[5], 0.7, 0.3);
  let t = 0, burst = false;
  return {
    update(dt) {
      t += dt;
      if (!burst && t > BLAST) {
        burst = true;
        lights.add(0, -TALL * 0.55, 190, C[5], 0.8, 0.25);
      }
      grains.update(dt);
      lights.update(dt);
    },
    draw(p) {
      const h = TALL * ease.outCubic(clamp(t / RISE)), gone = seg(t, BLAST, BLAST + 0.26), floor = FOOT + 8;
      for (let i = 0; i < 6; i++) dust(p, C, { x: (i - 2.5) * 46 * ease.outCubic(seg(t, 0, 0.5)), y: FOOT - 8, r: 30 + (i % 3) * 5, age: seg(t, 0, 0.62 + (i % 2) * 0.1), seed: i });
      if (gone < 1)
        p.shade(-100, floor - h - 30, 100, floor, (x, y, out) => {
          const up = floor - y, k = up / TALL, spin = t * 5.2, n = tileFbm(x / 20 + spin * 2, up / 13 - t * 16, 0, 0, o.seed, 3);
          // 밑동은 넓고 허리는 조이고 위는 다시 벌어진다. 기둥 전체가 뱀처럼 흔들린다.
          const sway = Math.sin(k * 5 - t * 15) * 9 * k, half = (40 + 30 * Math.exp(-up / 26) + 24 * k * k + Math.sin(up / 15 - t * 30) * 4) * (1 + gone * 0.5) + n * 9;
          if (up > h + n * 26) return;
          const nx = (x - sway) / half;
          if (Math.abs(nx) > 1) return;
          if (gone > 0 && n * 0.5 + 0.5 < gone * 1.15) return;
          if ((1 - Math.abs(nx)) * half < 1.8 || up > h + n * 26 - 2) {
            out.c = C[0];
            return;
          }
          // 기둥을 감아 오르는 띠
          const wrap = Math.asin(clamp(nx, -1, 1)), band = Math.sin(up / 17 - wrap * 2.1 - t * 34 + n * 2.2), thread = Math.sin(up / 3.4 - wrap * 5.5 - t * 90 + n * 5);
          out.c = sandTone(C, -nx * 0.62 + band * 0.42 + thread * 0.3 + n * 0.25 + 0.12, x, y + t * 300, 7);
        });
      for (let i = 0; i < 9; i++) dust(p, C, { x: (((i * 4) % 9) - 4) * (16 + 26 * ease.outCubic(seg(t, BLAST, LIFE))), y: -30 - i * 41 + 60 * seg(t, BLAST, LIFE), r: 34 - i, age: seg(t, BLAST - 0.03, LIFE - 0.08 - (i % 3) * 0.05), seed: i + 11, squash: 0.85 });
      if (h > 0) p.glow(0, -h * 0.45, 90, C[4], 0.16 * (1 - gone));
      grains.draw(p);
      lights.draw(p);
    },
  };
}
