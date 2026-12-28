// 차원 판도라 스킬(위상전이·공간도약·차원참·차원이동)이 함께 쓰는 그리기 재료: 별이 뜬 틈과 공간 파편.
// 점 하나가 1.6cm(한 칸에 64점)인 그림이라 길이는 모두 64점 기준이다. 게임에서 늘려 그리지 않고, 크기가 다르면 options로 따로 굽는다.
import { WHITE, TAU, clamp, fbm, fit, hash, noise } from "../../../ThirdParty/pixelfx/src/core/index.js";

// 밤하늘 → 판도라 색(#7d6cff) → 흰빛
export const PALETTE = ["#0a0720", "#1c1450", "#3a2aa0", "#7d6cff", "#a99cff", "#ddd6ff", "#ffffff"];
export const colors = (o) => fit(o.palette ?? PALETTE, 7);

/** 틈 너머의 하늘: 어두운 바탕에 옅은 성운 띠와 반짝이는 별. x, y는 효과 좌표라 틈이 움직여도 하늘은 멈춰 있다. */
export function sky(C, x, y, t, seed = 0) {
  const X = Math.floor(x), Y = Math.floor(y), cell = 8;
  const cx = Math.floor(X / cell), cy = Math.floor(Y / cell), h = hash(cx, cy, seed);
  const sx = cx * cell + 1 + (h % 6), sy = cy * cell + 1 + ((h >>> 4) % 6), dx = Math.abs(X - sx), dy = Math.abs(Y - sy);
  const twinkle = Math.sin(t * (9 + (h % 7)) + (h % 31));
  // 여덟 별 가운데 하나는 십자로 빛난다.
  if (dx + dy === 0 && (h >>> 9) % 10 < 7) return twinkle > -0.2 ? C[6] : C[4];
  if (dx + dy === 1 && (h >>> 9) % 10 === 0 && twinkle > 0) return C[4];
  const n = fbm(x * 0.05 + y * 0.03, y * 0.035 - t * 0.7, seed + 5, 3);
  return n > 0.4 ? C[2] : n > 0.16 ? C[1] : C[0];
}

/**
 * 공간이 갈라진 틈. (x, y)를 가운데로 angle 방향으로 길이 2*L, 가운데 너비 2*W인 잎사귀 모양이고 가장자리가 들쭉날쭉하다.
 * jag는 찢긴 정도(0이면 칼로 벤 듯 매끈하다), bend는 활처럼 휜 정도(px), heat는 흰 테의 굵기다.
 */
export function rift(p, C, { x = 0, y = 0, angle = 0, L, W, jag = 0, bend = 0, heat = 1, t = 0, seed = 0, power = 0.8, step = 5, skew = 0 }) {
  if (L < 2 || W < 0.3) return;
  const ca = Math.cos(angle), sa = Math.sin(angle), R = L + 4, wide = W * (1 + jag) + Math.abs(bend) + 4;
  const bx = Math.abs(ca) * R + Math.abs(sa) * wide, by = Math.abs(sa) * R + Math.abs(ca) * wide;
  // 찢긴 이빨은 한 순간에 12번 꼴로 바뀌어 틈이 살아 떨린다.
  const beat = Math.floor(t * 12);
  const zigzag = (u, size, side) => {
    const k = u / size, i = Math.floor(k), a = (hash(i, side, seed) % 100) / 100, b = (hash(i + 1, side, seed) % 100) / 100;
    return a + (b - a) * (k - i);
  };
  // 큰 물결에 잔 이빨을 얹는다.
  const tooth = (u, side) => zigzag(u, step * 2.6, side) * 0.55 + zigzag(u, step, side + 5) * 0.33 + ((hash(Math.floor(u / step), side, seed, beat) % 100) / 100) * 0.12;
  p.shade(x - bx, y - by, x + bx, y + by, (px, py, out) => {
    const dx = px - x, dy = py - y, u = dx * ca + dy * sa, s = u / L;
    if (s <= -1 || s >= 1) return;
    const round = lens(s, skew), v = -dx * sa + dy * ca - bend * round, base = W * Math.pow(round, power);
    const over = base * (1 - jag * tooth(u + 300, 1)), under = base * (1 - jag * tooth(u + 300, 2));
    const d = Math.min(v + over, under - v);
    if (d < -1.4) return;
    // 짙은 테두리: 밝은 땅에서도 틈이 떠 보인다.
    if (d < 0) {
      if (base > 1.2) out.c = C[1];
      return;
    }
    const thin = clamp(base / 9, 0.35, 1);
    // 흰 테 → 판도라 색 → 짙은 안벽 → 한 줄 더 들어간 안턱 → 하늘. 안턱이 틈의 두께로 보인다.
    if (d < 1.1 * heat * thin + 0.3) out.c = WHITE;
    else if (d < 2.2 * heat * thin + 0.2) out.c = C[5];
    else if (d < 3.6 * heat * thin) out.c = C[3];
    else if (d < 6.5 * thin) out.c = C[2];
    else if (d < 9.5 * thin) out.c = C[1];
    else if (base > 16 && d < 10.6) out.c = C[2];
    else out.c = sky(C, px, py, t, seed);
  });
}

