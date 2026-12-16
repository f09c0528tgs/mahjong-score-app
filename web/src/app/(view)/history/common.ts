// データ参照・対戦データで使う小さな道具
import type { Game } from "@/lib/pine/logic";
import { memo, type ViewData } from "@/lib/pine/view-data";

export type SP = Record<string, string | string[] | undefined>;
export const str = (q: SP, k: string) =>
  typeof q[k] === "string" ? (q[k] as string) : "";
export const isDate = (s: string) => /^\d{4}-\d{2}-\d{2}$/.test(s);

/** Streamlit 版の成績の並び (論理日付 → 卓 → 日時 → 番号。process_score_df の並べ替えと同じ) */
export const orderedGames = (v: ViewData) =>
  memo(v, "orderedGames", () =>
    [...v.games].sort(
      (a, b) =>
        (a.date ?? "").localeCompare(b.date ?? "") ||
        a.table - b.table ||
        (a.at < b.at ? -1 : a.at > b.at ? 1 : 0) ||
        a.id - b.id,
    ),
  );

/** その日・その卓の何回目か (DailyNo。時間帯で絞る前の全体で数える) */
export const dailyNo = (v: ViewData) =>
  memo(v, "dailyNo", () => {
    const m = new Map<number, number>();
    const cnt = new Map<string, number>();
    for (const g of orderedGames(v)) {
      const k = `${g.date}|${g.table}`;
      const n = (cnt.get(k) ?? 0) + 1;
      cnt.set(k, n);
      m.set(g.id, n);
    }
    return m;
  });

export const hour = (g: Game) => Number(g.at.slice(11, 13)) || 0;
/** 昼 = 9時〜20時台 (Streamlit 版の dt.hour.between(9, 20)) */
export const isDay = (g: Game) => {
  const h = hour(g);
  return h >= 9 && h <= 20;
};

/** numpy の round (ちょうど真ん中は偶数の側) */
export function npRound(x: number, d: number) {
  const p = 10 ** d;
  const y = x * p;
  let r = Math.round(y);
  if (Math.abs(y % 1) === 0.5) r = 2 * Math.round(y / 2);
  return r / p;
}

export const WD_MON = ["月", "火", "水", "木", "金", "土", "日"];
/** 月曜=0 の曜日番号 (Python の weekday()) */
export const weekdayMon = (date: string) =>
  (new Date(`${date}T00:00:00Z`).getUTCDay() + 6) % 7;

export { NONE, TIMES } from "./consts";
