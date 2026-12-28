// 화염 낙하가 남기는 불 장판의 땅. 그리는 법은 blaze-patch.js와 같고 크기만 다르다.
import { create, meta as patch } from "./blaze-patch.js";

export const meta = { ...patch, name: "Blaze scorch", size: [304, 188], origin: [152, 94], options: { ...patch.options, r: 132, ragged: 0.18, seed: 4 } };
export { create };
