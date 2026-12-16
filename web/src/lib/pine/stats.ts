// 閲覧アプリの集計 (Streamlit 版 main.py と同じ計算)。データベースは使わない。
import { type Game, SEATS, type Seat } from "./logic";
import { fx } from "./format";

// ===== レーティング & 段位 (main.py 2.6) =====
export const RATING_INIT = 1500;
const RANK_POINTS: Record<number, number> = { 1: 30, 2: -10, 3: -17 };
const RATING_CORRECTION_CAP = 5;
const DAN_POINTS: Record<number, number> = { 1: 30, 2: -3, 3: -15 };

/** 段位: [名前, 累積ptの閾値, 色] */
export const DAN_TABLE: [string, number, string][] = [
  ["新人", -99999, "#56605a"],
  ["9級", -100, "#56605a"],
  ["8級", 0, "#56605a"],
  ["7級", 100, "#525c56"],
  ["6級", 250, "#525c56"],
  ["5級", 450, "#525c56"],
  ["4級", 700, "#525c56"],
  ["3級", 1000, "#525c56"],
  ["2級", 1400, "#525c56"],
  ["1級", 1800, "#1d2320"],
  ["初段", 2300, "#274f85"],
  ["二段", 3000, "#274f85"],
  ["三段", 3800, "#24633f"],
  ["四段", 4700, "#24633f"],
  ["五段", 5700, "#1f4d3a"],
  ["六段", 6800, "#1f4d3a"],
  ["七段", 8100, "#8f4718"],
  ["八段", 9500, "#8f4718"],
  ["九段", 11500, "#9a2f2f"],
  ["十段", 14000, "#653d80"],
];

function danIndex(pts: number) {
  let idx = 0;
  DAN_TABLE.forEach((d, i) => {
    if (pts >= d[1]) idx = i;
  });
  return idx;
}
const adjustFactor = (games: number) =>
  games >= 350 ? 0.3 : Math.max(0.3, 1 - games * 0.002);

export type Rating = {
  rate: number;
  games: number;
  danIdx: number;
  danPt: number;
};
export type RatingInfo = Rating & {
  danName: string;
  danColor: string;
  next: number;
};
export type HistOpp = { name: string; rank: number; rate: number };
export type HistEntry = {
  id: number;
  at: string;
  table: number;
  set: number;
  seat: Seat;
  rank: number;
  opps: HistOpp[];
  start: number;
  end: number;
  delta: number;
  startDan: number;
  endDan: number;
};

/** 対局を時刻 → 卓 → セット → 番号 の順に並べる (レートの計算順) */
export function chronological(games: Game[]) {
  return [...games].sort((a, b) =>
    a.at < b.at
      ? -1
      : a.at > b.at
        ? 1
        : a.table - b.table || a.set - b.set || a.id - b.id,
  );
}

/** 全員のレート・段位と、1人ずつの対局ごとの変動 (compute_ratings_from_scratch + get_player_rating_history をまとめて1回で) */
export function computeRatings(games: Game[]) {
  const ratings = new Map<string, Rating>();
  const history = new Map<string, HistEntry[]>();
  for (const g of chronological(games)) {
    const players: { name: string; rank: number; seat: Seat }[] = [];
    let valid = true;
    for (const s of SEATS) {
      const { name, rank } = g.seats[s];
      if (!name || ![1, 2, 3].includes(rank)) {
        valid = false;
        break;
      }
      players.push({ name, rank, seat: s });
    }
    if (!valid) continue;
    if ([...players.map((p) => p.rank)].sort().join() !== "1,2,3") continue;
    if (new Set(players.map((p) => p.name)).size !== 3) continue;
    for (const p of players)
      if (!ratings.has(p.name))
        ratings.set(p.name, {
          rate: RATING_INIT,
          games: 0,
          danIdx: 0,
          danPt: 0,
        });
    const snap = new Map(
      players.map((p) => [p.name, { ...ratings.get(p.name)! }]),
    );
    for (const p of players) {
      const others = players
        .filter((o) => o.name !== p.name)
        .map((o) => snap.get(o.name)!.rate);
      const oppAvg = others.reduce((a, b) => a + b, 0) / others.length;
      const cur = snap.get(p.name)!;
      const corr = Math.max(
        -RATING_CORRECTION_CAP,
        Math.min(RATING_CORRECTION_CAP, (oppAvg - cur.rate) / 40),
      );
      const delta = (RANK_POINTS[p.rank] + corr) * adjustFactor(cur.games);
      const r = ratings.get(p.name)!;
      r.rate = cur.rate + delta;
      r.games = cur.games + 1;
      r.danPt = r.danPt + DAN_POINTS[p.rank];
      r.danIdx = danIndex(r.danPt);
    }
    for (const p of players) {
      const cur = snap.get(p.name)!;
      const r = ratings.get(p.name)!;
      const opps = players
        .filter((o) => o.name !== p.name)
        .map((o) => ({
          name: o.name,
          rank: o.rank,
          rate: snap.get(o.name)!.rate,
        }))
        .sort((a, b) => a.rank - b.rank);
      let h = history.get(p.name);
      if (!h) history.set(p.name, (h = []));
      h.push({
        id: g.id,
        at: g.at,
        table: g.table,
        set: g.set,
        seat: p.seat,
        rank: p.rank,
        opps,
        start: cur.rate,
        end: r.rate,
        delta: r.rate - cur.rate,
        startDan: cur.danIdx,
        endDan: r.danIdx,
      });
    }
  }
  return { ratings, history };
}

