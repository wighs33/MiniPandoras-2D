// 뱀 판도라 스킬(뱀의 송곳니·뱀 그림자·독니)이 함께 쓰는 그리기 재료: 비늘 덮인 몸통, 독사 머리, 송곳니, 독 방울.
// 모양 언어는 「S자로 미끄러지는 매끈한 곡선」이다. 몸은 그림자라 어둡고, 해를 받는 등과 눈과 독만 빛난다.
// 점 하나가 1.6cm(한 칸에 64점)인 그림이라 길이는 모두 64점 기준이다. 게임에서 늘려 그리지 않는다.
import { TAU, clamp, fit, noise2, rand, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";

// 테두리 → 그림자 → 어두운 비늘 → 비늘 → 밝은 비늘 → 독빛 → 흰빛. 풀밭에서 가라앉지 않게 어두운 쪽은 청록으로 기운다.
export const PALETTE = ["#03100d", "#0a2b26", "#124a3c", "#1f7a52", "#4fb85a", "#a8f070", "#e2ffc0", "#ffffff"];
export const colors = (o) => fit(o.palette ?? PALETTE, 8);

const MOUTH = fit(["#2e0a1a", "#6e1a34", "#b8425a"], 3);
const BONE = fit(["#8f7f54", "#e8dcae", "#fffbe8"], 3);
const EYE = fit(["#ff9a1f", "#ffe066", "#1a0a04"], 3);

/** 화면에서 발이 놓이는 줄(dimension/void-lib.js의 FOOT와 같은 까닭). */
export const FOOT = -8;

const LIGHT = [-0.5, -0.86];
const DEG = Math.PI / 180;

/** 조절점을 모두 지나는 매끈한 곡선. 점은 [x, y, 반지름]이다. */
export function spline(points, steps = 8) {
  const at = (i) => points[clamp(i, 0, points.length - 1)], out = [];
  for (let i = 0; i < points.length - 1; i++)
    for (let k = 0; k < steps; k++) {
      const t = k / steps, a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2);
      out.push([0, 1, 2].map((j) => 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t)));
    }
  out.push(at(points.length - 1));
  return out;
}

/** 무너져 사라지는 자리인가. gone 0~1, 가장자리는 독빛으로 탄다. 남으면 0, 타는 중이면 1, 없어졌으면 2. */
const dissolve = (px, py, along, gone, seed) => {
  if (gone <= 0) return 0;
  const k = noise2(px * 0.13, py * 0.13, seed + 5) * 0.5 + 0.5 + along * 0.55 - gone * 1.75;
  return k < 0 ? 2 : k < 0.07 ? 1 : 0;
};

/** 비늘 덮인 몸통. 꼬리에서 머리 쪽으로 가는 점들이고, 가는 방향의 오른쪽이 배다. slide는 비늘이 미끄러져 나간 길이. */
export function serpent(p, C, points, { slide = 0, gone = 0, seed = 0, floor = Infinity } = {}) {
  const lengths = [0];
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  points.forEach(([x, y, r], i) => {
    if (i) lengths.push(lengths[i - 1] + Math.hypot(x - points[i - 1][0], y - points[i - 1][1]));
    x0 = Math.min(x0, x - r - 2);
    y0 = Math.min(y0, y - r - 2);
    x1 = Math.max(x1, x + r + 2);
    y1 = Math.max(y1, y + r + 2);
  });
  const total = lengths[lengths.length - 1] || 1;
  p.shade(x0, y0, x1, Math.min(y1, floor), (px, py, out) => {
    if (py > floor) return;
    let best = Infinity, nx = 0, ny = 0, v = 0, along = 0;
    for (let i = 1; i < points.length; i++) {
      const [ax, ay, ar] = points[i - 1], [bx, by, br] = points[i], dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy || 1;
      const u = clamp(((px - ax) * dx + (py - ay) * dy) / L), qx = px - ax - dx * u, qy = py - ay - dy * u, r = ar + (br - ar) * u;
      const d = Math.hypot(qx, qy) - r;
      if (d < best) {
        const k = Math.sqrt(L);
        best = d;
        nx = qx / Math.max(r, 1);
        ny = qy / Math.max(r, 1);
        v = (qx * -dy + qy * dx) / k / Math.max(r, 1);
        along = lengths[i - 1] + (lengths[i] - lengths[i - 1]) * u;
      }
    }
    if (best > 1.2) return;
    const burnt = dissolve(px, py, along / total, gone, seed);
    if (burnt === 2) return;
    if (burnt === 1) {
      out.c = C[5];
      return;
    }
    if (best > 0) {
      out.c = C[0];
      return;
    }
    const s = along - slide, lit = nx * LIGHT[0] + ny * LIGHT[1];
    if (v > 0.42) {
      // 배: 가로 비늘판
      const plate = ((s % 8) + 8) % 8;
      out.c = plate < 1.3 ? C[2] : v > 0.86 ? C[3] : lit > -0.55 ? C[5] : C[4];
      return;
    }
    // 등: 마름모 비늘과 어두운 무늬
    const g = Math.asin(clamp(v, -1, 1)) * 1.5, f = (z) => z - Math.floor(z), a = f(s / 9 + g), b = f(s / 9 - g);
    const seam = a < 0.17 || b < 0.17, saddle = Math.sin((s / 46) * TAU) > 0.25 - Math.max(0, -v) * 0.5 ? 0.42 : 0;
    const k = lit - saddle - (seam ? 0.34 : 0) + (a > 0.55 && b > 0.55 ? 0.16 : 0);
    out.c = k > 0.78 ? C[5] : k > 0.42 ? C[4] : k > 0 ? C[3] : k > -0.48 ? C[2] : C[1];
  });
}

