// 무기가 지나간 자리의 바람 자국. 공격 그림에서 잰 무기 끝의 길(원의 중심, 반지름, 프레임마다의 각도)을 그대로 따라간다.
// 무기마다 effects.json의 options만 다르다. 60fps이고 한 장이 전투의 한 프레임이다(타격 정지 동안에는 그림도 함께 멈춘다).
//
// 모양: 밝은 땅에서도 보이도록 짙은 테두리를 두르고, 바깥 테가 밝고 안쪽으로 갈수록 짙은 색 띠. 반지름마다 길이와 밝기가 다른 결로 갈라지고 사이가 비친다.
// 점 하나가 1.6cm(한 칸에 64점)라 길이는 모두 인물 그림의 점 수와 같다.
// 끝날 때는 흐려지거나 오그라들지 않고, 지나간 자리에서 결을 따라 토막 나며 사라진다.
import { Particles, P, Rng, clamp, fit } from "../../../ThirdParty/pixelfx/src/core/index.js";

const DEG = Math.PI / 180;

export const meta = {
  name: "Weapon trail",
  desc: "Streaks of split air follow the real path of the swung weapon, fray at the tail and break into dashes.",
  tags: ["melee", "swing", "trail", "one-shot"],
  size: [194, 174],
  origin: [74, 150],
  duration: 14 / 60,
  loop: false,
  fps: 60,
  bg: "ground",
  options: {
    // 짙은 테두리부터 흰빛까지. 더 진한 주황은 불꽃 스킬처럼 보인다.
    palette: ["#3d160c", "#a84a1c", "#f0983a", "#ffe08c", "#fffdf0"],
    // 무기 끝이 도는 원(발밑에서 잰 px, 위가 음수)
    center: [16, -64],
    radius: 59,
    // 띠의 가장 굵은 폭
    width: 25,
    // 프레임마다 띠의 머리와 꼬리가 있는 각도(도, 오른쪽이 0, 위가 양수)
    head: [60, 47, 7, 5, -11, -13, -27, -29, -30, -30, -30, -30, -30, -30, -30, -30],
    tail: [112, 112, 110, 106, 101, 95, 86, 77, 69, 62, 56, 51, 47, 44, 42, 40],
    // 이 프레임부터 토막 난다
    breakAt: 6,
    // 띠 바깥에 따로 도는 가는 줄까지의 거리(0이면 없다). 센 공격에 쓴다.
    rim: 0,
    // 끝에서 흩날리는 조각 수, 발밑에 이는 흙먼지 수
    flecks: 5,
    dust: 0,
    dustColors: ["#a98a66", "#d9c19a"],
    seed: 3,
  },
};

export function create(o) {
  const C = fit(o.palette, 5), D = fit(o.dustColors, 2), rng = new Rng(o.seed), [cx, cy] = o.center, rings = Math.ceil(o.width) + 2;
  // 반지름 1px마다 꼬리 길이와 밝기, 끊어지는 때가 다르다. 그래서 빗자루처럼 갈라진 결이 생긴다.
  const lag = [], tone = [], gap = [], cuts = [];
  for (let k = 0; k < rings; k++) {
    lag.push(k < 3 ? 0 : rng.range(0.02, 0.5));
    tone.push(k > 4 && rng.chance(0.28) ? 1 : 0);
    // 결 사이가 벌어진 줄: 머리 쪽 이만큼에만 색이 있다.
    gap.push(k > 4 && k % 5 === o.seed % 5 ? rng.range(0.45, 0.75) : 0);
    // 토막마다 사라지는 때. 안쪽 결이 먼저 끊어지고 바깥 테가 가장 오래 남는다.
    const offset = rng.range(0, 14), size = rng.range(9, 17);
    cuts.push({ offset, size, at: Array.from({ length: 40 }, () => rng.range(0, 0.75) + (k < 5 ? 0.25 : 0)) });
  }
  const ps = new Particles({ rng, ground: () => 0, sparks: [C[4], C[3], C[2]] });
  let t = 0, flung = false, stepped = false;
  const frame = () => Math.min(o.head.length - 1, Math.floor(t * 60 + 0.001));
  const at = (deg, r) => [cx + Math.cos(deg * DEG) * r, cy - Math.sin(deg * DEG) * r];

  return {
    update(dt) {
      t += dt;
      const f = frame();
      if (!stepped && f >= 2) {
        stepped = true;
        for (let i = 0; i < o.dust; i++) {
          const side = i % 3 ? 1 : -1;
          ps.spawn(P.DUST, 23 * side + rng.range(-5, 5), -1, side * rng.range(33, 116), -rng.range(7, 43), rng.range(0.12, 0.2), rng.pick(D), rng.range(2.3, 4.3));
        }
      }
      if (!flung && f >= o.breakAt) {
        flung = true;
        for (let i = 0; i < o.flecks; i++) {
          const deg = o.head[f] + rng.range(0, 46), [x, y] = at(deg, o.radius - rng.range(-1, o.width * 0.5));
          const sp = rng.range(100, 250);
          ps.spawn(P.MOTE, x, y, Math.sin(deg * DEG) * sp, Math.cos(deg * DEG) * sp, rng.range(0.08, 0.15), rng.chance(0.5) ? C[4] : C[3], 1);
        }
      }
      ps.update(dt);
    },
    draw(p) {
      const f = frame(), head = o.head[f], tail = o.tail[f], span = tail - head, R = o.radius;
      const age = clamp((f - o.breakAt) / (o.head.length - 1 - o.breakAt));
      if (span > 1) {
        p.shade(cx - R - 2, cy - R - 2, cx + R + 2, cy + R + 2, (x, y, out) => {
          const dx = x - cx, dy = cy - y, r = Math.hypot(dx, dy), k = Math.floor(R - r);
          // k: 바깥 테에서 안으로 잰 px. -1은 바깥 테두리다.
          if (k < -1 || k >= rings) return;
          let deg = Math.atan2(dy, dx) / DEG;
          if (deg < -90) deg += 360;
          if (deg > tail || deg < head) return;
          // v: 꼬리 0, 머리 1
          const v = (tail - deg) / span, w = o.width * Math.pow(v, 0.9) * (1 - age * 0.3);
          if (k > w || (k > 0 && v < lag[k]) || v < gap[k] || (k < 0 && v < 0.12)) return;
          const c = cuts[Math.max(0, k)];
          if (f >= o.breakAt && c.at[Math.floor((deg + 90 + c.offset) / c.size)] < age * 1.1 + 0.05) return;
          const q = k / Math.max(1, w);
          let step = q < 0.16 ? 4 : q < 0.42 ? 3 : q < 0.74 ? 2 : 1;
          if (k < 0 || (k > w - 1.2 && w > 7)) {
            out.c = C[0];
            out.a = 1;
            return;
          }
          step += tone[k] - (v < 0.35 ? 1 : 0) - (age > 0.3 ? 1 : 0);
          out.c = C[clamp(step, 1, 4)];
          out.a = 1;
        });
        if (o.rim > 0) {
          for (let deg = head + 4; deg < tail - 14; deg += 0.6) {
            const c = cuts[Math.floor(deg / 40) & 1];
            if ((deg + 200) % 31 > 23 || c.at[Math.floor((deg + 90 + c.offset) / c.size)] < age * 1.1 + 0.05) continue;
            p.px(...at(deg, R + o.rim), deg < (head + tail) / 2 ? C[3] : C[2]);
          }
        }
        const [gx, gy] = at(head + 10, R - o.width * 0.5);
        p.glow(gx, gy, 27, C[2], 0.14 * (1 - age));
      }
      ps.draw(p);
    },
  };
}
