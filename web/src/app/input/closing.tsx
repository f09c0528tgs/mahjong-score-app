"use client";

// 締め (中間締め・1日締め) の欄。Streamlit 版の render_closing_section / _close_dialog / _render_mid_insert と同じ
import { type ReactNode, useEffect, useRef, useState } from "react";
import {
  addDays,
  calcGameFee,
  CLOSE_DAY,
  CLOSE_MID,
  type Closing,
  type Fee,
  feeCuts,
  type Game,
  hhmm,
  LOGICAL_DAY_HOUR,
  sheetOrder,
  toMs,
  weekday,
} from "@/lib/pine/logic";
import { doClosing, insertMidClosing, undoClosing } from "./actions";
import { errText, must } from "./ctx";
import { ActBtn } from "./parts";
import { AbTable, PaperSheet, StepLabel, TableTag } from "./sheet";

type Part = [string, Game[], Game[]?];

function CloseCard({ title, status, parts, done, children }: { title: string; status: string; parts: Part[]; done: boolean; children?: ReactNode }) {
  return (
    <div className={`close-card ${done ? "done" : "open"}`}>
      <div className="close-head">
        <span className="close-title">{title}</span>
        <span className="close-status">{status}</span>
      </div>
      {parts.map(([lbl, g, before]) => (
        <div key={lbl}>
          {parts.length > 1 && (
            <div className="ab-part">
              {lbl}
              <span>{g.length}回</span>
            </div>
          )}
          <AbTable games={g} before={before} />
        </div>
      ))}
      {children}
    </div>
  );
}

const isAuto = (c: Closing) => c.at.endsWith(" 12:00:00");

export function ClosingSection(props: {
  games: Game[];
  closings: Closing[];
  fees: Fee[];
  date: string;
  editable: boolean;
  toast: (m: string) => void;
  refresh: () => void;
}) {
  const { games, closings, fees, date, editable, toast, refresh } = props;
  const [dialog, setDialog] = useState<{ kind: string; confirm: boolean } | null>(null);
  const [err, setErr] = useState("");
  const mid = closings.find((c) => c.kind === CLOSE_MID) ?? null;
  const day = closings.find((c) => c.kind === CLOSE_DAY) ?? null;
  if (!editable && !mid && !day) return null;
  if (!games.length && !mid && !day) return null;

  const part = (lo?: number | null, hi?: number | null) => games.filter((g) => (lo == null || g.id > lo) && (hi == null || g.id <= hi));
  const midNo = mid?.last ?? null;
  const dayNo = day?.last ?? null;

  let card: ReactNode;
  let undoKind: string | null = null;
  let later = 0;
  if (day) {
    const dayHm = hhmm(day.at) + (isAuto(day) ? "（自動）" : "");
    const status = mid ? `✅ 中間締め ${hhmm(mid.at)} ／ 1日締め ${dayHm}` : `✅ 1日締め ${dayHm}`;
    const parts: Part[] = mid
      ? [["1日合計", part(null, dayNo)], ["中間締めまで", part(null, midNo)], ["中間締めのあと", part(midNo, dayNo), part(null, midNo)]]
      : [["1日合計", part(null, dayNo)]];
    card = <CloseCard title="1日締め" status={status} parts={parts} done />;
    later = part(dayNo).length;
    undoKind = CLOSE_DAY;
  } else if (mid) {
    card = (
      <CloseCard
        title="中間締め"
        status={`✅ 済 ${hhmm(mid.at)}`}
        parts={[["中間締めまで", part(null, midNo)], ["そのあと（いま）", part(midNo), part(null, midNo)]]}
        done
      />
    );
    undoKind = CLOSE_MID;
  } else {
    card = <CloseCard title="今日ここまで" status="⏳ まだ締めていません" parts={[["いまの時点", part()]]} done={false} />;
  }

  const views = ([[CLOSE_MID, mid], [CLOSE_DAY, day]] as const).filter(([, r]) => r).map(([k]) => k);
  const choices: string[] = [];
  if (editable && !mid && !day) choices.push(CLOSE_MID);
  if (editable && !day) choices.push(CLOSE_DAY);

  const undo = async (kind: string) => {
    setErr("");
    try {
      must(await undoClosing(kind, date));
      toast(`${kind}を取り消しました`);
      refresh();
    } catch (e) {
      setErr(`取り消せませんでした: ${errText(e)}`);
    }
  };

  return (
    <div className="close-area" style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
      <StepLabel left="締め（トップ回数とゲーム代）" right="全卓の合計" />
      {card}
      {editable && later > 0 && (
        <div className="alert warning">
          1日締めのあとに {later}回 記録されています（上の表には入っていません）。入れて数え直すときは「1日締めを取り消す」を押してから、もう一度締めてください。
        </div>
      )}
      {views.length > 0 && (
        <div className="row2">
          {views.map((k) => (
            <button type="button" key={k} className="btn" onClick={() => setDialog({ kind: k, confirm: false })}>
              {k}までの着順表を見る
            </button>
          ))}
        </div>
      )}
      {choices.length > 0 && (
        <div className="row2">
          {choices.map((k) => (
            <button type="button" key={k} className={"btn" + (k === CLOSE_DAY && mid ? " primary" : "")} onClick={() => setDialog({ kind: k, confirm: true })}>
              {k === CLOSE_MID ? "中間締めをする" : "1日を締める"}
            </button>
          ))}
        </div>
      )}
      {!mid && games.length > 0 && (editable || day) && <MidInsert games={games} fees={fees} date={date} day={day} toast={toast} refresh={refresh} />}
      {mid && day && (
        <ActBtn title="中間締めだけを消します。1日締めと対局の記録はそのままです。" onClick={() => undo(CLOSE_MID)}>
          中間締めを取り消す
        </ActBtn>
      )}
      {editable && undoKind && (
        <ActBtn title="押し間違えたときに。対局の記録は消えません。" onClick={() => undo(undoKind!)}>
          {undoKind}を取り消す
        </ActBtn>
      )}
      {err && <div className="alert error">{err}</div>}
      {dialog && (
        <CloseDialog
          {...dialog}
          games={games}
          fees={fees}
          closings={closings}
          date={date}
          midNo={midNo}
          dayNo={dayNo}
          rec={dialog.kind === CLOSE_MID ? mid : day}
          onClose={() => setDialog(null)}
          onDone={(msg) => {
            setDialog(null);
            toast(msg);
            refresh();
          }}
        />
      )}
    </div>
  );
}

