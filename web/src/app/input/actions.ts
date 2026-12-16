"use server";

import { updateTag } from "next/cache";
import { cookies } from "next/headers";
import { INPUT_COOKIE, inputAllowed } from "@/lib/pine/input-key";
import { db, query } from "@/lib/db";
import {
  loadClosings,
  loadDayGames,
  loadFees,
  loadGameById,
  loadMembers,
  loadDaySnapshot,
  loadRecent,
  PINE_TAG,
} from "@/lib/pine/data";
import {
  addDays,
  calcGameFee,
  CLOSE_DAY,
  CLOSE_MID,
  countTops,
  feeBreakdownText,
  type FeeInfo,
  type Game,
  gameText,
  hhmm,
  LOGICAL_CARRY_HOURS,
  LOGICAL_DAY_HOUR,
  logicalDateAt,
  normalizePlayType,
  nowJst,
  openSectionGames,
  SEATS,
  type Seat,
  toMs,
  TYPE_BUTTON_ORDER,
} from "@/lib/pine/logic";

// 入力アプリの書き込み (Streamlit 版の append_score_row / update_score_row / delete_score_row などと同じ流れ)。
// どれも書く直前にデータベースから最新を読み直して決める (ほかの端末の入力を取りこぼさないため)。

type Result<T = object> = ({ ok: true } & T) | { ok: false; error: string };
const fail = (e: unknown): { ok: false; error: string } => ({
  ok: false,
  error: e instanceof Error ? e.message : String(e),
});

async function writeLog(action: string, gameId: number | null, detail: string) {
  try {
    await query("INSERT INTO logs (logged_at, action, game_id, detail) VALUES (?, ?, ?, ?)", [nowJst(), action, gameId, detail]);
  } catch {
    // 記録に失敗しても本体の処理は止めない
  }
}

/** 入力アプリを開ける端末か確かめる (合言葉つきのリンクで開いた端末だけ。lib/pine/input-key.ts) */
async function requireInput() {
  if (!(await inputAllowed((await cookies()).get(INPUT_COOKIE)?.value)))
    throw new Error("この端末では入力アプリを使えません。スタッフ用のリンクから開き直してください。");
}

export type SeatInput = { name: string; type: string; rank: number };

/** 成績を1回分保存する。Returns: 新しい番号 */
export async function saveGame(input: { table: number; seats: Record<Seat, SeatInput>; memo: string }): Promise<Result<{ id: number }>> {
  try {
    await requireInput();
    const names = SEATS.map((s) => input.seats[s].name.trim());
    const ranks = SEATS.map((s) => Number(input.seats[s].rank));
    if (names.some((n) => !n) || new Set(names).size !== 3) throw new Error("名前を3人ぶん、別々に選んでください");
    if ([...ranks].sort().join() !== "1,2,3") throw new Error("着順が正しくありません");
    // SetNo は、その卓の今日最後のセット (無ければ 1)
    const closings = await loadClosings();
    const { today, games } = await loadRecent(closings);
    const tg = games.filter((g) => g.date === today && g.table === input.table).sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : a.id - b.id));
    const setNo = tg.length ? tg[tg.length - 1].set || 1 : 1;
    const now = nowJst();
    const tx = await db().begin();
    try {
      const r = (await tx.execute(
        "INSERT INTO games (table_no, set_no, played_at, note, created_at) VALUES (?, ?, ?, ?, ?)",
        [input.table, setNo, now, input.memo, now],
        { fullResult: true },
      )) as { lastInsertId: string | null };
      const id = Number(r.lastInsertId);
      if (!id) throw new Error("番号を受け取れませんでした");
      for (const s of SEATS) {
        const t = normalizePlayType(input.seats[s].type) ?? input.seats[s].type;
        await tx.execute("INSERT INTO game_seats (game_id, seat, player_name, play_type, rank_no) VALUES (?, ?, ?, ?, ?)", [
          id, s, input.seats[s].name.trim(), t, Number(input.seats[s].rank),
        ]);
      }
      await tx.commit();
      updateTag(PINE_TAG);
      return { ok: true, id };
    } catch (e) {
      await tx.rollback().catch(() => {});
      throw e;
    }
  } catch (e) {
    return fail(e);
  }
}

