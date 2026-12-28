// 검은 손의 팔 한 토막: 검은 불길 두 가닥이 꼬이며 손 쪽(오른쪽)으로 흐른다. 가로 48점마다 같은 무늬라 이어 붙여도 이음매가 없다.
import { TAU } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./abyss-lib.js";

const PERIOD = 0.6;
export const TILE = 48;

export const meta = {
  name: "Abyss arm",
  desc: "One tile of an arm of twisted black fire; repeats along x.",
  tags: ["demon", "arm", "loop"],
  size: [TILE, 48],
  origin: [TILE / 2, 24],
  duration: PERIOD,
  loop: true,
  fps: 15,
  bg: "ground",
  options: { palette: PALETTE },
};

/** from~to 사이에 꼬인 불길을 그린다. flare면 왼쪽 끝에서 가늘게 풀어진다. */
export function stream(p, C, { from, to, phase, flare = 0 }) {
  const strand = (x, side) => {
    const a = TAU * (x / TILE - phase) + (side ? Math.PI : 0);
    return { y: Math.sin(a) * 7.5, z: Math.cos(a) };
  };
  p.shade(from, -23, to, 23, (x, y, out) => {
    const open = flare ? Math.min(1, (x - from) / 14) : 1;
    let best = -1, color = 0;
    for (const side of [0, 1]) {
      const s = strand(x, side), r = (6.6 + s.z * 1.1) * (flare ? 0.5 + 0.5 * open : 1), d = Math.abs(y - s.y) - r;
      if (d < 0 && s.z > best) {
        const v = (y - s.y) / r;
        best = s.z;
        color = d > -1.1 ? C[0] : v < -0.45 ? (s.z > 0 ? C[5] : C[4]) : v < -0.1 ? C[3] : v < 0.45 ? C[2] : C[1];
        if (s.z > 0.7 && v > -0.45 && v < -0.2) color = C[6];
      }
    }
    if (best > -1) {
      out.c = color;
      return;
    }
    // 가닥 바깥으로 혀를 내미는 불길. 혀는 손 쪽으로 흐르며 뒤로 눕는다.
    const lick = (size, shift, speed) => {
      const k = x / size - phase * speed + shift, saw = k - Math.floor(k);
      return saw < 0.7 ? Math.pow(saw / 0.7, 1.8) : (1 - saw) / 0.3;
    };
    const tongue = y < 0 ? lick(16, 0, 3) * 7 + lick(24, 0.4, 2) * 4 : lick(16, 0.5, 3) * 5 + lick(24, 0.1, 2) * 3;
    const edge = (11.5 + tongue) * (0.4 + 0.6 * open) - Math.abs(y);
    if (edge > 0) out.c = edge < 1.2 ? C[0] : edge < 2.4 ? C[5] : edge < 4 ? C[4] : C[1];
  });
  for (let x = from + 6; x < to; x += 12) p.glow(x, 0, 24, C[4], 0.12);
}

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      stream(p, C, { from: -TILE / 2, to: TILE / 2, phase: t / PERIOD });
    },
  };
}
