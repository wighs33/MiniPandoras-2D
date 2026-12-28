// 차원이동의 문: 허공이 세로로 갈라져 사람 키보다 큰 문으로 벌어지고, 몸이 지나가면 오므라들어 한 점으로 꺼진다.
// layer "back"은 몸 뒤에 서는 문과 바닥의 빛, "front"는 몸 앞을 지나는 빛 줄기와 조각이다. exit면 빛이 빨려 들지 않고 밖으로 터진다. 원점은 발밑.
import { Lights, P, Particles, Rng, TAU, WHITE, clamp, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, PALETTE, Shards, colors, hoop, rift, seam } from "./void-lib.js";

const HALF = 88, WIDE = 42, MID = FOOT - 86, SHUT = 0.62;

export const meta = {
  name: "Void gate",
  desc: "A door tears open on a starry void, someone passes through, and it collapses to a point.",
  tags: ["portal", "rift", "arcane", "one-shot"],
  size: [240, 244],
  origin: [120, 210],
  duration: 0.9,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, layer: "back", exit: false, seed: 6 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), front = o.layer === "front", shards = new Shards(R, C), lights = new Lights();
  const ps = new Particles({ rng: R, ground: () => 0, sparks: [C[6], C[5], C[4], C[2]] });
  const openness = () => (t < 0.05 ? 0.06 : ease.outBack(seg(t, 0.04, 0.17), 1.6)) * (1 - ease.inCubic(seg(t, 0.4, SHUT)));
  // 문을 도는 빛 줄기: 각도, 도는 빠르기, 문에서 떨어진 거리
  const ribbons = Array.from({ length: 7 }, (_, i) => ({ a: (i / 7) * TAU + R.range(-0.3, 0.3), v: R.range(5, 9) * (o.exit ? 1 : -1), far: R.range(1.08, 1.3), span: R.range(0.5, 1.2) }));
  let t = 0, acc = 0, burst = false, gone = false;
  if (!front) lights.add(0, MID, 90, C[3], 0.8, 0.2);
  return {
    update(dt) {
      t += dt;
      if (front && !o.exit && t < 0.42)
        for (acc += dt * 95; acc > 1; acc--) {
          const a = R.range(0, TAU), d = R.range(70, 104), T = R.range(0.12, 0.22), v = (d * 3) / (Math.exp(3 * T) - 1);
          ps.spawn(P.STREAK, Math.cos(a) * d, MID + Math.sin(a) * d * 0.95, -Math.cos(a) * v, -Math.sin(a) * v * 0.95, T, R.chance(0.5) ? C[5] : C[4]);
        }
      if (front && !burst && t > (o.exit ? 0.1 : 0.06)) {
        burst = true;
        for (let i = 0; i < (o.exit ? 22 : 12); i++) {
          const a = R.range(0, TAU), sp = R.range(60, 240) * (o.exit ? 1.25 : 0.8);
          shards.add(Math.cos(a) * WIDE * 0.8, MID + Math.sin(a) * HALF * 0.8, Math.cos(a) * sp, Math.sin(a) * sp * 0.8, R.range(3, 8), R.range(0.3, 0.66), { g: 90 });
        }
      }
      if (!gone && t > SHUT) {
        gone = true;
        if (!front) lights.add(0, MID, 70, C[4], 1, 0.2);
        else
          for (let i = 0; i < 22; i++) {
            const a = (i / 22) * TAU, sp = R.range(60, 220);
            ps.spawn(R.chance(0.4) ? P.STAR : P.MOTE, 0, MID, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.12, 0.26), R.chance(0.5) ? C[5] : C[4], R.chance(0.3) ? 4 : 1);
          }
      }
      shards.update(dt);
      ps.update(dt);
      lights.update(dt);
    },
    draw(p) {
      const open = openness(), wide = WIDE * open, tall = HALF * (t < 0.05 ? 0.7 + 6 * t : 1) * (1 - 0.3 * seg(t, 0.4, SHUT));
      // 문 앞 바닥의 고리. 가까운 절반은 몸 앞에 둔다. 몸 뒤에 세우면 땅에 묻힌다.
      if (t < SHUT) hoop(p, C, 0, FOOT, 58 * clamp(open), 3, front ? "near" : "far", 1, 4, t);
      if (!front) {
        if (t < SHUT) {
          p.glow(0, FOOT, 84 * clamp(open), C[3], 0.35);
          rift(p, C, { y: MID, angle: Math.PI / 2, L: tall, W: wide, jag: 0.3, t, seed: o.seed, power: 0.5, heat: t < 0.12 ? 1.9 : 1.15, step: 8 });
          // 빛은 문 바깥 가장자리에만 돈다. 가운데까지 비추면 하늘이 뿌예진다.
          for (let i = 0; i < 40; i++) {
            const a = (i / 40) * TAU;
            p.glow(Math.cos(a) * (wide + 2), MID + Math.sin(a) * tall, 17, C[3], 0.17);
          }
        } else seam(p, C, 0, MID - HALF * 0.6, 0, MID + HALF * 0.6, seg(t, SHUT, 0.82), 7);
      } else {
        if (t < SHUT)
          for (const s of ribbons) {
            const a0 = s.a + s.v * t, n = 60;
            for (let i = 0; i < n; i++) {
              const u = i / n, a = a0 + s.span * u, r = 1 + (s.far - 1) * (o.exit ? 0.4 + 0.6 * u : 1 - 0.5 * u);
              const x = Math.cos(a) * (wide + 3) * r, y = MID + Math.sin(a) * (tall + 3) * r;
              // 머리 쪽이 굵고 희다.
              const head = s.v > 0 ? u : 1 - u;
              p.px(x, y, head > 0.8 ? WHITE : head > 0.5 ? C[5] : head > 0.25 ? C[4] : C[3]);
              if (head > 0.45) p.px(x, y + 1, head > 0.75 ? C[5] : C[3]);
              if (i % 8 === 0) p.glow(x, y, 7, C[3], 0.3 * head);
            }
          }
        else if (t < SHUT + 0.07) {
          for (let d = -26; d <= 26; d++) {
            p.px(d, MID, Math.abs(d) < 14 ? WHITE : C[4]);
            p.px(0, MID + d, Math.abs(d) < 14 ? WHITE : C[4]);
          }
          p.glow(0, MID, 50, C[4], 0.9);
        }
        shards.draw(p, t);
      }
      ps.draw(p);
      lights.draw(p);
    },
  };
}
