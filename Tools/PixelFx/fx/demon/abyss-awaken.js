// 검은 날개를 펼치는 순간: 발밑에서 검은 불기둥이 치솟았다가 바깥으로 갈라진다. 기둥은 몸 뒤(layer "back"), 낮은 불길과 재는 몸 앞(layer "front")이다. 원점은 발밑.
import { Lights, Rng, TAU, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { Ashes, FOOT, PALETTE, colors, flame } from "./abyss-lib.js";

const LIFE = 0.8;

export const meta = {
  name: "Abyss awaken",
  desc: "A pillar of black fire erupts behind the caster and splits outward.",
  tags: ["demon", "burst", "one-shot"],
  size: [288, 256],
  origin: [144, 216],
  duration: LIFE,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, layer: "back", seed: 4 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), front = o.layer === "front", ashes = new Ashes(R, C), lights = new Lights();
  const tongues = [];
  if (front) {
    // 몸을 가리지 않게 낮고, 바깥으로 밀려나며 눕는다. 밑동은 앞으로 휜 활인데, 더 내리면 땅에 묻혀 일자로 잘린다.
    for (let i = 0; i < 13; i++) {
      const u = i / 12 - 0.5, side = Math.abs(u) * 2;
      tongues.push({ x: u * 70, out: u * 150, y: FOOT + 9 - 14 * side * side, w: 46, h: 24 + 26 * side + R.range(0, 10), at: R.range(0, 0.03), life: 0.42, seed: i * 3 });
    }
    tongues.sort((a, b) => a.y - b.y);
  } else {
    for (const [x, w, h, at] of [[-46, 48, 96, 0.04], [46, 48, 100, 0.05], [-22, 56, 150, 0.02], [24, 56, 144, 0.03], [0, 74, 194, 0]]) tongues.push({ x, out: x * 0.9, y: FOOT - 6, w, h, at, life: 0.6, seed: Math.round(x) + 60 });
    lights.add(0, -80, 130, C[5], 0.9, 0.3);
  }
  for (let i = 0; i < (front ? 34 : 22); i++) {
    const a = R.range(0, TAU), v = R.range(60, 260);
    ashes.add(Math.cos(a) * 20, FOOT - R.range(0, 90), Math.cos(a) * v, -R.range(20, 190), R.range(0.3, 0.7), { size: R.chance(0.3) ? 3 : R.chance(0.5) ? 2 : 1, delay: R.range(0, 0.12), g: -30 });
  }
  let t = 0;
  return {
    update(dt) {
      t += dt;
      ashes.update(dt);
      lights.update(dt);
    },
    draw(p) {
      for (const f of tongues) {
        const k = seg(t, f.at, f.at + f.life);
        if (k <= 0 || k >= 1) continue;
        const up = k < 0.22 ? ease.outBack(k / 0.22, 1.5) : 1 - 0.55 * ease.inQuad((k - 0.22) / 0.78), wide = f.w * (0.55 + 0.45 * Math.min(1, k / 0.2)) * (1 - 0.35 * seg(k, 0.6, 1));
        const x = f.x + f.out * ease.outCubic(seg(k, 0.06, 1)) * (front ? 1 : 0.55);
        flame(p, C, { x, y: f.y, w: wide, h: f.h * up, phase: t * 2.2 + f.seed * 0.13, seed: f.seed, lean: f.x * 0.35 * k, fade: 0.75 * seg(k, 0.55, 1) });
        p.glow(x, f.y - f.h * 0.35 * up, wide * 1.2, C[5], 0.2 * (1 - k));
      }
      ashes.draw(p);
      lights.draw(p);
    },
  };
}
