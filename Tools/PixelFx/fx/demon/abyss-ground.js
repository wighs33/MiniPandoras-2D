// 검은 날개가 태우는 땅: 검게 물든 원과 그 가장자리를 도는 불길. 되풀이한다. 땅에 눕혀 그리므로 세로를 0.6으로 눌러 둔다.
import { TAU, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./abyss-lib.js";

const R0 = 256, SQUASH = 0.6, PERIOD = 1.2;

export const meta = {
  name: "Abyss ground",
  desc: "Scorched ground under black wings, ringed with low black fire; loops.",
  tags: ["demon", "ground", "loop"],
  size: [536, 324],
  origin: [268, 162],
  duration: PERIOD,
  loop: true,
  fps: 7.5,
  bg: "ground",
  options: { palette: PALETTE },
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
      p.shade(-R0 - 8, (-R0 - 8) * SQUASH, R0 + 8, (R0 + 8) * SQUASH, (x, row, out) => {
        const y = row / SQUASH, r = Math.hypot(x, y) / R0, u = Math.atan2(y, x) / TAU + 1;
        if (r > 1.03) return;
        // 가장자리의 불길은 안쪽에서 바깥으로 핥으며 돈다.
        const lick = tileFbm(u * 40, r * 9 - phase * 4, 40, 4, 3, 2), rim = 0.955 + 0.045 * lick - r;
        if (rim < 0) return;
        const d = rim * R0;
        if (d < 1.6) out.c = C[0];
        else if (d < 4) out.c = C[5];
        else if (d < 6.5) out.c = lick > 0.1 ? C[6] : C[4];
        else if (d < 12) out.c = C[3];
        else if (d < 18) out.c = C[2];
        else {
          // 땅에 밴 핏줄 같은 금: 천천히 맥이 뛴다.
          const vein = Math.abs(tileFbm(u * 14, r * 7, 14, 0, 8, 3)), beat = 0.5 + 0.5 * Math.sin(TAU * (phase - r * 2));
          if (vein < 0.03 + 0.02 * beat && r > 0.28) {
            out.c = beat > 0.75 ? C[5] : beat > 0.35 ? C[4] : C[3];
            return;
          }
          out.c = vein < 0.1 ? C[1] : C[0];
          out.a = r < 0.25 ? 0.42 : 0.42 + 0.25 * r;
        }
      });
      for (let i = 0; i < 48; i++) p.glow(Math.cos((i / 48) * TAU) * R0 * 0.94, Math.sin((i / 48) * TAU) * R0 * 0.94 * SQUASH, 26, C[5], 0.17);
    },
  };
}
