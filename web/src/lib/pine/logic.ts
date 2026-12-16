// ぱいん成績管理の決まりごと (Streamlit 版の ranking_view.py / main.py と同じ)。
// 画面 (ブラウザ) とサーバーの両方から使うので、データベースには触らない。
// 日時はすべて日本時間の文字 "2026-12-15 21:44:09" のまま扱う (タイムゾーンのずれを起こさないため)。

export const SEATS = ["A", "B", "C"] as const;
export type Seat = (typeof SEATS)[number];
export const SEAT_LABELS: Record<Seat, string> = { A: "A席", B: "B席", C: "C席" };

export const TYPE_BUTTON_ORDER = ["A客", "B客", "AS", "BS"] as const;
export type PlayType = (typeof TYPE_BUTTON_ORDER)[number];
export const TYPE_LABELS: Record<string, string> = { A客: "A客", B客: "B客", AS: "Aスタッフ", BS: "Bスタッフ" };
export const TYPE_SHORT: Record<string, string> = { A客: "A客", B客: "B客", AS: "AS", BS: "BS" };

// ゲーム代: トップを取った人が払う枚数
export const GAME_FEE_TABLE: Record<string, number> = { A客: 3, B客: 4, AS: 1, BS: 1 };

// 備考によるゲーム代の値引き (ゲーム代バック)
export const NOTE_DISCOUNTS: Record<string, number> = { 東１終了: 1, "２人飛ばし": 2, "５連勝〜": 5 };
export const MEMO_OPTIONS = Object.keys(NOTE_DISCOUNTS);
export const MEMO_SEP = "、";
export const NOTE_SHORT: Record<string, string> = { 東１終了: "東１", "２人飛ばし": "２飛", "５連勝〜": "５連" };

export const CLOSE_MID = "中間締め";
export const CLOSE_DAY = "1日締め";
export const AS_BACK_EVERY = 6; // Aスタッフゲームバック: 同じ人が Aスタッフとして6回打つごとに1枚
export const PAPER_CHUNK = 20; // 着順表の1列の回数

// 卓ごとの色と印
export const TABLE_MARKS = ["🔵", "🟠", "🟢", "🟣", "🔴", "🟤", "⚫", "🟡"];
export const TABLE_COLORS = ["#3f6597", "#a85a1f", "#2f7449", "#7c4593", "#a83a3a", "#6b4a2f", "#3d3d3d", "#8a6d00"];
export const tableMark = (t: number) => TABLE_MARKS[(t - 1) % TABLE_MARKS.length];
export const tableColor = (t: number) => TABLE_COLORS[(t - 1) % TABLE_COLORS.length];

// ---------- データの形 ----------
export type SeatRec = { name: string; type: string; rank: number };
export type Game = {
  id: number; // 内部用の通し番号 (スプレッドシートの GameNo にあたる)
  table: number;
  set: number;
  at: string; // 記録した日時 "YYYY-MM-DD HH:MM:SS"
  note: string;
  seats: Record<Seat, SeatRec>;
  date?: string; // 論理日付 (営業日) "YYYY-MM-DD"
};
export type Fee = { id: number; at: string; table: number; last: number; chips: number; breakdown: string };
export type Closing = {
  id: number;
  at: string;
  date: string;
  kind: string;
  last: number;
  games: number;
};

// ---------- 時刻の部品 (日本時間の文字を、UTC とみなして数にする) ----------
const HOUR = 3600_000;
const DAY = 86400_000;
export const LOGICAL_DAY_HOUR = 9; // 営業日の切り替え時刻
export const LOGICAL_CARRY_HOURS = 3; // 1日締めの前なら 9:00〜12:00 は前の日

