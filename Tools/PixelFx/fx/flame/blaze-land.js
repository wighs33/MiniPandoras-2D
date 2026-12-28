// 화염 낙하가 땅에 꽂히는 순간: 둘레로 불이 왕관처럼 솟아 바깥으로 눕는다. 몸 뒤(layer "back")와 몸 앞(layer "front")으로 나눈다. 원점은 발밑.
// 불바다를 일으키는 순간(blaze-erupt.js)과 뛰어오르며 땅을 차는 순간(blaze-kick.js)도 크기만 바꿔 이 그림을 쓴다.
import { Lights, Rng, TAU, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { Ashes } from "../demon/abyss-lib.js";
import { FOOT, PALETTE, blaze, colors, fireball } from "./blaze-lib.js";

export const meta = {
  name: "Blaze land",
  desc: "A crown of fire erupts around the impact and falls outward.",
  tags: ["fire", "burst", "one-shot"],
  size: [320, 184],
  origin: [160, 144],
  duration: 0.6,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, layer: "front", reach: 118, tall: 92, pillar: 0, seed: 5 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), front = o.layer === "front", { reach, tall, pillar } = o, ashes = new Ashes(R, C), lights = new Lights();
  const tongues = [];
  const n = front ? 13 : 11;
  for (let i = 0; i < n; i++) {
    const u = i / (n - 1) - 0.5, side = Math.abs(u) * 2;
    // 앞줄은 앞으로 휜 활이고 몸을 가리지 않게 낮다. 더 내리면 땅에 묻혀 일자로 잘린다. 뒷줄은 뒤로 휘고 높다.
    if (front) tongues.push({ x: u * 60, out: u * reach * 1.75, y: FOOT + 9 - 14 * side * side, w: 42, h: tall * (0.14 + 0.56 * side) + R.range(0, 6), at: R.range(0, 0.03), life: 0.44, seed: i * 3 });
    else tongues.push({ x: u * 84, out: u * reach * 1.5, y: FOOT - 8 - 16 * (1 - side * side), w: 50, h: tall * (1.05 - 0.35 * side) + R.range(0, 14), at: R.range(0, 0.04), life: 0.54, seed: i * 3 + 40 });
  }
  if (!front && pillar > 0) for (const [x, w, h, at] of [[-34, 50, 0.72, 0.03], [36, 50, 0.68, 0.04], [0, 78, 1, 0]]) tongues.push({ x, out: x * 0.7, y: FOOT - 6, w, h: pillar * h, at, life: 0.66, seed: x + 90 });
  tongues.sort((a, b) => a.y - b.y);
  if (!front) lights.add(0, -40, reach * 1.25, C[5], 0.95, 0.3);
  for (let i = 0; i < (front ? 44 : 26); i++) {
    const a = R.range(0, TAU), v = reach * R.range(0.6, 3);
    ashes.add(Math.cos(a) * 24, FOOT - R.range(0, 26), Math.cos(a) * v, -R.range(30, 250), R.range(0.25, 0.65), { size: R.chance(0.3) ? 3 : R.chance(0.5) ? 2 : 1, delay: R.range(0, 0.08), g: 120 });
  }
  let t = 0;
  return {
    update(dt) {
      t += dt;
      ashes.update(dt);
      lights.update(dt);
    },
    draw(p) {
      if (front) {
        // 발밑에서 밀려나는 불 먼지
        for (const s of [-1, 1]) {
          const age = seg(t, 0, 0.42);
          for (let i = 0; i < 3; i++) fireball(p, C, { x: s * (18 + (reach * 0.62 + i * 14) * ease.outCubic(age)), y: FOOT - 6 - i * 5 * age, r: 15 + 7 * age - i * 2, age: Math.min(1, age + i * 0.09), seed: i + s + 4, squash: 0.72 });
        }
      }
      for (const f of tongues) {
        const k = seg(t, f.at, f.at + f.life);
        if (k <= 0 || k >= 1) continue;
        const up = k < 0.2 ? ease.outBack(k / 0.2, 1.4) : 1 - 0.6 * ease.inQuad((k - 0.2) / 0.8), wide = f.w * (0.55 + 0.45 * Math.min(1, k / 0.18)) * (1 - 0.3 * seg(k, 0.6, 1));
        const x = f.x + f.out * 0.5 * ease.outCubic(seg(k, 0.04, 1));
        blaze(p, C, { x, y: f.y, w: wide, h: f.h * up, phase: t * 2.4 + f.seed * 0.13, seed: f.seed, lean: f.x * 0.45 * k, fade: 0.8 * seg(k, 0.5, 1) });
        p.glow(x, f.y - f.h * 0.35 * up, wide * 1.15, C[4], 0.2 * (1 - k));
      }
      ashes.draw(p);
      lights.draw(p);
    },
  };
}
