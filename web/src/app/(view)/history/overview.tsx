// データ参照の「期間統計・詳細検索」(Streamlit 版 _page_history_overview と同じ)
import { Fragment } from "react";
import { fx } from "@/lib/pine/format";
import {
  displayName,
  type Game,
  hhmm,
  noteDiscount,
  noteTags,
  SEATS,
} from "@/lib/pine/logic";
import { allNames, nameSheetInfo, type ViewData } from "@/lib/pine/view-data";
import { TrendChart } from "../charts";
import { ParamDateRange, ParamSelect } from "../params";
import { RecordForm } from "../personal/controls";
import { Alert, Expander, FitTable, type Row, SectionTitle } from "../ui";
import { dailyNo, isDate, isDay, NONE, orderedGames, type SP, str, TIMES } from "./common";
import { SearchForm } from "./search-form";

const PATTERNS = ["A3人", "A2人B1人", "A1人B2人", "B3人"] as const;
const pctx = (a: number, b: number, d: number) => `${fx((a / b) * 100, d)}%`;

function Metric({
  label,
  value,
  delta,
}: {
  label: string;
  value: string;
  delta?: string;
}) {
  return (
    <div>
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      {delta && <div className="metric-delta">↑ {delta}</div>}
    </div>
  );
}

/** 卓組構成・バック枚数 (トップの人のタイプで決める) */
function patternStats(games: Game[]) {
  const counts: Record<string, number> = Object.fromEntries(
    PATTERNS.map((k) => [k, 0]),
  );
  const winsA: Record<string, number> = Object.fromEntries(
    PATTERNS.map((k) => [k, 0]),
  );
  let backA = 0;
  let backB = 0;
  for (const g of games) {
    const disc = noteDiscount(g.note);
    const w = SEATS.find((s) => g.seats[s].rank === 1);
    const wt = w ? g.seats[w].type : null;
    const winnerIsA = wt === "A客" || wt === "AS";
    if (disc > 0 && wt) {
      if (wt === "A客") backA += disc;
      else if (wt === "B客") backB += disc;
    }
    const aSide = SEATS.filter((s) =>
      ["A客", "AS"].includes(g.seats[s].type),
    ).length;
    const key = PATTERNS[3 - aSide];
    counts[key] += 1;
    if (winnerIsA) winsA[key] += 1;
  }
  return { counts, winsA, backA, backB };
}

function PatternTable({
  counts,
  winsA,
}: {
  counts: Record<string, number>;
  winsA: Record<string, number>;
}) {
  const total = PATTERNS.reduce((a, k) => a + counts[k], 0);
  return (
    <FitTable
      rows={PATTERNS.map((k) => {
        const c = counts[k];
        const w = winsA[k];
        return {
          構成: k,
          回数: c,
          割合: total > 0 ? pctx(c, total, 1) : "0.0%",
          勝率:
            (k === "A2人B1人" || k === "A1人B2人") && c > 0
              ? `A: ${pctx(w, c, 1)} / B: ${pctx(c - w, c, 1)}`
              : "-",
        };
      })}
    />
  );
}

const rankRow = (label: Row, rs: number[]) => {
  const c = rs.length;
  const n = (k: number) => rs.filter((r) => r === k).length;
  return {
    ...label,
    打数: c,
    平均着順: fx(rs.reduce((a, b) => a + b, 0) / c, 3),
    "1着": `${n(1)} (${pctx(n(1), c, 2)})`,
    "2着": `${n(2)} (${pctx(n(2), c, 2)})`,
    "3着": `${n(3)} (${pctx(n(3), c, 2)})`,
  };
};

