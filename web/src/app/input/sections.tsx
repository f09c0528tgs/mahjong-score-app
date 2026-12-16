"use client";

// 「成績を付ける」の下の欄: ゲーム代を集める / まちがいを直す / 消したデータ一覧
import { useState } from "react";
import {
  calcGameFee,
  CLOSE_DAY,
  CLOSE_MID,
  displayName,
  feeBreakdownText,
  feeCuts,
  type Game,
  gameText,
  hhmm,
  mdHm,
  MEMO_OPTIONS,
  MEMO_SEP,
  normalizeNote,
  normalizePlayType,
  noteTags,
  openSectionGames,
  orderText,
  type Seat,
  SEAT_LABELS,
  SEATS,
  sheetOrder,
  tableMark,
} from "@/lib/pine/logic";
import { collectFee, deleteGame, type DeletedEntry, fixGame, listDeleted, restoreGame, undoFee } from "./actions";
import { errText, must, useApp } from "./ctx";
import { NameSheet } from "./name-sheet";
import { ActBtn, changeRank, MemoPills, type Ranks, RankRow, TypeSeg } from "./parts";
import { StepLabel } from "./sheet";
import { SwipeList } from "./swipe-list";

// ---------- ゲーム代を集める ----------
export function FeeSection({ table }: { table: number }) {
  const { snap, toast, refresh } = useApp();
  const [confirm, setConfirm] = useState(false);
  const [err, setErr] = useState("");
  const open = openSectionGames(snap.games, snap.fees, table);
  const info = open.length ? calcGameFee(open) : null;
  const dayIds = new Set(snap.games.filter((g) => g.table === table).map((g) => g.id));
  const hasCutToday = feeCuts(snap.fees, table).some((c) => dayIds.has(c.last));

  return (
    <>
      {!info ? (
        <StepLabel left={`${table}卓のゲーム代`} right="前回の集金のあとの対局はまだありません" />
      ) : (
        <>
          <StepLabel left={`${table}卓のゲーム代`} right="集めると着順表に区切りが入ります" />
          {confirm ? (
            <>
              <div className="alert warning">
                {table}卓の {info.games}回分、ゲーム代 {info.total}枚 を集めて、着順表に区切りを入れます。よろしいですか？
              </div>
              <div className="row2">
                <button type="button" className="btn keycap cancel" onClick={() => setConfirm(false)}>
                  やめる
                </button>
                <ActBtn
                  primary
                  keycap="go"
                  onClick={async () => {
                    setErr("");
                    try {
                      const r = must(await collectFee(table));
                      setConfirm(false);
                      toast(`${table}卓のゲーム代 ${r.info.total}枚 を集めました（${r.info.games}回分：${feeBreakdownText(r.info)}）`);
                      refresh();
                    } catch (e) {
                      setConfirm(false);
                      setErr(`集金を記録できませんでした: ${errText(e)}`);
                    }
                  }}
                >
                  集める
                </ActBtn>
              </div>
            </>
          ) : (
            <button type="button" className="btn keycap fee-start" onClick={() => setConfirm(true)}>
              ゲーム代を集める（{info.total}枚）
            </button>
          )}
        </>
      )}
      {err && <div className="alert error">{err}</div>}
      {hasCutToday && (
        <ActBtn
          title="押し間違えたときに。対局の記録は消えません。"
          onClick={async () => {
            setErr("");
            try {
              must(await undoFee(table, snap.today));
              toast(`${table}卓の直前の集金を取り消しました`);
              refresh();
            } catch (e) {
              setErr(`取り消せませんでした: ${errText(e)}`);
            }
          }}
        >
          直前の集金を取り消す（区切りを消す）
        </ActBtn>
      )}
    </>
  );
}

// ---------- まちがいを直す ----------
export function FixSection({ table, games, memberNames, recent }: { table: number; games: Game[]; memberNames: string[]; recent: string[] }) {
  const { snap } = useApp();
  const [pick, setPick] = useState<number | null>(null);
  const [delConfirm, setDelConfirm] = useState(false);
  const cuts = feeCuts(snap.fees, table);
  const ordered = sheetOrder(games, cuts);
  const row = ordered.find((g) => g.id === pick) ?? null;
  const items = ordered.map((g) => ({ gno: g.id, no: g.no, time: hhmm(g.at), text: orderText(g), memo: noteTags(g.note).join("・") }));

  return (
    <>
      <StepLabel left="まちがいを直す" />
      <SwipeList
        rows={items}
        selected={row ? row.id : null}
        onAct={(act, gno) => {
          setPick(gno);
          setDelConfirm(act === "delete");
        }}
      />
      {row && (
        <FixBox
          key={row.id}
          table={table}
          row={row}
          paidSection={row.sec < cuts.length}
          closedToday={snap.closings.some((c) => c.kind === CLOSE_MID || c.kind === CLOSE_DAY)}
          memberNames={memberNames}
          recent={recent}
          delConfirm={delConfirm}
          setDelConfirm={setDelConfirm}
          onClose={() => {
            setPick(null);
            setDelConfirm(false);
          }}
        />
      )}
    </>
  );
}


