// 紙の着順表と、締め・集金の A・B の表 (Streamlit 版の _render_table / _ab_table_html と同じ形)
import { Fragment, type ReactNode } from "react";
import { fx } from "@/lib/pine/format";
import {
  abStats,
  asBack,
  calcGameFee,
  CLOSE_MID,
  type Closing,
  dayPlayerStats,
  displayName,
  type Fee,
  feeCuts,
  type Game,
  hhmm,
  NOTE_DISCOUNTS,
  NOTE_SHORT,
  noteTags,
  PAPER_CHUNK,
  SEATS,
  sheetOrder,
  tableColor,
  tableMark,
} from "@/lib/pine/logic";

export function TableTag({ t, extra = "" }: { t: number; extra?: string }) {
  return (
    <span className="tbl-tag" style={{ background: tableColor(t) }}>
      {t}卓{extra}
    </span>
  );
}

export function StepLabel({
  left,
  right = "",
}: {
  left: ReactNode;
  right?: ReactNode;
}) {
  return (
    <div className="step-label">
      <b>{left}</b>
      <span>{right}</span>
    </div>
  );
}

/** A を上の段、B を下の段にした表 (客トップ・Sトップ・ゲーム代・ゲーム代バック・Aスタッフゲームバック) */
export function AbTable({
  games,
  before,
  showAs = true,
  compact = false,
}: {
  games: Game[];
  before?: Game[];
  showAs?: boolean;
  compact?: boolean;
}) {
  const ab = abStats(games);
  const as = showAs ? asBack(games, before) : { total: 0, people: [] };
  const rows: [string, string, (typeof ab)["A"]][] = [
    ["A", "A", ab.A],
    ["B", "B", ab.B],
  ];
  if (ab["?"].tops) rows.push(["?", "不明", ab["?"]]);
  const n = (v: number, unit: string, tag: string) => (
    <>
      <span className="ab-tag">{tag}</span>
      {v ? (
        <>
          <b>{v}</b>
          <small>{unit}</small>
        </>
      ) : (
        <span className="ab-zero">0</span>
      )}
    </>
  );
  const tags = (k: string) =>
    k === "?"
      ? ["不明", "不明", "不明", "不明"]
      : [`${k}客`, `${k}S`, `${k}代`, `${k}バック`];
  const tops = rows.reduce((a, r) => a + r[2].tops, 0);
  const disc = rows.reduce((a, r) => a + r[2].disc, 0);
  const tagCount: Record<string, number> = {};
  if (disc)
    for (const g of games)
      for (const t of noteTags(g.note)) tagCount[t] = (tagCount[t] ?? 0) + 1;
  return (
    <>
      <table className="ab-table">
        <thead>
          <tr>
            <th className="ab-corner">
              計<b>{tops}</b>
            </th>
            <th>
              客<br />
              トップ
            </th>
            <th>
              S<br />
              トップ
            </th>
            <th>ゲーム代</th>
            <th>
              ゲーム代
              <br />
              バック
            </th>
            {showAs && (
              <th className="ab-as-head">
                Aスタッフ
                <br />
                ゲーム
                <br />
                バック
              </th>
            )}
          </tr>
        </thead>
        <tbody>
          {rows.map(([k, lbl, g]) => {
            const tg = tags(k);
            return (
              <tr key={k} className={`ab-${k === "?" ? "q" : k.toLowerCase()}`}>
                <th>{lbl}</th>
                <td>{n(g.guest, "回", tg[0])}</td>
                <td>{n(g.staff, "回", tg[1])}</td>
                <td className="ab-fee">{n(g.fee, "枚", tg[2])}</td>
                <td className="ab-back">{n(g.disc, "枚", tg[3])}</td>
                {showAs &&
                  (k === "A" ? (
                    <td className="ab-back">{n(as.total, "枚", "AS代")}</td>
                  ) : (
                    <td className="ab-na" />
                  ))}
              </tr>
            );
          })}
        </tbody>
      </table>
      {disc > 0 && (
        <div className="ab-note">
          {compact ? "バック：" : "バックの内訳："}
          {Object.entries(tagCount)
            .map(([t, c]) => `${t} ${c}回 ${NOTE_DISCOUNTS[t] * c}枚`)
            .join("・")}
          {compact ? "" : "（ゲーム代はバックを引いたあとの枚数）"}
        </div>
      )}
      {as.people.length > 0 && (
        <div className="ab-note ab-note-as">
          Aスタッフゲームバック（6回ごとに1枚）：
          {as.people
            .map(
              (p) =>
                `${displayName(p.name)} ${p.before ? `${p.before}+${p.count}=${p.before + p.count}` : p.count}回→${p.chips}枚`,
            )
            .join("・")}
        </div>
      )}
    </>
  );
}

