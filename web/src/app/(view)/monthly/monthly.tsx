// 月間成績 (Streamlit 版 page_monthly と同じ: 月間成績ランキング・月間ランキングPT)
import { Fragment, type ReactNode } from "react";
import { fx } from "@/lib/pine/format";
import {
  allPlayerStats,
  buildRecords,
  competitionRank,
  type PlayerStat,
  rankingPoints,
  recordsByName,
} from "@/lib/pine/stats";
import { loadView, memo, type ViewData } from "@/lib/pine/view-data";
import { ParamSelect, ParamSlider, Tabs } from "../params";
import { PtInfo, PtList, Split } from "../ranking/ranking";
import { Alert, FitTable, type Row } from "../ui";

type SP = Record<string, string | string[] | undefined>;
const str = (q: SP, k: string) =>
  typeof q[k] === "string" ? (q[k] as string) : "";
const n = (r: PlayerStat, c: string) =>
  r[c] === null || r[c] === undefined ? null : Number(r[c]);
const jp = (ym: string) => `${ym.slice(0, 4)}年${ym.slice(5, 7)}月`;
const TITLES: [string, string] = ["🧑‍🤝‍🧑 お客さん", "👔 スタッフ"];

/** 対局のある月 (暦の月。新しい順) */
const monthsOf = (v: ViewData) =>
  memo(v, "calMonths", () =>
    [...new Set(v.games.map((g) => g.at.slice(0, 7)))].sort().reverse(),
  );

/** その月だけの成績 (月間成績は達成期間を「MM/DD」で出す) */
function monthStats(v: ViewData, ym: string, short: boolean) {
  return memo(v, `monthStats:${ym}:${short ? "s" : "l"}`, () =>
    allPlayerStats(
      recordsByName(
        buildRecords(v.games.filter((g) => g.at.slice(0, 7) === ym)),
      ),
      undefined,
      short,
    ),
  );
}

function MonthRank({
  rows,
  col,
  asc = false,
  fmt,
  excludeZero = false,
  samplesCol,
  minSamples = 0,
}: {
  rows: PlayerStat[];
  col: string;
  asc?: boolean;
  fmt: (v: number) => string;
  excludeZero?: boolean;
  samplesCol?: string;
  minSamples?: number;
}) {
  if (!rows.length) return <Alert>データなし</Alert>;
  let t = rows.filter((r) => n(r, col) !== null);
  if (excludeZero) t = t.filter((r) => (n(r, col) ?? 0) > 0);
  if (samplesCol) t = t.filter((r) => (n(r, samplesCol) ?? 0) >= minSamples);
  if (!t.length) return <Alert>該当者なし</Alert>;
  const dateCol = `${col}_date`;
  return (
    <FitTable
      rows={competitionRank(t, (r) => n(r, col)!, asc)
        .filter((r) => r.順位 <= 20)
        .map((r) => {
          const o: Row = {
            順位: r.順位,
            名前: r.name,
            記録: fmt(n(r, col)!),
            打数: r.games,
          };
          if (dateCol in r) o["達成期間"] = String(r[dateCol]);
          return o;
        })}
    />
  );
}

function TypeRank({
  rows,
  avgCol,
  gamesCol,
  minGames = 5,
}: {
  rows: PlayerStat[];
  avgCol: string;
  gamesCol: string;
  minGames?: number;
}) {
  if (!rows.length) return <Alert>データなし</Alert>;
  const t = rows.filter(
    (r) => (n(r, gamesCol) ?? 0) >= minGames && n(r, avgCol) !== null,
  );
  if (!t.length) return <Alert>{minGames}戦以上の該当者なし</Alert>;
  return (
    <FitTable
      rows={competitionRank(t, (r) => n(r, avgCol)!, true)
        .filter((r) => r.順位 <= 20)
        .map((r) => ({
          順位: r.順位,
          名前: r.name,
          平均着順: fx(n(r, avgCol)!, 3),
          打数: n(r, gamesCol),
        }))}
    />
  );
}