function FixBox(props: {
  table: number;
  row: Game & { no: number; sec: number };
  paidSection: boolean;
  closedToday: boolean;
  memberNames: string[];
  recent: string[];
  delConfirm: boolean;
  setDelConfirm: (v: boolean) => void;
  onClose: () => void;
}) {
  const { snap, toast, refresh } = useApp();
  const { table, row } = props;
  const curName = Object.fromEntries(SEATS.map((s) => [s, row.seats[s].name])) as Record<Seat, string>;
  const curType = Object.fromEntries(SEATS.map((s) => [s, normalizePlayType(row.seats[s].type) ?? "A客"])) as Record<Seat, string>;
  const curRank = Object.fromEntries(SEATS.map((s) => [s, [1, 2, 3].includes(row.seats[s].rank) ? row.seats[s].rank : null])) as Ranks;
  const [names, setNames] = useState(curName);
  const [types, setTypes] = useState(curType);
  const [ranks, setRanks] = useState<Ranks>(curRank);
  const [memoSel, setMemoSel] = useState<string[]>(noteTags(row.note));
  const [reason, setReason] = useState("");
  const [err, setErr] = useState("");

  // 備考は選べる項目だけを入れ直す (それ以外の書き込みがあれば残す)
  let other = normalizeNote(row.note);
  for (const t of MEMO_OPTIONS) other = other.split(t).join("");
  other = other.replace(/^[ 、,・]+|[ 、,・]+$/g, "");
  const newMemo = [...MEMO_OPTIONS.filter((m) => memoSel.includes(m)), ...(other ? [other] : [])].join(MEMO_SEP);

  const nameVals = SEATS.map((s) => names[s]);
  const namesOk = nameVals.every(Boolean) && new Set(nameVals).size === 3;
  const ranksOk = SEATS.map((s) => ranks[s]).filter((r) => r).sort().join() === "1,2,3";
  const changes: Parameters<typeof fixGame>[1] = {};
  for (const s of SEATS) {
    if (names[s] !== curName[s]) (changes.names ??= {})[s] = names[s];
    if (types[s] !== curType[s]) (changes.types ??= {})[s] = types[s];
    if (ranks[s] !== curRank[s]) (changes.ranks ??= {})[s] = ranks[s]!;
  }
  if (newMemo !== (row.note ?? "")) changes.memo = newMemo;
  const hasChanges = Object.keys(changes).length > 0;
  const r = reason.trim();
  const opts = props.memberNames;

  return (
    <div className="fix-box">
      <div className="fix-head">{row.no}回目を直す</div>
      {props.paidSection && <p className="caption">⚠️ この回はゲーム代を集金済みの区切りに入っています。直すと、その区切りの枚数も変わります。</p>}
      {props.closedToday && <p className="caption">⚠️ 今日はもう締めをしています。直すと、締めのトップ回数の一覧も変わります。</p>}
      <details className="expander">
        <summary>名前・タイプを直す</summary>
        <div className="exp-body">
          {SEATS.map((s) => {
            const list = curName[s] && !opts.includes(curName[s]) ? [curName[s], ...opts] : opts;
            return (
              <div className="seat-block" key={s}>
                <NameSheet
                  label={SEAT_LABELS[s]}
                  value={names[s]}
                  names={list}
                  types={snap.types}
                  recent={props.recent}
                  month={snap.month}
                  canClear={false}
                  taken={Object.fromEntries(SEATS.filter((x) => x !== s).map((x) => [names[x], SEAT_LABELS[x]]))}
                  onPick={(nm) => nm && setNames((v) => ({ ...v, [s]: nm }))}
                />
                <TypeSeg value={types[s]} onChange={(t) => setTypes((v) => ({ ...v, [s]: t }))} />
              </div>
            );
          })}
        </div>
      </details>
      <div className="fix-rank">
        {SEATS.map((s) => (
          <RankRow key={s} label={`${SEAT_LABELS[s]}　${displayName(names[s] ?? "")}`} value={ranks[s]} onPick={(v) => setRanks((p) => changeRank(p, s, v))} />
        ))}
      </div>
      <MemoPills label="備考" value={memoSel} onChange={setMemoSel} />
      {!namesOk ? <div className="alert error">同じ人が複数の席にいます</div> : !ranksOk ? <div className="alert error">着順を3人ぶん選んでください</div> : null}
      <div>
        <div className="wlabel">直す・消す理由（必ず書いてください）</div>
        <input type="text" maxLength={100} value={reason} placeholder="例: 着順を逆に押した、席の名前を取り違えた" onChange={(e) => setReason(e.target.value)} />
      </div>
      {hasChanges && !r && <p className="caption">理由を書くと「この内容で直す」が押せます</p>}
      <div className="row2" style={{ gap: 8 }}>
        <button type="button" className="btn" style={{ flex: 1 }} onClick={props.onClose}>
          やめる
        </button>
        <div style={{ flex: 1.6 }}>
          <ActBtn
            primary
            disabled={!(namesOk && ranksOk && hasChanges && r)}
            onClick={async () => {
              setErr("");
              const detail = `入力アプリ ${table}卓 ${row.no}回目: ${gameText(row)} → ${gameText(row, { ranks: ranks as Record<Seat, number>, names, types, memo: newMemo })} 理由: ${r}`;
              try {
                must(await fixGame(row.id, changes, detail));
                const order = [...SEATS].sort((a, b) => ranks[a]! - ranks[b]!);
                toast(`${table}卓の${row.no}回目を直しました：` + order.map((s) => names[s]).join(" → "));
                props.onClose();
                refresh();
              } catch (e) {
                setErr(`直せませんでした: ${errText(e)}`);
              }
            }}
          >
            この内容で直す
          </ActBtn>
        </div>
      </div>
      {err && <div className="alert error">{err}</div>}
      {props.delConfirm ? (
        <>
          <div className="alert warning">
            {row.no}回目（{gameText(row)}）を消します。よろしいですか？（まちがえたときは、下の「消したデータ一覧」から戻せます）
          </div>
          {!r && <div className="alert error">上の「直す・消す理由」に、消す理由を書いてください</div>}
          <div className="row2">
            <button type="button" className="btn" onClick={() => props.setDelConfirm(false)}>
              やめる
            </button>
            <ActBtn
              primary
              disabled={!r}
              onClick={async () => {
                setErr("");
                try {
                  must(await deleteGame(row.id, `入力アプリ ${table}卓 ${row.no}回目: ${gameText(row)} 理由: ${r}`));
                  toast(`${table}卓の${row.no}回目を消しました`);
                  props.onClose();
                  refresh();
                } catch (e) {
                  setErr(`消せませんでした: ${errText(e)}`);
                }
              }}
            >
              消す
            </ActBtn>
          </div>
        </>
      ) : (
        <button type="button" className="btn" title="入力のしすぎなど、この回そのものが無かったとき" onClick={() => props.setDelConfirm(true)}>
          この回を消す
        </button>
      )}
    </div>
  );
}