export function ratingInfo(r: Rating | undefined): RatingInfo | null {
  if (!r) return null;
  const rate = Math.round(r.rate * 100) / 100;
  const danPt = Math.round(r.danPt * 100) / 100;
  const next = r.danIdx + 1 < DAN_TABLE.length ? DAN_TABLE[r.danIdx + 1][1] : 0;
  return {
    ...r,
    rate,
    danPt,
    danName: DAN_TABLE[r.danIdx][0],
    danColor: DAN_TABLE[r.danIdx][2],
    next,
  };
}

// ===== 1人1対局の記録 (_build_score_records) =====
export type Rec = {
  name: string;
  rank: number;
  date: string;
  at: string;
  id: number;
  type: string;
  seat: Seat;
  table: number;
};

/** 名前が空の席・着順が1以上でない席は含めない。対局ごとに A, B, C の順 */
export function buildRecords(games: Game[]): Rec[] {
  const out: Rec[] = [];
  for (const g of games)
    for (const s of SEATS) {
      const { name, rank, type } = g.seats[s];
      if (name && rank > 0)
        out.push({
          name,
          rank,
          date: g.date ?? "",
          at: g.at,
          id: g.id,
          type: type ?? "",
          seat: s,
          table: g.table,
        });
    }
  return out;
}

/** 名前ごとの記録 (時刻 → 番号の順) */
export function recordsByName(recs: Rec[]) {
  const m = new Map<string, Rec[]>();
  for (const r of recs) {
    let a = m.get(r.name);
    if (!a) m.set(r.name, (a = []));
    a.push(r);
  }
  for (const a of m.values())
    a.sort((x, y) => (x.at < y.at ? -1 : x.at > y.at ? 1 : x.id - y.id));
  return m;
}

// ===== 連続記録 (ランキングと個人成績で共通。論理日付が変わったら数え直す) =====
export function maxStreak(
  ranks: number[],
  days: string[],
  cond: (r: number) => boolean,
) {
  let mx = 0,
    cur = 0;
  for (let i = 0; i < ranks.length; i++) {
    if (i > 0 && days[i] !== days[i - 1]) cur = 0;
    if (cond(ranks[i])) mx = Math.max(mx, ++cur);
    else cur = 0;
  }
  return mx;
}
export function currentStreak(
  ranks: number[],
  days: string[],
  cond: (r: number) => boolean,
) {
  let cur = 0;
  const last = days[days.length - 1];
  for (let i = ranks.length - 1; i >= 0; i--) {
    if (days[i] !== last || !cond(ranks[i])) break;
    cur++;
  }
  return cur;
}
/** 直後の着順の確率 (同じ日の次の回だけを見る)。[確率(%) or null, 分母] */
export function afterRate(
  ranks: number[],
  days: string[],
  target: number,
): [number | null, number] {
  let d = 0,
    n = 0;
  for (let i = 0; i < ranks.length - 1; i++) {
    if (days[i] !== days[i + 1]) continue;
    if (ranks[i] === target) {
      d++;
      if (ranks[i + 1] === target) n++;
    }
  }
  return [d ? (n / d) * 100 : null, d];
}

