// 발밑에서 불이 낮게 튀는 순간: 화염 낙하로 뛰어오를 때와 불꽃 고리를 퍼뜨릴 때. 그리는 법은 blaze-land.js와 같고 크기만 다르다.
import { create, meta as land } from "./blaze-land.js";

export const meta = { ...land, name: "Blaze kick", size: [208, 112], origin: [104, 84], options: { ...land.options, reach: 70, tall: 54, seed: 12 } };
export { create };
