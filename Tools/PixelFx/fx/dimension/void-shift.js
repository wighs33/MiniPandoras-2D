// 위상전이: 발밑에서 고리가 몸을 훑고 올라가며 몸을 다른 차원으로 옮긴다. reverse면 머리에서 발로 내려오며 되돌린다.
// 고리의 먼 쪽 절반은 몸 뒤에(half "far"), 가까운 쪽은 몸 앞에(half "near") 따로 구워 몸을 감싼다. 원점은 발밑.
import { Lights, P, Particles, Rng, WHITE, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, PALETTE, colors, hoop, sky } from "./void-lib.js";

const TOP = 116;

export const meta = {
  name: "Phase shift",
  desc: "A ring sweeps up the body and slides it half out of this world.",
  tags: ["buff", "rift", "arcane", "one-shot"],
  size: [136, 160],
  origin: [68, 138],
  duration: 0.7,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, half: "near", reverse: false, seed: 5 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), near = o.half === "near", lights = new Lights(), ps = new Particles({ rng: R, ground: () => 0, sparks: [C[6], C[5], C[4], C[2]] });
  if (near) lights.add(0, o.reverse ? -TOP : -4, 70, C[4], 0.7, 0.25);
  const rings = [{ at: 0, r: 34 }, { at: 0.07, r: 29 }, { at: 0.14, r: 25 }], SWEEP = 0.3;
  const heightAt = (f) => (o.reverse ? TOP * (1 - ease.inOutQuad(f)) : TOP * ease.inOutQuad(f));
  let t = 0, acc = 0;
  return {
    update(dt) {
      t += dt;
      // 고리가 지나간 높이에서 빛 부스러기가 흩어진다.
      if (t < SWEEP) {
        for (acc += dt * 70; acc > 1; acc--) {
          const a = R.range(0, 6.28);
          if (Math.sin(a) >= 0 !== near) continue;
          const y = FOOT - heightAt(t / SWEEP);
          ps.spawn(R.chance(0.35) ? P.STAR : P.MOTE, Math.cos(a) * 33, y + Math.sin(a) * 12, Math.cos(a) * R.range(10, 70), o.reverse ? R.range(0, 60) : -R.range(10, 80), R.range(0.14, 0.36), R.chance(0.5) ? C[5] : C[4], R.chance(0.3) ? 3 : 0.9);
        }
      }
      ps.update(dt);
      lights.update(dt);
    },
    draw(p) {
      // 발밑에 잠깐 열린 하늘. 발보다 앞쪽은 앞 층에 둔다. 몸 뒤에 세우면 땅에 묻힌다. 네 줄은 겹쳐 틈을 막는다.
      const pool = ease.outBack(seg(t, 0, 0.1), 2) * (1 - ease.inCubic(seg(t, 0.32, 0.55)));
      if (pool > 0.05) {
        const rx = 40 * pool, ry = rx * 0.36;
        p.shade(-rx - 2, FOOT + (near ? -4 : -ry - 2), rx + 2, FOOT + (near ? ry + 2 : -1), (x, row, out) => {
          const y = row - FOOT;
          const d = Math.hypot(x / rx, y / ry);
          if (Math.hypot(x / (rx + 1.5), y / (ry + 1.5)) > 1) return;
          out.c = d > 1 ? C[1] : d > 0.95 ? WHITE : d > 0.88 ? C[4] : d > 0.8 ? C[2] : sky(C, x, y * 2.4, t, 3);
        });
        if (!near) p.glow(0, FOOT, 54 * pool, C[3], 0.4);
      }
      rings.forEach((ring, i) => {
        const f = seg(t, ring.at, ring.at + SWEEP);
        if (f <= 0 || f >= 1) return;
        const end = f > 0.75 ? 1 - (f - 0.75) / 0.25 : 1;
        hoop(p, C, 0, FOOT - heightAt(f), ring.r * (0.55 + 0.45 * end), (5 - i) * end + 1, o.half, near ? (i > 0 ? 1 : 0) : 1, i, t);
      });
      ps.draw(p);
      lights.draw(p);
    },
  };
}
