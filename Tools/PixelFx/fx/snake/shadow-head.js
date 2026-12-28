// 땅을 기는 뱀 그림자의 머리. 고개를 조금 들고 혀를 날름거린다. view는 보이는 쪽(side는 오른쪽, front는 아래로, back은 위로 길 때)이다. 원점은 목이 땅에 닿는 곳.
import { TAU, clamp, fit } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors, serpent, spline, viper } from "./snake-lib.js";

const PERIOD = 0.5;
const EYE = fit(["#ff9a1f", "#ffe066"], 2), TONGUE = fit(["#b8425a"], 1);

export const meta = {
  name: "Shadow snake head",
  desc: "The raised head of a crawling shadow snake, seen from the side, the front or the back.",
  tags: ["snake", "head", "loop"],
  size: [136, 112],
  origin: [48, 88],
  duration: PERIOD,
  loop: true,
  fps: 12,
  bg: "ground",
  options: { palette: PALETTE, view: "side" },
};

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD, bob = Math.round(Math.sin(TAU * phase) * 2), flick = Math.max(0, Math.sin(TAU * phase));
      if (o.view === "side") {
        serpent(p, C, spline([[-20, -13, 18], [0, -14, 18], [14, -22, 17], [20, -36 + bob, 15]], 6), { floor: 2 });
        viper(p, C, { x: 22, y: -40 + bob, angle: 4, open: 0.5, size: 0.66, tongue: flick, seed: 1 });
        return;
      }
      const front = o.view === "front", y = -34 + bob;
      serpent(p, C, spline([[0, front ? -20 : -10, 18], [0, -24, 17], [0, y + 4, 16]], 6), { floor: 2 });
      // 위에서 본 세모난 머리: 볼이 넓고 주둥이가 좁다. 아래로 길 때는 주둥이가 아래, 위로 길 때는 위에 있다.
      const dir = front ? 1 : -1;
      if (front && flick > 0.2) for (const s of [-1, 1]) p.polyline([[0, y + 20], [0, y + 20 + 9 * flick], [s * 4 * flick, y + 20 + 16 * flick]], TONGUE[0]);
      p.shade(-34, y - 34, 34, y + 34, (px, py, out) => {
        const v = ((py - y) * dir + 22) / 46;
        if (v < -0.03 || v > 1.05) return;
        const half = v < 0.4 ? 17 + Math.sin(clamp(v / 0.4) * Math.PI * 0.5) * 9 : 26 - ((v - 0.4) / 0.6) ** 1.35 * 15, round = v > 0.86 ? Math.sqrt(Math.max(0, 1 - ((v - 0.86) / 0.17) ** 2)) : v < 0.2 ? Math.sqrt(Math.max(0, 1 - ((0.2 - v) / 0.22) ** 2)) : 1, d = Math.abs(px) - half * round;
        if (d > 1.2) return;
        if (d > 0 || v > 1.02 || v < 0) return void (out.c = C[0]);
        const u = px / half;
        const ex = Math.abs(px) - 15, ey = (py - y) * dir - 4 + ex * 0.4;
        if (front && Math.hypot(ex / 6, ey / 3.6) < 1) return void ((out.c = Math.abs(ex) < 1.2 ? C[0] : EYE[1]), (out.l = EYE[0]), (out.k = 0.4));
        if (front && Math.hypot(ex / 8, (ey + 1) / 5.4) < 1) return void (out.c = C[0]);
        if (front && Math.hypot(Math.abs(px) - 4, (py - y) - 17) < 1.7) return void (out.c = C[0]);
        // 정수리의 V 무늬
        const mark = Math.abs(v - 0.34 - Math.abs(u) * 0.34) < 0.05, f = (z) => z - Math.floor(z), seam = v < 0.55 && (f(px / 9 + py / 9) < 0.17 || f(px / 9 - py / 9) < 0.17), k = -u * 0.5 - ((py - y) / 24) * 0.8 - (mark ? 0.6 : 0) - (seam ? 0.3 : 0) + 0.05;
        out.c = k > 0.76 ? C[5] : k > 0.4 ? C[4] : k > -0.05 ? C[3] : k > -0.5 ? C[2] : C[1];
      });
    },
  };
}
