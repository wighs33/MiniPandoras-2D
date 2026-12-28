// 궁극기 「검은 날개」: 등에서 접힌 날개가 솟아 활짝 펴진 뒤 천천히 날갯짓한다. 그림은 악마의 날개(wings-field.js)와 같고 크기만 주인공 몸에 맞춘다.
// 앞의 RISE장은 펴지는 장이고 나머지는 되풀이하는 날갯짓이다. 원점은 등 한가운데(어깨 높이)다.
import { fit } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FLAP_FRAMES, FOLDED, OUTLINE, PALETTE, embers, flapPose, outline, wing } from "./wings-field.js";

const RISE = 6, FPS = 10, SIZE = 0.72;

export const meta = {
  name: "Black wings rising",
  desc: "Demon wings unfold from the back in six frames, then flap in a loop of eight.",
  tags: ["demon", "wings", "sprite"],
  size: [360, 240],
  origin: [180, 142],
  duration: (RISE + FLAP_FRAMES - 1) / FPS,
  loop: false,
  fps: FPS,
  bg: "ground",
  options: { palette: PALETTE },
};

const mix = (a, b, t) => a + (b - a) * t;

/** 접힌 날개에서 편 날개까지. 팔이 먼저 들리고 손가락이 뒤따라 부채처럼 펴지며 한 번 지나쳤다 돌아온다. */
function risePose(step) {
  const open = flapPose(0), at = (from, to) => Math.min(1, Math.max(0, (step - from) / (to - from)));
  const arm = at(0, 2.4), hand = at(0.6, 3.6), over = step === 4 ? 1.09 : step === 5 ? 1.04 : 1;
  return {
    upperArm: mix(FOLDED.upperArm, open.upperArm, arm * over),
    forearm: mix(FOLDED.forearm, open.forearm, hand * over),
    fingers: open.fingers.map((a, i) => mix(FOLDED.fingers[i], a, at(1 + i * 0.12, 4) * over)),
  };
}

export function create(o) {
  const C = fit(o.palette ?? PALETTE, 8), origin = { x: 0, y: 0 };
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const frame = Math.round(t * FPS), pose = frame < RISE ? risePose(frame) : flapPose(frame - RISE), size = SIZE * (frame === 0 ? 0.6 : frame === 1 ? 0.85 : 1);
      wing(p, C, -1, origin, pose, size);
      wing(p, C, 1, origin, pose, size);
      outline(p, OUTLINE, 1);
      if (frame >= RISE) embers(p, C, origin, frame - RISE, SIZE);
    },
  };
}
