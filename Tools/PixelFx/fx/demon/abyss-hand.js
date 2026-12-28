// 검은 손의 손: 손등이 보이는 커다란 발톱 손. 손목에서 검은 불길이 뒤로 흐른다. 원점은 손바닥 가운데이고 오른쪽으로 뻗는다.
// grip이면 적의 몸을 앞에서 감아쥔 손이다. stub은 막 나오거나 다 끌어온 때 쓰는, 손목에서 끊긴 손이다(긴 팔은 소용돌이 뒤로 튀어나온다). 모두 되풀이한다.
import { TAU } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { PALETTE, colors, limb } from "./abyss-lib.js";
import { stream } from "./abyss-arm.js";

const PERIOD = 0.6, DEG = Math.PI / 180;

// 손가락마다 [뿌리 x, 뿌리 y, 뿌리 각도, 마디가 꺾이는 각도, 길이, 굵기]. 뒤에 가려지는 것부터 그린다.
const OPEN = [
  { x: 4, y: -15, a: -46, bend: [20, 34], length: 46, r: 6.4 },
  { x: 11, y: -6, a: -17, bend: [8, 22], length: 55, r: 7 },
  { x: 11, y: 5, a: 11, bend: [-4, 10], length: 53, r: 7 },
  { x: 4, y: 14, a: 40, bend: [-16, -14], length: 42, r: 6.2 },
];
const GRIP = [
  { x: 2, y: 15, a: 16, bend: [14, 58], length: 44, r: 6.4 },
  { x: 8, y: 6, a: 2, bend: [18, 66], length: 51, r: 7.2 },
  { x: 8, y: -5, a: -12, bend: [22, 68], length: 54, r: 7.4 },
  { x: 2, y: -15, a: -28, bend: [28, 66], length: 52, r: 6.8 },
];

export const meta = {
  name: "Abyss hand",
  desc: "A huge black claw reaching right, rimmed with embers; option grip closes it around something.",
  tags: ["demon", "hand", "loop"],
  size: [152, 124],
  origin: [78, 60],
  duration: PERIOD,
  loop: true,
  fps: 15,
  bg: "ground",
  options: { palette: PALETTE, grip: false, stub: false },
};

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD, wave = (i) => Math.sin(TAU * phase + i * 0.9);
      if (!o.stub) stream(p, C, { from: -76, to: -20, phase, flare: 1 });
      const finger = (f, i) => {
        const flex = o.grip ? 2 * wave(i) : 5 * wave(i);
        let a = (f.a + (o.grip ? flex * 0.4 : flex * 0.7)) * DEG, x = f.x, y = f.y;
        const points = [[x - Math.cos(a) * 8, y - Math.sin(a) * 8, f.r * 0.95]], cut = [0.42, 0.3, 0.28];
        cut.forEach((part, k) => {
          x += Math.cos(a) * f.length * part;
          y += Math.sin(a) * f.length * part;
          // 마디는 조금 불거지고 끝은 발톱으로 뾰족하다.
          points.push([x, y, k === 2 ? 0.4 : f.r * (k === 0 ? 0.92 : 0.66)]);
          if (k < 2) a += (f.bend[k] + flex * (k + 1) * 0.6) * DEG;
        });
        limb(p, C, points, { claw: 0.34 });
        // 마디 틈으로 새는 불빛
        const [kx, ky] = points[1];
        p.px(kx, ky, C[6]);
        p.px(kx + 1, ky, C[5]);
        p.px(kx, ky + 1, C[5]);
        p.glow(kx, ky, 9, C[5], 0.4);
        const [cx, cy] = points[3];
        p.glow(cx, cy, 10, C[5], 0.4);
      };
      const thumb = o.grip ? curve3([-16, 15], [10, 34], [34, 20], 7) : curve3([-14, 16], [-2, 40], [22, 44], 7);
      if (!o.grip) limb(p, C, thumb, { claw: 0.36 });
      (o.grip ? GRIP : OPEN).forEach(finger);
      if (o.grip) limb(p, C, thumb, { claw: 0.36 });
      // 손등과 손목
      limb(p, C, [...(o.stub ? [] : [[-44, 1, 10]]), [-26, 0, 13.5], [-8, 0, 18.5], [4, 0, 15]], { rim: 2 });
      // 손등의 힘줄: 손목에서 손가락 뿌리로 부챗살처럼 갈라진다.
      for (const [dy, k] of [[-9, 0], [-2, 1], [6, 2]]) {
        p.line(-26, dy * 0.35, 5, dy * 1.15, (u) => (u > 0.75 ? C[5] : u > 0.3 ? C[4] : C[3]));
        p.glow(3, dy * 1.1, 8, C[5], 0.24 + 0.1 * wave(k));
      }
      p.glow(0, 0, 58, C[4], 0.16);
    },
  };
}

function curve3(from, middle, to, r) {
  const points = [];
  for (let i = 0; i <= 8; i++) {
    const t = i / 8, u = 1 - t;
    points.push([u * u * from[0] + 2 * u * t * middle[0] + t * t * to[0], u * u * from[1] + 2 * u * t * middle[1] + t * t * to[1], Math.max(0.4, r * (1 - t * t))]);
  }
  return points;
}
