// 불바다의 땅 오른쪽 반. 그리는 법은 blaze-sea.js와 같고 기준점만 왼쪽 끝이다.
import { create, meta as left } from "./blaze-sea.js";

export const meta = { ...left, name: "Blaze sea right", origin: [0, left.origin[1]], options: { ...left.options, side: "right" } };
export { create };