export function toMs(s: string): number {
  const m = /^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?/.exec(String(s ?? "").trim());
  if (!m) return NaN;
  return Date.UTC(+m[1], +m[2] - 1, +m[3], +(m[4] ?? 0), +(m[5] ?? 0), +(m[6] ?? 0));
}
const pad = (n: number) => String(n).padStart(2, "0");
export function msToDate(ms: number) {
  const d = new Date(ms);
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
}
export function msToDateTime(ms: number) {
  const d = new Date(ms);
  return `${msToDate(ms)} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}`;
}
export const addDays = (date: string, n: number) => msToDate(toMs(date) + n * DAY);
/** 今の日本時間 "YYYY-MM-DD HH:MM:SS" */
export const nowJst = () => msToDateTime(Date.now() + 9 * HOUR);
/** "HH:MM" (読めなければ空) */
export function hhmm(s: string | null | undefined) {
  const ms = toMs(String(s ?? ""));
  if (Number.isNaN(ms)) return "";
  const d = new Date(ms);
  return `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`;
}
/** "12/8 06:19" */
export function mdHm(s: string) {
  const ms = toMs(s);
  if (Number.isNaN(ms)) return "";
  const d = new Date(ms);
  return `${d.getUTCMonth() + 1}/${d.getUTCDate()} ${hhmm(s)}`;
}
export const WEEKDAYS = ["日", "月", "火", "水", "木", "金", "土"];
export const weekday = (date: string) => WEEKDAYS[new Date(toMs(date)).getUTCDay()];
/** "2026年12月05日" */
export function jpDate(date: string) {
  const [y, m, d] = date.split("-");
  return `${y}年${m}月${d}日`;
}

// ---------- 論理日付 (営業日) ----------
// 営業日は朝9時で切り替わる。ただし前の日の1日締めがまだなら 9:00〜12:00 の対局は前の日のまま。
// 1日締めをしたら、9時前でもその時点で次の日に切り替わる。締めと同じ分の回は LastGameNo より大きい番号なら締めたあと。
export type CloseTimes = Map<string, { t: number; last: number | null }>;

export function closeTimesByDate(closings: Closing[]): CloseTimes {
  const out: CloseTimes = new Map();
  for (const c of closings) {
    if (c.kind !== CLOSE_DAY) continue;
    const t = toMs(c.at);
    if (Number.isNaN(t) || !c.date) continue;
    const cur = out.get(c.date);
    if (!cur || t < cur.t) out.set(c.date, { t, last: c.last ?? null });
  }
  return out;
}

function isAfterClose(t: number, no: number | null | undefined, day: string, ct: CloseTimes) {
  const c = ct.get(day);
  if (!c) return false;
  if (c.t <= t) return true;
  if (c.last == null || no == null || no <= 0) return false;
  const floorMin = c.t - (c.t % 60_000);
  return t >= floorMin && no > c.last;
}

function carryInfo(times: number[]) {
  const base = times.map((t) => msToDate(t - LOGICAL_DAY_HOUR * HOUR));
  const carry = times.map((t) => new Date(t - LOGICAL_DAY_HOUR * HOUR).getUTCHours() < LOGICAL_CARRY_HOURS);
  const open = new Set(base.filter((_, i) => !carry[i]));
  return { base, carry, open };
}

function carriedDate(t: number, base: string, open: Set<string>, ct: CloseTimes, no?: number | null) {
  const prev = addDays(base, -1);
  if (!open.has(prev)) return base;
  if (isAfterClose(t, no, prev, ct)) return base;
  return prev;
}

function afterClose(t: number, d: string, ct: CloseTimes, no?: number | null) {
  for (let i = 0; i < 3; i++) {
    if (!isAfterClose(t, no, d, ct)) break;
    d = addDays(d, 1);
  }
  return d;
}

/** 対局に論理日付を付ける (games は前の日の対局も含めて渡すこと) */
export function assignLogicalDates<T extends { at: string; id: number; date?: string }>(games: T[], ct: CloseTimes): T[] {
  const times = games.map((g) => toMs(g.at));
  const { base, carry, open } = carryInfo(times.filter((t) => !Number.isNaN(t)));
  let k = 0;
  return games.map((g, i) => {
    const t = times[i];
    if (Number.isNaN(t)) return { ...g, date: "1900-01-01" };
    const b = base[k], c = carry[k];
    k++;
    let d = c ? carriedDate(t, b, open, ct, g.id) : b;
    if (ct.size && ct.has(d)) d = afterClose(t, d, ct, g.id);
    return { ...g, date: d };
  });
}

