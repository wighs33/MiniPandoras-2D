// 모래 늪: 땅이 소용돌이치며 가운데로 빨려든다. 되풀이한다. 땅에 눕혀 그리므로 세로를 0.6으로 눌러 둔다.
import { TAU, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors, sandTone } from "./sand-lib.js";

const R0 = 224, SQUASH = 0.6, PERIOD = 1.2, ARMS = 3;

export const meta = {
  name: "Quicksand",
  desc: "The ground swirls and drains into a dark throat; loops.",
  tags: ["sand", "ground", "loop"],
  size: [472, 288],
  origin: [236, 144],
  duration: PERIOD,
  loop: true,
  fps: 10,
  bg: "ground",
  options: { palette: PALETTE, seed: 4 },
};

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD;
      p.shade(-R0 - 10, (-R0 - 10) * SQUASH, R0 + 10, (R0 + 10) * SQUASH, (x, row, out) => {
        const y = row / SQUASH, r = Math.hypot(x, y) / R0, u = Math.atan2(y, x) / TAU + 1;
        const edge = 0.95 + 0.07 * tileFbm(u * 18, 2.3, 18, 0, o.seed, 3) - r;
        if (edge < 0) return;
        // 소용돌이 팔: 가운데로 갈수록 빨리 감긴다. 팔 하나가 한 바퀴의 1/3을 돌면 처음 모습이다.
        const turn = u * ARMS - Math.log(r + 0.05) * 1.7 + phase, n = tileFbm(turn * 4, r * 11, 4 * ARMS, 0, o.seed + 3, 3);
        const ridge = Math.sin(TAU * (turn + n * 0.16)), slope = r < 0.42 ? (0.42 - r) * 2.1 : 0;
        if (edge * R0 < 1.8) out.c = C[1];
        else if (r < 0.1 + 0.015 * ridge) out.c = C[0];
        else if (r < 0.15 + 0.02 * ridge) out.c = C[1];
        // 아래쪽 비탈은 빛을 받고 위쪽 비탈은 그늘진다.
        else out.c = sandTone(C, ridge * 0.55 + n * 0.45 + slope * (y > 0 ? 0.9 : 1.4) * (y / (r * R0 + 1)) - slope * 0.35, x + phase * 40, row, 5);
        if (edge < 0.07) out.a = 0.35 + edge * 9;
      });
      // 끌려 들어가는 돌멩이
      for (let i = 0; i < 26; i++) {
        const age = (phase + i / 26) % 1, r = R0 * (0.92 - 0.8 * age * age) * (0.75 + ((i * 7) % 10) / 40), a = ((i * 137.5) / 360) * TAU - age * (1.6 + age * 2.6);
        const x = Math.round(Math.cos(a) * r), y = Math.round(Math.sin(a) * r * SQUASH), s = i % 4 === 0 ? 4 : i % 2 ? 2 : 3;
        p.rect(x, y + 1, s, s, C[0]);
        p.rect(x, y, s, s - 1, i % 3 ? C[6] : C[2]);
      }
    },
  };
}
