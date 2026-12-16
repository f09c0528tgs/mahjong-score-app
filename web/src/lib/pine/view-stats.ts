import "server-only";
import { buildRecords, computeRatings } from "./stats";
import { memo, type ViewData } from "./view-data";

// よく使う重い集計 (同じデータの間は使い回す)
export const ratingsOf = (v: ViewData) => memo(v, "ratings", () => computeRatings(v.games));
export const recordsOf = (v: ViewData) => memo(v, "records", () => buildRecords(v.games));
