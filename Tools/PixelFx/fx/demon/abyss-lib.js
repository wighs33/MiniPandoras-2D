// 악마 판도라 스킬(검은 손·가시 덫·가시 숲·검은 날개)이 함께 쓰는 그리기 재료: 검은 불길, 뼈마디, 재로 타 없어지기.
// 색은 필드의 악마 날개(wings-field.js)와 같다. 몸은 검보랏빛이고 가장자리만 불붙은 듯 밝다.
// 점 하나가 1.6cm(한 칸에 64점)인 그림이라 길이는 모두 64점 기준이다. 게임에서 늘려 그리지 않고, 크기가 다르면 options로 따로 굽는다.
import { TAU, clamp, fit, hash, noise2, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";

// 테두리 → 검은 몸 → 보랏빛 살 → 불붙은 가장자리 → 흰빛
export const PALETTE = ["#07030c", "#190a28", "#311248", "#5a1c78", "#a82c88", "#ee3a6c", "#ffb09a", "#fff0e4"];
export const colors = (o) => fit(o.palette ?? PALETTE, 8);

/** 화면에서 발이 놓이는 줄(dimension/void-lib.js의 FOOT와 같은 까닭). */
export const FOOT = -8;

const LIGHT = [-0.5, -0.86];

/**
 * 뼈마디 하나: 점마다 굵기가 있는 꺾은선을 한 덩어리로 칠한다. points는 [x, y, 반지름] 목록이다.
 * claw는 끝에서 발톱이 되는 몫(0~1), burn은 타 없어진 정도(0~1), floor는 땅의 높이(그 아래는 묻힌다)다.
 */
export function limb(p, C, points, { claw = 0, burn = 0, seed = 0, rim = 1.7, tone = 0, floor = Infinity } = {}) {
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
    let best = Infinity, nx = 0, ny = 0, along = 0;
    for (let i = 1; i < points.length; i++) {
      const [ax, ay, ar] = points[i - 1], [bx, by, br] = points[i], dx = bx - ax, dy = by - ay;
      const u = clamp(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)), qx = px - ax - dx * u, qy = py - ay - dy * u;
      const r = ar + (br - ar) * u, far = Math.hypot(qx, qy), d = far - r;
      if (d < best) {
        best = d;
        nx = qx / Math.max(r, 1);
        ny = qy / Math.max(r, 1);
        along = (lengths[i - 1] + (lengths[i] - lengths[i - 1]) * u) / total;
      }
    }
    if (best > 1.2) return;
    if (burn > 0) {
      const ash = noise2(px * 0.22, py * 0.22, seed + 3) * 0.5 + 0.5 + (along - 0.5) * 0.5 - burn * 1.7;
      if (ash < 0) return;
      if (ash < 0.09) {
        out.c = ash < 0.04 ? C[4] : C[6];
        return;
      }
    }
    if (best > 0) {
      out.c = C[0];
      return;
    }
    const lit = nx * LIGHT[0] + ny * LIGHT[1] + tone;
    if (claw > 0 && along > 1 - claw) {
      const k = (along - 1 + claw) / claw;
      out.c = lit > 0.25 ? (k > 0.45 ? C[7] : C[6]) : k > 0.6 ? C[6] : k > 0.2 ? C[5] : C[4];
      return;
    }
    if (best > -rim && lit > 0.35) out.c = lit > 0.7 ? C[5] : C[4];
    else out.c = lit > 0.3 ? C[3] : lit > -0.3 ? C[2] : C[1];
  });
}

/** 두 조절점을 지나는 곡선을 굵기까지 함께 토막 낸다. */
export function curve(from, middle, to, r0, r1, steps = 10, power = 1) {
  const points = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps, u = 1 - t;
    points.push([u * u * from[0] + 2 * u * t * middle[0] + t * t * to[0], u * u * from[1] + 2 * u * t * middle[1] + t * t * to[1], r0 + (r1 - r0) * Math.pow(t, power)]);
  }
  return points;
}