function PeriodStats({ v, q }: { v: ViewData; q: SP }) {
  const all = orderedGames(v);
  const dates = all.map((g) => g.date ?? "").filter(Boolean);
  const minD = dates.reduce((a, b) => (b < a ? b : a), dates[0] ?? "");
  const maxD = dates.reduce((a, b) => (b > a ? b : a), dates[0] ?? "");
  const from = isDate(str(q, "sfrom")) ? str(q, "sfrom") : minD;
  const to = isDate(str(q, "sto")) ? str(q, "sto") : maxD;
  const time = TIMES.includes(str(q, "stime")) ? str(q, "stime") : "全日";
  let t = all.filter((g) => (g.date ?? "") >= from && (g.date ?? "") <= to);
  if (time === TIMES[1]) t = t.filter(isDay);
  else if (time === TIMES[2]) t = t.filter((g) => !isDay(g));
  const controls = (
    <div className="field-row" style={{ gridTemplateColumns: "2fr 1fr" }}>
      <ParamDateRange
        label="集計期間"
        from={from}
        to={to}
        min={minD}
        max={maxD}
        names={["sfrom", "sto"]}
      />
      <ParamSelect
        label="時間帯"
        name="stime"
        value={time}
        options={TIMES}
        def="全日"
      />
    </div>
  );
  if (!t.length)
    return (
      <>
        {controls}
        <Alert kind="warning">指定期間のデータはありません</Alert>
      </>
    );
  const days = new Set(t.map((g) => g.date)).size;
  const { counts, winsA, backA, backB } = patternStats(t);
  const seatR: Record<string, number[]> = { A: [], B: [], C: [] };
  const typeR = new Map<string, number[]>();
  for (const g of t)
    for (const s of SEATS) {
      const r = g.seats[s].rank;
      if (r < 1 || r > 3) continue;
      seatR[s].push(r);
      const tp = g.seats[s].type;
      const list = typeR.get(tp);
      if (list) list.push(r);
      else typeR.set(tp, [r]);
    }
  const order: Record<string, number> = { A客: 0, B客: 1, AS: 2, BS: 3 };
  const typeRows = [...typeR.keys()]
    .sort()
    .sort((a, b) => (order[a] ?? 99) - (order[b] ?? 99))
    .map((tp) => rankRow({ タイプ: tp }, typeR.get(tp)!));
  const seatRows = SEATS.filter((s) => seatR[s].length).map((s) =>
    rankRow({ 席: `${s}席` }, seatR[s]),
  );
  // 利益集計 (店の日ごとの利益)
  let daily = v.daily.filter((x) => x.date >= from && x.date <= to);
  if (time === TIMES[1]) daily = daily.filter((x) => x.slot === "Day");
  else if (time === TIMES[2]) daily = daily.filter((x) => x.slot === "Night");
  const sumMix = daily.reduce((a, x) => a + x.mix, 0);
  const sumReal = daily.reduce((a, x) => a + x.real, 0);
  return (
    <>
      {controls}
      <div className="cols4">
        <Metric label="総ゲーム数" value={`${t.length} 回`} />
        <Metric
          label="平均/日"
          value={`${fx(days ? t.length / days : 0, 1)} 回`}
        />
        <Metric
          label="A客バック累計"
          value={`${backA} 枚`}
          delta={`平均 ${fx(days ? backA / days : 0, 1)}/日`}
        />
        <Metric
          label="B客バック累計"
          value={`${backB} 枚`}
          delta={`平均 ${fx(days ? backB / days : 0, 1)}/日`}
        />
      </div>
      {v.daily.length > 0 && (
        <Expander title="💰 利益集計">
          <div className="cols2">
            <Metric label="MIX差 合計" value={sumMix.toLocaleString("en-US")} />
            <Metric
              label="実利益 合計"
              value={sumReal.toLocaleString("en-US")}
            />
          </div>
        </Expander>
      )}
      <Expander title="📊 卓組構成・タイプ別・席別成績">
        <p className="caption">
          卓組構成の割合 ({from} 〜 {to})
        </p>
        <PatternTable counts={counts} winsA={winsA} />
        {typeRows.length > 0 && (
          <>
            <h5>📊 タイプ別成績</h5>
            <FitTable rows={typeRows} />
          </>
        )}
        {seatRows.length > 0 && (
          <>
            <h5>🪑 席別成績</h5>
            <FitTable rows={seatRows} />
          </>
        )}
      </Expander>
    </>
  );
}

