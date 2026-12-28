// 불꽃 판도라 스킬(불씨탄·화염 낙하·불꽃 고리·불바다)이 함께 쓰는 그리기 재료: 타오르는 불길, 터지는 불덩이.
// 악마의 검은 불길(demon/abyss-lib.js)과 반대로 속이 하얗게 달고 가장자리로 갈수록 검붉다.
// 점 하나가 1.6cm(한 칸에 64점)인 그림이라 길이는 모두 64점 기준이다. 게임에서 늘려 그리지 않고, 크기가 다르면 options로 따로 굽는다.
import { TAU, clamp, fit, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";

// 검붉은 테두리 → 빨강 → 주황 → 노랑 → 하얗게 단 속
export const PALETTE = ["#2b0907", "#6e150d", "#b4250f", "#e6420f", "#ff6a1e", "#ff9a2c", "#ffc84a", "#fff4c0"];
export const colors = (o) => fit(o.palette ?? PALETTE, 8);

/** 화면에서 발이 놓이는 줄(dimension/void-lib.js의 FOOT와 같은 까닭). */
export const FOOT = -8;

/** 달아오른 정도(0 바깥 끝 ~ 1 속)를 색으로 바꾼다. thin은 가는 불길에서 테두리가 불을 다 덮지 않게 하는 값이다. */
export function heatColor(C, heat, thin = 1) {
  const e = heat * thin;
  return e < 0.07 ? C[0] : e < 0.14 ? C[1] : e < 0.24 ? C[2] : e < 0.36 ? C[3] : e < 0.52 ? C[4] : e < 0.7 ? C[5] : e < 0.95 ? C[6] : C[7];
}

/** 불길 한 자락. (x, y)가 밑동이고 위로 h만큼 솟는다. phase 0과 1이 같은 모습이라 되풀이한다. fade가 커지면 식으며 사그라든다. */
export function blaze(p, C, { x = 0, y = 0, w, h, phase = 0, seed = 0, lean = 0, rough = 0.7, fade = 0 }) {
  const cells = 4;
  p.shade(x - w * 0.85 - Math.abs(lean), y - h - 4, x + w * 0.85 + Math.abs(lean), y, (px, py, out) => {
    const v = (y - py) / h;
    if (v > 1.05) return;
    // 밑동은 둥글다. 반듯하게 자르면 땅에 세운 판처럼 보인다.
    const side = (px - x) / (w * 0.5);
    if (y - py < side * side * w * 0.16) return;
    const sway = Math.sin(TAU * (phase + v * 0.75) + seed) * w * 0.13 * v + lean * v * v;
    const half = (w / 2) * Math.pow(Math.max(0, 1 - v), 0.7) * Math.min(1, 0.66 + v * 3);
    if (half < 0.4) return;
    const n = tileFbm(px / 9 + seed * 7.3, py / 14 + phase * cells, 0, cells, seed, 3);
    const k = 1 - Math.abs(px - x - sway) / half + rough * n * (0.3 + v * 1.2) - v * 0.14 - fade;
    if (k < 0) return;
    // 위로 갈수록 식어서 끝은 붉다.
    out.c = heatColor(C, k * (1.15 - v * 0.55) * (1 - fade * 0.4), 1 / clamp(half / 13, 0.55, 1.15));
  });
}

/**
 * 한쪽으로 나는 불덩이와 뒤로 끌리는 꼬리. (x, y)가 불덩이 가운데이고 (ax, ay)가 나는 쪽이다.
 * phase 0과 1이 같은 모습이라 되풀이한다. fade가 커지면 식으며 사그라든다.
 */
export function comet(p, C, { x = 0, y = 0, ax = 1, ay = 0, r, tail, phase = 0, seed = 5, fade = 0, sway = 5 }) {
  const X0 = Math.min(x + ax * (r + 3), x - ax * tail) - r - 6, X1 = Math.max(x + ax * (r + 3), x - ax * tail) + r + 6;
  const Y0 = Math.min(y + ay * (r + 3), y - ay * tail) - r - 6, Y1 = Math.max(y + ay * (r + 3), y - ay * tail) + r + 6;
  p.shade(X0, Y0, X1, Y1, (px, py, out) => {
    const along = (px - x) * ax + (py - y) * ay, across = (py - y) * ax - (px - x) * ay;
    const u = clamp(-along / tail), n = tileFbm(along / 12 + phase * 4, across / 8, 4, 0, seed, 3);
    const half = along > 0 ? Math.sqrt(Math.max(0, r * r - along * along)) : r * Math.pow(1 - u, 0.62);
    if (half < 0.5) return;
    const k = 1 - Math.abs(across - Math.sin(TAU * (phase + u * 1.1)) * sway * u) / half + 0.75 * n * (0.16 + u * 1.25) - u * 0.12 - fade;
    if (k < 0) return;
    out.c = heatColor(C, k * (1.3 - u * 0.95) * (1 - fade * 0.4), 1 / clamp(half / 14, 0.6, 1.1));
  });
}

/** 터지는 불덩이. age 0~1 동안 부풀었다가 속부터 비고 재로 흩어진다. squash는 세로를 누르는 정도다. */
export function fireball(p, C, { x = 0, y = 0, r, age, seed = 0, squash = 1 }) {
  if (age >= 1) return;
  const R = r * 1.35;
  p.shade(x - R, y - R * squash, x + R, y + R * squash, (px, py, out) => {
    const dx = px - x, dy = (py - y) / squash, d = Math.hypot(dx, dy) / r;
    const n = tileFbm(dx / 13 + seed * 5.1, dy / 13 + age * 5, 0, 0, seed, 3);
    const k = 1 - d + 0.6 * n - Math.max(0, age - 0.35) * (1.7 - d * 1.1);
    if (k < 0) return;
    const heat = k * (1.5 - age * 1.35) + (1 - age) * 0.18;
    // 다 탄 자리는 검은 연기로 남았다가 걷힌다.
    if (age > 0.62 && heat < 0.16) {
      out.c = n > 0.1 ? C[1] : C[0];
      out.a = 0.75 * (1 - (age - 0.62) / 0.38);
      return;
    }
    out.c = heatColor(C, Math.max(0.01, heat));
  });
}
