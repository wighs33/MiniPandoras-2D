// 가시 덫의 예고: 땅에 가시덩굴 문양이 그어지고 가운데부터 달아오른다. 게임은 덫이 찬 만큼의 장을 고른다. 땅에 눕혀 그리므로 세로를 0.6으로 눌러 둔다.
import { Rng, TAU, clamp, ease, seg, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { Ashes, PALETTE, colors } from "./abyss-lib.js";

const R0 = 118, SQUASH = 0.6, LIFE = 0.8, POINTS = 5;

export const meta = {
  name: "Abyss sigil",
  desc: "A circle of thorned vines is drawn on the ground and heats up from the middle.",
  tags: ["demon", "circle", "ground", "telegraph"],
  size: [248, 152],
  origin: [124, 76],
  duration: LIFE,
  loop: false,
  fps: 20,
  bg: "ground",
  options: { palette: PALETTE, seed: 2 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), ashes = new Ashes(R, C);
  let t = 0, acc = 0;
  return {
    update(dt) {
      t += dt;
      for (acc += dt * (12 + 60 * (t / LIFE)); acc > 1; acc--) {
        const a = R.range(0, TAU), r = R0 * Math.sqrt(R.next()) * 0.9;
        ashes.add(Math.cos(a) * r, Math.sin(a) * r * SQUASH, 0, -R.range(6, 26), R.range(0.12, 0.26), { size: R.chance(0.3) ? 2 : 1 });
      }
      ashes.update(dt);
    },
    draw(p) {
      const k = clamp(t / LIFE), drawn = ease.outCubic(seg(k, 0, 0.38)), heat = seg(k, 0.25, 1);
      const pit = 0.2 + 0.72 * ease.inQuad(heat);
      p.shade(-R0 - 4, (-R0 - 4) * SQUASH, R0 + 4, (R0 + 4) * SQUASH, (x, row, out) => {
        const y = row / SQUASH, r = Math.hypot(x, y) / R0, a = Math.atan2(y, x), turn = (a / TAU + 1.25) % 1;
        if (r > 1.03 || r > drawn * 1.2) return;
        const shown = Math.abs(turn - 0.5) * 2 > 1 - drawn;
        // 바깥 덩굴: 두 가닥이 꼬이고 바깥쪽으로 가시가 돋는다.
        const twist = Math.sin(a * 14) * 0.022, vine = Math.min(Math.abs(r - 0.93 - twist), Math.abs(r - 0.93 + twist));
        const w = ((a / TAU) * 28 + 28) % 1, thorn = r < 0.93 && r > 0.8 && Math.abs(w - 0.5) < (r - 0.8) * 2.6;
        if (shown && (vine < 0.014 || thorn)) {
          out.c = heat > 0.75 ? C[6] : vine < 0.014 ? C[5] : C[4];
          return;
        }
        if (shown && vine < 0.034) {
          out.c = C[0];
          return;
        }
        if (r > 0.95) return;
        // 가운데의 별: 가시 다섯이 밖을 찌른다.
        const s = Math.abs(((turn * POINTS + 0.5) % 1) - 0.5) * 2, star = 0.24 + 0.56 * Math.pow(1 - s, 2.7), edge = (star * ease.outCubic(seg(k, 0.1, 0.5)) - r) * R0;
        if (edge > 0) {
          if (edge < 2) out.c = heat > 0.6 ? C[7] : C[6];
          else if (edge < 4.5) out.c = C[5];
          else {
            const glow = pit * 0.8 - r * 0.7 + 0.18 * tileFbm((a / TAU + 1) * 10, r * 6 - k * 6, 10, 0, 4, 2);
            out.c = glow > 0.5 ? C[5] : glow > 0.36 ? C[4] : glow > 0.2 ? C[3] : glow > 0.06 ? C[2] : C[1];
          }
          return;
        }
        if (edge > -2.2) {
          out.c = C[0];
          return;
        }
        // 땅이 검게 물든다. 달아오를수록 금이 밝아진다.
        const vein = Math.abs(tileFbm((a / TAU + 1) * 9, r * 4, 9, 0, 11, 3));
        if (vein < 0.05 && r < 0.3 + 0.7 * heat) {
          out.c = heat > 0.6 ? C[5] : C[4];
          return;
        }
        out.c = r < pit + 0.12 ? C[1] : C[0];
        out.a = 0.3 + 0.5 * drawn * (r < pit + 0.12 ? 1 : 0.7);
      });
      p.glow(0, 0, 60 + 40 * heat, C[5], 0.12 + 0.34 * heat);
      ashes.draw(p);
    },
  };
}
