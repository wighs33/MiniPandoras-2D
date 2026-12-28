// 차원참: 한 줄로 공간이 갈라졌다가 벌어져 별 뜬 하늘이 드러나고, 양 끝부터 탁 닫히며 공간 조각이 유리처럼 깨져 나간다.
// 원점은 베인 적의 가슴이고 왼쪽 위에서 오른쪽 아래로 벤다(왼쪽을 볼 때는 게임이 뒤집는다).
import { Lights, P, Particles, Rng, WHITE, clamp, ease, flare, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, Shards, colors, crack, jagged, rift, riftLight, seam } from "./void-lib.js";

const DEG = Math.PI / 180;

export const meta = {
  name: "Void cut",
  desc: "Space splits along one stroke, gapes on a starry void and snaps shut, bursting into glass shards of space.",
  tags: ["melee", "slash", "rift", "arcane", "one-shot"],
  size: [272, 224],
  origin: [136, 112],
  duration: 0.8,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, half: 98, width: 17, slope: 40, bend: -9, shards: 26, cracks: 7, seed: 4 },
};

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), A = o.slope * DEG, ca = Math.cos(A), sa = Math.sin(A), H = o.half, scale = H / 98;
  const shards = new Shards(R, C), lights = new Lights(), ps = new Particles({ rng: R, sparks: [C[6], C[5], C[4], C[2]] });
  const on = (u, v = 0) => [u * ca - v * sa, u * sa + v * ca];
  const cracks = Array.from({ length: o.cracks }, (_, i) => {
    const u = ((i + 0.5) / o.cracks) * 1.5 * H - 0.75 * H, side = i % 2 ? 1 : -1, [x, y] = on(u, side * 4);
    return { line: jagged(R, x, y, A + side * R.range(0.7, 1.5), R.range(26, 46) * scale), at: 0.02 + R.range(0, 0.05) };
  });
  lights.add(0, 0, 90 * scale, C[3], 0.9, 0.16);
  let t = 0, burst = false, shut = false;
  return {
    update(dt) {
      t += dt;
      if (!burst && t > 0.05) {
        burst = true;
        for (let i = 0; i < o.shards; i++) {
          const u = R.range(-0.8, 0.8) * H, side = R.sign(), [x, y] = on(u, side * o.width * 0.6), sp = R.range(90, 300) * scale, a = A + side * (Math.PI / 2 + R.range(-0.6, 0.6));
          shards.add(x, y, Math.cos(a) * sp, Math.sin(a) * sp, R.range(3, 9.5) * (0.5 + scale / 2), R.range(0.3, 0.68), { delay: R.range(0, 0.05) });
        }
        for (let i = 0; i < o.shards * 0.8; i++) {
          const [x, y] = on(R.range(-1, 1) * H), a = A + (R.chance(0.5) ? 0 : Math.PI) + R.range(-0.35, 0.35), sp = R.range(120, 420) * scale;
          ps.spawn(P.MOTE, x, y, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.12, 0.34), R.chance(0.5) ? C[5] : C[4], 1.2);
        }
      }
      if (!shut && t > 0.27) {
        shut = true;
        lights.add(0, 0, 80 * scale, C[3], 0.7, 0.2);
        for (let i = 0; i < o.shards * 0.6; i++) {
          const [x, y] = on(R.range(-0.9, 0.9) * H);
          ps.spawn(P.STAR, x, y, R.range(-26, 26), R.range(-30, 14), R.range(0.18, 0.44), R.chance(0.4) ? C[5] : C[4], R.chance(0.25) ? R.range(3, 5) : 0.8, R.range(0, 0.1));
        }
      }
      shards.update(dt);
      ps.update(dt);
      lights.update(dt);
    },
    draw(p) {
      const open = t < 0.12 ? ease.outBack(seg(t, 0, 0.1), 2) : 1 - ease.inCubic(seg(t, 0.17, 0.27));
      const length = H * (t < 0.17 ? 1 : 1 - 0.35 * ease.inQuad(seg(t, 0.17, 0.27)));
      for (const c of cracks) if (t >= c.at) crack(p, C, c.line, seg(t, c.at, c.at + 0.07), seg(t, 0.16, 0.42), c.line.length * 7);
      // 갈라진 두 쪽이 서로 어긋나 미끄러진 자국
      if (t > 0.02 && t < 0.3)
        for (const side of [-1, 1]) {
          const v = side * (o.width + 6 * scale), slide = side * 18 * scale * ease.outCubic(seg(t, 0.02, 0.2)), [x0, y0] = on(-0.62 * H + slide, v), [x1, y1] = on(0.62 * H + slide, v);
          seam(p, C, x0, y0, x1, y1, seg(t, 0.06, 0.3) * 0.9 + 0.1, side + 9);
        }
      if (t < 0.03) {
        // 첫 장: 흰 선 한 줄
        const [x0, y0] = on(-H * 1.12), [x1, y1] = on(H * 1.12);
        p.beam(x0, y0, x1, y1, 3 + 3 * scale, (u, v) => (v < 0.55 ? WHITE : C[5]));
        flare(p, 0, 0, 34 * scale, 1, [C[3], C[4], C[5], C[6]]);
        p.glowLine(x0, y0, x1, y1, 26 * scale, C[3], 0.9);
      } else if (t < 0.27) {
        rift(p, C, { angle: A, L: length, W: o.width * open, bend: o.bend * scale * clamp(open), jag: 0.16, t, seed: o.seed, power: 1.1, skew: 0.35, heat: t < 0.08 ? 1.7 : 1, step: 9 });
        riftLight(p, C, { angle: A, L: length, W: o.width * open, bend: o.bend * scale * clamp(open), power: 1.1, skew: 0.35, r: 9 + 8 * scale, k: 0.14 * clamp(open) });
      } else {
        const [x0, y0] = on(-H * 0.92, o.bend * 0.1), [x1, y1] = on(H * 0.92, o.bend * 0.1);
        seam(p, C, x0, y0, x1, y1, seg(t, 0.27, 0.56), 2);
      }
      shards.draw(p, t);
      ps.draw(p);
      lights.draw(p);
    },
  };
}
