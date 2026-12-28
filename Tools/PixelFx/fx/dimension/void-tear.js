// 몸이 넘나드는 세로 틈. mode "in"은 몸을 삼키고 닫히고(차원참·공간도약의 출발), "out"은 찢어지며 몸을 뱉는다(도착).
// 원점은 발밑이고 틈은 몸 뒤에 선다.
import { Lights, P, Particles, Rng, WHITE, clamp, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, Shards, colors, rift, riftLight, seam } from "./void-lib.js";

const MID = -58;

export const meta = {
  name: "Void tear",
  desc: "A body-high rip in the air: swallows someone and zips shut, or rips open and spits them out with shards.",
  tags: ["rift", "warp", "arcane", "one-shot"],
  size: [192, 160],
  origin: [96, 138],
  duration: 0.54,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, mode: "in", height: 64, width: 21, shards: 12, seed: 2 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), out = o.mode === "out", shards = new Shards(R, C), lights = new Lights();
  const ps = new Particles({ rng: R, ground: () => 0, sparks: [C[6], C[5], C[4], C[2]] });
  lights.add(0, MID, 70, C[3], 0.7, 0.12);
  // 삼키는 틈은 둘레의 빛을 끌어당기고, 뱉는 틈은 조각을 앞(오른쪽)으로 뿌린다.
  for (let i = 0; i < (out ? o.shards : 5); i++) {
    const a = out ? R.range(-0.7, 0.7) : R.range(0, 6.28), sp = R.range(90, 260);
    shards.add(R.range(-6, 8), MID + R.range(-44, 44), Math.cos(a) * sp, Math.sin(a) * sp * 0.7, R.range(2.5, 7), R.range(0.24, 0.5));
  }
  if (!out)
    for (let i = 0; i < 26; i++) {
      const a = R.range(0, 6.28), d = R.range(38, 80), T = R.range(0.1, 0.2), v = (d * 3) / (Math.exp(3 * T) - 1);
      ps.spawn(P.STREAK, Math.cos(a) * d, MID + Math.sin(a) * d * 0.8, -Math.cos(a) * v, -Math.sin(a) * v * 0.8, T, R.chance(0.5) ? C[5] : C[4], 1, R.range(0, 0.12));
    }
  else
    for (let i = 0; i < 18; i++) ps.spawn(P.MOTE, R.range(-4, 8), MID + R.range(-50, 50), R.range(120, 380), R.range(-70, 70), R.range(0.1, 0.26), R.chance(0.5) ? C[5] : C[4], 1.2);
  let t = 0;
  return {
    update(dt) {
      t += dt;
      shards.update(dt);
      ps.update(dt);
      lights.update(dt);
    },
    draw(p) {
      const shut = 0.24, open = out ? ease.outBack(seg(t, 0, 0.06), 2.4) : 1, close = ease.inCubic(seg(t, out ? 0.1 : 0.06, shut));
      const wide = (0.35 + 0.65 * open) * (1 - close), tall = 1 - 0.25 * close;
      if (t < shut) {
        rift(p, C, { y: MID, angle: Math.PI / 2, L: o.height * tall, W: o.width * wide, jag: 0.5, t, seed: o.seed, power: 0.7, heat: t < 0.05 ? 1.8 : 1.1, step: 6 });
        riftLight(p, C, { y: MID, angle: Math.PI / 2, L: o.height, W: o.width * wide, power: 0.7, r: 17, k: 0.16 * clamp(wide) });
      } else seam(p, C, 0, MID - o.height * 0.75, 0, MID + o.height * 0.75, seg(t, shut, 0.42), 3);
      // 닫히는 순간 한 점으로 모인 빛
      if (t >= shut - 0.02 && t < shut + 0.05) {
        const n = 11;
        for (let d = -n; d <= n; d++) p.px(d, MID, Math.abs(d) < n * 0.5 ? WHITE : C[4]);
        p.glow(0, MID, 30, C[4], 0.8);
      }
      shards.draw(p, t);
      ps.draw(p);
      lights.draw(p);
    },
  };
}
