// 過去の着順表 (Streamlit 版 page_sheets / render_score_sheet と同じ)
import { Fragment, type ReactNode } from "react";
import { DayPlayers } from "@/app/input/sheet";
import {
  displayName,
  GAME_FEE_TABLE,
  type Game,
  hhmm,
  jpDate,
  NOTE_DISCOUNTS,
  NOTE_SHORT,
  normalizePlayType,
  noteTags,
  PAPER_CHUNK,
  SEATS,
  weekday,
} from "@/lib/pine/logic";
import { loadView, memo } from "@/lib/pine/view-data";
import { ParamSelect } from "../params";
import { Alert, Expander, FitTable, type Row } from "../ui";
import { EditPick } from "./edit-pick";

type SP = Record<string, string | string[] | undefined>;
const TYPES = ["A客", "AS", "B客", "BS"] as const;

/** 卓 → セット → 時刻 → 入力順 (入力アプリと同じ) */
const bySheet = (a: Game, b: Game) =>
  a.table - b.table ||
  a.set - b.set ||
  (a.at < b.at ? -1 : a.at > b.at ? 1 : 0) ||
  a.id - b.id;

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
      <th className="seat-head-A">A席</th>
      <th className="seat-head-B">B席</th>
      <th className="seat-head-C">C席</th>
    </tr>
  </thead>
);

