// 불씨탄이 닿아 터지는 순간과 손에서 피어오르는 순간(r을 작게, ring 없이). 원점은 터진 자리의 가운데.
import { Lights, Rng, TAU, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { Ashes } from "../demon/abyss-lib.js";
import { PALETTE, colors, fireball } from "./blaze-lib.js";

const LIFE = 0.55;

export const meta = {
  name: "Blaze burst",
  desc: "A fireball bursts into rolling fire, sparks and thin smoke.",
  tags: ["fire", "impact", "one-shot"],
  size: [192, 176],
  origin: [96, 88],
  duration: LIFE,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, r: 48, sparks: 34, ring: true, seed: 6 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), { r: R0 } = o, ashes = new Ashes(R, C), lights = new Lights();
  lights.add(0, 0, R0 * 1.8, C[5], 0.95, 0.24);
  const puffs = Array.from({ length: 6 }, (_, i) => ({ a: (i / 6) * TAU + R.range(-0.3, 0.3), far: R0 * R.range(0.5, 0.78), r: R0 * R.range(0.4, 0.62), at: R.range(0.02, 0.07), seed: i + 2 }));
  for (let i = 0; i < o.sparks; i++) {
    const a = R.range(0, TAU), v = R0 * R.range(2, 8);
    ashes.add(Math.cos(a) * R0 * 0.3, Math.sin(a) * R0 * 0.3, Math.cos(a) * v, Math.sin(a) * v * 0.85, R.range(0.18, 0.5), { size: R.chance(0.3) ? 3 : R.chance(0.5) ? 2 : 1, g: 40, drag: 5 });
  }
  let t = 0;
  return {
    update(dt) {
      t += dt;
      ashes.update(dt);
      lights.update(dt);
    },
    draw(p) {
      for (const f of puffs) {
        const age = seg(t, f.at, LIFE * 0.86);
        if (age <= 0) continue;
        const out = f.far * ease.outCubic(Math.min(1, age * 1.6));
        fireball(p, C, { x: Math.cos(f.a) * out, y: Math.sin(f.a) * out * 0.9 - 12 * age, r: f.r * (0.6 + 0.5 * ease.outQuad(age)), age: 0.12 + age * 0.88, seed: f.seed });
      }
      const core = seg(t, 0, LIFE * 0.66);
      fireball(p, C, { r: R0 * (0.45 + 0.55 * ease.outCubic(Math.min(1, core * 2.2))), age: core, seed: 1 });
      if (o.ring && t < 0.17) p.ring(0, 0, R0 * (0.5 + 1.1 * ease.outQuad(seg(t, 0, 0.17))), 4 * (1 - seg(t, 0, 0.17)) + 0.8, (v) => (v > 0.6 ? C[7] : C[5]));
      ashes.draw(p);
      lights.draw(p);
    },
  };
}
