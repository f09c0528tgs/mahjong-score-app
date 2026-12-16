import "server-only";
import { io } from "next/cache";
import { db, query } from "@/lib/db";
import {
  assignLogicalDates,
  closeTimesByDate,
  type Game,
  guessTypeFromName,
  logicalDateAt,
  normalizePlayType,
  nowJst,
  SEATS,
} from "./logic";
import { loadClosings, monthAgo } from "./data";

// 閲覧アプリ (Streamlit 版 main.py) のデータ。
// 全部の対局 (2万回以上) を読むのは約0.7秒かかるので、1回読んだら使い回す。
// 「データの指紋」(回数・いちばん新しい番号など) を毎回だけ確かめ、変わっていたら読み直す (Streamlit 版の _memo_by_data と同じ考え)。
// 重い集計 (レート・ランキング) も、同じ指紋の間は使い回す (memo)。

export type MemberFull = {
  name: string;
  type: string | null;
  registered: string;
  maxHan: number;
  maxHanDetail: string;
  maxHanOn: string;
  yakuman: number;
};
export type Profit = { name: string; ym: string; pt: number; memo: string };
/** 店の日ごとの利益 (daily_profits)。slot は "Day" (昼) / "Night" (夜) */
export type DailyProfit = {
  date: string;
  slot: string;
  mix: number;
  real: number;
};

export type ViewData = {
  key: string; // データの指紋
  games: Game[]; // 全部の対局 (論理日付付き・番号順)
  members: MemberFull[];
  profits: Profit[];
  daily: DailyProfit[];
  today: string; // 今日の営業日
};

// 対局は「回数・いちばん新しい番号・ログの番号」(直す・消すは必ずログを書く)、メンバーと収支は中身の検査値で見る
const FINGERPRINT_SQL = `SELECT (SELECT COUNT(*) FROM games), (SELECT MAX(id) FROM games), (SELECT MAX(id) FROM logs),
  (SELECT MAX(id) FROM day_closings),
  (SELECT CONCAT(COUNT(*), ':', COALESCE(BIT_XOR(CRC32(CONCAT_WS('|', name, play_type, registered_on, max_han, max_han_detail, max_han_on, yakuman_count))), 0)) FROM members),
  (SELECT CONCAT(COUNT(*), ':', COALESCE(BIT_XOR(CRC32(CONCAT_WS('|', player_name, month, profit_pt, memo))), 0)) FROM player_profits),
  (SELECT CONCAT(COUNT(*), ':', COALESCE(BIT_XOR(CRC32(CONCAT_WS('|', business_date, time_slot, mix_diff, real_profit))), 0)) FROM daily_profits)`;

// 3つの席を横に並べて読む (ドライバーは1回に1万行までしか返さないので、番号で区切って8000回ずつ)
const PAGE_SQL = `SELECT g.id, g.table_no, g.set_no, g.played_at, g.note,
  MAX(CASE WHEN s.seat='A' THEN s.player_name END), MAX(CASE WHEN s.seat='A' THEN s.play_type END), MAX(CASE WHEN s.seat='A' THEN s.rank_no END),
  MAX(CASE WHEN s.seat='B' THEN s.player_name END), MAX(CASE WHEN s.seat='B' THEN s.play_type END), MAX(CASE WHEN s.seat='B' THEN s.rank_no END),
  MAX(CASE WHEN s.seat='C' THEN s.player_name END), MAX(CASE WHEN s.seat='C' THEN s.play_type END), MAX(CASE WHEN s.seat='C' THEN s.rank_no END)
  FROM games g JOIN game_seats s ON s.game_id = g.id WHERE g.id > ? GROUP BY g.id ORDER BY g.id LIMIT 8000`;

async function loadAllGames(): Promise<Game[]> {
  const out: Game[] = [];
  let after = 0;
  for (;;) {
    const rows = (await db().execute(PAGE_SQL, [after], {
      arrayMode: true,
    })) as unknown[][];
    for (const r of rows) {
      const seat = (i: number) => ({
        name: String(r[5 + i * 3] ?? "").trim(),
        type: String(r[6 + i * 3] ?? ""),
        rank: Number(r[7 + i * 3]) || 0,
      });
      out.push({
        id: Number(r[0]),
        table: Number(r[1]),
        set: Number(r[2]),
        at: String(r[3]),
        note: String(r[4] ?? ""),
        seats: { A: seat(0), B: seat(1), C: seat(2) },
      });
    }
    if (rows.length < 8000) break;
    after = out[out.length - 1].id;
  }
  return out;
}

async function loadMembersFull(): Promise<MemberFull[]> {
  const rows = await query<{
    name: string;
    play_type: string | null;
    registered_on: string | null;
    max_han: number | null;
    max_han_detail: string | null;
    max_han_on: string | null;
    yakuman_count: number;
  }>(
    "SELECT name, play_type, registered_on, max_han, max_han_detail, max_han_on, yakuman_count FROM members ORDER BY id",
  );
  return rows.map((r) => ({
    name: String(r.name).trim(),
    type: r.play_type ? String(r.play_type) : null,
    registered: r.registered_on ? String(r.registered_on).slice(0, 10) : "",
    maxHan: Number(r.max_han) || 0,
    maxHanDetail: String(r.max_han_detail ?? ""),
    maxHanOn: r.max_han_on
      ? String(r.max_han_on).slice(0, 10).replaceAll("-", "/")
      : "",
    yakuman: Number(r.yakuman_count) || 0,
  }));
}

