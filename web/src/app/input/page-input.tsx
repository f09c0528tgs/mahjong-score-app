"use client";

// 「成績を付ける」(Streamlit 版 page_input と同じ並び・動き)
import { useEffect, useMemo, useState } from "react";
import {
  calcGameFee,
  displayName,
  type Fee,
  feeCuts,
  type Game,
  hhmm,
  MEMO_OPTIONS,
  MEMO_SEP,
  NOTE_DISCOUNTS,
  noteDiscount,
  openSectionGames,
  type Seat,
  SEAT_LABELS,
  SEATS,
  tableColor,
  tableMark,
  TYPE_LABELS,
  TYPE_SHORT,
} from "@/lib/pine/logic";
import { saveGame, undoSave } from "./actions";
import { errText, must, useApp } from "./ctx";
import { NameSheet } from "./name-sheet";
import { changeRank, MemoPills, NO_RANKS, type Ranks, RankRow, SaveButton, TypeSeg } from "./parts";
import { FeeSection, FixSection, RestoreSection } from "./sections";
import { PaperTable, StepLabel, TableTag } from "./sheet";

const UNDO_SECONDS = 10; // スナックバーを出しておく秒数
const nowMs = () => Date.now();

type TableMem = { names: Record<Seat, string | null>; types: Record<string, string>; ranks: Ranks; memo: string[] };
const emptyMem = (): TableMem => ({ names: { A: null, B: null, C: null }, types: {}, ranks: { ...NO_RANKS }, memo: [] });

type Offer = {
  id: number;
  table: number;
  no: number;
  t: number;
  result: string;
  names: Record<Seat, string>;
  ranks: Record<Seat, number>;
  memo: string[];
  detail: string;
};

export type TableStat = { games: number; lastSet: number; openFee: number; lastMembers: Set<string>; lastTime: string };

/** 今日の卓ごとの状況 */
export function tableStatus(games: Game[], fees: Fee[]) {
  const out = new Map<number, TableStat>();
  for (const t of [...new Set(games.map((g) => g.table))].sort((a, b) => a - b)) {
    const g = games.filter((x) => x.table === t).sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : a.id - b.id));
    const last = g[g.length - 1];
    const open = openSectionGames(games, fees, t);
    out.set(t, {
      games: g.length,
      lastSet: last.set || 1,
      openFee: open.length ? calcGameFee(open).total : 0,
      lastMembers: new Set(SEATS.map((s) => last.seats[s].name).filter(Boolean)),
      lastTime: last.at,
    });
  }
  return out;
}