/** 卓ごとの集金済 / 未集金 の枚数 */
function FeeByTable({ games, fees }: { games: Game[]; fees: Fee[] }) {
  const tables = [...new Set(games.map((g) => g.table))].sort((a, b) => a - b);
  if (!tables.length) return null;
  return (
    <>
      <div className="cdlg-sub">卓ごとのゲーム代</div>
      {tables.map((t) => {
        const tg = games.filter((g) => g.table === t);
        const cuts = feeCuts(fees, t);
        const lastCut = cuts.length ? cuts[cuts.length - 1].last : null;
        const done = calcGameFee(tg.filter((g) => lastCut !== null && g.id <= lastCut)).total;
        const open = calcGameFee(tg.filter((g) => lastCut === null || g.id > lastCut)).total;
        return (
          <div className="fee-line" key={t}>
            <span>
              <TableTag t={t} /> {tg.length}回
            </span>
            <span>
              集金済 {done}枚{open > 0 && <>・<b className="cdlg-open">未集金 {open}枚</b></>}
            </span>
          </div>
        );
      })}
    </>
  );
}

/** 締めの一覧 (画面の上に重ねて出す)。confirm なら下に [やめる] [締める] */
function CloseDialog(props: {
  kind: string;
  confirm: boolean;
  games: Game[];
  fees: Fee[];
  closings: Closing[];
  date: string;
  midNo: number | null;
  dayNo: number | null;
  rec: Closing | null;
  onClose: () => void;
  onDone: (msg: string) => void;
}) {
  const { kind, confirm, date, midNo } = props;
  const ref = useRef<HTMLDialogElement>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  const hi = confirm ? null : kind === CLOSE_MID ? props.midNo : props.dayNo;
  // 締めの時点までの対局と集金 (締めたあとに集めた分を「集金済」と出さないように)
  const scope = hi == null ? props.games : props.games.filter((g) => g.id <= hi);
  let fees = props.fees;
  if (hi != null) {
    const until = props.rec ? toMs(props.rec.at) : NaN;
    fees = fees.filter((f) => f.last <= hi && (Number.isNaN(until) || Number.isNaN(toMs(f.at)) || toMs(f.at) <= until));
  }
  const parts: Part[] =
    kind === CLOSE_DAY && midNo !== null
      ? [["1日合計", scope], ["中間締めまで", scope.filter((g) => g.id <= midNo)], ["中間締めのあと", scope.filter((g) => g.id > midNo), scope.filter((g) => g.id <= midNo)]]
      : [[confirm ? "いまの時点" : `${kind}まで`, scope]];
  const [, m, d] = date.split("-");
  const when = `${m}月${d}日（${weekday(date)}）`;
  const cards = parts.map(([lbl, g, before], i) => (
    <div className="close-card" key={lbl}>
      <div className="close-head">
        <span className="close-title">{lbl}</span>
        <span className="close-status">全卓 {g.length}回</span>
      </div>
      <AbTable games={g} before={before} />
      {i === 0 && <FeeByTable games={scope} fees={fees} />}
    </div>
  ));
  return (
    <dialog className="cdlg" ref={ref} onClose={props.onClose} onCancel={props.onClose}>
      <div className="cdlg-inner">
        <div className="cdlg-title">
          <span>{confirm ? `${kind}の確認` : `${kind}までの着順表`}</span>
          <button type="button" aria-label="閉じる" onClick={() => ref.current?.close()}>
            ✕
          </button>
        </div>
        <div className="cdlg-lead">
          {confirm ? (
            <>
              {when} の、いまの時点までの <b>{scope.length}回</b> で{kind}をします。
            </>
          ) : (
            <>
              {when} {props.rec ? hhmm(props.rec.at) : ""} の{kind}までの <b>{scope.length}回</b> です。
            </>
          )}
        </div>
        {cards.length === 3 ? (
          <>
            {cards[0]}
            <div className="cdlg-pair">
              {cards[1]}
              {cards[2]}
            </div>
          </>
        ) : (
          <div className="cdlg-grid">{cards}</div>
        )}
        <StepLabel left="着順表" right="回の番号の下は記録した時刻" />
        {scope.length ? <PaperSheet games={scope} fees={fees} closings={props.closings} sideBySide /> : <div className="alert info">この時点までの対局はありません。</div>}
        {err && <div className="alert error">{err}</div>}
        {confirm ? (
          <div className="cdlg-foot">
            <div className="row2">
              <button type="button" className="btn keycap cancel" onClick={() => ref.current?.close()}>
                やめる
              </button>
              <ActBtn
                primary
                keycap="go"
                onClick={async () => {
                  setErr("");
                  try {
                    const r = must(await doClosing(kind));
                    props.onDone(`${kind}をしました（${r.counts.games}回分）`);
                  } catch (e) {
                    setErr(`締めを記録できませんでした: ${errText(e)}`);
                  }
                }}
              >
                {kind}をする
              </ActBtn>
            </div>
          </div>
        ) : (
          <div style={{ height: 16 }} />
        )}
      </div>
    </dialog>
  );
}