function NameCell({ nm, tp }: { nm: string; tp: string }) {
  return (
    <td>
      <span className="name-txt">{displayName(nm)}</span>
      {tp && <span className="name-type">{tp}</span>}
    </td>
  );
}

const THEAD = (
  <thead>
    <tr>
      <th className="col-no">回</th>
      <th>A席</th>
      <th>B席</th>
      <th>C席</th>
    </tr>
  </thead>
);

/** 1卓分の着順表。メンバー (名前かタイプ) が変わったら名前行を入れる。集金の区切りごとにゲーム代の行 */
export function PaperTable({
  games,
  cuts,
  mid,
}: {
  games: Game[];
  cuts: Fee[];
  mid?: Closing | null;
}) {
  const ordered = sheetOrder(games, cuts);
  let midAfter: number | null = null;
  if (mid) {
    const inside = ordered.filter((g) => g.id <= mid.last);
    if (inside.length) midAfter = inside[inside.length - 1].id;
  }
  const totals = { done: 0, open: 0 };
  type Entry = {
    sec: number;
    members: string;
    name: ReactNode;
    row: ReactNode;
    fee: ReactNode;
  };
  const entries: Entry[] = [];
  const secs = [...new Set(ordered.map((g) => g.sec))];
  for (const sec of secs) {
    const inSec = ordered.filter((g) => g.sec === sec);
    const paid = sec < cuts.length;
    inSec.forEach((g, i) => {
      const members =
        SEATS.map((s) => g.seats[s].name).join("|") +
        "|" +
        SEATS.map((s) => g.seats[s].type.trim()).join("|");
      const name = (
        <tr className={"name-row" + (paid ? " paid" : "")}>
          <td className="col-no" />
          {SEATS.map((s) => (
            <NameCell
              key={s}
              nm={g.seats[s].name || "-"}
              tp={g.seats[s].type.trim()}
            />
          ))}
        </tr>
      );
      const t = hhmm(g.at);
      const row = (
        <tr className={paid ? "paid" : undefined}>
          <td className="col-no">
            {g.no}
            {t && !g.at.startsWith("1900") && (
              <span className="no-time">{t}</span>
            )}
          </td>
          {SEATS.map((s) => {
            const rk = g.seats[s].rank;
            if (rk === 1)
              return (
                <td key={s} className="rank-cell rank1">
                  1
                  {noteTags(g.note).map((tg) => (
                    <span key={tg} className="memo-tag">
                      {NOTE_SHORT[tg]}−{NOTE_DISCOUNTS[tg]}
                    </span>
                  ))}
                </td>
              );
            if (rk === 2 || rk === 3)
              return (
                <td key={s} className="rank-cell">
                  {rk}
                </td>
              );
            return (
              <td key={s} className="empty-cell">
                ·
              </td>
            );
          })}
        </tr>
      );
      let fee: ReactNode = null;
      if (i === inSec.length - 1) {
        const info = calcGameFee(inSec);
        const cut = sec < cuts.length ? cuts[sec] : null;
        totals[cut ? "done" : "open"] += info.total;
        fee = (
          <tr className={"fee-row" + (cut ? " paid" : "")}>
            <td colSpan={4}>
              <details className="fee-fold" open={!cut}>
                <summary>
                  <span className="fee-head">
                    ゲーム代 <b className="fee-total">{info.total}枚</b>
                    <span className="fee-games">
                      {inSec[0].no}〜{g.no}回
                    </span>
                  </span>
                  <span className="fee-right">
                    {cut ? (
                      <span className="fee-status done">
                        集金済 {hhmm(cut.at)}
                      </span>
                    ) : (
                      <span className="fee-status open">未集金</span>
                    )}
                    <span className="fee-more">内訳</span>
                  </span>
                </summary>
                <div className="fee-detail">
                  <AbTable games={inSec} showAs={false} compact />
                </div>
              </details>
            </td>
          </tr>
        );
      }
      if (midAfter !== null && g.id === midAfter && mid)
        fee = (
          <>
            {fee}
            <tr className="mid-row">
              <td colSpan={4}>
                中間締め {hhmm(mid.at)}
                <span>（ここまで{mid.games}回・全卓）</span>
              </td>
            </tr>
          </>
        );
      entries.push({ sec, members, name, row, fee });
    });
  }
  const cols: Entry[][] = [];
  for (let i = 0; i < entries.length; i += PAPER_CHUNK)
    cols.push(entries.slice(i, i + PAPER_CHUNK));
  const total = totals.done + totals.open;
  return (
    <div className="paper-wrap">
      <div className="paper-cols">
        {cols.map((col, ci) => {
          let prevSec: number | null = null;
          let prevMembers: string | null = null;
          return (
            <div className="paper-block" key={ci}>
              <table className="paper-table">
                {THEAD}
                <tbody>
                  {col.map((e, i) => {
                    if (e.sec !== prevSec) {
                      prevMembers = null;
                      prevSec = e.sec;
                    }
                    const showName = e.members !== prevMembers;
                    prevMembers = e.members;
                    return (
                      <Fragment key={i}>
                        {showName && e.name}
                        {e.row}
                        {e.fee}
                      </Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
          );
        })}
      </div>
      <table className="paper-table paper-foot">
        <tbody>
          <tr className="gamecount-row">
            <td className="col-no">計</td>
            <td colSpan={3} style={{ textAlign: "left", paddingLeft: 8 }}>
              この卓のゲーム代 合計 <strong>{total}枚</strong>
              {totals.open > 0 &&
                `（集金済 ${totals.done}枚・未集金 ${totals.open}枚）`}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

/** その日の全卓の着順表 (卓ごとに見出し + 表)。sideBySide なら幅のある画面で卓を横に並べる */
export function PaperSheet({
  games,
  fees,
  closings,
  sideBySide = false,
}: {
  games: Game[];
  fees: Fee[];
  closings: Closing[];
  sideBySide?: boolean;
}) {
  if (!games.length)
    return <div className="alert info">この日の対局データはありません。</div>;
  const tables = [...new Set(games.map((g) => g.table))].sort((a, b) => a - b);
  const mid = closings.find((c) => c.kind === CLOSE_MID) ?? null;
  const one = (t: number) => (
    <div className="sheet-one" key={t}>
      <div
        className="paper-title"
        style={{ borderTop: `4px solid ${tableColor(t)}` }}
      >
        {tableMark(t)} {t}卓
      </div>
      <PaperTable
        games={games.filter((g) => g.table === t)}
        cuts={feeCuts(fees, t)}
        mid={mid}
      />
    </div>
  );
  if (!sideBySide || tables.length === 1) return <>{tables.map(one)}</>;
  return (
    <div
      className="sheets-side"
      style={{ ["--per" as string]: Math.min(tables.length, 3) }}
    >
      {tables.map(one)}
    </div>
  );
}

/** その日のサマリバッジと、だれが何回打ったか */
export function DaySummary({ games }: { games: Game[] }) {
  const players = new Set<string>();
  for (const g of games)
    for (const s of SEATS) if (g.seats[s].name) players.add(g.seats[s].name);
  return (
    <>
      <div>
        <span className="summary-badge">
          対局 <strong>{games.length}</strong>
        </span>
        <span className="summary-badge">
          卓 <strong>{new Set(games.map((g) => g.table)).size}</strong>
        </span>
        <span className="summary-badge">
          参加 <strong>{players.size}</strong>人
        </span>
      </div>
      <DayPlayers games={games} />
    </>
  );
}

/** その日だれが何回打ったか (着順の内訳つき。両アプリ共通の day_players_html と同じ) */
export function DayPlayers({ games }: { games: Game[] }) {
  const rows = dayPlayerStats(games);
  if (!rows.length) return null;
  return (
    <details className="dp-fold">
      <summary>
        <span>だれが何回打ったか（{rows.length}人）</span>
        <span className="dp-more">着順の内訳</span>
      </summary>
      <div className="dp-wrap">
        <table className="dp-table">
          <thead>
            <tr>
              <th className="dp-name">名前</th>
              <th>打数</th>
              <th className="dp-r1">1着</th>
              <th className="dp-r2">2着</th>
              <th className="dp-r3">3着</th>
              <th>平均着順</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => {
              const ranked = r.r1 + r.r2 + r.r3;
              return (
                <tr key={r.name}>
                  <td className="dp-name">
                    {displayName(r.name)}
                    {r.type && <span className="dp-type">{r.type}</span>}
                  </td>
                  <td className="dp-games">{r.games}</td>
                  {[r.r1, r.r2, r.r3].map((v, i) => (
                    <td
                      key={i}
                      className={`dp-r${i + 1}${v === 0 ? " dp-zero" : ""}`}
                    >
                      {v}
                    </td>
                  ))}
                  <td className="dp-avg">
                    {ranked
                      ? fx((r.r1 + 2 * r.r2 + 3 * r.r3) / ranked, 2)
                      : "-"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </details>
  );
}
