// データ参照の「店舗データ分析」(Streamlit 版 _page_shop_analytics と同じ)
import { fx } from "@/lib/pine/format";
import { SEATS } from "@/lib/pine/logic";
import type { ViewData } from "@/lib/pine/view-data";
import { BarChart } from "../charts";
import { ParamDateRange, ParamSelect, Tabs } from "../params";
import { Alert, FitTable } from "../ui";
import {
  hour,
  isDate,
  isDay,
  npRound,
  orderedGames,
  type SP,
  str,
  WD_MON,
  weekdayMon,
} from "./common";

const TIMES = ["全日", "9:00-21:00 (昼)", "21:00-翌9:00 (夜)"];
type Rec = {
  name: string;
  rank: number;
  seat: string;
  type: string;
  date: string;
  hour: number;
  ym: string;
  wd: number;
};

const mean = (a: number[]) => a.reduce((x, y) => x + y, 0) / a.length;
function groupBy<T>(list: T[], key: (x: T) => string | number) {
  const m = new Map<string | number, T[]>();
  for (const x of list) {
    const k = key(x);
    const a = m.get(k);
    if (a) a.push(x);
    else m.set(k, [x]);
  }
  return m;
}
const uniq = <T,>(a: T[]) => new Set(a).size;
/** 安定した並べ替え (大きい順) */
const desc = <T,>(a: T[], k: (x: T) => number) =>
  [...a].sort((x, y) => k(y) - k(x));