// ===== TOP5 に入っている項目 (_top5_all_stats / get_player_top5_rankings) =====
export type PlayerStat = Record<string, number | null | string> & {
  name: string;
  cat: "staff" | "guest";
  games: number;
};

export const isStaffCat = (name: string) =>
  name.toLowerCase().endsWith("s") ? "staff" : "guest";

/** 連続記録とその期間 (ランキングの「達成期間」用に、いちばん長かったときの最初と最後の回の日時) */
function streakStats(rs: Rec[], shortDates = false) {
  const ranks = rs.map((r) => r.rank);
  const days = rs.map((r) => r.date);
  let three = 0,
    four = 0,
    five = 0;
  const conds: Record<string, (r: number) => boolean> = {
    win: (r) => r === 1,
    last: (r) => r === 3,
    second: (r) => r === 2,
    last_avoid: (r) => r === 1 || r === 2,
    no_top: (r) => r === 2 || r === 3,
  };
  const cur: Record<string, number> = {},
    mx: Record<string, number> = {},
    span: Record<string, [number, number] | null> = {};
  for (const k in conds) {
    cur[k] = 0;
    mx[k] = 0;
    span[k] = null;
  }
  for (let i = 0; i < ranks.length; i++) {
    if (i > 0 && days[i] !== days[i - 1]) for (const k in conds) cur[k] = 0;
    for (const k in conds) {
      if (conds[k](ranks[i])) {
        cur[k]++;
        if (cur[k] > mx[k]) {
          mx[k] = cur[k];
          span[k] = [i - cur[k] + 1, i];
        }
      } else cur[k] = 0;
    }
    if (ranks[i] === 1) {
      if (cur.win === 3) three++;
      if (cur.win === 4) four++;
      if (cur.win === 5) five++;
    }
  }
  const label = (k: string) => {
    const sp = span[k];
    if (!sp) return "";
    const d1 = rs[sp[0]].at.slice(0, 10).replaceAll("-", "/"),
      d2 = rs[sp[1]].at.slice(0, 10).replaceAll("-", "/");
    // 月間成績は「MM/DD」(年なし。Streamlit 版の compute_period_basic_stats と同じ)
    if (shortDates)
      return d1 === d2 ? d1.slice(5) : `${d1.slice(5)}〜${d2.slice(5)}`;
    if (d1 === d2) return d1;
    if (d1.slice(0, 4) === d2.slice(0, 4)) return `${d1}〜${d2.slice(5)}`;
    return `${d1}〜${d2}`;
  };
  const [tat, tatN] = afterRate(ranks, days, 1);
  const [sas, sasN] = afterRate(ranks, days, 2);
  const [lal, lalN] = afterRate(ranks, days, 3);
  return {
    max_win_streak: mx.win,
    max_last_streak: mx.last,
    max_second_streak: mx.second,
    max_last_avoid_streak: mx.last_avoid,
    max_no_top_streak: mx.no_top,
    max_win_streak_date: label("win"),
    max_last_streak_date: label("last"),
    max_second_streak_date: label("second"),
    max_last_avoid_streak_date: label("last_avoid"),
    max_no_top_streak_date: label("no_top"),
    three_win_count: three,
    four_win_count: four,
    five_win_count: five,
    five_win_rate: ranks.length ? (five / ranks.length) * 100 : null,
    five_win_samples: ranks.length,
    second_count: ranks.filter((r) => r === 2).length,
    top_after_top_rate: tat,
    top_after_top_samples: tatN,
    second_after_second_rate: sas,
    second_after_second_samples: sasN,
    last_after_last_rate: lal,
    last_after_last_samples: lalN,
  };
}

