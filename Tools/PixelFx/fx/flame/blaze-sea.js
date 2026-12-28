// 불바다의 땅: 자리 전체가 그을고 갈라진 틈으로 불이 바깥으로 물결친다. 되풀이한다. 땅에 눕혀 그리므로 세로를 0.6으로 눌러 둔다.
// 한 장이 너무 넓어서 왼쪽 반(이 파일)과 오른쪽 반(blaze-sea-right.js)으로 나눠 굽는다. 기준점이 둘 다 자리의 한가운데라 같은 곳에 놓으면 이어진다.
import { TAU, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./blaze-lib.js";

const HALF = 612, R0 = 600, SQUASH = 0.6, PERIOD = 0.8;

export const meta = {
  name: "Blaze sea",
  desc: "One half of a wide burning ground: cracks with fire rolling outward; loops.",
  tags: ["fire", "ground", "loop"],
  size: [HALF, 736],
  origin: [HALF, 368],
  duration: PERIOD,
  loop: true,
  fps: 5,
  bg: "ground",
  options: { palette: PALETTE, side: "left" },
};

export function create(o) {
  const C = colors(o), from = o.side === "right" ? 0 : -HALF;
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD;
      p.shade(from, -368, from + HALF, 368, (x, row, out) => {
        const y = row / SQUASH, r = Math.hypot(x, y) / R0, u = Math.atan2(y, x) / TAU + 1;
        if (r > 1.02) return;
        const shape = tileFbm(u * 26, 1.7, 26, 0, 3, 3), lick = tileFbm(u * 90, r * 24 - phase * 4, 90, 4, 7, 2);
        const d = (0.965 + 0.05 * shape + 0.012 * lick - r) * R0;
        if (d < 0) return;
        if (d < 1.6) out.c = C[1];
        else if (d < 4) out.c = lick > 0.1 ? C[6] : C[4];
        else if (d < 8) out.c = lick > 0 ? C[4] : C[3];
        else if (d < 14) out.c = C[2];
        else {
          // 갈라진 틈 두 굵기. 불의 물결이 가운데에서 바깥으로 지나갈 때 틈이 벌어지며 달아오른다.
          const warp = tileFbm(x / 60, y / 60, 0, 0, 21, 2) * 22;
          const wide = Math.abs(tileFbm((x + warp) / 74 + 3, (y - warp) / 74, 0, 0, 11, 3)), fine = Math.abs(tileFbm(x / 27, y / 27 + 9, 0, 0, 17, 3));
          const wave = 0.5 + 0.5 * Math.sin(TAU * (phase - r * 4 + shape * 0.6)), vein = Math.min(wide, fine * 1.7);
          const open = 0.03 + 0.05 * wave * wave;
          if (vein < open) {
            const hot = (1 - vein / open) * (0.45 + 0.75 * wave);
            out.c = hot > 0.85 ? C[7] : hot > 0.6 ? C[6] : hot > 0.4 ? C[5] : hot > 0.22 ? C[4] : C[3];
          } else if (vein < open + 0.035) out.c = C[2];
          else {
            out.c = vein < open + 0.09 ? C[1] : C[0];
            out.a = vein < open + 0.09 ? 0.8 : 0.58;
          }
        }
      });
    },
  };
}