async function loadProfits(): Promise<Profit[]> {
  const rows = await query<{
    player_name: string;
    month: string;
    profit_pt: number;
    memo: string;
  }>("SELECT player_name, month, profit_pt, memo FROM player_profits");
  return rows
    .map((r) => ({
      name: String(r.player_name).trim(),
      ym: String(r.month),
      pt: Number(r.profit_pt) || 0,
      memo: String(r.memo ?? ""),
    }))
    .filter((r) => r.name && r.ym);
}

async function loadDaily(): Promise<DailyProfit[]> {
  const rows = await query<{
    business_date: string;
    time_slot: string;
    mix_diff: number | null;
    real_profit: number | null;
  }>(
    "SELECT business_date, time_slot, mix_diff, real_profit FROM daily_profits ORDER BY business_date, time_slot",
  );
  return rows.map((r) => ({
    date: String(r.business_date).slice(0, 10),
    slot: String(r.time_slot ?? ""),
    mix: Number(r.mix_diff) || 0,
    real: Number(r.real_profit) || 0,
  }));
}

let cache: { key: string; data: Promise<Omit<ViewData, "today">> } | null =
  null;

/** 閲覧アプリのデータ一式 (データが変わっていなければ前回のものを使う) */
export async function loadView(): Promise<ViewData> {
  await io(); // 「ここは毎回読む」と Next.js に伝える
  const fp = (await db().execute(FINGERPRINT_SQL, [], {
    arrayMode: true,
  })) as unknown[][];
  const key = (fp[0] ?? []).map(String).join("|");
  if (!cache || cache.key !== key) {
    const data = (async () => {
      const [games, closings, members, profits, daily] = await Promise.all([
        loadAllGames(),
        loadClosings(),
        loadMembersFull(),
        loadProfits(),
        loadDaily(),
      ]);
      const ct = closeTimesByDate(closings);
      return {
        key,
        games: assignLogicalDates(games, ct),
        members,
        profits,
        daily,
        closings,
        ct,
      };
    })();
    cache = { key, data };
    data.catch(() => {
      if (cache?.data === data) cache = null;
    });
  }
  const d = (await cache.data) as Omit<ViewData, "today"> & {
    ct: ReturnType<typeof closeTimesByDate>;
  };
  const now = nowJst();
  const recent = d.games.slice(-300).map((g) => g.at);
  return {
    key: d.key,
    games: d.games,
    members: d.members,
    profits: d.profits,
    daily: d.daily,
    today: logicalDateAt(now, recent, d.ct),
  };
}

const memoStore = new Map<string, { key: string; value: unknown }>();
/** 重い集計を、同じデータの間は使い回す (name: 集計の名前と引数) */
export function memo<T>(v: ViewData, name: string, fn: () => T): T {
  const hit = memoStore.get(name);
  if (hit && hit.key === v.key) return hit.value as T;
  const value = fn();
  if (memoStore.size > 300) memoStore.clear();
  memoStore.set(name, { key: v.key, value });
  return value;
}

/** 名前の一覧 (Streamlit 版 get_all_member_names と同じ: 最後に打ったのが新しい順。打っていない登録者は最後) */
export function allNames(v: ViewData) {
  return memo(v, "allNames", () => {
    const last = new Map<string, string>();
    for (const g of v.games)
      for (const s of SEATS) {
        const n = g.seats[s].name;
        if (n && (!last.has(n) || g.at > last.get(n)!)) last.set(n, g.at);
      }
    const list = v.members.map((m) => ({
      n: m.name,
      t: last.get(m.name) ?? "1900-01-01",
    }));
    const reg = new Set(v.members.map((m) => m.name));
    for (const [n, t] of last) if (!reg.has(n)) list.push({ n, t });
    // 同じ時刻なら元の並び (登録順 → 打った順) のまま (Python の sorted と同じく安定)
    return list
      .map((x, i) => ({ ...x, i }))
      .sort((a, b) => (a.t < b.t ? 1 : a.t > b.t ? -1 : a.i - b.i))
      .map((x) => x.n);
  });
}

/** 名前を選ぶシートに出す情報 (Streamlit 版 _name_sheet_info と同じ。タイプはメンバー登録 → 前回の対局) */
export function nameSheetInfo(v: ViewData) {
  return memo(v, "nameSheet:" + v.today, () => {
    const types: Record<string, string> = {};
    const recent: string[] = [];
    const month: string[] = [];
    const since = monthAgo(v.today);
    const seenR = new Set<string>(),
      seenM = new Set<string>();
    const sorted = [...v.games].sort((a, b) =>
      a.at < b.at ? 1 : a.at > b.at ? -1 : b.id - a.id,
    );
    for (const g of sorted)
      for (const s of SEATS) {
        const { name, type } = g.seats[s];
        if (!name) continue;
        if (!(name in types)) {
          const t = normalizePlayType(type);
          if (t) types[name] = t;
        }
        if (g.date === v.today && !seenR.has(name)) {
          seenR.add(name);
          recent.push(name);
        }
        if (
          g.date &&
          g.date >= since &&
          g.date <= v.today &&
          !seenM.has(name)
        ) {
          seenM.add(name);
          month.push(name);
        }
      }
    for (const m of [...v.members].reverse()) {
      const t = normalizePlayType(m.type);
      if (t) types[m.name] = t;
    }
    return { types, recent, month };
  });
}

/** 名前ごとのタイプ (分からなければ名前から推測) */
export function typesFor(v: ViewData, names: string[]) {
  const info = nameSheetInfo(v);
  return Object.fromEntries(
    names.map((n) => [n, info.types[n] ?? guessTypeFromName(n)]),
  );
}