/** 다각형까지의 거리. 안쪽이 음수다. */
function away(shape, x, y) {
  let d = Infinity, inside = false;
  for (let i = 0, j = shape.length - 1; i < shape.length; j = i++) {
    const [ax, ay] = shape[i], [bx, by] = shape[j], ex = bx - ax, ey = by - ay, wx = x - ax, wy = y - ay, u = clamp((wx * ex + wy * ey) / (ex * ex + ey * ey));
    d = Math.min(d, (wx - ex * u) ** 2 + (wy - ey * u) ** 2);
    if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside;
  }
  return inside ? -Math.sqrt(d) : Math.sqrt(d);
}

// 오른쪽을 보는 독사 머리. 원점은 턱관절이고 길이는 90점이다.
const HINGE = [-4, 8];
const UPPER = [[-40, -8], [-30, -24], [-14, -34], [6, -37], [22, -36], [33, -30], [42, -25], [58, -21], [72, -15], [81, -6], [82, 1], [76, 5], [58, 4], [38, 5], [20, 9], [4, 15], [-14, 18], [-30, 14], [-40, 6]];
const LOWER = [[-22, 9], [-6, 13], [18, 12], [44, 9], [66, 7], [75, 8], [75, 13], [62, 18], [38, 23], [10, 27], [-12, 26], [-24, 19]];
const GUMS = [[-6, 6], [30, 2], [60, 1], [66, 8], [40, 14], [4, 16]];
const FANG = [[57, 1], [67, 1], [66, 13], [61, 24], [54, 34], [56, 22], [56, 11]];
const FANG_FAR = [[69, 1], [76, 1], [75, 11], [71, 20], [66, 27], [67, 17], [67, 9]];
const TEETH = [[[60, 9], [65, 8], [64, -3]], [[48, 11], [53, 10], [52, 1]]];

const turn = (x, y, a, [cx, cy] = [0, 0]) => {
  const c = Math.cos(a), s = Math.sin(a), dx = x - cx, dy = y - cy;
  return [cx + dx * c + dy * s, cy - dx * s + dy * c];
};

