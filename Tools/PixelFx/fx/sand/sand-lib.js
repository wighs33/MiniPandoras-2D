// 모래 판도라 스킬(사박·모래 늪·열풍·라의 심판)이 함께 쓰는 그리기 재료. 모양 언어는 「수평으로 흐르는 입자」다: 층이 가로로 흐르고 알갱이가 떨어진다.
// 점 하나가 1.6cm(한 칸에 64점)인 그림이라 길이는 모두 64점 기준이다. 게임에서 늘려 그리지 않는다.
import { clamp, fit, hash, noise2, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";

// 테두리 → 젖은 모래 → 마른 모래 → 햇빛 받은 모래 → 흰 알갱이
export const PALETTE = ["#2c1a0a", "#5e3f1a", "#8f6428", "#bf8f3f", "#e3bb62", "#f7dd93", "#fff4cf", "#ffffff"];
export const colors = (o) => fit(o.palette ?? PALETTE, 8);

/** 화면에서 발이 놓이는 줄(dimension/void-lib.js의 FOOT와 같은 까닭). */
export const FOOT = -8;

const LIGHT = [-0.5, -0.86];

/** 밝기(-1 어두움 ~ 1 밝음)를 모래색으로 바꾼다. 알갱이가 드문드문 튄다. */
export function sandTone(C, lit, px, py, seed = 0) {
  const grain = hash(Math.round(px), Math.round(py), seed);
  const v = lit + (grain < 0.05 ? 0.45 : grain > 0.95 ? -0.4 : 0);
  return v > 0.95 ? C[6] : v > 0.5 ? C[5] : v > 0.12 ? C[4] : v > -0.28 ? C[3] : v > -0.62 ? C[2] : C[1];
}

/**
 * 모래로 빚은 덩이: 점마다 굵기가 있는 꺾은선을 한 덩어리로 칠한다. points는 [x, y, 반지름] 목록이다.
 * flow는 겉을 흐르는 층이 내려간 만큼, melt는 무너진 정도(0~1), floor는 땅의 높이(그 아래는 묻힌다)다.
 */
export function mound(p, C, points, { flow = 0, melt = 0, seed = 0, floor = Infinity, rough = 2.4 } = {}) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y, r] of points) {
    x0 = Math.min(x0, x - r - 4);
    y0 = Math.min(y0, y - r - 4);
    x1 = Math.max(x1, x + r + 4);
    y1 = Math.max(y1, y + r + 4);
  }
  p.shade(x0, y0, x1, Math.min(y1, floor), (px, py, out) => {
    if (py > floor) return;
    let best = Infinity, nx = 0, ny = 0;
    for (let i = 1; i < points.length; i++) {
      const [ax, ay, ar] = points[i - 1], [bx, by, br] = points[i], dx = bx - ax, dy = by - ay;
      const u = clamp(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)), qx = px - ax - dx * u, qy = py - ay - dy * u;
      const r = ar + (br - ar) * u, d = Math.hypot(qx, qy) - r;
      if (d < best) {
        best = d;
        nx = qx / Math.max(r, 1);
        ny = qy / Math.max(r, 1);
      }
    }
    const n = tileFbm(px / 16 + seed * 3.7, (py - flow) / 6, 0, 0, seed, 3);
    if (best + n * rough > 0.8) return;
    if (melt > 0 && noise2(px * 0.2, py * 0.2, seed + 3) * 0.5 + 0.5 + (py - y0) / (y1 - y0) * 0.5 - melt * 1.6 < 0) return;
    if (best + n * rough > -0.6) {
      out.c = C[0];
      return;
    }
    out.c = sandTone(C, (nx * LIGHT[0] + ny * LIGHT[1]) * 0.95 + n * 0.5 + 0.1, px, py, seed);
  });
}

/** 튀어 오르고 떨어지는 모래 알갱이. 땅(floor)에 닿으면 멎었다가 사라진다. */
export class Grains {
  constructor(rng, C, floor = 0) {
    this.R = rng;
    this.C = C;
    this.floor = floor;
    this.list = [];
  }
  add(x, y, vx, vy, life, { size = 0, g = 420, drag = 0.8, delay = 0, tone = 0 } = {}) {
    this.list.push({ x, y, vx, vy, life, max: life, size: size || (this.R.chance(0.25) ? 3 : this.R.chance(0.5) ? 2 : 1), g, drag, delay, tone: tone || 3 + Math.floor(this.R.range(0, 3.6)) });
  }
  update(dt) {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const a = this.list[i];
      if ((a.delay -= dt) > 0) continue;
      if ((a.life -= dt) <= 0) {
        this.list.splice(i, 1);
        continue;
      }
      a.vx -= a.vx * a.drag * dt;
      a.vy += a.g * dt - a.vy * a.drag * dt;
      a.x += a.vx * dt;
      a.y += a.vy * dt;
      if (a.y > this.floor) {
        a.y = this.floor;
        a.vx = a.vy = 0;
        a.g = 0;
      }
    }
  }
  draw(p) {
    for (const a of this.list) {
      if (a.delay > 0) continue;
      const s = a.life / a.max < 0.25 ? 1 : a.size;
      if (s > 1) p.rect(Math.round(a.x), Math.round(a.y) + 1, s, s - 1, this.C[1]);
      p.rect(Math.round(a.x), Math.round(a.y), s, Math.max(1, s - 1), this.C[Math.min(6, a.tone)]);
    }
  }
}

/** 부풀어 오르다 흩어지는 모래 먼지. age 0~1. */
export function dust(p, C, { x, y, r, age, seed = 0, squash = 0.7 }) {
  if (age >= 1 || age <= 0) return;
  const R = r * 1.3;
  p.shade(x - R, y - R * squash, x + R, y + R * squash, (px, py, out) => {
    const dx = px - x, dy = (py - y) / squash, d = Math.hypot(dx, dy) / r, n = tileFbm(dx / 14 + seed * 5.1, dy / 11 + age * 2, 0, 0, seed, 3);
    const k = 1 - d + 0.55 * n - age * age * 1.1;
    if (k < 0) return;
    out.c = sandTone(C, (-dx * 0.5 - dy * 0.86) / r + n * 0.4 + 0.15, px, py, seed);
    out.a = k < 0.2 ? 0.55 : 0.9 - age * 0.6;
  });
}