function TableSheet({
  t,
  games,
  date,
}: {
  t: number;
  games: Game[];
  date: string;
}) {
  const label = `${t}卓`;
  const typeCounts: Record<string, number> = { A客: 0, AS: 0, B客: 0, BS: 0, 不明: 0 };
  const disc: Record<string, number> = Object.fromEntries(
    Object.keys(NOTE_DISCOUNTS).map((k) => [k, 0]),
  );
  const players = new Map<string, Map<string, number>>(); // 名前 → {タイプ: 枚数}
  const add = (nm: string, k: string, v: number) => {
    const m = players.get(nm) ?? new Map<string, number>();
    m.set(k, (m.get(k) ?? 0) + v);
    players.set(nm, m);
  };
  type Entry = { members: string; name: ReactNode; row: ReactNode };
  const entries: Entry[] = games.map((g, i) => {
    for (const s of SEATS) {
      const { name, type, rank } = g.seats[s];
      if (!name || rank !== 1) continue;
      const tp = normalizePlayType(type);
      if (tp) {
        typeCounts[tp] += GAME_FEE_TABLE[tp];
        add(name, tp, GAME_FEE_TABLE[tp]);
      } else {
        typeCounts["不明"] += 1;
        add(name, "不明", 1);
      }
    }
    const tags = noteTags(g.note);
    for (const tg of tags) disc[tg] += 1;
    const members =
      SEATS.map((s) => g.seats[s].name.trim()).join("|") +
      "|" +
      SEATS.map((s) => g.seats[s].type.trim()).join("|");
    const time = g.at.startsWith("1900") ? "" : hhmm(g.at);
    return {
      members,
      name: (
        <tr className="name-row">
          <td className="col-no" />
          {SEATS.map((s) => (
            <NameCell
              key={s}
              nm={g.seats[s].name.trim() || "-"}
              tp={g.seats[s].type.trim()}
            />
          ))}
        </tr>
      ),
      row: (
        <tr>
          <td className="col-no">
            {i + 1}
            {time && <span className="no-time">{time}</span>}
          </td>
          {SEATS.map((s) => {
            const rk = g.seats[s].rank;
            if (rk === 1)
              return (
                <td key={s} className="rank-cell rank1">
                  1
                  {tags.map((tg) => (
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
      ),
    };
  });
  const cols: Entry[][] = [];
  for (let i = 0; i < entries.length; i += PAPER_CHUNK)
    cols.push(entries.slice(i, i + PAPER_CHUNK));
  const discTotal = Object.entries(disc).reduce(
    (a, [k, n]) => a + NOTE_DISCOUNTS[k] * n,
    0,
  );
  const totalPieces =
    TYPES.reduce((a, k) => a + typeCounts[k], 0) + typeCounts["不明"] - discTotal;
  const parts: ReactNode[] = TYPES.filter((k) => typeCounts[k] > 0).map((k) => (
    <Fragment key={k}>
      {k} <strong>{typeCounts[k]}</strong>
    </Fragment>
  ));
  if (typeCounts["不明"] > 0)
    parts.push(
      <span key="u" style={{ color: "#b04" }}>
        タイプ未設定のトップ <strong>{typeCounts["不明"]}</strong>回
      </span>,
    );
  if (discTotal)
    parts.push(
      <span key="d" style={{ color: "#9a2f2f" }}>
        値引き{" "}
        {Object.entries(disc)
          .filter(([, n]) => n)
          .map(([k, n], i) => (
            <Fragment key={k}>
              {i > 0 && "・"}
              {k}×{n} <strong>−{NOTE_DISCOUNTS[k] * n}</strong>
            </Fragment>
          ))}
      </span>,
    );
  // プレイヤー別の内訳 (枚数の多い順。列は出てきた順。Streamlit 版の DataFrame と同じ)
  const pRows = [...players].map(([nm, m]) => {
    const r: Row = { 名前: nm };
    for (const k of [...TYPES, "不明"]) if (m.get(k)) r[k] = m.get(k)!;
    r["合計"] = [...m.values()].reduce((a, b) => a + b, 0);
    return r;
  });
  pRows.sort((a, b) => Number(b["合計"]) - Number(a["合計"]));
  const colOrder: string[] = [];
  for (const r of pRows)
    for (const k of Object.keys(r)) if (!colOrder.includes(k)) colOrder.push(k);
  const pTable = pRows.map(
    (r) => Object.fromEntries(colOrder.map((k) => [k, r[k] ?? 0])) as Row,
  );

  return (
    <>
      <div className="paper-title">🎲 {label}</div>
      <div className="paper-wrap">
        <div className="paper-cols">
          {cols.map((col, ci) => {
            const shown = col.map(
              (e, i) => i === 0 || e.members !== col[i - 1].members,
            );
            return (
              <div className="paper-block" key={ci}>
                <table className="paper-table">
                  {THEAD}
                  <tbody>
                    {col.map((e, i) => (
                      <Fragment key={i}>
                        {shown[i] && e.name}
                        {e.row}
                      </Fragment>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          })}
        </div>
        <table className="paper-table paper-foot">
          <tbody>
            <tr className="gamecount-row">
              <td className="col-no">代</td>
              <td colSpan={3} style={{ textAlign: "left", paddingLeft: 8 }}>
                {parts.length ? (
                  <>
                    {parts.map((p, i) => (
                      <Fragment key={i}>
                        {i > 0 && "　"}
                        {p}
                      </Fragment>
                    ))}
                    　/　計 <strong>{totalPieces}</strong>枚
                  </>
                ) : (
                  `計 ${games.length} 戦`
                )}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <EditPick
        label={`${label}の修正する回`}
        back={`/sheets?date=${date}`}
        options={games.map((g, i) => ({
          id: g.id,
          text:
            `${i + 1}回目：` +
            SEATS.map(
              (s) =>
                `${displayName(g.seats[s].name.trim()) || "-"} ${g.seats[s].rank}着`,
            ).join(" / "),
        }))}
      />
      {pRows.length > 0 && (
        <Expander title={`🧾 ${label} のゲーム代内訳 (プレイヤー別)`}>
          <FitTable rows={pTable} />
          <p className="caption">
            この卓の総枚数: <strong>{totalPieces}枚</strong> (全{games.length}
            半荘)　／　料金: A客3枚・B客4枚・AS1枚・BS1枚
            (トップを取った人が支払い)
          </p>
        </Expander>
      )}
    </>
  );
}

export async function Sheets({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const v = await loadView();
  // 対局のある日 (今日は除き、昨日から。入力アプリと同じ)
  const dates = memo(v, "sheetDates:" + v.today, () =>
    [...new Set(v.games.map((g) => g.date ?? ""))]
      .filter((d) => d && d !== "1900-01-01" && d < v.today)
      .sort()
      .reverse(),
  );
  if (!dates.length) return <Alert>過去の対局データがありません。</Alert>;
  const date =
    typeof q.date === "string" && dates.includes(q.date) ? q.date : dates[0];
  const labels = Object.fromEntries(dates.map((d) => [d, `${jpDate(d)} (${weekday(d)})`]));
  const day = v.games.filter((g) => g.date === date).sort(bySheet);
  const players = new Set<string>();
  for (const g of day)
    for (const s of SEATS)
      if (g.seats[s].name.trim()) players.add(g.seats[s].name.trim());
  const tables = [...new Set(day.map((g) => g.table))].sort((a, b) => a - b);
  return (
    <>
      <ParamSelect
        label="📅 日付を選択"
        name="date"
        value={date}
        options={dates}
        def={dates[0]}
        labels={labels}
      />
      {!day.length ? (
        <Alert>この日の対局データはありません。</Alert>
      ) : (
        <>
          <div className="pts" style={{ margin: "0.5rem 0 0.8rem" }}>
            <span className="rankpt-pt">
              🀄 対局数 <strong>{day.length}</strong>
            </span>
            <span className="rankpt-pt">
              🎲 卓数 <strong>{tables.length}</strong>
            </span>
            <span className="rankpt-pt">
              👥 参加者 <strong>{players.size}</strong>人
            </span>
          </div>
          <DayPlayers games={day} />
          {tables.map((t) => (
            <TableSheet
              key={t}
              t={t}
              games={day.filter((g) => g.table === t)}
              date={date}
            />
          ))}
        </>
      )}
    </>
  );
}