function best100(rs: Rec[]) {
  const W = 100;
  const ranks = rs.map((r) => r.rank);
  if (ranks.length < W)
    return {
      best100_avg: null,
      best100_first: 0,
      best100_second: 0,
      best100_third: 0,
      best100_top_rate: null,
      best100_start: "",
      best100_end: "",
      best100_start_idx: 0,
      best100_end_idx: 0,
    };
  let sum = ranks.slice(0, W).reduce((a, b) => a + b, 0);
  let best = sum / W,
    start = 0;
  for (let i = 1; i <= ranks.length - W; i++) {
    sum += ranks[i + W - 1] - ranks[i - 1];
    if (sum / W < best) {
      best = sum / W;
      start = i;
    }
  }
  const win = ranks.slice(start, start + W);
  const c = (r: number) => win.filter((x) => x === r).length;
  return {
    best100_avg: best,
    best100_first: c(1),
    best100_second: c(2),
    best100_third: c(3),
    best100_top_rate: (c(1) / W) * 100,
    best100_start: rs[start].at,
    best100_end: rs[start + W - 1].at,
    best100_start_idx: start + 1,
    best100_end_idx: start + W,
  };
}

const mean = (a: number[]) =>
  a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;

/** 全員の成績の表 (名前の順)。ratings を渡すとレート・段位ptも付ける */
export function allPlayerStats(
  byName: Map<string, Rec[]>,
  ratings?: Map<string, Rating>,
  shortDates = false,
): PlayerStat[] {
  const out: PlayerStat[] = [];
  for (const name of [...byName.keys()].sort()) {
    const rs = byName.get(name)!;
    const ranks = rs.map((r) => r.rank);
    const games = ranks.length;
    const first = ranks.filter((r) => r === 1).length;
    const third = ranks.filter((r) => r === 3).length;
    const st = streakStats(rs, shortDates);
    const days = new Set(rs.map((r) => r.date)).size;
    const row: PlayerStat = {
      name,
      cat: isStaffCat(name),
      games,
      days,
      games_per_day: games / days,
      avg_rank: mean(ranks),
      first_count: first,
      third_count: third,
      ...st,
      ...best100(rs),
      top_rate: (first / games) * 100,
      second_rate: (st.second_count / games) * 100,
      last_avoid_rate: ((games - third) / games) * 100,
    };
    for (const t of ["A客", "AS", "B客", "BS"]) {
      const x = rs.filter((r) => r.type === t).map((r) => r.rank);
      row[`avg_rank_${t}`] = mean(x);
      row[`games_${t}`] = x.length;
    }
    for (const s of SEATS) {
      const x = rs.filter((r) => r.seat === s).map((r) => r.rank);
      row[`avg_rank_seat_${s}`] = mean(x);
      row[`games_seat_${s}`] = x.length;
    }
    if (ratings) {
      const rt = ratings.get(name);
      row["レート"] = rt ? Math.round(rt.rate * 100) / 100 : null;
      row["段位pt"] = rt ? rt.danPt : null;
    }
    out.push(row);
  }
  return out;
}

/** 標準競争順位 (1224方式)。良い順に並べ、同じ値は同じ順位。同じ値どうしは元の並び (名前の順) */
export function competitionRank<T>(
  rows: T[],
  val: (r: T) => number,
  asc: boolean,
): (T & { 順位: number })[] {
  const sorted = [...rows].sort((a, b) =>
    asc ? val(a) - val(b) : val(b) - val(a),
  );
  let prev: number | null = null,
    pos = 0;
  return sorted.map((r, i) => {
    const v = val(r);
    if (prev === null || v !== prev) pos = i + 1;
    prev = v;
    return { ...r, 順位: pos };
  });
}

// ===== ランキングPT (compute_ranking_points_all) =====
export const RANKING_PT_TABLE: Record<number, number> = {
  1: 10,
  2: 7,
  3: 5,
  4: 3,
  5: 2,
  6: 1,
  7: 1,
  8: 1,
  9: 1,
  10: 1,
};
export type PtEntry = {
  name: string;
  total: number;
  breakdown: { label: string; pos: number; pt: number; value: string }[];
};