/** 時刻 at の論理日付 (gameTimes は今までの対局の日時) */
export function logicalDateAt(at: string, gameTimes: string[], ct: CloseTimes) {
  const t = toMs(at);
  const shifted = t - LOGICAL_DAY_HOUR * HOUR;
  let d = msToDate(shifted);
  if (new Date(shifted).getUTCHours() < LOGICAL_CARRY_HOURS && gameTimes.length) {
    const { open } = carryInfo(gameTimes.map(toMs).filter((x) => !Number.isNaN(x)));
    d = carriedDate(t, d, open, ct);
  }
  return afterClose(t, d, ct);
}

// ---------- 名前・タイプ ----------
const ZEN2HAN: Record<string, string> = Object.fromEntries(
  [..."ＡＢＣＳａｂｃｓ０１２３４５６７８９"].map((c, i) => [c, "ABCSabcs0123456789"[i]]),
);
const toHan = (s: string) => [...s].map((c) => ZEN2HAN[c] ?? c).join("");

/** タイプの表記ゆれを A客 / AS / B客 / BS にそろえる。読めなければ null */
export function normalizePlayType(tp: unknown): PlayType | null {
  let s = String(tp ?? "").trim();
  if (!s) return null;
  s = toHan(s).replace(/[ 　]/g, "").toUpperCase().replace(/[（(].*?[)）]/g, "");
  if (!s) return null;
  if (["A客", "A", "AK", "ACLIENT"].includes(s)) return "A客";
  if (["B客", "B", "BK", "BCLIENT"].includes(s)) return "B客";
  if (["AS", "ASTAFF", "Aスタッフ"].includes(s)) return "AS";
  if (["BS", "BSTAFF", "Bスタッフ"].includes(s)) return "BS";
  if (s.startsWith("A") && s.endsWith("S")) return "AS";
  if (s.startsWith("B") && s.endsWith("S")) return "BS";
  if (s.startsWith("A")) return "A客";
  if (s.startsWith("B")) return "B客";
  return null;
}

/** 名前の最後の文字からタイプを推測する (最後の手段) */
export function guessTypeFromName(name: string): PlayType {
  const n = toHan(String(name).trim()).toUpperCase();
  if (n.endsWith("BS")) return "BS";
  if (n.endsWith("S")) return "AS";
  if (n.endsWith("B")) return "B客";
  return "A客";
}

/** 画面に出す名前 (かっこの中の読みがなを出さない) */
export function displayName(nm: string | null | undefined): string {
  const s = String(nm ?? "");
  const out = s.replace(/\s*[（(][^（()）]*[）)]\s*/g, "").trim();
  return out || s;
}

/** 名前を選ぶ一覧用 {名前: 表示名}。かっこを除くと同じになる人どうしは元の名前のまま */
export function displayNames(names: string[]): Record<string, string> {
  const short = Object.fromEntries(names.map((n) => [n, displayName(n)]));
  const count: Record<string, number> = {};
  for (const v of Object.values(short)) count[v] = (count[v] ?? 0) + 1;
  return Object.fromEntries(Object.entries(short).filter(([n, v]) => v !== n && count[v] === 1));
}

// ---------- 備考 ----------
export function normalizeNote(note: unknown) {
  let s = String(note ?? "");
  s = s.replace(/[0-9]/g, (c) => String.fromCharCode(c.charCodeAt(0) + 0xfee0)).replace(/[~～]/g, "〜");
  return s.replace(/東発終了|東初終了/g, "東１終了");
}
export function noteTags(note: unknown) {
  const s = normalizeNote(note);
  return MEMO_OPTIONS.filter((t) => s.includes(t));
}
export const noteDiscount = (note: unknown) => noteTags(note).reduce((a, t) => a + NOTE_DISCOUNTS[t], 0);

// ---------- ゲーム代 ----------
export type FeeInfo = {
  games: number;
  lines: [string, number, number, number][];
  discounts: [string, number, number, number][];
  gross: number;
  discount: number;
  total: number;
  unknown: number;
};

