// 불바다가 일어나는 순간: 가운데서 불기둥이 솟고 둘레가 왕관처럼 갈라진다. 그리는 법은 blaze-land.js와 같고 크기만 다르다.
import { create, meta as land } from "./blaze-land.js";

export const meta = { ...land, name: "Blaze erupt", size: [352, 256], origin: [176, 216], options: { ...land.options, reach: 150, tall: 104, seed: 8 } };
export { create };