const TYPE_COLORS: Record<string, string> = {
  A客: "#274f85",
  B客: "#8f4718",
  AS: "#24633f",
  BS: "#9a2f2f",
};
const RANK_CHAR: Record<number, string> = { 1: "①", 2: "②", 3: "③" };

/** 集計表 (render_paper_sheet。卓ごとに1つの表) */
function PaperSheet({ v, games }: { v: ViewData; games: Game[] }) {
  const dn = dailyNo(v);
  const tables = [...new Set(games.map((g) => g.table))].sort((a, b) => a - b);
  return (
    <>
      {tables.map((t) => {
        const sub = games
          .filter((g) => g.table === t)
          .sort(
            (a, b) =>
              (a.date ?? "").localeCompare(b.date ?? "") ||
              (dn.get(a.id) ?? 0) - (dn.get(b.id) ?? 0),
          );
        const stats: Record<string, number> = { A客: 0, B客: 0, AS: 0, BS: 0 };
        let fee = 0;
        for (const g of sub) {
          const w = SEATS.find((s) => g.seats[s].rank === 1);
          const wt = w ? g.seats[w].type : "";
          if (wt in stats) {
            stats[wt] += 1;
            fee += ({ A客: 3, B客: 4, AS: 1, BS: 1 } as Record<string, number>)[
              wt
            ];
          }
          fee -= noteDiscount(g.note);
        }
        const shown = SEATS.map((s) =>
          sub.map(
            (g, i) => i === 0 || g.seats[s].name !== sub[i - 1].seats[s].name,
          ),
        );
        return (
          <table className="score-sheet" key={t}>
            <thead>
              <tr className="set-header">
                <td colSpan={6}>📄 {t}卓</td>
              </tr>
              <tr>
                <th style={{ width: "5%" }}>No</th>
                <th style={{ width: "9%" }}>時刻</th>
                <th style={{ width: "24%" }}>A席</th>
                <th style={{ width: "24%" }}>B席</th>
                <th style={{ width: "24%" }}>C席</th>
                <th style={{ width: "14%" }}>備考</th>
              </tr>
            </thead>
            <tbody>
              {sub.map((g, i) => (
                <tr key={g.id}>
                  <td style={{ color: "#56605a", fontSize: 12 }}>
                    {dn.get(g.id)}
                  </td>
                  <td style={{ color: "#56605a", fontSize: 12 }}>
                    {g.at.startsWith("1900") ? "" : hhmm(g.at)}
                  </td>
                  {SEATS.map((s, si) => {
                    const { name, type, rank } = g.seats[s];
                    const top = rank === 1;
                    const special = top && noteTags(g.note).length > 0;
                    return (
                      <td key={s} className={top ? "cell-top" : undefined}>
                        <div
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            padding: "0 4px",
                          }}
                        >
                          <span>
                            {shown[si][i] && (
                              <>
                                {displayName(name)}
                                <span
                                  style={{
                                    fontSize: 10,
                                    color: TYPE_COLORS[type] ?? "#56605a",
                                    marginLeft: 4,
                                    background: "rgba(20,40,30,0.07)",
                                    padding: "1px 5px",
                                    borderRadius: 3,
                                  }}
                                >
                                  {type}
                                </span>
                              </>
                            )}
                          </span>
                          {special ? (
                            <span className="rank-num">
                              <span className="rank-special">❶</span>
                            </span>
                          ) : (
                            <span
                              className="rank-num"
                              style={{
                                color: top
                                  ? "#1f4d3a"
                                  : rank === 3
                                    ? "#56605a"
                                    : "#1d2320",
                              }}
                            >
                              {RANK_CHAR[rank] ?? rank}
                            </span>
                          )}
                        </div>
                      </td>
                    );
                  })}
                  <td
                    style={{
                      color: g.note ? "#9a2f2f" : "transparent",
                      fontSize: 11,
                      fontWeight: 700,
                    }}
                  >
                    {g.note}
                  </td>
                </tr>
              ))}
              <tr className="summary-row">
                <td
                  colSpan={2}
                  style={{ textAlign: "right", color: "#56605a", fontSize: 12 }}
                >
                  合計
                </td>
                <td>
                  ゲーム代:{" "}
                  <span
                    style={{
                      fontSize: 18,
                      color: fee >= 0 ? "#24633f" : "#9a2f2f",
                    }}
                  >
                    {fee}
                  </span>{" "}
                  枚
                </td>
                <td
                  colSpan={3}
                  style={{ fontSize: 11, textAlign: "left", color: "#56605a" }}
                >
                  A客:{stats["A客"]} / B客:{stats["B客"]} / AS:{stats["AS"]} /
                  BS:{stats["BS"]}
                </td>
              </tr>
            </tbody>
          </table>
        );
      })}
    </>
  );
}

