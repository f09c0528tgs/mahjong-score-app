import "server-only";
import { query } from "@/lib/db";
import {
  addDays,
  assignLogicalDates,
  closeTimesByDate,
  type Closing,
  type Fee,
  type Game,
  guessTypeFromName,
  logicalDateAt,
  normalizePlayType,
  nowJst,
  SEATS,
  type Seat,
} from "./logic";

// データベースから読む部品 (サーバーだけで使う)。
// 入力アプリの画面は、ほかの端末の入力もすぐ見えるよう、毎回データベースから読む (使い回さない)。
// 全部の対局を読む重いもの (過去の日付の一覧など) だけ使い回し、書き込んだら updateTag("pine") で捨てる。

export const PINE_TAG = "pine";

type GameRow = {
  id: number;
  table_no: number;
  set_no: number;
  played_at: string;
  note: string;
  seat: Seat;
  player_name: string;
  play_type: string;
  rank_no: number;
};

const GAME_SQL = `SELECT g.id, g.table_no, g.set_no, g.played_at, g.note, s.seat, s.player_name, s.play_type, s.rank_no
  FROM games g JOIN game_seats s ON s.game_id = g.id`;

function rowsToGames(rows: GameRow[]): Game[] {
  const map = new Map<number, Game>();
  for (const r of rows) {
    const id = Number(r.id);
    let g = map.get(id);
    if (!g) {
      g = {
        id,
        table: Number(r.table_no),
        set: Number(r.set_no),
        at: String(r.played_at),
        note: String(r.note ?? ""),
        seats: {
          A: { name: "", type: "", rank: 0 },
          B: { name: "", type: "", rank: 0 },
          C: { name: "", type: "", rank: 0 },
        },
      };
      map.set(id, g);
    }
    g.seats[r.seat] = { name: String(r.player_name ?? "").trim(), type: String(r.play_type ?? ""), rank: Number(r.rank_no) || 0 };
  }
  return [...map.values()].sort((a, b) => a.id - b.id);
}

/** 日時 from 以降 (〜 to より前) の対局 */
export async function loadGamesBetween(from: string, to?: string): Promise<Game[]> {
  const rows = await query<GameRow>(
    `${GAME_SQL} WHERE g.played_at >= ?${to ? " AND g.played_at < ?" : ""} ORDER BY g.id, s.seat`,
    to ? [from, to] : [from],
  );
  return rowsToGames(rows);
}

export async function loadGameById(id: number): Promise<Game | null> {
  const rows = await query<GameRow>(`${GAME_SQL} WHERE g.id = ? ORDER BY s.seat`, [id]);
  return rowsToGames(rows)[0] ?? null;
}

export async function loadFees(): Promise<Fee[]> {
  const rows = await query<{ id: number; collected_at: string; table_no: number; last_game_id: number; chips: number; breakdown: string }>(
    "SELECT id, collected_at, table_no, last_game_id, chips, breakdown FROM fee_collections ORDER BY id",
  );
  return rows.map((r) => ({
    id: Number(r.id), at: String(r.collected_at), table: Number(r.table_no), last: Number(r.last_game_id),
    chips: Number(r.chips), breakdown: String(r.breakdown ?? ""),
  }));
}

export async function loadClosings(): Promise<Closing[]> {
  const rows = await query<{ id: number; closed_at: string; business_date: string; kind: string; last_game_id: number; games: number }>(
    "SELECT id, closed_at, business_date, kind, last_game_id, games FROM day_closings ORDER BY id",
  );
  return rows.map((r) => ({
    id: Number(r.id), at: String(r.closed_at), date: String(r.business_date).slice(0, 10), kind: String(r.kind),
    last: Number(r.last_game_id), games: Number(r.games),
  }));
}

export type Member = { id: number; name: string; type: string | null; registered: string };
export async function loadMembers(): Promise<Member[]> {
  const rows = await query<{ id: number; name: string; play_type: string | null; registered_on: string | null }>(
    "SELECT id, name, play_type, registered_on FROM members ORDER BY id",
  );
  return rows.map((r) => ({
    id: Number(r.id), name: String(r.name).trim(), type: r.play_type ? String(r.play_type) : null,
    registered: r.registered_on ? String(r.registered_on).slice(0, 10) : "",
  }));
}

/** 各プレイヤーが最後の対局で使ったタイプ */
export async function lastPlayedTypes(): Promise<Record<string, string>> {
  const rows = await query<{ player_name: string; play_type: string }>(
    `SELECT s.player_name, s.play_type FROM game_seats s
       JOIN (SELECT player_name, MAX(game_id) AS gid FROM game_seats GROUP BY player_name) m
         ON m.player_name = s.player_name AND m.gid = s.game_id`,
  );
  const out: Record<string, string> = {};
  for (const r of rows) {
    const t = normalizePlayType(r.play_type);
    if (t) out[String(r.player_name).trim()] = t;
  }
  return out;
}

/** 名前ごとの自動のタイプ (メンバー登録 → 前回の対局 → 名前から推測) と出どころ */
export function resolveTypes(members: Member[], last: Record<string, string>) {
  const types: Record<string, string> = {};
  const src: Record<string, string> = {};
  for (const m of members) {
    const mt = normalizePlayType(m.type);
    if (mt) {
      types[m.name] = mt;
      src[m.name] = "メンバー登録";
    } else if (last[m.name]) {
      types[m.name] = last[m.name];
      src[m.name] = "前回の対局";
    } else {
      types[m.name] = guessTypeFromName(m.name);
      src[m.name] = "名前から推測";
    }
  }
  return { types, src };
}