/** 검은 불길 한 자락. (x, y)가 밑동이고 위로 h만큼 솟는다. phase 0과 1이 같은 모습이라 되풀이한다. */
export function flame(p, C, { x = 0, y = 0, w, h, phase = 0, seed = 0, lean = 0, rough = 0.62, fade = 0 }) {
  const cells = 4;
  p.shade(x - w * 0.8 - Math.abs(lean), y - h - 4, x + w * 0.8 + Math.abs(lean), y, (px, py, out) => {
    const v = (y - py) / h;
    if (v > 1.05) return;
    // 밑동은 둥글다. 반듯하게 자르면 땅에 세운 판처럼 보인다.
    const side = (px - x) / (w * 0.5);
    if (y - py < side * side * w * 0.16) return;
    const sway = Math.sin(TAU * (phase + v * 0.75) + seed) * w * 0.13 * v + lean * v * v;
    const half = (w / 2) * Math.pow(Math.max(0, 1 - v), 0.72) * Math.min(1, 0.62 + v * 3);
    if (half < 0.4) return;
    const n = tileFbm(px / 10 + seed * 7.3, py / 13 + phase * cells, 0, cells, seed, 3);
    const k = 1 - Math.abs(px - x - sway) / half + rough * n * (0.3 + v * 1.1) - v * 0.12 - fade;
    if (k < 0) return;
    const thin = clamp(half / 12, 0.45, 1.2);
    out.c = k < 0.09 / thin ? C[0] : k < 0.19 / thin ? C[5] : k < 0.27 / thin ? (n > 0.25 ? C[6] : C[4]) : k < 0.44 / thin ? C[3] : k < 0.66 ? C[2] : C[1];
  });
}

/** 땅이 갈라진 금. line은 꺾인 점들이고 grow 0~1만큼 자란다. width는 밑동의 반너비다. 속은 달아 있고 둘레는 검다. */
export function fissure(p, C, line, grow, heat = 1, width = 2.6) {
  const n = (line.length - 1) * grow, strokes = [];
  for (let i = 0; i < n; i++) {
    const f = Math.min(1, n - i), [x0, y0] = line[i], [x1, y1] = line[i + 1];
    strokes.push([x0, y0, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, Math.max(0.5, width * (1 - i / line.length) * (0.5 + 0.5 * grow))]);
  }
  for (const [a, b, c, d, w] of strokes) p.beam(a, b, c, d, w * 2 + 2.4, C[0]);
  for (const [a, b, c, d, w] of strokes) p.beam(a, b, c, d, w * 2, heat > 0.5 ? C[5] : C[4]);
  for (const [a, b, c, d, w] of strokes) if (w > 1) p.line(a, b, c, d, heat > 0.75 ? C[7] : C[6]);
}

/** 재와 불씨: 떠오르며 식는다. */
export class Ashes {
  constructor(rng, C) {
    this.R = rng;
    this.C = C;
    this.list = [];
  }
  add(x, y, vx, vy, life, { size = 1, g = -40, drag = 2.4, delay = 0 } = {}) {
    this.list.push({ x, y, vx, vy, life, max: life, size, g, drag, delay, seed: this.R.range(0, 9) });
  }
  update(dt) {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const a = this.list[i];
      if ((a.delay -= dt) > 0) continue;
      if ((a.life -= dt) <= 0) {
        this.list.splice(i, 1);
        continue;
      }
      a.vx += Math.sin(a.life * 14 + a.seed) * 60 * dt - a.vx * a.drag * dt;
      a.vy += a.g * dt - a.vy * a.drag * dt;
      a.x += a.vx * dt;
      a.y += a.vy * dt;
    }
  }
  draw(p) {
    const C = this.C;
    for (const a of this.list) {
      if (a.delay > 0) continue;
      const k = a.life / a.max, c = k > 0.7 ? C[7] : k > 0.45 ? C[6] : k > 0.22 ? C[5] : C[4], s = a.size * (k < 0.3 ? 0.6 : 1);
      if (s < 1.5) p.px(a.x, a.y, c);
      else p.rect(Math.round(a.x), Math.round(a.y), Math.round(s), Math.round(s), c);
      if (k > 0.3) p.glow(a.x, a.y, 5 + a.size * 2, C[5], 0.35 * k);
    }
  }
}

/** 흙덩이: 솟는 가시에 튕겨 나와 떨어진다. */
export class Clods {
  constructor(rng) {
    this.R = rng;
    this.list = [];
  }
  add(x, y, vx, vy, size, floor) {
    this.list.push({ x, y, vx, vy, size, floor, seed: this.R.int(0, 99), rest: 0 });
  }
  update(dt) {
    for (const c of this.list) {
      if (c.rest > 0) {
        c.rest += dt;
        continue;
      }
      c.vy += 620 * dt;
      c.x += c.vx * dt;
      c.y += c.vy * dt;
      if (c.y > c.floor && c.vy > 0) {
        c.y = c.floor;
        c.rest = dt;
      }
    }
    this.list = this.list.filter((c) => c.rest < 0.22);
  }
  draw(p, C) {
    for (const c of this.list) {
      const s = c.size;
      p.shade(c.x - s, c.y - s, c.x + s, c.y + s, (x, y, out) => {
        const d = Math.hypot(x - c.x, (y - c.y) * 1.25) - s * (0.7 + 0.3 * ((hash(Math.floor(Math.atan2(y - c.y, x - c.x) * 1.6), c.seed) % 100) / 100));
        if (d < 0) out.c = d > -1 ? C[0] : y < c.y - s * 0.2 ? C[3] : C[2];
      });
    }
  }
}