/** 保存したばかりの1回を消す (スナックバーの「取り消す」。入力欄に戻すので控えは取らない) */
export async function undoSave(id: number, detail: string): Promise<Result> {
  try {
    await requireInput();
    const r = (await query("DELETE FROM games WHERE id = ?", [id])) as unknown;
    void r;
    await writeLog("削除", id, detail);
    updateTag(PINE_TAG);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

/** 1回分を直す (変わったところだけ書き換える) */
export async function fixGame(
  id: number,
  changes: { names?: Partial<Record<Seat, string>>; types?: Partial<Record<Seat, string>>; ranks?: Partial<Record<Seat, number>>; memo?: string },
  detail: string,
): Promise<Result> {
  try {
    const cur = await loadGameById(id);
    if (!cur) throw new Error("この回が見つかりません（ほかの端末で変更された可能性があります。再読み込みしてください）");
    const tx = await db().begin();
    try {
      if (changes.memo !== undefined) await tx.execute("UPDATE games SET note = ? WHERE id = ?", [changes.memo, id]);
      for (const s of SEATS) {
        const sets: string[] = [], vals: unknown[] = [];
        if (changes.names?.[s] !== undefined) { sets.push("player_name = ?"); vals.push(changes.names[s]); }
        if (changes.types?.[s] !== undefined) { sets.push("play_type = ?"); vals.push(changes.types[s]); }
        if (changes.ranks?.[s] !== undefined) { sets.push("rank_no = ?"); vals.push(changes.ranks[s]); }
        if (sets.length) await tx.execute(`UPDATE game_seats SET ${sets.join(", ")} WHERE game_id = ? AND seat = ?`, [...vals, id, s]);
      }
      await tx.commit();
    } catch (e) {
      await tx.rollback().catch(() => {});
      throw e;
    }
    await writeLog("修正", id, detail);
    updateTag(PINE_TAG);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

function snapshot(g: Game) {
  const o: Record<string, string | number> = { GameNo: g.id, TableNo: g.table, SetNo: g.set, 日時: g.at, 備考: g.note };
  for (const s of SEATS) {
    o[`${s}さん`] = g.seats[s].name;
    o[`${s}タイプ`] = g.seats[s].type;
    o[`${s}着順`] = g.seats[s].rank;
  }
  return o;
}

/** 1回分を消す。消す直前に中身を deleted_games に写す (写せなければ消さない) */
export async function deleteGame(id: number, detail: string): Promise<Result> {
  try {
    const g = await loadGameById(id);
    if (!g) throw new Error("この回が見つかりません（ほかの端末で変更された可能性があります。再読み込みしてください）");
    const tx = await db().begin();
    try {
      await tx.execute("INSERT INTO deleted_games (deleted_at, detail, game_snapshot) VALUES (?, ?, ?)", [
        nowJst(), detail, JSON.stringify(snapshot(g)),
      ]);
      await tx.execute("DELETE FROM games WHERE id = ?", [id]);
      await tx.commit();
    } catch (e) {
      await tx.rollback().catch(() => {});
      throw e;
    }
    await writeLog("削除", id, detail);
    updateTag(PINE_TAG);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

export type DeletedEntry = { did: number; orig: number; deletedAt: string; detail: string; game: Game };

/** この卓で今日 (今の営業日) 消したまま戻していない回 (新しく消した順・15件まで) */
export async function listDeleted(table: number): Promise<Result<{ items: DeletedEntry[] }>> {
  try {
    await requireInput();
    const closings = await loadClosings();
    const { today, games, ct } = await loadRecent(closings);
    const rows = await query<{ id: number; deleted_at: string; detail: string; game_snapshot: string | object }>(
      "SELECT id, deleted_at, detail, game_snapshot FROM deleted_games WHERE restored_at IS NULL ORDER BY deleted_at DESC, id DESC",
    );
    const times = games.map((g) => g.at);
    const items: DeletedEntry[] = [];
    for (const r of rows) {
      const snap = (typeof r.game_snapshot === "string" ? JSON.parse(r.game_snapshot) : r.game_snapshot) as Record<string, unknown>;
      if (Number(snap.TableNo) !== table) continue;
      if (logicalDateAt(String(r.deleted_at), times, ct) !== today) continue;
      const seats = Object.fromEntries(
        SEATS.map((s) => [s, { name: String(snap[`${s}さん`] ?? ""), type: String(snap[`${s}タイプ`] ?? ""), rank: Number(snap[`${s}着順`]) || 0 }]),
      ) as Game["seats"];
      items.push({
        did: Number(r.id), orig: Number(snap.GameNo), deletedAt: String(r.deleted_at), detail: String(r.detail ?? ""),
        game: { id: Number(snap.GameNo), table, set: Number(snap.SetNo) || 1, at: String(snap["日時"] ?? ""), note: String(snap["備考"] ?? ""), seats },
      });
      if (items.length >= 15) break;
    }
    return { ok: true, items };
  } catch (e) {
    return fail(e);
  }
}

/** 消した回を戻す。番号は元の番号 (もう使われていれば新しい番号)。日時は元のまま */
export async function restoreGame(did: number, table: number): Promise<Result<{ id: number }>> {
  try {
    await requireInput();
    const rows = await query<{ game_snapshot: string | object; restored_at: string | null }>(
      "SELECT game_snapshot, restored_at FROM deleted_games WHERE id = ?", [did],
    );
    if (!rows.length) throw new Error("消した回が見つかりません");
    if (rows[0].restored_at) throw new Error("この回はもう戻してあります（ほかの端末で戻した可能性があります）");
    const snap = (typeof rows[0].game_snapshot === "string" ? JSON.parse(rows[0].game_snapshot) : rows[0].game_snapshot) as Record<string, unknown>;
    const orig = Number(snap.GameNo);
    const used = await query("SELECT id FROM games WHERE id = ?", [orig]);
    const now = nowJst();
    const tx = await db().begin();
    let id: number;
    try {
      const vals = [Number(snap.TableNo), Number(snap.SetNo) || 1, String(snap["日時"]), String(snap["備考"] ?? ""), now];
      if (used.length) {
        const r = (await tx.execute("INSERT INTO games (table_no, set_no, played_at, note, created_at) VALUES (?, ?, ?, ?, ?)", vals, { fullResult: true })) as { lastInsertId: string | null };
        id = Number(r.lastInsertId);
      } else {
        await tx.execute("INSERT INTO games (id, table_no, set_no, played_at, note, created_at) VALUES (?, ?, ?, ?, ?, ?)", [orig, ...vals]);
        id = orig;
      }
      for (const s of SEATS)
        await tx.execute("INSERT INTO game_seats (game_id, seat, player_name, play_type, rank_no) VALUES (?, ?, ?, ?, ?)", [
          id, s, String(snap[`${s}さん`] ?? ""), String(snap[`${s}タイプ`] ?? ""), Number(snap[`${s}着順`]) || 0,
        ]);
      await tx.execute("UPDATE deleted_games SET restored_at = ? WHERE id = ?", [now, did]);
      await tx.commit();
    } catch (e) {
      await tx.rollback().catch(() => {});
      throw e;
    }
    const g = await loadGameById(id);
    await writeLog("復活", id, `入力アプリ ${table}卓 元の番号 ${orig}: ${g ? gameText(g) : ""}`);
    updateTag(PINE_TAG);
    return { ok: true, id };
  } catch (e) {
    return fail(e);
  }
}

/** ゲーム代を集める (= 着順表に区切りを入れる) */
export async function collectFee(table: number): Promise<Result<{ info: FeeInfo }>> {
  try {
    await requireInput();
    const [closings, fees] = await Promise.all([loadClosings(), loadFees()]);
    const { today, games } = await loadRecent(closings);
    const open = openSectionGames(games.filter((g) => g.date === today), fees, table);
    if (!open.length) throw new Error("前回の集金のあとの対局がありません");
    const info = calcGameFee(open);
    await query("INSERT INTO fee_collections (collected_at, table_no, last_game_id, chips, breakdown) VALUES (?, ?, ?, ?, ?)", [
      nowJst(), table, Math.max(...open.map((g) => g.id)), info.total, feeBreakdownText(info),
    ]);
    updateTag(PINE_TAG);
    return { ok: true, info };
  } catch (e) {
    return fail(e);
  }
}

/** その卓の、その日の最後の集金を取り消す */
export async function undoFee(table: number, date: string): Promise<Result> {
  try {
    await requireInput();
    const [closings, fees] = await Promise.all([loadClosings(), loadFees()]);
    const dayIds = new Set((await loadDayGames(date, closings)).filter((g) => g.table === table).map((g) => g.id));
    const cand = fees.filter((f) => f.table === table && dayIds.has(f.last));
    if (!cand.length) throw new Error("取り消せる集金がありません");
    const last = cand.reduce((a, b) => (b.last > a.last || (b.last === a.last && b.id > a.id) ? b : a));
    await query("DELETE FROM fee_collections WHERE id = ?", [last.id]);
    updateTag(PINE_TAG);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

type Counts = ReturnType<typeof countTops>;
async function insertClosing(at: string, date: string, kind: string, last: number, c: Counts) {
  await query(
    `INSERT INTO day_closings (closed_at, business_date, kind, last_game_id, games, a_guest, b_guest, a_staff, b_staff, unknown)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
    [at, date, kind, last, c.games, c.tops["A客"], c.tops["B客"], c.tops["AS"], c.tops["BS"], c.unknown],
  );
}

/** 中間締め / 1日締めをする。targetDate / at を渡すと、その営業日をその日時で締める (12時の自動の1日締め用) */
export async function doClosing(kind: string, targetDate?: string, at?: string): Promise<Result<{ counts: Counts }>> {
  try {
    await requireInput();
    const closings = await loadClosings();
    const today = targetDate ?? (await loadRecent(closings)).today;
    const done = new Set(closings.filter((c) => c.date === today).map((c) => c.kind));
    if (done.has(kind)) throw new Error(`今日の${kind}はもう済んでいます（ほかの端末で押された可能性があります）`);
    if (kind === CLOSE_MID && done.has(CLOSE_DAY)) throw new Error("今日はもう1日締めが済んでいます");
    const day = await loadDayGames(today, closings);
    if (!day.length) throw new Error("今日の対局がまだありません");
    const c = countTops(day);
    await insertClosing(at ?? nowJst(), today, kind, Math.max(...day.map((g) => g.id)), c);
    updateTag(PINE_TAG);
    return { ok: true, counts: c };
  } catch (e) {
    return fail(e);
  }
}

/** 中間締めを後から入れるときの時刻 (9時より前は次の暦日。その分の59秒) */
function midWhen(date: string, time: string) {
  const [h, m] = time.split(":").map(Number);
  const d = h < LOGICAL_DAY_HOUR ? addDays(date, 1) : date;
  return `${d} ${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:59`;
}

/** 中間締めを後から入れる (時刻 time "HH:MM" までに記録した回で) */
export async function insertMidClosing(date: string, time: string): Promise<Result<{ counts: Counts; at: string }>> {
  try {
    await requireInput();
    const closings = await loadClosings();
    const done = closings.filter((c) => c.date === date);
    if (done.some((c) => c.kind === CLOSE_MID)) throw new Error("この日の中間締めはもう入っています（ほかの端末で入れた可能性があります）");
    const when = midWhen(date, time);
    const dayRec = done.find((c) => c.kind === CLOSE_DAY);
    if (dayRec && toMs(when) >= toMs(dayRec.at)) throw new Error(`1日締め（${hhmm(dayRec.at)}）より前の時刻にしてください`);
    const day = await loadDayGames(date, closings);
    const sel = day.filter((g) => toMs(g.at) <= toMs(when));
    if (!sel.length) throw new Error("この時刻までに記録した回がありません");
    const last = Math.max(...sel.map((g) => g.id));
    const c = countTops(day.filter((g) => g.id <= last));
    await insertClosing(when, date, CLOSE_MID, last, c);
    updateTag(PINE_TAG);
    return { ok: true, counts: c, at: when };
  } catch (e) {
    return fail(e);
  }
}

/** 指定日の締めを取り消す */
export async function undoClosing(kind: string, date: string): Promise<Result> {
  try {
    await requireInput();
    const cand = (await loadClosings()).filter((c) => c.date === date && c.kind === kind);
    if (!cand.length) throw new Error("取り消せる締めがありません");
    await query("DELETE FROM day_closings WHERE id = ?", [Math.max(...cand.map((c) => c.id))]);
    updateTag(PINE_TAG);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

// 12時の自動の1日締め: 1日締めがまだの、いちばん新しい前の営業日を、次の日の12時を過ぎていれば締める。
// 同じ日は1つのサーバーで1回だけ試す。
const AUTO_CLOSE_HOUR = LOGICAL_DAY_HOUR + LOGICAL_CARRY_HOURS;
const AUTO_CLOSE_LOOKBACK_DAYS = 3;
const autoTried = new Set<string>();

export async function autoClosePreviousDay(): Promise<{ closed: string | null }> {
  try {
    await requireInput();
    const closings = await loadClosings();
    const { today, games } = await loadRecent(closings, AUTO_CLOSE_LOOKBACK_DAYS + 2);
    const days = games.map((g) => g.date!).filter((d) => d < today);
    if (!days.length) return { closed: null };
    const d = days.sort().at(-1)!;
    const diff = (toMs(today) - toMs(d)) / 86400_000;
    if (diff > AUTO_CLOSE_LOOKBACK_DAYS || closings.some((c) => c.date === d && c.kind === CLOSE_DAY)) return { closed: null };
    const at = `${addDays(d, 1)} ${String(AUTO_CLOSE_HOUR).padStart(2, "0")}:00:00`;
    if (nowJst() < at) return { closed: null };
    if (autoTried.has(d)) return { closed: null };
    autoTried.add(d);
    const r = await doClosing(CLOSE_DAY, d, at);
    return { closed: r.ok ? d : null };
  } catch {
    return { closed: null };
  }
}

/** 新規登録 (members に1人追加) */
export async function registerMember(name: string, type: string): Promise<Result> {
  try {
    await requireInput();
    name = name.trim();
    if (!name) throw new Error("名前を入れてください");
    if (!TYPE_BUTTON_ORDER.includes(type as never)) throw new Error("タイプを選んでください");
    const members = await loadMembers();
    if (members.some((m) => m.name === name)) throw new Error(`「${name}」さんはもう登録されています`);
    await query("INSERT INTO members (name, play_type, registered_on, max_han, yakuman_count) VALUES (?, ?, ?, 0, 0)", [
      name, type, nowJst().slice(0, 10),
    ]);
    updateTag(PINE_TAG);
    return { ok: true };
  } catch (e) {
    return fail(e);
  }
}

/** 過去の着順表の1日分を読む */
export async function fetchDay(date: string) {
  await requireInput();
  return loadDaySnapshot(date);
}