/** 今日 (今の営業日) と、その判断に使った対局 (論理日付付き。3日前から) */
export async function loadRecent(closings: Closing[], days = 3) {
  const now = nowJst();
  const from = addDays(now.slice(0, 10), -days) + " 00:00:00";
  const ct = closeTimesByDate(closings);
  const games = assignLogicalDates(await loadGamesBetween(from), ct);
  const today = logicalDateAt(now, games.map((g) => g.at), ct);
  return { now, today, games, ct };
}

/** ある営業日の対局 (前後の日も読んで論理日付を決めてから絞る) */
export async function loadDayGames(date: string, closings: Closing[]) {
  const ct = closeTimesByDate(closings);
  const games = assignLogicalDates(await loadGamesBetween(addDays(date, -2) + " 00:00:00", addDays(date, 3) + " 00:00:00"), ct);
  return games.filter((g) => g.date === date);
}

/** 対局のある営業日の一覧 (新しい順)。
 * 全部の対局を読むと重いので「日時 − 9時間」の日付で数える (正午までの持ち越しで、対局が0回の日が混ざることがまれにある。
 * その日を選ぶと「この日の対局データはありません」と出る) */
export async function loadAllDates(): Promise<string[]> {
  const rows = await query<{ d: string }>(
    "SELECT DISTINCT DATE(DATE_SUB(played_at, INTERVAL 9 HOUR)) AS d FROM games ORDER BY d DESC",
  );
  return rows.map((r) => String(r.d).slice(0, 10));
}

/** 日時 from 以降に打った人 (最後に打ったのが新しい順) */
export async function namesSince(from: string): Promise<string[]> {
  const rows = await query<{ player_name: string }>(
    `SELECT s.player_name, MAX(g.played_at) AS t, MAX(g.id) AS i FROM game_seats s JOIN games g ON g.id = s.game_id
      WHERE g.played_at >= ? GROUP BY s.player_name ORDER BY t DESC, i DESC`,
    [from],
  );
  return rows.map((r) => String(r.player_name).trim()).filter(Boolean);
}

export type Snapshot = {
  now: string;
  today: string;
  games: Game[]; // 今日 (今の営業日) の対局
  fees: Fee[]; // 今日の対局にかかわる集金
  closings: Closing[]; // 今日の締め
  members: { name: string; type: string | null; registered: string }[]; // 登録順
  types: Record<string, string>; // 名前ごとの自動のタイプ
  typeSrc: Record<string, string>; // その出どころ
  month: string[]; // 直近1ヶ月で打った人
  dates: string[]; // 過去の着順表に出す日 (新しい順・今日より前)
};

/** その日の対局にかかわる集金だけ (区切りは番号で比べるので、それより前の集金は要らない) */
export function feesFor(games: Game[], fees: Fee[]) {
  if (!games.length) return [];
  const lo = Math.min(...games.map((g) => g.id));
  return fees.filter((f) => f.last >= lo);
}

/** 入力アプリの画面に渡すデータ一式 */
export async function loadInputSnapshot(): Promise<Snapshot> {
  const [closings, fees, members, last] = await Promise.all([loadClosings(), loadFees(), loadMembers(), lastPlayedTypes()]);
  const { now, today, games } = await loadRecent(closings);
  const day = games.filter((g) => g.date === today);
  const [month, dates] = await Promise.all([namesSince(monthAgo(today) + " 09:00:00"), loadAllDates()]);
  const { types, src } = resolveTypes(members, last);
  return {
    now, today, games: day, fees: feesFor(day, fees), closings: closings.filter((c) => c.date === today),
    members: members.map((m) => ({ name: m.name, type: m.type, registered: m.registered })),
    types, typeSrc: src, month, dates: dates.filter((d) => d < today),
  };
}

/** 過去の1日分 */
export async function loadDaySnapshot(date: string) {
  const [closings, fees] = await Promise.all([loadClosings(), loadFees()]);
  const games = await loadDayGames(date, closings);
  return { games, fees: feesFor(games, fees), closings: closings.filter((c) => c.date === date) };
}

/** 直近1ヶ月 (1ヶ月前の同じ日〜今日の営業日) に打った人。最後に打ったのが新しい順 */
export function recentNames(games: Game[]) {
  const sorted = [...games].sort((a, b) => (a.at < b.at ? 1 : a.at > b.at ? -1 : b.id - a.id));
  const out: string[] = [];
  const seen = new Set<string>();
  for (const g of sorted)
    for (const s of SEATS) {
      const n = g.seats[s].name;
      if (n && !seen.has(n)) {
        seen.add(n);
        out.push(n);
      }
    }
  return out;
}

export function monthAgo(date: string) {
  // pandas の DateOffset(months=1) と同じく、無い日 (3/31 → 2/31) は月末にそろえる
  const [y, m, d] = date.split("-").map(Number);
  const py = m === 1 ? y - 1 : y, pm = m === 1 ? 12 : m - 1;
  const last = new Date(Date.UTC(py, pm, 0)).getUTCDate();
  return `${py}-${String(pm).padStart(2, "0")}-${String(Math.min(d, last)).padStart(2, "0")}`;
}