/** 「中間締めを後から入れる」: 押し忘れたときに、時刻を選んで中間締めを入れる */
function MidInsert({ games, fees, date, day, toast, refresh }: { games: Game[]; fees: Fee[]; date: string; day: Closing | null; toast: (m: string) => void; refresh: () => void }) {
  const [open, setOpen] = useState(false);
  const [time, setTime] = useState("21:00");
  const [err2, setErr2] = useState("");
  if (!open)
    return (
      <button type="button" className="btn" title="中間締めを押し忘れたときに。選んだ時刻までに記録した回で中間締めにします" onClick={() => setOpen(true)}>
        中間締めを後から入れる（時刻を選ぶ）
      </button>
    );
  const [h, mi] = time.split(":").map(Number);
  const d = h < LOGICAL_DAY_HOUR ? addDays(date, 1) : date;
  const when = `${d} ${time}:59`;
  const sel = games.filter((g) => toMs(g.at) <= toMs(when));
  const lastNo = sel.length ? Math.max(...sel.map((g) => g.id)) : null;
  const scope = lastNo === null ? [] : games.filter((g) => g.id <= lastNo);
  let err: string | null = null;
  if (day && toMs(when) >= toMs(day.at)) err = `1日締め（${hhmm(day.at)}）より前の時刻にしてください`;
  if (!err && lastNo === null) err = "この時刻までに記録した回がありません";
  if (Number.isNaN(h) || Number.isNaN(mi)) err = "時刻を選んでください";
  let after: Game[] = [];
  if (!err && lastNo !== null) {
    after = games.filter((g) => g.id > lastNo && (!day || g.id <= day.last));
  }
  const tables = [...new Set(games.map((g) => g.table))].sort((a, b) => a - b);
  return (
    <div className="fix-box">
      <div className="fix-head">中間締めを後から入れる</div>
      <div>
        <div className="wlabel">中間締めの時刻（この時刻までに記録した回が「中間締めまで」になります）</div>
        <input type="time" step={60} value={time} onChange={(e) => setTime(e.target.value)} />
      </div>
      {err ? (
        <div className="alert error">{err}</div>
      ) : (
        <CloseCard title={`${time} で中間締めにすると`} status={`全卓 ${scope.length}回`} parts={[["中間締めまで", scope], ["中間締めのあと", after, scope]]} done={false}>
          {tables.map((t) => {
            const o = sheetOrder(
              games.filter((g) => g.table === t),
              feeCuts(fees, t),
            );
            const inside = o.filter((g) => g.id <= lastNo!);
            const r = inside.length ? inside.reduce((a, b) => (b.no > a.no ? b : a)) : null;
            return (
              <div className="fee-line" key={t}>
                <span>
                  <TableTag t={t} />
                </span>
                <span>{r ? `${r.no}回目（${hhmm(r.at)}）まで` : "まだ0回"}</span>
              </div>
            );
          })}
        </CloseCard>
      )}
      {err2 && <div className="alert error">{err2}</div>}
      <div className="row2">
        <button type="button" className="btn" onClick={() => setOpen(false)}>
          やめる
        </button>
        <ActBtn
          primary
          disabled={!!err}
          onClick={async () => {
            setErr2("");
            try {
              const r = must(await insertMidClosing(date, time));
              setOpen(false);
              toast(`${time} の中間締めを入れました（${r.counts.games}回分）`);
              refresh();
            } catch (e) {
              setErr2(`中間締めを入れられませんでした: ${errText(e)}`);
            }
          }}
        >
          この時刻で中間締めを入れる
        </ActBtn>
      </div>
    </div>
  );
}