export function Shop({ v, q }: { v: ViewData; q: SP }) {
  const all = orderedGames(v);
  const dates = all.map((g) => g.date ?? "").filter(Boolean);
  const minD = dates.reduce((a, b) => (b < a ? b : a), dates[0] ?? "");
  const maxD = dates.reduce((a, b) => (b > a ? b : a), dates[0] ?? "");
  const from = isDate(str(q, "hfrom")) ? str(q, "hfrom") : minD;
  const to = isDate(str(q, "hto")) ? str(q, "hto") : maxD;
  const time = TIMES.includes(str(q, "htime")) ? str(q, "htime") : "全日";
  let d = all.filter((g) => (g.date ?? "") >= from && (g.date ?? "") <= to);
  if (time === TIMES[1]) d = d.filter(isDay);
  else if (time === TIMES[2]) d = d.filter((g) => !isDay(g));
  const head = (
    <>
      <p className="caption">
        店舗全体の稼働状況を、月別・曜日別・時間帯別などさまざまな切り口で分析します。
      </p>
      <div className="field-row" style={{ gridTemplateColumns: "2fr 1fr" }}>
        <ParamDateRange
          label="集計期間"
          from={from}
          to={to}
          min={minD}
          max={maxD}
          names={["hfrom", "hto"]}
        />
        <ParamSelect
          label="時間帯"
          name="htime"
          value={time}
          options={TIMES}
          def="全日"
        />
      </div>
    </>
  );
  if (!d.length)
    return (
      <>
        {head}
        <Alert kind="warning">指定条件のデータはありません</Alert>
      </>
    );
  const recs: Rec[] = [];
  for (const g of d)
    for (const s of SEATS) {
      const { name, rank, type } = g.seats[s];
      if (!name.trim() || rank < 1 || rank > 3) continue;
      const date = g.date ?? "";
      recs.push({
        name: name.trim(),
        rank,
        seat: s,
        type: type.trim(),
        date,
        hour: hour(g),
        ym: date.slice(0, 7),
        wd: weekdayMon(date),
      });
    }
  if (!recs.length)
    return (
      <>
        {head}
        <Alert kind="warning">集計できるデータがありません</Alert>
      </>
    );
  const totalDays = uniq(d.map((g) => g.date));
  const tables = uniq(d.map((g) => g.table));

  // 月別稼働
  const byYm = [...groupBy(recs, (r) => r.ym)]
    .map(([ym, rs]) => {
      const games = Math.trunc(rs.length / 3);
      const days = uniq(rs.map((r) => r.date));
      return {
        年月: String(ym),
        半荘数: games,
        稼働日数: days,
        "1日平均": npRound(games / days, 1),
        参加者数: uniq(rs.map((r) => r.name)),
      };
    })
    .sort((a, b) => a.年月.localeCompare(b.年月));

  // 時間帯別 (9時始まり)
  const hourOrder = [...Array(15).keys()]
    .map((i) => i + 9)
    .concat([...Array(9).keys()]);
  const byHour = [...groupBy(recs, (r) => r.hour)]
    .map(([h, rs]) => ({
      h: Number(h),
      半荘数: npRound(rs.length / 3, 1),
      平均着順: mean(rs.map((r) => r.rank)),
    }))
    .sort((a, b) => hourOrder.indexOf(a.h) - hourOrder.indexOf(b.h));
  const dayN = recs.filter((r) => r.hour >= 9 && r.hour <= 20).length / 3;
  const nightN = recs.filter((r) => !(r.hour >= 9 && r.hour <= 20)).length / 3;
  const totN = dayN + nightN;

  // 曜日別
  const byWd = [...groupBy(recs, (r) => r.wd)]
    .map(([w, rs]) => {
      const games = Math.trunc(rs.length / 3);
      const days = uniq(rs.map((r) => r.date));
      return {
        w: Number(w),
        曜日: WD_MON[Number(w)],
        半荘数: games,
        稼働日数: days,
        "1日平均": npRound(games / days, 1),
        参加者数: uniq(rs.map((r) => r.name)),
      };
    })
    .sort((a, b) => a.w - b.w);
  const bestWd = byWd.reduce(
    (a, b) => (b["1日平均"] > a["1日平均"] ? b : a),
    byWd[0],
  );

  // ルール別
  const typed = recs.filter((r) => r.type !== "");
  const byType = desc(
    [...groupBy(typed, (r) => r.type)]
      .sort((a, b) => String(a[0]).localeCompare(String(b[0])))
      .map(([tp, rs]) => ({
        タイプ: String(tp),
        打数: rs.length,
        平均着順: mean(rs.map((r) => r.rank)),
        人数: uniq(rs.map((r) => r.name)),
      })),
    (x) => x.打数,
  );
  const typeTotal = byType.reduce((a, x) => a + x.打数, 0);

  // 席別
  const bySeat = SEATS.filter((s) => recs.some((r) => r.seat === s)).map(
    (s) => {
      const rs = recs.filter((r) => r.seat === s);
      return {
        席: `${s}席`,
        打数: rs.length,
        avg: mean(rs.map((r) => r.rank)),
        top: npRound(
          (rs.filter((r) => r.rank === 1).length / rs.length) * 100,
          2,
        ),
        last: npRound(
          (rs.filter((r) => r.rank === 3).length / rs.length) * 100,
          2,
        ),
      };
    },
  );
  const seatDiff =
    Math.max(...bySeat.map((x) => x.avg)) -
    Math.min(...bySeat.map((x) => x.avg));

  // 卓別
  const byTable = desc(
    [...groupBy(d, (g) => g.table)]
      .sort((a, b) => Number(a[0]) - Number(b[0]))
      .map(([t, gs]) => {
        const days = uniq(gs.map((g) => g.date));
        return {
          卓番: `${t}卓`,
          半荘数: gs.length,
          稼働日数: days,
          "1日平均": npRound(gs.length / days, 1),
        };
      }),
    (x) => x.半荘数,
  );

  // プレイヤー稼働 (打数上位30人)
  const byName = desc(
    [...groupBy(recs, (r) => r.name)]
      .sort((a, b) => (String(a[0]) < String(b[0]) ? -1 : 1))
      .map(([nm, rs]) => {
        const days = uniq(rs.map((r) => r.date));
        return {
          名前: String(nm),
          打数: rs.length,
          来店日数: days,
          "1日平均打数": npRound(rs.length / days, 1),
          平均着順: fx(mean(rs.map((r) => r.rank)), 3),
        };
      }),
    (x) => x.打数,
  )
    .slice(0, 30)
    .map((x, i) => ({ 順位: i + 1, ...x }));

  // 繁忙日 (上位30日)
  const players = new Map(
    [...groupBy(recs, (r) => r.date)].map(([dt, rs]) => [
      dt,
      uniq(rs.map((r) => r.name)),
    ]),
  );
  const busy = desc(
    [...groupBy(d, (g) => g.date ?? "")]
      .sort((a, b) => String(a[0]).localeCompare(String(b[0])))
      .map(([dt, gs]) => ({ dt: String(dt), n: gs.length })),
    (x) => x.n,
  )
    .slice(0, 30)
    .map((x, i) => ({
      順位: i + 1,
      日付: x.dt,
      曜日: WD_MON[weekdayMon(x.dt)],
      半荘数: x.n,
      参加者数: players.get(x.dt) ?? null,
    }));

  const cap = (t: string) => <p className="caption">{t}</p>;
  return (
    <>
      {head}
      <div className="pts" style={{ margin: "0.5rem 0 1rem" }}>
        <span className="rankpt-pt">
          🀄 総対局 <strong>{d.length.toLocaleString("en-US")}</strong>
        </span>
        <span className="rankpt-pt">
          📅 稼働日数 <strong>{totalDays}</strong>日
        </span>
        <span className="rankpt-pt">
          📈 1日平均{" "}
          <strong>{fx(totalDays ? d.length / totalDays : 0, 1)}</strong>半荘
        </span>
        <span className="rankpt-pt">
          👥 のべ参加者 <strong>{uniq(recs.map((r) => r.name))}</strong>人
        </span>
        <span className="rankpt-pt">
          🎲 使用卓数 <strong>{tables}</strong>
        </span>
      </div>
      <Tabs
        labels={[
          "📅 月別稼働",
          "🕐 時間帯別",
          "📆 曜日別",
          "🎯 ルール別",
          "💺 席別",
          "🎲 卓別",
          "👥 プレイヤー稼働",
          "🔥 繁忙日ランキング",
        ]}
        panels={[
          <div key="ym" className="stats-stack">
            {cap("月ごとの対局数・稼働日数・参加人数の推移。")}
            <BarChart
              items={byYm.map((x) => ({ label: x.年月, value: x.半荘数 }))}
              yLabel="半荘数"
              height={260}
              color="#1f4d3a"
            />
            <FitTable rows={[...byYm].reverse()} />
          </div>,
          <div key="h" className="stats-stack">
            {cap(
              "何時台に何半荘打たれているか。深夜帯(0-8時)は翌日ではなく前営業日として集計。",
            )}
            <BarChart
              items={byHour.map((x) => ({
                label: `${String(x.h).padStart(2, "0")}時台`,
                value: x.半荘数,
              }))}
              yLabel="半荘数"
              height={260}
              color="#274f85"
            />
            {totN > 0 && (
              <div className="pts" style={{ margin: "0.6rem 0" }}>
                <span className="rankpt-pt">
                  ☀️ 昼 (9-21時) <strong>{fx(dayN, 0)}</strong>半荘 (
                  {fx((dayN / totN) * 100, 1)}%)
                </span>
                <span className="rankpt-pt">
                  🌙 夜 (21-翌9時) <strong>{fx(nightN, 0)}</strong>半荘 (
                  {fx((nightN / totN) * 100, 1)}%)
                </span>
              </div>
            )}
            <FitTable
              rows={byHour.map((x) => ({
                時間帯: `${String(x.h).padStart(2, "0")}時台`,
                半荘数: x.半荘数,
                平均着順: fx(x.平均着順, 3),
              }))}
            />
          </div>,
          <div key="wd" className="stats-stack">
            {cap("曜日ごとの稼働状況。どの曜日が忙しいかが分かります。")}
            <BarChart
              items={byWd.map((x) => ({ label: x.曜日, value: x.半荘数 }))}
              yLabel="半荘数"
              height={260}
              color="#24633f"
            />
            <FitTable
              rows={byWd.map(({ 曜日, 半荘数, 稼働日数, 参加者数, ...x }) => ({
                曜日,
                半荘数,
                稼働日数,
                "1日平均": x["1日平均"],
                参加者数,
              }))}
            />
            <p className="caption">
              💡 1日あたりの半荘数が最も多い曜日:{" "}
              <strong>{bestWd.曜日}曜日</strong> (
              {String(bestWd["1日平均"]).includes(".")
                ? bestWd["1日平均"]
                : `${bestWd["1日平均"]}.0`}
              半荘/日)
            </p>
          </div>,
          <div key="tp" className="stats-stack">
            {cap(
              "A客/AS/B客/BS それぞれの打数比率。ゲーム代の内訳把握にも使えます。",
            )}
            {!byType.length ? (
              <Alert>タイプ情報のあるデータがありません</Alert>
            ) : (
              <>
                <BarChart
                  items={byType.map((x) => ({
                    label: x.タイプ,
                    value: x.打数,
                  }))}
                  yLabel="打数"
                  height={260}
                  color="#8f4718"
                />
                <FitTable
                  rows={byType.map((x) => ({
                    タイプ: x.タイプ,
                    打数: x.打数,
                    比率: `${fx(npRound((x.打数 / typeTotal) * 100, 2), 2)}%`,
                    人数: x.人数,
                    平均着順: fx(x.平均着順, 3),
                  }))}
                />
              </>
            )}
          </div>,
          <div key="seat" className="stats-stack">
            {cap(
              "A席/B席/C席の有利不利を検証。理論上はすべて平均2.000になるはずです。",
            )}
            <FitTable
              rows={bySeat.map((x) => ({
                席: x.席,
                打数: x.打数,
                平均着順: fx(x.avg, 4),
                トップ率: `${fx(x.top, 2)}%`,
                ラス率: `${fx(x.last, 2)}%`,
              }))}
            />
            <p className="caption">
              💡 席による平均着順の最大差: <strong>{fx(seatDiff, 4)}</strong>{" "}
              (0に近いほど席の有利不利がない)
            </p>
          </div>,
          <div key="tbl" className="stats-stack">
            {cap("卓ごとの使用状況。")}
            <BarChart
              items={byTable.map((x) => ({ label: x.卓番, value: x.半荘数 }))}
              yLabel="半荘数"
              height={260}
              color="#6e4290"
            />
            <FitTable rows={byTable} />
          </div>,
          <div key="pl" className="stats-stack">
            {cap("よく来ているプレイヤーの稼働状況 (打数上位30人)。")}
            <FitTable rows={byName} />
          </div>,
          <div key="busy" className="stats-stack">
            {cap("1日の半荘数が多かった日のランキング (上位30日)。")}
            <FitTable rows={busy} />
          </div>,
        ]}
      />
    </>
  );
}
