// 불씨탄: 오른쪽으로 나는 불덩이와 뒤로 흐르는 꼬리. 되풀이한다. 원점은 불덩이 가운데.
import { PALETTE, colors, comet } from "./blaze-lib.js";

const PERIOD = 0.4;

export const meta = {
  name: "Blaze bolt",
  desc: "A fireball flying right with a streaming tail; loops.",
  tags: ["fire", "projectile", "loop"],
  size: [152, 76],
  origin: [112, 38],
  duration: PERIOD,
  loop: true,
  fps: 20,
  bg: "ground",
  options: { palette: PALETTE, r: 22, tail: 84 },
};

export function create(o) {
  const C = colors(o), { r: R0, tail } = o;
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD;
      comet(p, C, { r: R0, tail, phase });
      // 하얗게 단 알맹이는 앞쪽으로 치우쳐 있어 나는 쪽이 읽힌다.
      p.circle(R0 * 0.22, 0, R0 * 0.46, C[7]);
      for (let i = 0; i < 9; i++) {
        const age = (phase + i / 9) % 1, side = ((i * 47) % 23) - 11, x = -R0 * 0.6 - age * (tail * 0.95 - (i % 3) * 12), y = side * (0.5 + age * 1.1);
        const s = age < 0.4 ? 3 : age < 0.7 ? 2 : 1;
        p.rect(Math.round(x), Math.round(y), s, s, age < 0.3 ? C[7] : age < 0.6 ? C[6] : C[4]);
      }
      p.glow(0, 0, R0 * 2.1, C[4], 0.42);
      p.glow(-tail * 0.45, 0, R0 * 1.5, C[3], 0.22);
    },
  };
}