/** 독사 머리(옆모습). angle은 고개의 각도(도, 아래가 +), open은 입을 벌린 정도(0~1), size는 크기(1이면 90점). */
export function viper(p, C, { x, y, angle = 0, open = 0, size = 1, gone = 0, seed = 0, tongue = 0, floor = Infinity }) {
  const a = angle * DEG, R = 104 * size, up = -open * 34 * DEG, down = open * 40 * DEG, LX = LIGHT[0] * Math.cos(a) + LIGHT[1] * Math.sin(a), LY = -LIGHT[0] * Math.sin(a) + LIGHT[1] * Math.cos(a);
  p.shade(x - R, y - R, x + R, Math.min(y + R, floor), (px, py, out) => {
    if (py > floor) return;
    const [qx, qy] = turn((px - x) / size, (py - y) / size, a);
    const [ux, uy] = turn(qx, qy, up, HINGE), [lx, ly] = turn(qx, qy, down, HINGE);
    if (gone > 0) {
      const burnt = dissolve(px, py, 1, gone, seed);
      if (burnt === 2) return;
      if (burnt === 1 && (away(UPPER, ux, uy) < 0 || away(LOWER, lx, ly) < 0)) return void (out.c = C[5]);
    }
    const edge = 1.3 / size;
    // 윗머리
    const u = away(UPPER, ux, uy);
    if (u < 0) {
      const eye = Math.hypot((ux - 30) * 0.8, uy + 17);
      if (eye < 6.4) {
        out.c = eye > 5 ? C[0] : Math.abs(ux - 31) < 1.5 ? EYE[2] : uy < -18 ? EYE[1] : EYE[0];
        if (eye < 5) (out.l = EYE[0]), (out.k = 0.35);
        return;
      }
      // 눈 위의 성난 눈썹뼈
      if (Math.abs(uy + 25.5 - (ux - 30) * 0.32) < 2.2 && ux > 14 && ux < 44) return void (out.c = C[5]);
      if (Math.abs(uy + 22 - (ux - 30) * 0.32) < 1.6 && ux > 16 && ux < 42) return void (out.c = C[0]);
      if (Math.hypot(ux - 73, (uy + 8) * 1.4) < 2.6) return void (out.c = C[0]);
      // 입술: 밝은 비늘판
      const lip = 5 - Math.max(0, 20 - ux) * -0.42;
      if (uy > lip - 9 && ux > -26) return void (out.c = ((ux % 9) + 9) % 9 < 1.4 || uy > lip + 3 ? C[3] : C[5]);
      const f = (z) => z - Math.floor(z), s = f(ux / 11 + uy / 9), t = f(ux / 11 - uy / 9), seam = ux < 26 && (s < 0.17 || t < 0.17);
      const nx = (ux - 10) / 60, ny = (uy + 10) / 22, k = (nx * LX + ny * LY) * 0.9 - (seam ? 0.3 : 0) + (u > -3.4 && ny * LY > 0.25 ? 0.4 : 0);
      out.c = k > 0.72 ? C[5] : k > 0.36 ? C[4] : k > -0.05 ? C[3] : k > -0.5 ? C[2] : C[1];
      return;
    }
    if (open > 0.05) {
      const fang = Math.min(away(FANG, ux, uy), 99), far = away(FANG_FAR, ux, uy);
      if (fang < 0) return void (out.c = ux + uy * 0.3 > 67 ? BONE[1] : BONE[2]);
      if (fang < edge) return void (out.c = C[0]);
      if (far < 0) return void (out.c = BONE[1]);
      if (far < edge) return void (out.c = C[0]);
    }
    // 아래턱
    const l = away(LOWER, lx, ly);
    if (l < 0) {
      out.c = ly < 12.5 + (lx > 40 ? -2 : 0) && lx > 0 ? MOUTH[2] : ((lx % 9) + 9) % 9 < 1.4 ? C[2] : ly > 21 - Math.max(0, lx - 20) * 0.14 ? C[3] : C[4];
      return;
    }
    if (open > 0.05) for (const tooth of TEETH) if (away(tooth, lx, ly) < 0.3) return void (out.c = BONE[1]);
    if (u < edge || l < edge) return void (out.c = C[0]);
    // 벌어진 입속
    if (open > 0.05 && qx > HINGE[0] - 4 && qx < 52) {
      const at = Math.atan2(qy - HINGE[1], qx - HINGE[0]), deep = Math.hypot(qx - HINGE[0], qy - HINGE[1]);
      if (at > up - 0.05 && at < down + 0.05 && deep < 46) {
        out.c = deep > 43 ? C[0] : deep < 24 ? MOUTH[0] : MOUTH[1];
        return;
      }
    }
    // 날름거리는 혀
    if (tongue > 0) {
      const m = qx - 60, tip = 34 * tongue;
      if (m > 0 && m < tip + 8) {
        const wave = Math.sin(m * 0.16 + seed) * 2.4 + 8, fork = m > tip * 0.62 ? (m - tip * 0.62) * 0.42 : 0;
        if (Math.abs(Math.abs(qy - wave) - fork) < 1.5) return void (out.c = MOUTH[2]);
      }
    }
  });
}