export function rankingPoints(stats: PlayerStat[], minGames: number) {
  const num = (r: PlayerStat, c: string) =>
    r[c] === null || r[c] === undefined ? null : Number(r[c]);
  const defs: [
    string,
    string,
    boolean,
    (r: PlayerStat) => boolean,
    (v: number) => string,
  ][] = [
    [
      "games",
      "📊 打数",
      false,
      (r) => r.games >= 1,
      (v) => `${Math.trunc(v)}戦`,
    ],
    [
      "avg_rank",
      "🥇 平均着順",
      true,
      (r) => r.games >= minGames,
      (v) => fx(v, 3),
    ],
    [
      "top_rate",
      "👑 トップ率",
      false,
      (r) => r.games >= minGames,
      (v) => `${fx(v, 1)}%`,
    ],
    [
      "last_avoid_rate",
      "🛡 ラス回避率",
      false,
      (r) => r.games >= minGames,
      (v) => `${fx(v, 1)}%`,
    ],
    [
      "max_win_streak",
      "🔥 最長連勝",
      false,
      (r) => (num(r, "max_win_streak") ?? 0) > 0,
      (v) => `${v}連勝`,
    ],
    [
      "max_last_avoid_streak",
      "🛡️ 最長連続ラス回避",
      false,
      (r) => (num(r, "max_last_avoid_streak") ?? 0) > 0,
      (v) => `${v}連続`,
    ],
    [
      "five_win_count",
      "⭐ 5連勝以上回数",
      false,
      (r) => (num(r, "five_win_count") ?? 0) > 0,
      (v) => `${v}回`,
    ],
    [
      "best100_avg",
      "🌟 ベスト100半荘",
      true,
      (r) => num(r, "best100_avg") !== null,
      (v) => fx(v, 3),
    ],
  ];
  const result: Record<"guest" | "staff", PtEntry[]> = { guest: [], staff: [] };
  for (const cat of ["guest", "staff"] as const) {
    const pool = stats.filter((r) => r.cat === cat);
    const totals = new Map<string, PtEntry>();
    for (const [col, label, asc, ok, fmt] of defs) {
      const list = pool.filter((r) => ok(r) && num(r, col) !== null);
      for (const r of competitionRank(list, (x) => num(x, col)!, asc)) {
        const pt = RANKING_PT_TABLE[r.順位] ?? 0;
        if (pt <= 0) continue;
        let e = totals.get(r.name);
        if (!e)
          totals.set(r.name, (e = { name: r.name, total: 0, breakdown: [] }));
        e.total += pt;
        e.breakdown.push({ label, pos: r.順位, pt, value: fmt(num(r, col)!) });
      }
    }
    const list = [...totals.values()];
    for (const e of list)
      e.breakdown.sort(
        (a, b) =>
          a.pos - b.pos || (a.label < b.label ? -1 : a.label > b.label ? 1 : 0),
      );
    // 合計の多い順。同じ合計なら、最初にポイントが付いた順 (Streamlit 版の辞書の順)
    result[cat] = list
      .map((e, i) => ({ e, i }))
      .sort((a, b) => b.e.total - a.e.total || a.i - b.i)
      .map((x) => x.e);
  }
  return result;
}

type Def = {
  col: string;
  label: string;
  asc: boolean;
  fmt: (v: number) => string;
  ok?: (r: PlayerStat) => boolean;
};
const n = (r: PlayerStat, c: string) => Number(r[c] ?? 0) || 0;

