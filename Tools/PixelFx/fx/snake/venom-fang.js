// 독니: 쓰는 사람의 등 뒤에서 독사가 고개를 치켜들었다가 머리 위로 넘어와 상대의 목덜미를 물고 그림자로 흩어지면, 문 자리에서 독이 터져 구름으로 번진다.
// 원점은 상대의 발밑이고 뱀은 왼쪽에서 온다. 얼굴을 가리지 않게 독사(back)는 몸 뒤에, 독(front)은 몸 앞에 그린다.
// nip이면 뱀 그림자가 지나가며 문 자리에 튀는 독만 그린다.
import { Rng, ease, lerp, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, PALETTE, Venom, bubble, clash, colors, miasma, serpent, spline, viper } from "./snake-lib.js";

const LIFE = 0.9, SHUT = 0.1, LET_GO = 0.32;

export const meta = {
  name: "Venom fang",
  desc: "A viper's head shoots out of the striking hand, bites, and the wound bursts into a cloud of venom.",
  tags: ["snake", "bite", "one-shot"],
  size: [264, 232],
  origin: [164, 200],
  duration: LIFE,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, layer: "both", nip: false, seed: 7 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), venom = new Venom(R, C), AT = o.nip ? 0.01 : SHUT, HEART = o.nip ? -46 : -72, S = o.nip ? 0.6 : 1;
  venom.burst(0, HEART, o.nip ? 14 : 30, o.nip ? 170 : 240, 0.6, { delay: AT });
  if (!o.nip) for (let i = 0; i < 7; i++) venom.add(R.range(-22, 0), HEART + R.range(16, 26), R.range(-10, 10), 0, 0.55, { delay: SHUT + 0.04 + i * 0.03, size: 2.4 });
  const clouds = Array.from({ length: o.nip ? 4 : 8 }, (_, i) => ({ a: i * 2.4, far: R.range(16, 50) * S, r: R.range(36, 48) * S, from: AT + 0.03 + i * 0.018, seed: i }));
  const foam = Array.from({ length: o.nip ? 4 : 11 }, (_, i) => ({ x: R.range(-54, 54) * S, y: HEART + R.range(-6, 50) * S, r: R.range(1.6, 4.4), from: AT + 0.08 + i * 0.035, seed: i }));
  let t = 0;
  return {
    update(dt) {
      t += dt;
      venom.update(dt);
    },
    draw(p) {
      if (o.layer !== "front" && !o.nip) rear(p, C, t);
      if (o.layer === "back") return;
      for (const c of clouds) {
        const age = seg(t, c.from, Math.min(LIFE, c.from + 0.62)), go = ease.outCubic(age);
        miasma(p, C, { x: Math.cos(c.a) * c.far * go, y: HEART + 8 + Math.sin(c.a) * c.far * 0.6 * go - age * 8, r: c.r, age, seed: c.seed });
      }
      clash(p, C, { x: 0, y: HEART, r: 66 * S, age: seg(t, AT - 0.01, AT + 0.17), seed: 9, spikes: o.nip ? 7 : 10 });
      for (const b of foam) bubble(p, C, { ...b, age: seg(t, b.from, b.from + 0.5) });
      venom.draw(p);
    },
  };
}

// 등 뒤에서 치켜든 목과 머리. 목은 땅 쪽으로 갈수록 그림자로 풀린다.
function rear(p, C, t) {
  const lunge = ease.inOutCubic(seg(t, 0.02, SHUT)), gone = seg(t, LET_GO, 0.62), tug = t > SHUT && t < LET_GO ? Math.sin((t - SHUT) * 52) * 4 * (1 - seg(t, SHUT, LET_GO)) : 0;
  if (gone >= 1) return;
  const x = lerp(-96, -62, lunge) + tug, y = lerp(-140, -124, lunge), open = t < SHUT * 0.75 ? 0.95 : 1 - 0.78 * ease.outCubic(seg(t, SHUT * 0.75, SHUT + 0.04));
  serpent(p, C, spline([[-122, -14, 7], [-138, -58, 12], [lerp(-134, -128, lunge), -108, 14], [lerp(-116, -98, lunge), lerp(-138, -136, lunge), 15], [x - 6, y - 3, 15]], 6), { slide: t * 60, gone: 0.24 + gone * 0.76, seed: 2 });
  viper(p, C, { x, y, angle: lerp(-6, 34, lunge) + tug * 0.8, open, size: 0.8, gone, seed: 4 });
}