export function calcGameFee(games: Game[]): FeeInfo {
  const tops: Record<string, number> = { A客: 0, B客: 0, AS: 0, BS: 0 };
  const disc: Record<string, number> = Object.fromEntries(MEMO_OPTIONS.map((t) => [t, 0]));
  let unknown = 0;
  for (const g of games) {
    for (const t of noteTags(g.note)) disc[t]++;
    for (const s of SEATS) {
      if (g.seats[s].rank !== 1) continue;
      const t = normalizePlayType(g.seats[s].type);
      if (t) tops[t]++;
      else unknown++;
    }
  }
  const lines = TYPE_BUTTON_ORDER.filter((t) => tops[t] > 0).map(
    (t) => [t, tops[t], GAME_FEE_TABLE[t], tops[t] * GAME_FEE_TABLE[t]] as [string, number, number, number],
  );
  const discounts = MEMO_OPTIONS.filter((t) => disc[t] > 0).map(
    (t) => [t, disc[t], NOTE_DISCOUNTS[t], disc[t] * NOTE_DISCOUNTS[t]] as [string, number, number, number],
  );
  const gross = lines.reduce((a, l) => a + l[3], 0);
  const discount = discounts.reduce((a, d) => a + d[3], 0);
  return { games: games.length, lines, discounts, gross, discount, total: gross - discount, unknown };
}

export function feeBreakdownText(info: FeeInfo, sep = "、") {
  const parts = info.lines.map(([t, n, unit, sub]) => `${TYPE_LABELS[t]}トップ ${n}回×${unit}枚=${sub}枚`);
  parts.push(...info.discounts.map(([t, n, unit, sub]) => `値引き ${t} ${n}回×${unit}枚=−${sub}枚`));
  if (info.unknown) parts.push(`タイプ不明のトップ ${info.unknown}回（0枚で計算）`);
  return parts.join(sep);
}

export function countTops(games: Game[]) {
  const tops: Record<string, number> = { A客: 0, B客: 0, AS: 0, BS: 0 };
  let unknown = 0;
  for (const g of games)
    for (const s of SEATS) {
      if (g.seats[s].rank !== 1) continue;
      const t = normalizePlayType(g.seats[s].type);
      if (t) tops[t]++;
      else unknown++;
    }
  return { games: games.length, tops, unknown };
}

/** 指定卓の集金 (区切り) を LastGameNo の順に */
export const feeCuts = (fees: Fee[], table: number) =>
  fees.filter((f) => f.table === table).sort((a, b) => a.last - b.last);

/** 卓・SetNo・番号の順 */
export const sortDay = (games: Game[]) =>
  [...games].sort((a, b) => a.table - b.table || a.set - b.set || a.id - b.id);

/** まだゲーム代を集めていない回 (その卓の最後の区切りより後) */
export function openSectionGames(dayGames: Game[], fees: Fee[], table: number) {
  const cuts = feeCuts(fees, table);
  let g = dayGames.filter((x) => x.table === table);
  if (cuts.length) g = g.filter((x) => x.id > cuts[cuts.length - 1].last);
  return g.sort((a, b) => a.id - b.id);
}

export type OrderedGame = Game & { sec: number; no: number };
/** 着順表に出す順 (区切り → セット → 日時 → 番号)。sec = 区切り番号、no = 表の「回」 */
export function sheetOrder(tableGames: Game[], cuts: Fee[]): OrderedGame[] {
  const nos = cuts.map((c) => c.last).sort((a, b) => a - b);
  const secOf = (id: number) => {
    let lo = 0, hi = nos.length;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (nos[mid] < id) lo = mid + 1;
      else hi = mid;
    }
    return lo;
  };
  return tableGames
    .map((g) => ({ ...g, sec: secOf(g.id), no: 0 }))
    .sort((a, b) => a.sec - b.sec || a.set - b.set || toMs(a.at) - toMs(b.at) || a.id - b.id)
    .map((g, i) => ({ ...g, no: i + 1 }));
}