export function PageInput() {
  const { snap, toast, refresh } = useApp();
  const memberNames = useMemo(() => snap.members.map((m) => m.name), [snap.members]);
  const known = useMemo(() => new Set(memberNames), [memberNames]);
  const [curTable, setCurTable] = useState(1);
  const [mems, setMems] = useState<Record<number, TableMem>>({});
  const [saving, setSaving] = useState<"next" | "reset" | null>(null);
  const [saveDone, setSaveDone] = useState<{ kind: string; at: number } | null>(null);
  const [notice, setNotice] = useState<{ kind: "error" | "warning"; text: string } | null>(null);
  const [offer, setOffer] = useState<Offer | null>(null);
  const [lastSaved, setLastSaved] = useState<{ sig: string; t: number } | null>(null);

  // スナックバーは10秒で消す
  useEffect(() => {
    if (!offer) return;
    const left = UNDO_SECONDS * 1000 - (nowMs() - offer.t);
    const t = setTimeout(() => setOffer(null), Math.max(0, left));
    return () => clearTimeout(t);
  }, [offer]);

  if (!memberNames.length) return <div className="alert warning">メンバーが登録されていません。「新規登録」から先にメンバー登録をしてください。</div>;

  const today = snap.games;
  const tstat = tableStatus(today, snap.fees);
  const memOf = (t: number) => mems[t] ?? emptyMem();
  const setMem = (t: number, f: (m: TableMem) => TableMem) => setMems((all) => ({ ...all, [t]: f(all[t] ?? emptyMem()) }));

  // --- 卓を選ぶ (今日立っている卓 + 新しい卓) ---
  const activeTables = [...new Set([...tstat.keys(), curTable])].sort((a, b) => a - b);
  const newTable = Math.max(...activeTables) + 1;
  const running = tstat.size;
  const tableNo = curTable;
  const color = tableColor(tableNo);
  const mem = memOf(tableNo);

  // --- メンバー ---
  const names: Record<Seat, string | null> = { A: null, B: null, C: null };
  for (const s of SEATS) names[s] = mem.names[s] && known.has(mem.names[s]!) ? mem.names[s] : null;
  const recent = recentNamesOf(today);
  const seatInfo = Object.fromEntries(
    SEATS.map((s) => {
      const nm = names[s];
      if (!nm) return [s, { name: null, type: null, src: "" }];
      const auto = snap.types[nm] ?? "A客";
      const manual = mem.types[`${s}|${nm}`];
      const type = manual ?? auto;
      return [s, { name: nm, type, src: type === auto ? snap.typeSrc[nm] ?? "名前から推測" : "手動で変更" }];
    }),
  ) as Record<Seat, { name: string | null; type: string | null; src: string }>;
  const namesSel = SEATS.map((s) => names[s]);
  const membersReady = namesSel.every(Boolean) && new Set(namesSel).size === 3;

  // --- 他の卓にも入っている人がいないか (卓の選び間違い防止) ---
  const elsewhere: string[] = [];
  for (const nm of namesSel.filter(Boolean) as string[]) {
    for (const [t, info] of tstat)
      if (t !== tableNo && info.lastMembers.has(nm)) elsewhere.push(`${displayName(nm)}さんは ${t}卓の最後の回（${hhmm(info.lastTime)}）にも入っています`);
    for (const t of activeTables)
      if (t !== tableNo && Object.values(memOf(t).names).includes(nm)) elsewhere.push(`${displayName(nm)}さんは ${t}卓の入力欄にも入っています`);
  }

  // --- 着順 ---
  const ranks = membersReady ? mem.ranks : NO_RANKS;
  const rankVals = SEATS.map((s) => ranks[s]);
  const ranksOk = rankVals.every((r) => r !== null) && [...rankVals].sort().join() === "1,2,3";
  const canSave = membersReady && ranksOk;
  const memo = MEMO_OPTIONS.filter((m) => mem.memo.includes(m)).join(MEMO_SEP);
  const gamesHere = tstat.get(tableNo)?.games ?? 0;

  const clearSeats = (t: number) => setMem(t, (m) => ({ ...m, names: { A: null, B: null, C: null }, ranks: { ...NO_RANKS }, memo: [] }));

  const save = async (kind: "next" | "reset") => {
    if (!canSave || saving) return;
    setSaving(kind);
    setNotice(null);
    const sig = JSON.stringify([tableNo, namesSel, rankVals]);
    try {
      if (lastSaved && lastSaved.sig === sig && nowMs() - lastSaved.t < 15000) {
        // ボタンの二度押し対策
        setNotice({ kind: "warning", text: "同じ内容を保存したばかりなので、二重登録を防ぐため保存しませんでした。" });
        return;
      }
      const seats = Object.fromEntries(SEATS.map((s) => [s, { name: seatInfo[s].name!, type: seatInfo[s].type!, rank: ranks[s]! }])) as Record<
        Seat,
        { name: string; type: string; rank: number }
      >;
      const r = must(await saveGame({ table: tableNo, seats, memo }));
      setLastSaved({ sig, t: nowMs() });
      setSaveDone({ kind, at: nowMs() });
      const order = [...SEATS].sort((a, b) => ranks[a]! - ranks[b]!);
      setOffer({
        id: r.id,
        table: tableNo,
        no: gamesHere + 1,
        t: nowMs(),
        result: order.map((s) => displayName(seatInfo[s].name!)).join(" → "),
        names: Object.fromEntries(SEATS.map((s) => [s, seatInfo[s].name!])) as Record<Seat, string>,
        ranks: Object.fromEntries(SEATS.map((s) => [s, ranks[s]!])) as Record<Seat, number>,
        memo: [...mem.memo],
        detail: SEATS.map((s) => `${SEAT_LABELS[s]} ${seatInfo[s].name}(${seatInfo[s].type}) ${ranks[s]}着`).join(" / ") + (memo ? ` / 備考 ${memo}` : ""),
      });
      setMem(tableNo, (m) => ({ ...m, ranks: { ...NO_RANKS }, memo: [], names: kind === "reset" ? { A: null, B: null, C: null } : m.names }));
      refresh();
    } catch (e) {
      setNotice({ kind: "error", text: `保存に失敗しました（もう一度押してください）: ${errText(e)}` });
    } finally {
      setSaving(null);
    }
  };

  const undo = async (o: Offer) => {
    setOffer(null);
    try {
      must(await undoSave(o.id, `入力アプリ ${o.table}卓 ${o.no}回目 保存の取り消し: ${o.detail}`));
    } catch (e) {
      setNotice({ kind: "error", text: `取り消せませんでした（「まちがいを直す」から消してください）: ${errText(e)}` });
      return;
    }
    setLastSaved(null); // 同じ内容をすぐ保存し直せるように
    setCurTable(o.table);
    setMem(o.table, (m) => ({ ...m, names: { ...o.names }, ranks: { ...o.ranks }, memo: [...o.memo] }));
    toast(`${o.table}卓の${o.no}回目の保存を取り消しました（入力を元に戻しました）`);
    refresh();
  };

  const tableGames = today.filter((g) => g.table === tableNo);
  const others = [...tstat.keys()].filter((t) => t !== tableNo);
  const openFee = tstat.get(tableNo)?.openFee ?? 0;
  const top = SEATS.find((s) => ranks[s] === 1);
  const firstEmpty = SEATS.find((s) => !names[s]);
  const activeChip = top ?? firstEmpty;
  const nSet = SEATS.filter((s) => ranks[s] !== null).length;

  return (
    <>
      {/* 上のカード */}
      <div className="sum-card" style={{ borderLeft: `6px solid ${color}` }}>
        <div>
          <span className="sum-label">
            <TableTag t={tableNo} />
          </span>
          {others.length > 0 && (
            <div className="sum-others">
              ほかの卓:{" "}
              {others.map((t) => (
                <TableTag key={t} t={t} extra={` ${tstat.get(t)!.games}回`} />
              ))}
            </div>
          )}
        </div>
        <span className="sum-value">
          {tableGames.length + 1}回目 <small>/ {openFee ? `未集金 ${openFee}枚` : "未集金なし"}</small>
        </span>
      </div>

      {/* 選手チップ */}
      <div className="chips">
        {SEATS.map((s) => {
          const nm = seatInfo[s].name, tp = seatInfo[s].type;
          const cls = nm ? (s === activeChip ? "active" : "done") : s === activeChip ? "active" : "empty";
          return (
            <div key={s} className={`chip ${cls}`}>
              {nm && <span className="chip-check">✓</span>}
              <div className="chip-seat">{SEAT_LABELS[s]}</div>
              <div className="chip-name">{nm ? displayName(nm) : "未選択"}</div>
              <div className="chip-sub">
                {nm ? (
                  <>
                    {ranks[s] !== null ? (
                      <>
                        <span className={`rk rk${ranks[s]}`}>{ranks[s]}</span>着
                      </>
                    ) : (
                      "---"
                    )}
                    {tp ? `・${TYPE_SHORT[tp] ?? ""}` : ""}
                  </>
                ) : (
                  "---"
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* 卓 */}
      <StepLabel left="卓" right={running >= 2 ? `今日 ${running}卓 立っています` : "2卓以上立ったら、ここで切り替えます"} />
      <div className="seg tables" role="group" aria-label="入力する卓">
        {[...activeTables, newTable].map((t) => {
          const n = tstat.get(t)?.games ?? 0;
          return (
            <button type="button" key={t} className={t === tableNo ? "on" : undefined} aria-pressed={t === tableNo} onClick={() => setCurTable(t)}>
              {t === newTable ? `＋ ${t}卓` : n ? `${tableMark(t)} ${t}卓 ${n}回` : `${tableMark(t)} ${t}卓`}
            </button>
          );
        })}
      </div>
      <div className="table-now">
        <TableTag t={tableNo} />
        <span>に入力します</span>
      </div>

      {/* メンバー */}
      <StepLabel left="メンバー" right="席を押すと名前の一覧が出ます" />
      {SEATS.map((s) => {
        const info = seatInfo[s];
        const taken = Object.fromEntries(SEATS.filter((x) => x !== s && names[x]).map((x) => [names[x]!, SEAT_LABELS[x]]));
        return (
          <div className="seat-block" key={s}>
            <NameSheet
              label={SEAT_LABELS[s]}
              value={names[s]}
              names={memberNames}
              types={snap.types}
              recent={recent}
              month={snap.month}
              taken={taken}
              onPick={(nm) => setMem(tableNo, (m) => ({ ...m, names: { ...m.names, [s]: nm }, ranks: { ...NO_RANKS } }))}
            />
            {info.name && (
              <>
                <TypeSeg
                  value={info.type!}
                  onChange={(t) =>
                    setMem(tableNo, (m) => {
                      const types = { ...m.types };
                      if (t === (snap.types[info.name!] ?? "A客")) delete types[`${s}|${info.name}`];
                      else types[`${s}|${info.name}`] = t;
                      return { ...m, types };
                    })
                  }
                />
                <p className="type-caption">
                  タイプ: {TYPE_LABELS[info.type!]}（{info.src}）
                </p>
              </>
            )}
          </div>
        );
      })}

      {elsewhere.length > 0 && <div className="alert warning">{"入力する卓が合っているか確認してください。\n\n" + [...new Set(elsewhere)].join("\n\n")}</div>}

      {/* 着順 */}
      <div className="rank-area">
        {!namesSel.every(Boolean) ? (
          <StepLabel left="着順" right="3人とも名前を選ぶと入力できます" />
        ) : !membersReady ? (
          <>
            <StepLabel left="着順" />
            <div className="alert error">同じ人が複数の席にいます</div>
          </>
        ) : (
          <>
            <StepLabel left="着順" right={nSet < 2 ? "各席の着順をタップ（2人決めると残りは自動）" : "変えるときは、その席の着順をタップ（入れ替わります）"} />
            {SEATS.map((s) => (
              <RankRow
                key={s}
                label={`${SEAT_LABELS[s]}　${displayName(names[s]!)}`}
                value={ranks[s]}
                onPick={(r) => setMem(tableNo, (m) => ({ ...m, ranks: changeRank(m.ranks, s, r) }))}
              />
            ))}
          </>
        )}
      </div>

      {/* 備考 */}
      <MemoPills label="ゲーム代バック" value={mem.memo} onChange={(v) => setMem(tableNo, (m) => ({ ...m, memo: v }))} />
      {mem.memo.length > 0 && (
        <div className="memo-total">
          この回のゲーム代から <b>−{noteDiscount(memo)}枚</b> 値引き（
          {MEMO_OPTIONS.filter((m) => mem.memo.includes(m))
            .map((m) => `${m} −${NOTE_DISCOUNTS[m]}`)
            .join("・")}
          ）
        </div>
      )}

      {/* 操作ボタン (画面の下に固定) */}
      <div className="action-bar">
        {notice && <div className={`alert ${notice.kind}`}>{notice.text}</div>}
        {!notice && offer && !saving && (
          <div className="undo-bar" style={{ ["--snack-left" as string]: `${UNDO_SECONDS}s` }}>
            <div className="snack-text">
              ✅ {tableMark(offer.table)} {offer.table}卓 {offer.no}回目を保存しました<small>{offer.result}</small>
            </div>
            <button type="button" title="保存したこの回を消して、入力欄を元に戻します" onClick={() => undo(offer)}>
              取り消す
            </button>
          </div>
        )}
        <div className="bar-target">
          入力先 <TableTag t={tableNo} />
          <span>{gamesHere + 1}回目</span>
        </div>
        <div className="action-row">
          <button type="button" className="btn" title="この卓を全員空席に戻します" disabled={!!saving || !namesSel.some(Boolean)} onClick={() => clearSeats(tableNo)}>
            クリア
          </button>
          <SaveButton
            label="保存して次へ"
            help="同じメンバーのまま次の回へ"
            busy={saving === "next"}
            disabled={!!saving || !canSave}
            doneAt={saveDone?.kind === "next" ? saveDone.at : null}
            onPress={() => save("next")}
          />
          <SaveButton
            label="保存して空席に"
            help="保存して、この卓を空席に戻します"
            light
            busy={saving === "reset"}
            disabled={!!saving || !canSave}
            doneAt={saveDone?.kind === "reset" ? saveDone.at : null}
            onPress={() => save("reset")}
          />
        </div>
      </div>

      {/* ゲーム代 (集めると着順表に区切りが入る) */}
      <FeeSection table={tableNo} />

      {/* この卓の今日の記録 */}
      {tableGames.length > 0 && (
        <>
          <StepLabel left={`${tableMark(tableNo)} ${tableNo}卓の今日の記録`} right={`${tableGames.length}回`} />
          <PaperTable games={tableGames} cuts={feeCuts(snap.fees, tableNo)} mid={snap.closings.find((c) => c.kind === "中間締め")} />
          <FixSection key={tableNo} table={tableNo} games={tableGames} memberNames={memberNames} recent={recentNamesOf(tableGames)} />
        </>
      )}
      <RestoreSection key={`r${tableNo}`} table={tableNo} />
    </>
  );
}

/** その日の対局に出た人 (最後に打ったのが新しい順) */
export function recentNamesOf(games: Game[]) {
  const sorted = [...games].sort((a, b) => (a.at < b.at ? 1 : a.at > b.at ? -1 : b.id - a.id));
  const out: string[] = [];
  for (const g of sorted) for (const s of SEATS) if (g.seats[s].name && !out.includes(g.seats[s].name)) out.push(g.seats[s].name);
  return out;
}