function StatsTab({ v, q }: { v: ViewData; q: SP }) {
  const months = monthsOf(v);
  if (!months.length) return <Alert>対局データがありません。</Alert>;
  const ym = months.includes(str(q, "month")) ? str(q, "month") : months[0];
  const labels = Object.fromEntries(
    months.map((m, i) => [
      m,
      `${jp(m)}${i === 0 ? " (今月)" : i === 1 ? " (先月)" : ""}`,
    ]),
  );
  const raw = Math.trunc(Number(str(q, "min")));
  const minG = raw >= 1 && raw <= 50 ? raw : 5;
  const controls = (
    <>
      <p className="caption">
        月を選んで、その月の各種成績ランキングを表示します。
      </p>
      <ParamSelect
        label="📅 対象の月"
        name="month"
        value={ym}
        options={months}
        def={months[0]}
        labels={labels}
      />
      <ParamSlider
        label="規定打数 (この打数未満は非表示)"
        name="min"
        value={minG}
        def={5}
        min={1}
        max={50}
      />
    </>
  );
  const all = monthStats(v, ym, true).filter((r) => r.games >= minG);
  const g = all.filter((r) => r.cat === "guest");
  const s = all.filter((r) => r.cat === "staff");
  if (!g.length && !s.length)
    return (
      <>
        {controls}
        <Alert kind="warning">
          {jp(ym)}に規定打数({minG}戦)以上のプレイヤーがいません。
        </Alert>
      </>
    );
  const total = all.reduce((a, r) => a + r.games, 0);
  const split = (
    col: string,
    asc: boolean,
    fmt: (v: number) => string,
    opt: {
      excludeZero?: boolean;
      samplesCol?: string;
      minSamples?: number;
    } = {},
  ) => (
    <Split
      g={g}
      s={s}
      titles={TITLES}
      render={(rows) => (
        <MonthRank rows={rows} col={col} asc={asc} fmt={fmt} {...opt} />
      )}
    />
  );
  const typeSplit = (avgCol: string, gamesCol: string) => (
    <Split
      g={g}
      s={s}
      titles={TITLES}
      render={(rows) => (
        <TypeRank rows={rows} avgCol={avgCol} gamesCol={gamesCol} />
      )}
    />
  );
  const f0 = (x: number) => fx(x, 0),
    f3 = (x: number) => fx(x, 3),
    p1 = (x: number) => `${fx(x, 1)}%`,
    p2 = (x: number) => `${fx(x, 2)}%`;
  const ez = { excludeZero: true };
  const cap = (t: string) => <p className="caption">{t}</p>;
  const tabs: [string, ReactNode][] = [
    [
      "📊 打数",
      <>
        {cap("その月の対局数が多い順。")}
        {split("games", false, f0)}
      </>,
    ],
    [
      "🥇 平均着順",
      <>
        {cap("その月の平均着順が良い順。")}
        {split("avg_rank", true, f3)}
      </>,
    ],
    [
      "🎯 平均着順(ルール別)",
      <>
        {cap("ルール(タイプ)別の平均着順。各タイプ5戦以上。")}
        <Tabs
          labels={["🟦 A客", "🟪 AS", "🟨 B客", "🟩 BS"]}
          panels={["A客", "AS", "B客", "BS"].map((t) => (
            <Fragment key={t}>
              {typeSplit(`avg_rank_${t}`, `games_${t}`)}
            </Fragment>
          ))}
        />
      </>,
    ],
    [
      "💺 平均着順(席別)",
      <>
        {cap("席別の平均着順。各席5戦以上。")}
        <Tabs
          labels={["🅰️ A席", "🅱️ B席", "🇨 C席"]}
          panels={["A", "B", "C"].map((t) => (
            <Fragment key={t}>
              {typeSplit(`avg_rank_seat_${t}`, `games_seat_${t}`)}
            </Fragment>
          ))}
        />
      </>,
    ],
    [
      "👑 トップ率",
      <>
        {cap("その月のトップ率が高い順。")}
        {split("top_rate", false, p1)}
      </>,
    ],
    [
      "🥈 2着率",
      <>
        {cap("その月の2着率が高い順。")}
        {split("second_rate", false, p1)}
      </>,
    ],
    [
      "🛡 ラス回避率",
      <>
        {cap("その月のラス回避率が高い順。")}
        {split("last_avoid_rate", false, p1)}
      </>,
    ],
    [
      "🔥 最長連勝",
      <>
        {cap("その月の最長連勝。記録0は非表示。")}
        {split("max_win_streak", false, f0, ez)}
      </>,
    ],
    [
      "💀 最長連続ラス",
      <>
        {cap("その月の最長連続ラス。記録0は非表示。")}
        {split("max_last_streak", false, f0, ez)}
      </>,
    ],
    [
      "😐 最長連続2着",
      <>
        {cap("その月の最長連続2着。記録0は非表示。")}
        {split("max_second_streak", false, f0, ez)}
      </>,
    ],
    [
      "🛡️ 最長連続ラス回避",
      <>
        {cap("その月の最長連続ラス回避。記録0は非表示。")}
        {split("max_last_avoid_streak", false, f0, ez)}
      </>,
    ],
    [
      "😑 最長連続トップ無し",
      <>
        {cap("その月の最長連続トップ無し。記録0は非表示。")}
        {split("max_no_top_streak", false, f0, ez)}
      </>,
    ],
    [
      "🎊 3連勝以上回数",
      <>
        {cap("その月の3連勝以上回数。記録0は非表示。")}
        {split("three_win_count", false, f0, ez)}
      </>,
    ],
    [
      "✨ 4連勝以上回数",
      <>
        {cap("その月の4連勝以上回数。記録0は非表示。")}
        {split("four_win_count", false, f0, ez)}
      </>,
    ],
    [
      "⭐ 5連勝以上回数",
      <>
        {cap("その月の5連勝以上回数。記録0は非表示。")}
        {split("five_win_count", false, f0, ez)}
      </>,
    ],
    [
      "🌠 5連勝以上確率",
      <>
        {cap(
          "5連勝以上を達成した回数 ÷ 打数。打数が多いほど達成しにくいので、打数あたりの爆発力の指標。20戦以上。",
        )}
        {split("five_win_rate", false, p2, {
          samplesCol: "five_win_samples",
          minSamples: 20,
        })}
      </>,
    ],
    [
      "🔁 連勝確率",
      <>
        {cap("トップの直後にトップを取った確率。サンプル5以上。")}
        {split("top_after_top_rate", false, p2, {
          samplesCol: "top_after_top_samples",
          minSamples: 5,
        })}
      </>,
    ],
    [
      "🔄 連続2着率",
      <>
        {cap("2着の直後に2着を取った確率。サンプル5以上。")}
        {split("second_after_second_rate", false, p2, {
          samplesCol: "second_after_second_samples",
          minSamples: 5,
        })}
      </>,
    ],
    [
      "☠️ 連続ラス率",
      <>
        {cap("ラスの直後にラスを取った確率。サンプル5以上。")}
        {split("last_after_last_rate", false, p2, {
          samplesCol: "last_after_last_samples",
          minSamples: 5,
        })}
      </>,
    ],
    [
      "🌟 ベスト100半荘",
      <>
        {cap("その月の連続100半荘での最良平均着順(100戦以上)。")}
        {split("best100_avg", true, f3)}
      </>,
    ],
  ];
  return (
    <>
      {controls}
      <h3>🗓️ {jp(ym)} の成績ランキング</h3>
      <div className="pts" style={{ marginBottom: "0.8rem" }}>
        <span className="rankpt-pt">
          👥 参加者 <strong>{all.length}</strong>人
        </span>
        <span className="rankpt-pt">
          🀄 のべ対局 <strong>{total}</strong>
        </span>
      </div>
      <Tabs
        labels={tabs.map((t) => t[0])}
        panels={tabs.map((t) => (
          <Fragment key={t[0]}>{t[1]}</Fragment>
        ))}
      />
    </>
  );
}