// ---------- 締めの A・B の表 ----------
export type AbGroup = { guest: number; staff: number; tops: number; fee: number; disc: number };
export function abStats(games: Game[]) {
  const out: Record<"A" | "B" | "?", AbGroup> = {
    A: { guest: 0, staff: 0, tops: 0, fee: 0, disc: 0 },
    B: { guest: 0, staff: 0, tops: 0, fee: 0, disc: 0 },
    "?": { guest: 0, staff: 0, tops: 0, fee: 0, disc: 0 },
  };
  for (const g of games) {
    const top = SEATS.find((s) => g.seats[s].rank === 1);
    if (!top) continue;
    const t = normalizePlayType(g.seats[top].type);
    const grp = t === "A客" || t === "AS" ? "A" : t === "B客" || t === "BS" ? "B" : "?";
    const o = out[grp];
    o.tops++;
    if (t === "A客" || t === "B客") o.guest++;
    else if (t === "AS" || t === "BS") o.staff++;
    const d = noteDiscount(g.note);
    o.fee += (t ? GAME_FEE_TABLE[t] : 0) - d;
    o.disc += d;
  }
  return out;
}

function asCounts(games: Game[]) {
  const c: Record<string, number> = {};
  for (const g of games)
    for (const s of SEATS) {
      const n = g.seats[s].name.trim();
      if (n && normalizePlayType(g.seats[s].type) === "AS") c[n] = (c[n] ?? 0) + 1;
    }
  return c;
}

/** Aスタッフゲームバック。回数は1日通しで数える (before = その日のこの範囲より前の対局) */
export function asBack(games: Game[], before?: Game[]) {
  const now = asCounts(games);
  const prev = before ? asCounts(before) : {};
  const people = Object.entries(now).map(([n, c]) => {
    const b = prev[n] ?? 0;
    return { name: n, count: c, before: b, chips: Math.floor((b + c) / AS_BACK_EVERY) - Math.floor(b / AS_BACK_EVERY) };
  });
  people.sort((a, b) => b.count + b.before - (a.count + a.before));
  return { total: people.reduce((a, p) => a + p.chips, 0), people };
}

// ---------- その日の人ごとの打数 ----------
export function dayPlayerStats(games: Game[]) {
  const st = new Map<string, { games: number; r: [number, number, number]; types: Record<string, number> }>();
  for (const g of games)
    for (const s of SEATS) {
      const nm = g.seats[s].name.trim();
      if (!nm) continue;
      const v = st.get(nm) ?? { games: 0, r: [0, 0, 0] as [number, number, number], types: {} };
      v.games++;
      const rk = g.seats[s].rank;
      if (rk >= 1 && rk <= 3) v.r[rk - 1]++;
      const tp = normalizePlayType(g.seats[s].type);
      if (tp) v.types[tp] = (v.types[tp] ?? 0) + 1;
      st.set(nm, v);
    }
  const out = [...st.entries()].map(([nm, v]) => {
    const tp = Object.entries(v.types).sort((a, b) => b[1] - a[1])[0]?.[0] ?? "";
    return { name: nm, type: tp, games: v.games, r1: v.r[0], r2: v.r[1], r3: v.r[2] };
  });
  out.sort((a, b) => b.games - a.games || b.r1 - a.r1 || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  return out;
}

/** 1回分を文字にする (ログ用)。例: 'A席 田中(A客) 1着 / B席 … / 備考 東１終了' */
export function gameText(
  g: Pick<Game, "seats" | "note">,
  over?: { ranks?: Partial<Record<Seat, number>>; names?: Partial<Record<Seat, string>>; types?: Partial<Record<Seat, string>>; memo?: string },
) {
  const parts = SEATS.map((s) => {
    const nm = over?.names?.[s] ?? g.seats[s].name.trim();
    const tp = over?.types?.[s] ?? (normalizePlayType(g.seats[s].type) || g.seats[s].type);
    const rk = over?.ranks?.[s] ?? g.seats[s].rank;
    return `${SEAT_LABELS[s]} ${nm}(${tp}) ${rk}着`;
  });
  const m = over?.memo ?? g.note ?? "";
  if (m) parts.push(`備考 ${m}`);
  return parts.join(" / ");
}

/** 着順の順に名前を並べる: "小林 → 大塚 → 宇野店長s" */
export const orderText = (g: Pick<Game, "seats">) =>
  [...SEATS].sort((a, b) => (g.seats[a].rank || 9) - (g.seats[b].rank || 9)).map((s) => displayName(g.seats[s].name)).join(" → ");

/** 名前の比べ方 (全角/半角・大文字/小文字・空白の違いは同じ) */
export const nameKey = (name: string) => String(name).normalize("NFKC").replace(/\s+/g, "").toLowerCase();