// ---------- 消したデータ一覧 (この卓で今日消した回を元に戻す) ----------
export function RestoreSection({ table }: { table: number }) {
  const { toast, refresh } = useApp();
  const [items, setItems] = useState<DeletedEntry[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [confirm, setConfirm] = useState<number | null>(null);

  const load = async () => {
    setLoading(true);
    setErr("");
    try {
      setItems(must(await listDeleted(table)).items);
    } catch (e) {
      setErr(`消した回を読めませんでした: ${errText(e)}`);
      setItems([]);
    } finally {
      setLoading(false);
    }
  };

  if (items === null)
    return (
      <button type="button" className="btn" title="まちがえて消した回を、消す前の内容で着順表に戻します" disabled={loading} onClick={load}>
        {loading ? "読み込み中…" : "消したデータ一覧"}
      </button>
    );
  return (
    <>
      <StepLabel left="消したデータ一覧" right={`${tableMark(table)} ${table}卓・今日消した回`} />
      {err && <div className="alert error">{err}</div>}
      {!items.length && <p className="caption">この卓で今日消した回はありません</p>}
      {items.map((e) => {
        const names = orderText(e.game);
        const memo = noteTags(e.game.note).join("・");
        const m = /理由: (.*)$/.exec(e.detail);
        const notes = [`${mdHm(e.deletedAt)} に消した`, ...(m ? [`理由: ${m[1]}`] : [])];
        const when = e.game.at ? `${mdHm(e.game.at)} の回` : "日時不明の回";
        return (
          <div key={e.did} style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div className="restore-item">
              <div className="restore-when">{when}</div>
              <div className="restore-names">
                {names}
                {memo && <span className="restore-note">（{memo}）</span>}
              </div>
              <div className="restore-note">{notes.join(" ／ ")}</div>
            </div>
            {confirm !== e.did ? (
              <button type="button" className="btn" onClick={() => setConfirm(e.did)}>
                元に戻す
              </button>
            ) : (
              <>
                <div className="alert warning">
                  {when}（{names}）を着順表に戻します。よろしいですか？
                </div>
                <div className="row2">
                  <button type="button" className="btn" onClick={() => setConfirm(null)}>
                    やめる
                  </button>
                  <ActBtn
                    primary
                    onClick={async () => {
                      try {
                        must(await restoreGame(e.did, table));
                        setConfirm(null);
                        toast(`${table}卓の ${when}（${names}）を元に戻しました`);
                        refresh();
                        await load();
                      } catch (x) {
                        setConfirm(null);
                        setErr(`戻せませんでした: ${errText(x)}`);
                      }
                    }}
                  >
                    戻す
                  </ActBtn>
                </div>
              </>
            )}
          </div>
        );
      })}
      <button
        type="button"
        className="btn"
        onClick={() => {
          setItems(null);
          setConfirm(null);
        }}
      >
        閉じる
      </button>
    </>
  );
}
