// 가시 덫과 가시 숲의 가시: 땅을 뚫고 단번에 솟았다가 재로 타 없어진다. 원점은 발밑.
// 큰 가시는 적을 에워싸게 몸 뒤(layer "back")와 몸 앞(layer "front") 두 층으로 굽고, 작은 무더기(small, abyss-thorn.js)는 고리를 따라 여럿 놓으므로 한 층이다.
import { Lights, Rng, TAU, clamp, ease, hash, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { Ashes, Clods, FOOT, PALETTE, colors, curve, limb } from "./abyss-lib.js";

export const DURATION = { big: 0.8, small: 0.6 };
const SQUASH = 0.42;

export const meta = {
  name: "Abyss thorns",
  desc: "Black thorns with ember tips stab out of the ground, stand a moment and burn to ash.",
  tags: ["demon", "thorns", "ground", "one-shot"],
  size: [272, 248],
  origin: [136, 208],
  duration: DURATION.big,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, layer: "front", small: false, seed: 7 },
};

/** 가시들의 자리와 크기. 두 층을 같은 seed로 굽기 때문에 층을 고르기 전에 모두 정한다. */
function plant(o) {
  const R = new Rng(o.seed), list = [];
  if (o.small) {
    for (let i = 0; i < 5; i++) {
      const u = (i + 0.5) / 5 - 0.5, tall = 1 - Math.abs(u) * 1.1;
      list.push({ x: u * 62 + R.range(-4, 4), y: FOOT + R.range(-7, 8), h: (46 + R.range(-6, 10)) * (0.62 + 0.75 * tall), r: 5 + 3 * tall, lean: u * 46 + R.range(-6, 6), at: R.range(0, 0.04), seed: i });
    }
    return list;
  }
  // 바깥 고리는 적을 에워싸고 안쪽 고리는 그 틈을 메운다. 먼 쪽 가시일수록 높다.
  const rings = [{ n: 11, rx: 92, h: 82 }, { n: 7, rx: 48, h: 116 }];
  for (const ring of rings)
    for (let i = 0; i < ring.n; i++) {
      const a = ((i + 0.25) / ring.n) * TAU + R.range(-0.12, 0.12), depth = Math.sin(a);
      const x = Math.cos(a) * ring.rx * R.range(0.9, 1.08), y = FOOT + depth * ring.rx * SQUASH;
      list.push({ x, y, h: ring.h * R.range(0.85, 1.2) * (depth < 0 ? 1.12 : 0.62), r: R.range(7, 10) * (depth < 0 ? 1 : 0.9), lean: (x / ring.rx) * 34 + R.range(-6, 6), at: R.range(0, 0.05), seed: list.length });
    }
  return list;
}

export function create(o) {
  const C = colors(o), R = new Rng(o.seed + 50), front = o.small || o.layer === "front", life = o.small ? DURATION.small : DURATION.big;
  const thorns = plant(o).filter((s) => o.small || s.y > FOOT === front).sort((a, b) => a.y - b.y);
  const ashes = new Ashes(R, C), clods = new Clods(R), lights = new Lights();
  const HOLD = life * 0.52, GONE = life * 0.92;
  for (const s of thorns) {
    lights.add(s.x, s.y - 10, 40, C[5], 0.4, 0.2);
    const n = o.small ? 2 : 3;
    for (let i = 0; i < n; i++) clods.add(s.x + R.range(-8, 8), s.y, R.range(-60, 60) + s.lean * 1.5, -R.range(80, o.small ? 170 : 230), R.range(1.6, 3.6), s.y + R.range(0, 6));
    // 탈 때 몸에서 떠오르는 재
    for (let i = 0; i < (o.small ? 3 : 5); i++) {
      const u = R.next();
      ashes.add(s.x + s.lean * u * u, s.y - s.h * u, R.range(-14, 14), -R.range(10, 50), R.range(0.16, 0.34), { size: R.chance(0.4) ? 2 : 1, delay: HOLD + (1 - u) * (GONE - HOLD) * 0.6 + R.range(0, 0.08) });
    }
  }
  let t = 0;
  return {
    update(dt) {
      t += dt;
      ashes.update(dt);
      clods.update(dt);
      lights.update(dt);
    },
    draw(p) {
      for (const s of thorns) {
        const grow = ease.outBack(seg(t, s.at, s.at + 0.09), 1.9), burn = seg(t, HOLD + s.at, GONE);
        if (grow <= 0.02) continue;
        hole(p, C, s, clamp(grow) * (1 - seg(t, GONE - 0.08, life)));
        if (burn >= 1) continue;
        const h = s.h * grow, tip = [s.x + s.lean * grow, s.y - h];
        const spine = curve([s.x, s.y + 3, 0], [s.x + s.lean * 0.15, s.y - h * 0.6], tip, s.r, 0.4, 9, 1.25);
        // 곁가시: 줄기 옆으로 돋은 작은 갈고리
        if (!o.small || s.seed % 2 === 0)
          for (const [at, side] of o.small ? [[4, s.lean < 0 ? 1 : -1]] : [[3, s.seed % 2 ? 1 : -1], [5, s.seed % 2 ? -1 : 1]]) {
            const [bx, by, br] = spine[at], long = br * 2.6;
            limb(p, C, [[bx, by, br * 0.55], [bx + side * long, by - long * 0.8, 0.4]], { claw: 0.35, burn, seed: s.seed + 9, floor: s.y });
          }
        limb(p, C, spine, { claw: 0.3, burn, seed: s.seed, floor: s.y + 1, rim: 1.5 });
        if (burn < 0.3) p.glow(tip[0], tip[1] + 6, 14, C[5], 0.42);
      }
      clods.draw(p, C);
      ashes.draw(p);
      lights.draw(p);
    },
  };
}

/** 가시가 뚫고 나온 자리: 갈라진 흙이 들린 구멍. */
function hole(p, C, s, k) {
  const rx = (s.r + 6) * k, ry = rx * SQUASH;
  if (rx < 1.5) return;
  p.shade(s.x - rx - 1, s.y - ry - 1, s.x + rx + 1, s.y + ry + 1, (x, y, out) => {
    const a = Math.atan2((y - s.y) / SQUASH, x - s.x), d = Math.hypot((x - s.x) / rx, (y - s.y) / ry), jag = 0.78 + 0.22 * ((hash(Math.floor(a * 2.4), s.seed) % 100) / 100);
    if (d > jag) return;
    out.c = d > jag - 0.16 ? C[0] : d > jag - 0.38 && y > s.y ? C[4] : C[1];
  });
}
