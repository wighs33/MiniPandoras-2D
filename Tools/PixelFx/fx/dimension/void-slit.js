// 공간도약이 지나간 길. 두 프레임마다 가슴 높이에 하나씩 놓여 길게 이어진 틈이 되고, 놓인 차례대로 닫힌다.
// upright면 화면 안쪽(위아래)으로 뛸 때 쓰는 세운 틈이다.
import { P, Particles, Rng, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors, rift, riftLight, seam } from "./void-lib.js";

export const meta = {
  name: "Void slit",
  desc: "One piece of the split a leap leaves behind: a thin gash with trailing threads that zips shut.",
  tags: ["dash", "trail", "rift", "one-shot"],
  size: [136, 136],
  origin: [68, 68],
  duration: 0.4,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, half: 56, width: 12, upright: false, seed: 3 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), A = o.upright ? Math.PI / 2 : 0, on = (u, v) => (o.upright ? [v, u] : [u, v]);
  const ps = new Particles({ rng: R, sparks: [C[6], C[5], C[4], C[2]] });
  // 몸을 스친 바람결: 틈 위아래의 가는 줄
  const threads = Array.from({ length: 5 }, (_, i) => ({ v: (i % 2 ? 1 : -1) * R.range(9, 32), from: -R.range(20, 56), to: R.range(10, 56), wait: R.range(0, 0.06) }));
  for (let i = 0; i < 8; i++) {
    const [x, y] = on(R.range(-46, 46), R.range(-5, 5)), [vx, vy] = on(R.range(-90, 20), R.range(-60, 60));
    ps.spawn(R.chance(0.4) ? P.STAR : P.MOTE, x, y, vx, vy, R.range(0.12, 0.32), R.chance(0.5) ? C[5] : C[4], R.chance(0.3) ? 3 : 0.9, R.range(0, 0.08));
  }
  let t = 0;
  return {
    update(dt) {
      t += dt;
      ps.update(dt);
    },
    draw(p) {
      const shut = 0.2, W = o.width * (1 - ease.inQuad(seg(t, 0.04, shut)));
      for (const s of threads) if (t >= s.wait) seam(p, C, ...on(s.from, s.v), ...on(s.to, s.v), 0.3 + 0.7 * seg(t, s.wait, 0.26), Math.floor(s.v));
      if (t < shut) {
        rift(p, C, { angle: A, L: o.half, W, jag: 0.65, t, seed: o.seed, power: 0.6, heat: t < 0.04 ? 1.6 : 1, step: 7 });
        riftLight(p, C, { angle: A, L: o.half, W, power: 0.6, r: 12, k: 0.13 * (W / o.width) });
      } else seam(p, C, ...on(-o.half * 0.85, 0), ...on(o.half * 0.85, 0), seg(t, shut, 0.36), 5);
      ps.draw(p);
    },
  };
}
