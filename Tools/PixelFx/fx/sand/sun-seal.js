// 라의 심판의 땅: 모래가 스스로 날개 달린 해를 그리고, 다 그려지면 번쩍인 뒤 흩어진다. 땅에 눕혀 그리므로 세로를 0.6으로 눌러 둔다.
// 왼쪽과 오른쪽이 같아서 오른쪽 반만 굽고, 게임이 왼쪽에 뒤집어 한 번 더 그린다. 원점은 해의 한가운데(그림의 왼쪽 끝).
import { TAU, clamp, ease, hash, seg, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors } from "./sand-lib.js";

const R0 = 400, SQUASH = 0.6, LIFE = 1.3, FLASH = 0.8, RAYS = 24;

export const meta = {
  name: "Sun seal",
  desc: "Right half of a winged sun drawn in glowing sand on the ground; flashes and scatters.",
  tags: ["sand", "ground", "one-shot"],
  size: [412, 496],
  origin: [0, 248],
  duration: LIFE,
  loop: false,
  fps: 12,
  bg: "ground",
  options: { palette: PALETTE, seed: 3 },
};

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const circle = ease.outCubic(seg(t, 0, 0.34)), rays = ease.outCubic(seg(t, 0.22, 0.56)), wings = ease.outCubic(seg(t, 0.36, 0.74)), gone = seg(t, FLASH + 0.08, LIFE - 0.05);
      const flash = t < FLASH ? 0 : 1 - seg(t, FLASH, FLASH + 0.28);
      p.shade(0, -248, 412, 248, (x, row, out) => {
        const y = row / SQUASH, r = Math.hypot(x, y), a = Math.atan2(x, y) / Math.PI;
        if (r > R0 + 6) return;
        const n = tileFbm(x / 26, y / 26, 0, 0, o.seed, 3);
        // 선(밝은 금)과 면(모래로 채운 무늬)에서 떨어진 거리(점). 안쪽이 음수다. 아래(앞)에서 시작해 양옆으로 돌아 위에서 만난다.
        let line = Infinity, face = Infinity;
        const stroke = (d) => (line = Math.min(line, d)), shape = (d) => (face = Math.min(face, d));
        if (a < circle * 1.02) {
          shape(Math.abs(r - 384) - 9);
          stroke(Math.abs(r - 392) - 2.2);
          stroke(Math.abs(r - 372) - 1.6);
          stroke(Math.abs(r - 284) - 2.2);
        }
        const turn = (Math.atan2(y, x) / TAU + 1) * RAYS, off = Math.abs((turn % 1) - 0.5) * (TAU / RAYS) * r;
        // 두 고리 사이의 햇살: 바깥으로 갈수록 뾰족하다.
        if (rays > 0 && r > 290 && r < 290 + 74 * rays) shape(off - (1 - (r - 290) / 74) * 25);
        if (circle > 0.5) stroke(Math.abs(r - 86) - 3);
        if (circle > 0.7) shape(r - 74);
        // 날개: 해의 옆에서 뻗는 깃 세 겹. 아래로 갈수록 짧다.
        if (wings > 0 && x > 88 && x < 88 + 180 * wings)
          for (let k = 0; k < 3; k++) {
            const u = (x - 88) / (180 - k * 38), v = y - (-52 + k * 42 - 40 * u);
            if (u >= 1) continue;
            const half = 19 * Math.sqrt(clamp((1 - u) * 4)), quill = Math.abs((((x + v * 0.8) / 27 + 9) % 1) - 0.5) * 27;
            shape(Math.max(Math.abs(v) - half, 2.6 - (13.5 - quill)));
          }
        line += n * 3;
        face += n * 3;
        const grain = hash(x, row, 5);
        if (gone > 0 && grain * 0.7 + n * 0.3 + 0.15 < gone) return;
        if (line < 0) {
          const heat = flash + (grain > 0.8 ? 0.3 : 0);
          out.c = heat > 0.9 ? C[7] : heat > 0.25 ? C[6] : C[5];
        } else if (face < 0) {
          const heat = flash * 1.2 + (grain > 0.9 ? 0.35 : grain < 0.12 ? -0.3 : 0) + (face > -2.4 ? 0.5 : 0) + n * 0.4;
          out.c = heat > 1 ? C[6] : heat > 0.35 ? C[5] : heat > -0.1 ? C[4] : C[3];
        } else if (Math.min(line, face) < 2.6) out.c = C[1];
        else if (r < 392 && a < circle) {
          // 원 안의 땅에 얇게 깔린 모래
          out.c = n > 0.1 ? C[3] : C[2];
          out.a = (0.34 + 0.3 * flash) * (n > -0.2 ? 1 : 0.55);
        }
      });
      p.glow(0, 0, 90, C[5], 0.35 * circle * (1 - gone) + 0.5 * flash);
    },
  };
}