export function top5Items(
  stats: PlayerStat[],
  target: string,
  topN = 5,
  minGames = 30,
) {
  const me = stats.find((s) => s.name === target);
  if (!me) return null;
  const cat = me.cat;
  const pool = stats.filter((s) => s.cat === cat);
  const has = (t: string) => stats.some((s) => n(s, `games_${t}`) > 0);
  const f3 = (v: number) => fx(v, 3),
    p2 = (v: number) => `${fx(v, 2)}%`;
  const defs: Def[] = [
    {
      col: "games",
      label: "📊 打数",
      asc: false,
      fmt: (v) => `${Math.trunc(v)} 戦`,
      ok: (r) => r.games >= 1,
    },
    {
      col: "avg_rank",
      label: "🥇 平均着順",
      asc: true,
      fmt: f3,
      ok: (r) => r.games >= minGames,
    },
    {
      col: "top_rate",
      label: "👑 トップ率",
      asc: false,
      fmt: p2,
      ok: (r) => r.games >= minGames,
    },
    {
      col: "second_rate",
      label: "🥈 2着率",
      asc: false,
      fmt: p2,
      ok: (r) => r.games >= minGames,
    },
    {
      col: "last_avoid_rate",
      label: "🛡 ラス回避率",
      asc: false,
      fmt: p2,
      ok: (r) => r.games >= minGames,
    },
    {
      col: "max_win_streak",
      label: "🔥 最長連勝",
      asc: false,
      fmt: (v) => `${v} 連勝`,
    },
    {
      col: "max_last_streak",
      label: "💀 最長連続ラス",
      asc: false,
      fmt: (v) => `${v} 連続`,
    },
    {
      col: "max_second_streak",
      label: "😐 最長連続2着",
      asc: false,
      fmt: (v) => `${v} 連続`,
    },
    {
      col: "max_last_avoid_streak",
      label: "🛡️ 最長連続ラス回避",
      asc: false,
      fmt: (v) => `${v} 連続`,
    },
    {
      col: "max_no_top_streak",
      label: "😑 最長連続トップ無し",
      asc: false,
      fmt: (v) => `${v} 連続`,
    },
    {
      col: "four_win_count",
      label: "✨ 4連勝以上回数",
      asc: false,
      fmt: (v) => `${v} 回`,
    },
    {
      col: "five_win_count",
      label: "⭐ 5連勝以上回数",
      asc: false,
      fmt: (v) => `${v} 回`,
    },
    {
      col: "best100_avg",
      label: "🌟 ベスト100半荘 平均着順",
      asc: true,
      fmt: f3,
    },
    {
      col: "top_after_top_rate",
      label: "🔁 連勝確率",
      asc: false,
      fmt: p2,
      ok: (r) => n(r, "top_after_top_samples") >= 10,
    },
    {
      col: "second_after_second_rate",
      label: "🔄 連続2着率",
      asc: false,
      fmt: p2,
      ok: (r) => n(r, "second_after_second_samples") >= 10,
    },
    {
      col: "last_after_last_rate",
      label: "☠️ 連続ラス率",
      asc: false,
      fmt: p2,
      ok: (r) => n(r, "last_after_last_samples") >= 10,
    },
    ...["A客", "AS", "B客", "BS"].filter(has).map((t) => ({
      col: `avg_rank_${t}`,
      label: `🎯 平均着順 (${t})`,
      asc: true,
      fmt: f3,
      ok: (r: PlayerStat) => n(r, `games_${t}`) >= 10,
    })),
    ...SEATS.map((s) => ({
      col: `avg_rank_seat_${s}`,
      label: `💺 平均着順 (${s}席)`,
      asc: true,
      fmt: f3,
      ok: (r: PlayerStat) => n(r, `games_seat_${s}`) >= 10,
    })),
    {
      col: "レート",
      label: "🏅 レーティング",
      asc: false,
      fmt: (v) => `R${fx(v, 1)}`,
    },
    {
      col: "段位pt",
      label: "🎖️ 段位(累積pt)",
      asc: false,
      fmt: (v) => `${fx(v, 0)} pt`,
    },
  ];
  const out: { label: string; pos: number; value: string; total: number }[] =
    [];
  for (const d of defs) {
    const list = pool.filter(
      (r) => (!d.ok || d.ok(r)) && r[d.col] !== null && r[d.col] !== undefined,
    );
    if (!list.length) continue;
    // 同じ値どうしは名前の順 (Streamlit 版は並べ方の都合で同じ値の順番が決まっていない。そこだけは一致しないことがある)
    list.sort((a, b) =>
      d.asc
        ? Number(a[d.col]) - Number(b[d.col])
        : Number(b[d.col]) - Number(a[d.col]),
    );
    const i = list.findIndex((r) => r.name === target);
    if (i < 0 || i + 1 > topN) continue;
    out.push({
      label: d.label,
      pos: i + 1,
      value: d.fmt(Number(list[i][d.col])),
      total: list.length,
    });
  }
  return { cat, items: out };
}

// ===== 収支 (compute_profit_per_game_stats など) =====
export type ProfitRow = { name: string; ym: string; pt: number; memo: string };
export const PROFIT_RANK_MIN_GAMES = 20;