function PtTab({ v }: { v: ViewData }) {
  // 各月のランキングPT (月内20戦以上)。どちらのカテゴリにも誰もいない月は出さない
  const res = memo(v, "monthlyPt", () =>
    monthsOf(v)
      .map((ym) => ({ ym, pt: rankingPoints(monthStats(v, ym, false), 20) }))
      .filter((x) => x.pt.guest.length || x.pt.staff.length),
  );
  const info = (
    <>
      <PtInfo title="📋 集計対象の8項目 (その月だけのデータで計算)" />
      <p className="caption">
        月内 <strong>20戦以上</strong>{" "}
        のプレイヤーが対象。お客さん/スタッフは別々に集計。
      </p>
    </>
  );
  if (!res.length)
    return (
      <>
        {info}
        <Alert>集計できる対局データがありません</Alert>
      </>
    );
  const [latest, ...past] = res;
  return (
    <>
      {info}
      <h2>🌟 今月({latest.ym})のランキングPT</h2>
      <Split
        g={latest.pt.guest}
        s={latest.pt.staff}
        titles={["🧑‍🤝‍🧑 お客さん 今月Top20", "👔 スタッフ 今月Top20"]}
        head="h3"
        render={(list) =>
          list.length ? (
            <PtList list={list} n={20} />
          ) : (
            <Alert>今月の対局データがありません</Alert>
          )
        }
      />
      <hr />
      {!past.length ? (
        <Alert>過去のランキングPTはまだありません(今月が最初の月です)</Alert>
      ) : (
        <>
          <h2>📜 過去のランキングPT TOP3 ({past.length}ヶ月分)</h2>
          <p className="caption">
            各月のTOP3。名前をクリックすると、その月に何の項目で何位だったかの内訳が見られます。
          </p>
          {past.map((x) => (
            <div
              key={x.ym}
              className="stats-stack"
              style={{ marginBottom: "0.6rem" }}
            >
              <h3>📆 {jp(x.ym)}</h3>
              <Split
                g={x.pt.guest}
                s={x.pt.staff}
                titles={TITLES}
                head="strong"
                render={(list) =>
                  list.length ? (
                    <PtList list={list} n={3} />
                  ) : (
                    <div
                      style={{
                        color: "var(--text-muted)",
                        fontSize: "0.85rem",
                        padding: "0.4rem 0",
                      }}
                    >
                      — データなし —
                    </div>
                  )
                }
              />
            </div>
          ))}
        </>
      )}
    </>
  );
}

export async function Monthly({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const v = await loadView();
  return (
    <Tabs
      labels={["📊 月間成績ランキング", "🏆 月間ランキングPT"]}
      panels={[<StatsTab key="s" v={v} q={q} />, <PtTab key="p" v={v} />]}
    />
  );
}
