// 열사폭풍: 말려 넘어지는 모래 물마루가 오른쪽으로 밀려간다. 되풀이한다. 원점은 물마루 앞의 땅.
import { TAU, clamp, tileFbm } from "../../../ThirdParty/pixelfx/src/core/index.js";
import { FOOT, PALETTE, colors, sandTone } from "./sand-lib.js";

const PERIOD = 0.5, TAIL = 168;
// 말린 속(원)의 가운데와 반지름, 처마의 굵기. 물마루의 모든 곡선이 이 원에 맞닿는다.
const EX = 12, EY = -88, ER = 38, LIP = 34;
const FLOOR = FOOT + 6;

export const meta = {
  name: "Sand wave",
  desc: "A curling breaker of hot sand rolling right; loops.",
  tags: ["sand", "wave", "loop"],
  size: [288, 208],
  origin: [184, 184],
  duration: PERIOD,
  loop: true,
  fps: 16,
  bg: "ground",
  options: { palette: PALETTE, seed: 6 },
};

export function create(o) {
  const C = colors(o);
  let t = 0;
  return {
    update(dt) {
      t += dt;
    },
    draw(p) {
      const phase = t / PERIOD, bob = Math.sin(TAU * phase) * 3, ey = EY + bob, crest = ey - ER - LIP;
      p.shade(-TAIL - 8, crest - 16, 100, FLOOR, (x, y, out) => {
        const n = tileFbm(x / 24 + phase * 3, y / 10, 3, 0, o.seed, 3), dx = x - EX, dy = y - ey, d = Math.hypot(dx, dy), a = Math.atan2(dy, dx);
        // 처마: 꼭대기(-90도)에서 앞으로 넘어오며 가늘어져 -90 → 40도쯤에서 끝난다.
        const over = clamp((a + Math.PI / 2) / 2.25), lip = LIP * Math.pow(1 - over, 0.62) + n * 5;
        const inLip = a > -Math.PI / 2 && a < 0.68 && d >= ER && d < ER + lip;
        // 등: 꼬리에서 꼭대기까지 오르는 비탈. 꼭대기에서 누워 처마와 매끄럽게 이어진다.
        const back = clamp((x + TAIL) / (EX + TAIL)), top = FLOOR - (FLOOR - crest) * Math.sin(Math.pow(back, 1.45) * Math.PI * 0.5) - n * 9 * (1.1 - back);
        // 앞 자락: 속의 아래에서 땅으로 흘러내린다.
        const toe = clamp((x - EX) / 62), skirt = FLOOR - (FLOOR - ey - ER * 0.8) * Math.pow(1 - toe, 1.7) + n * 5;
        const inBody = d >= ER && (x <= EX ? y > top : y > skirt && toe < 1), depth = x <= EX ? y - top : y - skirt;
        if (inLip || inBody) {
          const rim = inLip ? Math.min(ER + lip - d, d - ER) : depth;
          if (rim < 1.6) {
            out.c = C[0];
            return;
          }
          // 모래 층은 등을 타고 올라 원을 돌며 말린다: 원에서 멀어질수록 비탈을, 가까울수록 원을 따른다.
          const round = clamp(1 - (d - ER) / 58), flow = (1 - round) * ((x * 0.34 + (FLOOR - y)) / 8) + round * (d / 6.2);
          const line = Math.sin(flow + n * 3.2 - a * round * 1.2 - TAU * phase * 2), light = clamp((FLOOR - y) / (FLOOR - crest));
          const shine = (inLip ? ER + lip - d : depth) < 8 ? 0.5 : 0;
          out.c = sandTone(C, line * 0.42 + n * 0.3 + light * 0.7 + shine - 0.4, x + phase * 96, y, 3);
          return;
        }
        // 말린 속: 안쪽 벽이 그늘 속에 보이고 앞은 트여 있다.
        const mouth = EX + 6 + Math.pow(dy / ER, 2) * 20 + n * 6;
        if (d < ER && x < mouth) {
          const line = Math.sin(d / 4.6 - a * 1.2 + n * 3 - TAU * phase * 2);
          out.c = d > ER - 6 && line > 0 ? C[2] : line > 0.35 ? C[1] : C[0];
        }
      });
      // 처마 끝에서 쏟아지는 알갱이
      for (let i = 0; i < 40; i++) {
        const age = (phase + i / 40) % 1, k = ((i * 17) % 40) / 40, x = EX + 12 + k * 46 + age * (14 + k * 14), y = ey - ER - 14 + k * 58 + age * age * 74 - age * 10;
        const s = age < 0.45 ? 1 + (i % 3) : 1;
        if (y < FLOOR) p.rect(Math.round(x), Math.round(y), s, s, i % 3 ? C[5] : C[6]);
      }
      // 바닥을 앞서 달리는 알갱이와 꼬리에서 날리는 알갱이
      for (let i = 0; i < 20; i++) {
        const age = (phase + i / 20) % 1, y = FLOOR - 1 - ((i * 7) % 16) * age;
        p.rect(Math.round(54 + age * 38 + (i % 4) * 3), Math.round(y), 2, 2, i % 2 ? C[4] : C[3]);
        p.rect(Math.round(-60 - (i * 5) % 90 - age * 22), Math.round(FLOOR - 26 - ((i * 13) % 60) * (1 - ((i * 5) % 90) / 110) - 14 * age), 2, 1, i % 2 ? C[5] : C[4]);
      }
    },
  };
}
