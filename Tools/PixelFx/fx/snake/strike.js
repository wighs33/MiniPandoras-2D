// 뱀의 송곳니: 몸 뒤의 그림자에서 커다란 뱀이 솟구쳐 머리 위로 휘돌아 상대를 물어뜯고, 그림자로 흩어진다.
// 원점은 물리는 상대의 발밑이고 뱀은 왼쪽 뒤에서 온다. 무는 순간은 게임의 돌진이 끝나는 때(10프레임)와 같다.
import { Rng, ease, lerp, seg } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, PALETTE, Venom, clash, colors, serpent, spline, viper } from "./snake-lib.js";

const LIFE = 0.8, BITE = 10 / 60, HOLD = 0.46;

export const meta = {
  name: "Snake strike",
  desc: "A great shadow snake rears out of the ground, arcs over and sinks its fangs into the target.",
  tags: ["snake", "strike", "one-shot"],
  size: [336, 288],
  origin: [236, 252],
  duration: LIFE,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { palette: PALETTE, seed: 3 },
};

// 그림자에서 나온 자리 → 목. 앞의 둘은 막 솟은 자세와 문 자세이고 점마다 [x, y, 반지름]이다.
const REARED = [[-166, 34, 22], [-176, -28, 22], [-196, -84, 21], [-186, -138, 20], [-152, -164, 19], [-124, -160, 18]];
const BITING = [[-166, 34, 22], [-190, -34, 22], [-198, -112, 21], [-160, -186, 20], [-98, -194, 19], [-62, -146, 18]];
const HEAD = { reared: [-112, -154, 8], biting: [-52, -126, 40] };

export function create(o) {
  const C = colors(o), R = new Rng(o.seed), venom = new Venom(R, C);
  venom.burst(-4, -82, 26, 230, 0.55, { delay: BITE });
  for (let i = 0; i < 8; i++) venom.add(R.range(-20, 6), -R.range(56, 74), R.range(-14, 14), R.range(0, 30), 0.5, { delay: BITE + 0.06 + i * 0.045, size: 2.4 });
  let t = 0;
  return {
    update(dt) {
      t += dt;
      venom.update(dt);
    },
    draw(p) {
      const rise = ease.outCubic(seg(t, 0, 0.09)), lunge = ease.inCubic(seg(t, 0.07, BITE)), gone = seg(t, HOLD, LIFE * 0.97), sink = (1 - rise) * 190;
      const tug = t > BITE && t < HOLD ? Math.sin((t - BITE) * 46) * 5 * (1 - seg(t, BITE, HOLD)) : 0;
      const points = spline(BITING.map((b, i) => {
        const a = REARED[i], far = i / (BITING.length - 1);
        return [lerp(a[0], b[0], lunge) + tug * far, lerp(a[1], b[1], lunge) + sink * (i ? 1 : 0.4), b[2]];
      }), 7);
      // 내리꽂히는 바람
      if (lunge > 0.05 && t < BITE + 0.05)
        for (let i = 0; i < 4; i++) {
          const k = i * 13;
          p.beam(-96 - k, -196 + k * 0.7, lerp(-96 - k, -30 - k * 0.6, lunge), lerp(-196 + k * 0.7, -112 + k * 1.1, lunge), 2, C[6], 0.7);
        }
      serpent(p, C, points, { slide: lunge * 60 + t * 24, gone, floor: FOOT + 6, seed: 2 });
      const [hx, hy, ha] = HEAD.reared.map((v, i) => lerp(v, HEAD.biting[i], lunge));
      const open = t < BITE ? ease.outCubic(seg(t, 0.03, 0.12)) : 1 - 0.72 * ease.outCubic(seg(t, BITE, BITE + 0.05));
      viper(p, C, { x: hx + tug, y: hy + sink, angle: ha + tug * 0.8, open, size: 1, gone, seed: 4, floor: FOOT + 6 });
      clash(p, C, { x: -4, y: -82, r: 62, age: seg(t, BITE - 0.01, BITE + 0.16), seed: 5 });
      venom.draw(p);
    },
  };
}