/** 틈의 두 가장자리에서 번지는 빛. 가운데까지 비추면 틈 속 하늘이 뿌예지므로 가장자리에만 놓는다. */
export function riftLight(p, C, { x = 0, y = 0, angle = 0, L, W, r, k, power = 0.8, skew = 0, bend = 0 }) {
  const ca = Math.cos(angle), sa = Math.sin(angle), n = Math.ceil(L / 6);
  for (let i = -n; i <= n; i++) {
    const s = i / (n + 0.5), round = lens(s, skew), v = W * Math.pow(round, power);
    for (const side of [-1, 1]) {
      const w = bend * round + side * (v + 1), u = s * L;
      p.glow(x + u * ca - w * sa, y + u * sa + w * ca, r, C[3], k);
    }
  }
}

/** 잎사귀 모양의 두께(0~1). skew만큼 가장 두꺼운 곳이 앞쪽(+)으로 옮겨 간다. */
const lens = (s, skew) => {
  const q = s < skew ? (s - skew) / (1 + skew) : (s - skew) / (1 - skew);
  return 1 - q * q;
};

/** 유리처럼 깨져 나온 공간 조각. 돌면서 얇아졌다 넓어지고, 정면을 볼 때 한 번 번쩍인다. 안에는 틈 너머의 하늘이 비친다. */
export class Shards {
  constructor(rng, C) {
    this.R = rng;
    this.C = C;
    this.list = [];
  }
  add(x, y, vx, vy, size, life, { delay = 0, g = 60, drag = 3.2 } = {}) {
    const R = this.R, n = R.chance(0.6) ? 3 : 4, a0 = R.range(0, TAU), points = [];
    for (let i = 0; i < n; i++) {
      const a = a0 + ((i + R.range(-0.28, 0.28)) / n) * TAU, r = size * R.range(0.6, 1.15);
      points.push([Math.cos(a) * r, Math.sin(a) * r]);
    }
    this.list.push({ x, y, vx, vy, points, life, max: life, delay, g, drag, a: R.range(0, TAU), va: R.range(-5, 5), tumble: R.range(0, TAU), vt: R.range(5, 13), seed: R.int(0, 999) });
  }
  update(dt) {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const s = this.list[i];
      if (s.delay > 0) {
        s.delay -= dt;
        continue;
      }
      if ((s.life -= dt) <= 0) {
        this.list.splice(i, 1);
        continue;
      }
      s.vx -= s.vx * s.drag * dt;
      s.vy += s.g * dt - s.vy * s.drag * dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      s.a += s.va * dt;
      s.tumble += s.vt * dt;
    }
  }
  draw(p, t) {
    const C = this.C;
    for (const s of this.list) {
      if (s.delay > 0) continue;
      const k = s.life / s.max, size = k < 0.4 ? k / 0.4 : 1, turn = Math.cos(s.tumble), ca = Math.cos(s.a), sa = Math.sin(s.a);
      const at = s.points.map(([x, y]) => [s.x + (x * turn * ca - y * sa) * size, s.y + (x * turn * sa + y * ca) * size]);
      const shine = turn > 0.93, dim = k < 0.3 ? 2 : k < 0.55 ? 1 : 0;
      if (Math.abs(turn) > 0.22) p.poly(at, shine ? () => C[5 - dim] : (x, y) => (turn < 0 ? C[2] : sky(C, x, y, t, s.seed)));
      for (let i = 0; i < at.length; i++) {
        const [x0, y0] = at[i], [x1, y1] = at[(i + 1) % at.length];
        // 왼쪽 위를 보는 변이 빛을 받는다.
        const lit = (x0 + x1) / 2 + (y0 + y1) / 2 < s.x + s.y;
        p.line(x0, y0, x1, y1, lit ? C[6 - dim] : C[3 - (dim > 1 ? 1 : 0)]);
      }
      p.glow(s.x, s.y, 9, C[3], (shine ? 0.5 : 0.22) * k);
    }
  }
}

