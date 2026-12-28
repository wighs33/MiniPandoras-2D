// 위상전이 중에 공격이 몸을 뚫고 지나간 자리: 물결처럼 번지는 고리 둘과 흩어지는 파편. 원점은 가슴.
import { P, Particles, Rng, TAU, WHITE, ease, noise, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, Shards, colors, sky } from "./void-lib.js";

export const meta = {
  name: "Phase slip",
  desc: "A blow passes through a phased body: ripples in the air and a few shards.",
  tags: ["dodge", "ripple", "one-shot"],
  size: [144, 144],
  origin: [72, 72],
  duration: 0.5,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, seed: 8 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), shards = new Shards(R, C), ps = new Particles({ rng: R, sparks: [C[6], C[5], C[4], C[2]] });
  for (let i = 0; i < 9; i++) {
    const a = R.range(0, TAU), sp = R.range(70, 210);
    shards.add(Math.cos(a) * 12, Math.sin(a) * 12, Math.cos(a) * sp, Math.sin(a) * sp, R.range(2.5, 5.5), R.range(0.22, 0.42));
    ps.spawn(P.MOTE, 0, 0, Math.cos(a + 0.4) * sp * 1.6, Math.sin(a + 0.4) * sp * 1.6, R.range(0.1, 0.24), C[5], 1.1);
  }
  let t = 0;
  return {
    update(dt) {
      t += dt;
      shards.update(dt);
      ps.update(dt);
    },
    draw(p) {
      for (let i = 0; i < 2; i++) {
        const f = seg(t, i * 0.06, 0.32 + i * 0.06);
        if (f <= 0 || f >= 1) continue;
        const r = 10 + 46 * ease.outCubic(f), w = (i ? 4 : 7) * (1 - f) + 1;
        p.ring(0, 0, r + 3, w + 6, (v, a) => {
          const edge = 0.5 + 0.28 * noise(a * 4 + i * 9, 3), d = Math.abs(v - edge) * (w + 6);
          // 물결이라 고리가 군데군데 끊긴다.
          if (d > w / 2 + 1 || noise(a * 2.2 + i * 5, 9) < -0.25 - 0.3 * (1 - f)) return 0;
          return d < 0.9 ? (f < 0.5 ? WHITE : C[5]) : d < w * 0.28 ? C[4] : d < w / 2 ? (i ? C[3] : sky(C, Math.cos(a) * r, Math.sin(a) * r, t, 6)) : C[2];
        });
        p.glowRing(0, 0, r, 14, C[3], 0.4 * (1 - f));
      }
      shards.draw(p, t);
      ps.draw(p);
    },
  };
}