function PlayerResult({
  v,
  games,
  player,
}: {
  v: ViewData;
  games: Game[];
  player: string;
}) {
  const ranks: number[] = [];
  const played = new Set<string>();
  const compat = new Map<string, { count: number; score: number }>();
  const seatR: Record<string, number[]> = { A: [], B: [], C: [] };
  for (const g of games) {
    const me = SEATS.find((s) => g.seats[s].name === player);
    if (!me) continue;
    const my = g.seats[me].rank;
    if (!my) continue;
    ranks.push(my);
    played.add(g.date ?? "");
    seatR[me].push(my);
    for (const s of SEATS) {
      if (s === me) continue;
      const { name, rank } = g.seats[s];
      if (!name || !rank) continue;
      const c = compat.get(name) ?? { count: 0, score: 0 };
      c.count += 1;
      c.score += rank - my;
      compat.set(name, c);
    }
  }
  const m = v.members.find((x) => x.name === player);
  const n = ranks.length;
  const cnt = (k: number) => ranks.filter((r) => r === k).length;
  const recent = ranks.slice(-20);
  const ma =
    recent.length >= 5
      ? recent.map((_, i) => {
          const w = recent.slice(Math.max(0, i - 4), i + 1);
          return w.reduce((a, b) => a + b, 0) / w.length;
        })
      : [];
  const comp = [...compat].map(([name, d]) => ({
    名前: name,
    同卓回数: d.count,
    相性スコア: d.score,
  }));
  const top5 = (key: "同卓回数" | "相性スコア", asc: boolean) =>
    [...comp]
      .sort((a, b) => (asc ? a[key] - b[key] : b[key] - a[key]))
      .slice(0, 5)
      .map((r) => ({ 名前: r.名前, [key]: r[key] }));
  return (
    <>
      <SectionTitle icon="👤">{displayName(player)} さんの成績</SectionTitle>
      {n > 0 && (
        <>
          <div className="fit-wrap">
            <table className="stats-table">
              <thead>
                <tr>
                  <th>総回数</th>
                  <th>平均着順</th>
                  <th>トップ率</th>
                  <th>ラス回避率</th>
                  <th>🥇 1着</th>
                  <th>🥈 2着</th>
                  <th>🥉 3着</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>{n} 回</td>
                  <td style={{ color: "var(--accent)" }}>
                    {fx(ranks.reduce((a, b) => a + b, 0) / n, 3)}
                  </td>
                  <td style={{ color: "var(--green)" }}>
                    {pctx(cnt(1), n, 3)}
                  </td>
                  <td style={{ color: "var(--blue)" }}>
                    {pctx(n - cnt(3), n, 3)}
                  </td>
                  {[1, 2, 3].map((k) => (
                    <td key={k}>
                      {cnt(k)}
                      <span className="stats-sub">{pctx(cnt(k), n, 2)}</span>
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
          <Expander title="🪑 席別成績">
            <FitTable
              rows={SEATS.filter((s) => seatR[s].length).map((s) =>
                rankRow({ 席: `${s}席` }, seatR[s]),
              )}
            />
          </Expander>
          <hr />
          <div className="cols-2-1">
            <div className="stats-stack">
              <SectionTitle icon="📈">直近20戦の着順推移</SectionTitle>
              <TrendChart
                ranks={recent}
                ma={ma}
                label="5戦移動平均"
                line
                xTitle="直近ゲーム"
                height={280}
              />
              {ma.length > 0 && (
                <p className="caption">🟤 着順 / 🔵 5戦移動平均</p>
              )}
            </div>
            <div className="stats-stack">
              <SectionTitle icon="📅">稼働日</SectionTitle>
              <FitTable
                rows={[...played]
                  .sort()
                  .reverse()
                  .map((d) => ({ 日付: d }))}
                height={300}
              />
            </div>
          </div>
        </>
      )}
      {comp.length > 0 && (
        <>
          <hr />
          <SectionTitle icon="🤝">対戦相手データ (TOP5)</SectionTitle>
          <div className="cols3">
            <div className="stats-stack">
              <strong>👬 同卓回数</strong>
              <FitTable rows={top5("同卓回数", false)} />
            </div>
            <div className="stats-stack">
              <strong>💖 相性が良い</strong>
              <FitTable rows={top5("相性スコア", false)} />
            </div>
            <div className="stats-stack">
              <strong>💀 相性が悪い</strong>
              <FitTable rows={top5("相性スコア", true)} />
            </div>
          </div>
        </>
      )}
      <hr />
      <Expander title="🀄 個人記録の更新">
        <RecordForm
          name={player}
          registered={!!m}
          maxHan={m?.maxHan ?? 0}
          detail={m?.maxHanDetail ?? ""}
          date={m?.maxHanOn ?? ""}
          yakuman={m?.yakuman ?? 0}
        />
      </Expander>
    </>
  );
}

function DetailSearch({ v, q }: { v: ViewData; q: SP }) {
  const all = orderedGames(v);
  const dates = [...new Set(all.map((g) => g.date ?? ""))]
    .filter((d) => d && d !== "1900-01-01")
    .sort()
    .reverse();
  const names = allNames(v);
  const ns = nameSheetInfo(v);
  const date = dates.includes(str(q, "d")) ? str(q, "d") : NONE;
  const time = TIMES.includes(str(q, "dt")) ? str(q, "dt") : "全日";
  const player = str(q, "p") || NONE;
  const form = (
    <>
      <SectionTitle icon="🔍">詳細検索</SectionTitle>
      <SearchForm
        key={`${date}|${time}|${player}`}
        dates={dates}
        info={{ names, types: ns.types, recent: ns.recent, month: ns.month }}
        date={date}
        time={time}
        player={player}
      />
      <hr />
    </>
  );
  if (date === NONE && player === NONE)
    return (
      <>
        {form}
        <Alert>☝️ 条件を選択して「絞り込み」を押してください</Alert>
      </>
    );
  let f = all;
  if (date !== NONE) f = f.filter((g) => g.date === date);
  if (player !== NONE)
    f = f.filter((g) => SEATS.some((s) => g.seats[s].name === player));
  if (time === TIMES[1]) f = f.filter(isDay);
  else if (time === TIMES[2]) f = f.filter((g) => !isDay(g));
  if (!f.length)
    return (
      <>
        {form}
        <Alert kind="warning">条件に一致するデータが見つかりませんでした</Alert>
      </>
    );
  const { counts, winsA, backA, backB } = patternStats(f);
  return (
    <>
      {form}
      <SectionTitle icon="📅">選択期間の集計</SectionTitle>
      <div className="cols3">
        <Metric label="ゲーム回数" value={`${f.length} 回`} />
        <Metric label="A客バック" value={`${backA} 枚`} />
        <Metric label="B客バック" value={`${backB} 枚`} />
      </div>
      <Expander title="📋 卓組構成">
        <PatternTable counts={counts} winsA={winsA} />
      </Expander>
      <hr />
      {player !== NONE ? (
        <PlayerResult v={v} games={f} player={player} />
      ) : (
        <>
          <SectionTitle icon="📝">集計表</SectionTitle>
          <PaperSheet v={v} games={f} />
        </>
      )}
    </>
  );
}

export function Overview({ v, q }: { v: ViewData; q: SP }) {
  return (
    <Fragment>
      <SectionTitle icon="📈">期間別統計</SectionTitle>
      <PeriodStats v={v} q={q} />
      <hr />
      <DetailSearch v={v} q={q} />
    </Fragment>
  );
}
