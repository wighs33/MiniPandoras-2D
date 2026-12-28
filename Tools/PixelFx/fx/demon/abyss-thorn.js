// 가시 숲에서 고리를 따라 여럿 솟는 작은 가시 무더기. 그리는 법은 큰 가시(abyss-thorns.js)와 같고 크기와 시간만 다르다.
import { DURATION, create as plantThorns, meta as thorns } from "./abyss-thorns.js";

export const meta = { ...thorns, name: "Abyss thorn", desc: "A small tuft of black thorns.", size: [128, 128], origin: [64, 112], duration: DURATION.small, options: { palette: thorns.options.palette, seed: 7 } };

export const create = (o) => plantThorns({ ...o, small: true });
