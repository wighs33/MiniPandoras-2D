// 사박(沙縛): 땅에서 모래 손이 솟아 상대의 옆에서 몸통을 병 쥐듯 움켜쥐었다가 무너진다. 머리와 다리는 보인다. 원점은 잡힌 상대의 발밑.
import { Rng, clamp, ease, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, Grains, PALETTE, colors, dust, mound } from "./sand-lib.js";

const LIFE = 1.1, RISE = 0.15, SHUT = 0.28, CRUMBLE = 0.74;

export const meta = {
  name: "Sand grasp",
  desc: "A hand of sand bursts from the ground, closes around the body and crumbles.",
  tags: ["sand", "bind", "one-shot"],
  size: [208, 184],
  origin: [98, 156],
  duration: LIFE,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, seed: 5 },
};

// 손가락마다 [밑동, 벌렸을 때 마디와 끝, 쥐었을 때 마디와 끝]. 위에서부터 검지, 중지, 약지, 새끼.
const FINGERS = [
  { base: [40, -92], open: [[26, -126], [2, -150]], shut: [[2, -98], [-31, -86]], r: 10 },
  { base: [42, -76], open: [[12, -106], [-24, -122]], shut: [[0, -80], [-36, -68]], r: 11 },
  { base: [42, -60], open: [[6, -78], [-34, -84]], shut: [[0, -62], [-34, -51]], r: 10 },
  { base: [40, -45], open: [[8, -50], [-28, -46]], shut: [[2, -45], [-27, -36]], r: 8 },
];

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), grains = new Grains(R, C, FOOT + 6);
  for (let i = 0; i < 46; i++) grains.add(R.range(10, 78), FOOT, R.range(-110, 110), -R.range(60, 330), R.range(0.35, 0.8), { delay: R.range(0, 0.12) });
  for (let i = 0; i < 18; i++) grains.add(R.range(-40, 40), -R.range(40, 100), R.range(-90, 30), R.range(-60, 40), R.range(0.3, 0.6), { delay: SHUT - 0.02 });
  for (let i = 0; i < 90; i++) grains.add(R.range(-34, 66), -R.range(6, 104), R.range(-24, 24), R.range(-10, 60), R.range(0.18, 0.36), { delay: CRUMBLE + R.range(0, 0.16) });
  let t = 0;
  return {
    update(dt) {
      t += dt;
      grains.update(dt);
    },
    draw(p) {
      const up = ease.outBack(clamp(t / RISE), 1.3), shut = ease.outBack(seg(t, RISE * 0.7, SHUT), 1.6), melt = seg(t, CRUMBLE, LIFE * 0.94), sink = (1 - up) * 150, floor = FOOT + 8, flow = t * 46;
      const style = { flow, melt, floor };
      const drop = ([x, y]) => [x, y + sink + melt * 26];
      if (melt < 1) {
        // 팔목 둘레에 솟은 모래 언덕
        mound(p, C, [[22, floor, 12], [52, floor - 3, 20 * Math.min(1, up)], [84, floor, 11]], { ...style, melt: melt * 0.8, seed: 9 });
        mound(p, C, [[...drop([62, 6]), 25], [...drop([56, -34]), 20], [...drop([48, -62]), 25], [...drop([44, -82]), 20]], { ...style, seed: 2 });
        // 아래 손가락부터 겹쳐 쥔다.
        for (let i = FINGERS.length - 1; i >= 0; i--) {
          const f = FINGERS[i], at = (k) => drop([f.open[k][0] + (f.shut[k][0] - f.open[k][0]) * shut, f.open[k][1] + (f.shut[k][1] - f.open[k][1]) * shut]);
          mound(p, C, [[...drop(f.base), f.r + 2], [...at(0), f.r], [...at(1), f.r * 0.72]], { ...style, seed: i + 4, rough: 1.7 });
        }
      }
      for (let i = 0; i < 4; i++) dust(p, C, { x: 56 + (i - 1.5) * 34 * ease.outCubic(seg(t, 0, 0.4)), y: FOOT - 2, r: 17 + i * 2, age: seg(t, 0, 0.42 + i * 0.03), seed: i });
      for (let i = 0; i < 4; i++) dust(p, C, { x: 40 + (i - 1.5) * 32, y: FOOT - 4, r: 20, age: seg(t, CRUMBLE + 0.03 * i, LIFE), seed: i + 9 });
      grains.draw(p);
    },
  };
}
