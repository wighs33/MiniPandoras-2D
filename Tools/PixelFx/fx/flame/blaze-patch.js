// 불길 아래의 달아오른 땅. 되풀이한다. 땅에 눕혀 그리므로 세로를 0.6으로 눌러 둔다. 크기가 다른 자리는 r로 따로 굽는다.
import { TAU, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./blaze-lib.js";

const SQUASH = 0.6, PERIOD = 1.2;

export const meta = {
  name: "Blaze patch",
  desc: "Ground glowing under fire: charred crust split by molten veins; loops.",
  tags: ["fire", "ground", "loop"],
  size: [128, 80],
  origin: [64, 40],
  duration: PERIOD,
  loop: true,
  fps: 7.5,
  bg: "ground",
  options: { palette: PALETTE, r: 54, ragged: 0.34, seed: 2 },
};

export function create(o) {
  const C = colors(o), { r: R0, ragged, seed } = o;
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD;
      p.shade(-R0 * 1.15, -R0 * 1.15 * SQUASH, R0 * 1.15, R0 * 1.15 * SQUASH, (x, row, out) => {
        const y = row / SQUASH, r = Math.hypot(x, y) / R0, u = Math.atan2(y, x) / TAU + 1;
        // 가장자리는 들쭉날쭉하고, 안쪽에서 바깥으로 불이 핥는다.
        const shape = tileFbm(u * 9, 1.7, 9, 0, seed, 3), lick = tileFbm(u * Math.round(R0 / 5), r * 6 - phase * 4, Math.round(R0 / 5), 4, seed + 4, 2);
        const d = (1 - ragged * 0.4 + ragged * shape + 0.05 * lick - r) * R0;
        if (d < 0) return;
        if (d < 1.6) out.c = C[1];
        else if (d < 3.6) out.c = lick > 0.1 ? C[6] : C[4];
        else if (d < 7) out.c = lick > 0 ? C[4] : C[3];
        else if (d < 11) out.c = C[2];
        else {
          const vein = Math.abs(tileFbm(x / 17 + seed, y / 17, 0, 0, seed + 8, 3)), beat = 0.5 + 0.5 * Math.sin(TAU * (phase - r * 1.4));
          if (vein < 0.05 + 0.035 * beat) {
            out.c = vein < 0.02 ? (beat > 0.5 ? C[7] : C[6]) : beat > 0.4 ? C[5] : C[3];
            return;
          }
          out.c = vein < 0.11 ? C[2] : vein < 0.2 ? C[1] : C[0];
          out.a = vein < 0.11 ? 0.9 : 0.72;
        }
      });
      p.glow(0, 0, R0 * 1.1, C[3], 0.2 + 0.05 * Math.sin(TAU * phase));
    },
  };
}