/** 名前 × 年月 (営業日の月) ごとの着順の回数 */
export function monthlyRanks(recs: Rec[]) {
  const m = new Map<string, [number, number, number]>();
  for (const r of recs) {
    if (![1, 2, 3].includes(r.rank) || !r.date) continue;
    const k = `${r.name}\t${r.date.slice(0, 7)}`;
    let c = m.get(k);
    if (!c) m.set(k, (c = [0, 0, 0]));
    c[r.rank - 1]++;
  }
  return m;
}

export type ProfitMonth = {
  name: string;
  ym: string;
  pt: number;
  c1: number;
  c2: number;
  c3: number;
  games: number;
  perGame: number | null;
};

export function profitMonthsWithGames(
  rows: ProfitRow[],
  mr: Map<string, [number, number, number]>,
): ProfitMonth[] {
  const sum = new Map<string, ProfitMonth>();
  for (const r of rows) {
    const k = `${r.name}\t${r.ym}`;
    const s = sum.get(k);
    if (s) s.pt += r.pt;
    else
      sum.set(k, {
        name: r.name,
        ym: r.ym,
        pt: r.pt,
        c1: 0,
        c2: 0,
        c3: 0,
        games: 0,
        perGame: null,
      });
  }
  for (const [k, s] of sum) {
    const c = mr.get(k) ?? [0, 0, 0];
    [s.c1, s.c2, s.c3] = c;
    s.games = c[0] + c[1] + c[2];
    s.perGame = s.games > 0 ? s.pt / s.games : null;
  }
  return [...sum.values()].sort((a, b) =>
    a.name < b.name
      ? -1
      : a.name > b.name
        ? 1
        : a.ym < b.ym
          ? -1
          : a.ym > b.ym
            ? 1
            : 0,
  );
}

export type ProfitStat = {
  name: string;
  total: number;
  months: number;
  bestMonth: number;
  worstMonth: number;
  avg: number;
  plusRate: number;
  games: number;
  perGame: number | null;
  avgRank: number | null;
  topRate: number | null;
  lastAvoid: number | null;
  bestPG: number | null;
  bestPGym: string | null;
  worstPG: number | null;
  worstPGym: string | null;
};

export function profitPerGameStats(
  rows: ProfitRow[],
  mr: Map<string, [number, number, number]>,
  minMonthGames = 10,
): ProfitStat[] {
  const d = profitMonthsWithGames(rows, mr);
  const by = new Map<string, ProfitMonth[]>();
  for (const x of d) {
    let a = by.get(x.name);
    if (!a) by.set(x.name, (a = []));
    a.push(x);
  }
  const out: ProfitStat[] = [];
  for (const [name, g] of by) {
    const total = g.reduce((a, x) => a + x.pt, 0);
    const games = g.reduce((a, x) => a + x.games, 0);
    const n1 = g.reduce((a, x) => a + x.c1, 0),
      n2 = g.reduce((a, x) => a + x.c2, 0),
      n3 = g.reduce((a, x) => a + x.c3, 0);
    const q = g.filter((x) => x.games >= minMonthGames && x.perGame !== null);
    let bestPG: number | null = null,
      bestPGym: string | null = null,
      worstPG: number | null = null,
      worstPGym: string | null = null;
    for (const x of q) {
      if (bestPG === null || x.perGame! > bestPG)
        [bestPG, bestPGym] = [x.perGame, x.ym];
      if (worstPG === null || x.perGame! < worstPG)
        [worstPG, worstPGym] = [x.perGame, x.ym];
    }
    out.push({
      name,
      total,
      months: g.length,
      bestMonth: Math.max(...g.map((x) => x.pt)),
      worstMonth: Math.min(...g.map((x) => x.pt)),
      avg: g.length ? Number(fx(total / g.length, 0)) : 0, // Python の round (ちょうど半分は偶数へ)
      plusRate: g.filter((x) => x.pt > 0).length / g.length,
      games,
      perGame: games > 0 ? total / games : null,
      avgRank: games > 0 ? (n1 + 2 * n2 + 3 * n3) / games : null,
      topRate: games > 0 ? n1 / games : null,
      lastAvoid: games > 0 ? (n1 + n2) / games : null,
      bestPG,
      bestPGym,
      worstPG,
      worstPGym,
    });
  }
  return out;
}