/** 점선으로 토막 나며 사라지는 가는 줄. age 0이면 온전하고 1이면 없다. */
export function seam(p, C, x0, y0, x1, y1, age, seed = 0) {
  const n = Math.hypot(x1 - x0, y1 - y0);
  p.line(x0, y0, x1, y1, (u) => {
    const cut = (hash(Math.floor((u * n) / 7), seed) % 100) / 100;
    if (cut < age * 1.15) return 0;
    return age < 0.25 ? WHITE : age < 0.5 ? C[5] : age < 0.75 ? C[4] : C[3];
  });
}

/** 틈에서 뻗은 금: 꺾인 선 하나. grow 0~1만큼 자라고 age 0~1로 토막 나 사라진다. */
export function crack(p, C, line, grow, age, seed) {
  const n = (line.length - 1) * grow;
  for (let i = 0; i < n; i++) {
    const f = Math.min(1, n - i), [x0, y0] = line[i], [x1, y1] = line[i + 1];
    seam(p, C, x0, y0, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, clamp(age + i * 0.12), seed + i);
  }
}

/** (x, y)에서 angle 쪽으로 length만큼 꺾이며 나아가는 선의 점들. */
export function jagged(R, x, y, angle, length, bends = 4) {
  const line = [[x, y]];
  for (let i = 0; i < bends; i++) {
    const a = angle + R.range(-0.7, 0.7), d = (length / bends) * R.range(0.7, 1.3);
    x += Math.cos(a) * d;
    y += Math.sin(a) * d;
    line.push([x, y]);
  }
  return line;
}

/** 화면에서 발이 놓이는 줄. 게임이 효과를 몸보다 앞으로 내어 그려서 발은 원점보다 조금 위에 보이고, 몸 뒤 층은 이 줄 아래가 땅에 묻힌다. */
export const FOOT = -8;

/** 바닥에 누운 고리(원근 0.36). half가 "far"면 먼 쪽, "near"면 가까운 쪽 절반만 그린다. */
export function hoop(p, C, x, y, r, thick, half, dim = 0, seed = 0, t = 0) {
  if (r < 2) return;
  const sy = 0.36, n = Math.ceil(r * TAU * 1.3);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU, s = Math.sin(a);
    if (half === "far" ? s >= 0 : half === "near" ? s < 0 : false) continue;
    const wave = noise(a * 3 + t * 14, seed), w = thick * (0.75 + 0.5 * wave);
    for (let d = 0; d < w; d += 0.5) {
      const c = d < 1 ? (dim ? C[4] : WHITE) : d < w * 0.55 ? C[5 - dim] : C[3 - (dim ? 1 : 0)];
      p.px(x + Math.cos(a) * r, y + s * r * sy - d, c);
    }
    if (i % 5 === 0) p.glow(x + Math.cos(a) * r, y + s * r * sy, 8, C[3], dim ? 0.12 : 0.24);
  }
}