/** 튀고 흘러내리는 독 방울. 땅에 닿으면 잠깐 고였다가 마른다. */
export class Venom {
  constructor(rng, C, floor = FOOT) {
    this.R = rng;
    this.C = C;
    this.floor = floor;
    this.list = [];
  }
  add(x, y, vx, vy, life, { size = 0, g = 520, delay = 0 } = {}) {
    this.list.push({ x, y, vx, vy, life, max: life, size: size || this.R.range(1.2, 3.4), g, delay, wet: 0 });
  }
  burst(x, y, count, speed, life, { up = 60, delay = 0, spread = 1 } = {}) {
    for (let i = 0; i < count; i++) {
      const a = this.R.range(0, TAU), v = speed * this.R.range(0.3, 1.25), from = this.R.range(4, 26);
      this.add(x + Math.cos(a) * from, y + Math.sin(a) * from, Math.cos(a) * v * spread, Math.sin(a) * v - up, life * this.R.range(0.5, 1), { delay: delay + this.R.range(0, 0.05) });
    }
  }
  update(dt) {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const a = this.list[i];
      if ((a.delay -= dt) > 0) continue;
      if ((a.life -= dt) <= 0) {
        this.list.splice(i, 1);
        continue;
      }
      if (a.wet) continue;
      a.vy += a.g * dt;
      a.x += a.vx * dt;
      a.y += a.vy * dt;
      if (a.y > this.floor + rand(Math.round(a.size * 97)) * 10) a.wet = 1;
    }
  }
  draw(p) {
    const C = this.C;
    for (const a of this.list) {
      if (a.delay > 0) continue;
      const k = a.life / a.max, r = a.size * (k < 0.3 ? 0.6 : 1);
      if (a.wet) {
        p.ellipse(a.x, a.y, r * 1.8 + 1, r * 0.8 + 0.6, C[3]);
        p.ellipse(a.x, a.y, r * 1.4, Math.max(0.5, r * 0.5), C[5]);
        continue;
      }
      // 빠르면 길게 늘어난다.
      const v = Math.hypot(a.vx, a.vy) || 1, L = Math.min(9, v * 0.022) + r;
      p.beam(a.x - (a.vx / v) * L, a.y - (a.vy / v) * L, a.x, a.y, r * 2 + 2, C[1]);
      p.beam(a.x - (a.vx / v) * L, a.y - (a.vy / v) * L, a.x, a.y, r * 2, C[4]);
      p.circle(a.x, a.y, r, C[5]);
      if (r > 1.6) p.px(a.x - 1, a.y - 1, C[7]);
    }
  }
}

/** 이빨이 맞물린 순간: 뾰족한 빛살이 사방으로 튄다. age 0~1. */
export function clash(p, C, { x, y, r, age, seed = 0, spikes = 9 }) {
  if (age <= 0 || age >= 1) return;
  for (let i = 0; i < spikes; i++) {
    const a = (i / spikes) * TAU + rand(seed, i) * 0.5, far = r * (0.6 + 0.5 * rand(seed + 1, i)), from = far * age * 0.85, to = far * Math.min(1, 0.35 + age), w = (1 - age) * r * 0.1 + 0.8;
    const c = Math.cos(a), s = Math.sin(a), mid = from + (to - from) * 0.35;
    const spike = (k) => [[x + c * (from - k), y + s * (from - k)], [x + c * mid - s * (w + k), y + s * mid + c * (w + k)], [x + c * (to + k), y + s * (to + k)], [x + c * mid + s * (w + k), y + s * mid - c * (w + k)]];
    p.poly(spike(1.6), C[3]);
    p.poly(spike(0), age < 0.45 ? C[7] : C[6]);
  }
  p.glow(x, y, r * 1.1, C[5], 0.5 * (1 - age));
}

/** 독구름: 뭉게뭉게 번졌다가 옅어진다. age 0~1. */
export function miasma(p, C, { x, y, r, age, seed = 0, squash = 0.72 }) {
  if (age <= 0 || age >= 1) return;
  const R = r * 1.35, wide = 0.45 + 0.55 * Math.sqrt(age);
  p.shade(x - R, y - R * squash, x + R, y + R * squash, (px, py, out) => {
    const dx = (px - x) / wide, dy = (py - y) / squash / wide, n = tileFbm(dx / 17 + seed * 5.1, dy / 15 + age * 1.6, 0, 0, seed, 3), k = 1 - Math.hypot(dx, dy) / r + 0.6 * n - age * age * 0.9;
    if (k < 0) return;
    const lit = (-dx * 0.5 - dy * 0.86) / r + n * 0.8;
    out.c = k < 0.06 ? C[2] : lit > 0.72 ? C[6] : lit > 0.3 ? C[5] : lit > -0.15 ? C[4] : C[3];
    out.a = (k < 0.16 ? 0.5 : 0.82) - age * 0.55;
  });
}

/** 독거품: 흔들리며 떠오르다 터진다. age 0~1. */
export function bubble(p, C, { x, y, r, age, seed = 0 }) {
  if (age <= 0 || age >= 1) return;
  const bx = x + Math.sin(age * 9 + seed) * 4, by = y - age * 46;
  if (age > 0.88) {
    for (let i = 0; i < 5; i++) p.px(bx + Math.cos((i / 5) * TAU) * (r + 2), by + Math.sin((i / 5) * TAU) * (r + 2), C[6]);
    return;
  }
  p.circle(bx, by, r + 1, C[1]);
  p.circle(bx, by, r, C[4]);
  if (r > 2) p.circle(bx, by, r - 1.4, C[3]);
  p.px(bx - r * 0.4, by - r * 0.5, C[7]);
}
