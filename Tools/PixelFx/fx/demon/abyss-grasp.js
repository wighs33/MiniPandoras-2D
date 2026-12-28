// 검은 손이 적을 움켜쥔 순간: 검은 가시 별이 터지고 조인 자리에서 불씨가 튄다. 원점은 잡힌 적의 가슴.
import { Lights, Rng, TAU, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { Ashes, PALETTE, colors, limb } from "./abyss-lib.js";

export const meta = {
  name: "Abyss grasp",
  desc: "The claw snaps shut: black thorns burst outward and embers scatter.",
  tags: ["demon", "impact", "one-shot"],
  size: [176, 160],
  origin: [88, 80],
  duration: 0.45,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, seed: 3 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), ashes = new Ashes(R, C), lights = new Lights();
  const thorns = Array.from({ length: 9 }, (_, i) => ({ a: (i / 9) * TAU + R.range(-0.2, 0.2), length: R.range(34, 66), r: R.range(4, 7) }));
  lights.add(0, 0, 76, C[5], 0.8, 0.22);
  for (let i = 0; i < 26; i++) {
    const a = R.range(0, TAU), v = R.range(90, 340);
    ashes.add(Math.cos(a) * 14, Math.sin(a) * 14, Math.cos(a) * v, Math.sin(a) * v * 0.85, R.range(0.16, 0.42), { size: R.chance(0.35) ? 3 : R.chance(0.5) ? 2 : 1, g: 30, drag: 5 });
  }
  let t = 0;
  return {
    update(dt) {
      t += dt;
      ashes.update(dt);
      lights.update(dt);
    },
    draw(p) {
      const out = ease.outCubic(seg(t, 0, 0.1)), age = seg(t, 0.12, 0.36);
      if (age < 1)
        for (const s of thorns) {
          const near = 16 + 26 * age, far = near + s.length * out * (1 - 0.35 * age);
          limb(p, C, [[Math.cos(s.a) * near, Math.sin(s.a) * near * 0.9, s.r * (1 - age * 0.6)], [Math.cos(s.a) * far, Math.sin(s.a) * far * 0.9, 0.4]], { claw: 0.5, burn: age, seed: 5 });
        }
      const ring = 12 + 52 * ease.outQuad(seg(t, 0, 0.2));
      if (t < 0.2) p.ring(0, 0, ring, 4 * (1 - seg(t, 0, 0.2)) + 0.8, (v) => (v > 0.6 ? C[7] : C[5]));
      ashes.draw(p);
      lights.draw(p);
    },
  };
}
