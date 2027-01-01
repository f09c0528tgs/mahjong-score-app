// ランキングの「通算収支」タブ。打数・着順の数え方は、収支のページと同じ (profitPerGameStats。月は営業日で数える)
import Link from "next/link";
import { displayName } from "@/lib/pine/logic";
import { fx } from "@/lib/pine/format";
import {
  competitionRank,
  monthlyRanks,
  PROFIT_RANK_MIN_GAMES,
  type ProfitMonth,
  profitMonthsWithGames,
  profitPerGameStats,
  type ProfitStat,
} from "@/lib/pine/stats";
import { memo, type ViewData } from "@/lib/pine/view-data";
import { recordsOf } from "@/lib/pine/view-stats";
import { BarChart } from "../charts";
import { Alert, FitTable, signed } from "../ui";
import { RaceChart } from "./race-chart";
import { RankList } from "./rank-list";

// 人ごとの線の色。隣どうしが色覚の違いでも見分けられる並び (この順番で使う)
const COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const RECENT = 3;
const MIN_GAMES = PROFIT_RANK_MIN_GAMES;

type P = ProfitStat & {
  list: ProfitMonth[]; // 月の古い順
  recent: number; // 登録のある最後の3か月の合計
  bestYm: string;
  worstYm: string;
};

type Sort = {
  val: (p: P) => number | null;
  text: (v: number) => string;
  note: string;
  asc?: boolean;
  money?: boolean; // プラス・マイナスで色を付ける
  rate?: boolean; // 打数が少ないと極端になるので、規定打数で絞る
  ym?: (p: P) => string; // その記録の月
};
const pc = (d: number) => (v: number) => `${fx(v * 100, d)}%`;
const SORTS: Record<string, Sort> = {
  通算収支: { val: (p) => p.total, text: (v) => signed(v), note: "収支の合計", money: true },
  月平均: { val: (p) => p.avg, text: (v) => signed(v), note: "1か月あたりの収支", money: true },
  "1半荘あたり": { val: (p) => p.perGame, text: (v) => signed(v, 1), note: "収支の合計 ÷ 打数", money: true, rate: true },
  直近3か月: { val: (p) => p.recent, text: (v) => signed(v), note: "最後の3か月の合計", money: true },
  プラス月の割合: { val: (p) => p.plusRate, text: pc(0), note: "勝った月の割合" },
  最高月: { val: (p) => p.bestMonth, text: (v) => signed(v), note: "いちばん勝った月の収支", money: true, ym: (p) => p.bestYm },
  最低月: { val: (p) => p.worstMonth, text: (v) => signed(v), note: "負けが小さい順", money: true, ym: (p) => p.worstYm },
  平均着順: { val: (p) => p.avgRank, text: (v) => fx(v, 3), note: "小さいほど良い", asc: true, rate: true },
  トップ率: { val: (p) => p.topRate, text: pc(2), note: "1着を取った割合", rate: true },
  ラス回避率: { val: (p) => p.lastAvoid, text: pc(2), note: "3着にならなかった割合", rate: true },
  打数: { val: (p) => p.games, text: (v) => v.toLocaleString("en-US"), note: "収支がある月の対局数" },
};

const tone = (v: number) => (v > 0 ? "plus" : v < 0 ? "minus" : undefined);
const plusMonths = (p: P) => p.list.filter((m) => m.pt > 0).length;

function Detail({ p }: { p: P }) {
  const facts: [string, string, string?, number?][] = [
    ["通算収支", signed(p.total), undefined, p.total],
    ["月平均", signed(p.avg), undefined, p.avg],
    ["1半荘あたり", p.perGame === null ? "—" : signed(p.perGame, 1), undefined, p.perGame ?? 0],
    ["最高月", signed(p.bestMonth), p.bestYm, p.bestMonth],
    ["最低月", signed(p.worstMonth), p.worstYm, p.worstMonth],
    ["直近3か月", signed(p.recent), undefined, p.recent],
    ["平均着順", p.avgRank === null ? "—" : fx(p.avgRank, 3)],
    ["トップ率", p.topRate === null ? "—" : pc(1)(p.topRate)],
    ["ラス回避率", p.lastAvoid === null ? "—" : pc(1)(p.lastAvoid)],
  ];
  const cum = cumulative(p.list.map((m) => m.pt));
  return (
    <>
      <dl className="pf-facts">
        {facts.map(([k, v, s, t]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd className={t === undefined ? undefined : tone(t)}>{v}</dd>
            {s && <dd className="ym">{s}</dd>}
          </div>
        ))}
      </dl>
      {p.list.length >= 2 && (
        <BarChart
          yLabel="月別収支 (pt)"
          height={200}
          items={p.list.map((m) => ({ label: m.ym, value: m.pt, title: `${m.ym}: ${signed(m.pt)}` }))}
        />
      )}
      <FitTable
        rows={p.list
          .map((m, i) => ({
            年月: m.ym,
            収支: signed(m.pt),
            累計: signed(cum[i]),
            打数: m.games,
            "1半荘": m.perGame === null ? "—" : signed(m.perGame, 1),
            平均着順: m.games ? fx((m.c1 + 2 * m.c2 + 3 * m.c3) / m.games, 2) : "—",
          }))
          .reverse()}
      />
      <Link className="pf-more" href={`/personal?name=${encodeURIComponent(p.name)}`}>
        {displayName(p.name)}の個人成績を見る
      </Link>
    </>
  );
}

function cumulative(v: number[]) {
  let sum = 0;
  return v.map((x) => (sum += x));
}

/** その項目でいちばんの人 (同じ値なら全員) */
function leader(ps: P[], val: (p: P) => number | null) {
  const live = ps.filter((p) => val(p) !== null);
  if (!live.length) return null;
  const best = Math.max(...live.map((p) => val(p)!));
  const who = live.filter((p) => val(p) === best);
  return { best, who };
}

/** 1つの項目の順位表 (小さい表。スマホで横に2つ並べる) */
function ItemTable({ title, s, ps }: { title: string; s: Sort; ps: P[] }) {
  const show = ps.filter((p) => s.val(p) !== null && (!s.rate || p.games >= MIN_GAMES));
  return (
    <section className="pf-item">
      <h5>{title}</h5>
      <p>{s.note}</p>
      {!show.length ? (
        <p>データなし</p>
      ) : (
        <table>
          <thead className="sr">
            <tr>
              <th>順位</th>
              <th>名前</th>
              <th>{title}</th>
            </tr>
          </thead>
          <tbody>
            {competitionRank(show, (p) => s.val(p)!, !!s.asc).map((p) => {
              const x = s.val(p)!;
              return (
                <tr key={p.name} className={p.順位 === 1 ? "first" : undefined}>
                  <td>{p.順位}</td>
                  <th scope="row">{displayName(p.name)}</th>
                  <td className={s.money ? tone(x) : undefined}>
                    {s.text(x)}
                    {s.ym && <small>{s.ym(p)}</small>}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}

/** 月 × 人の早見表。万pt の小数1桁 */
function MonthGrid({ ps, yms }: { ps: P[]; yms: string[] }) {
  const max = Math.max(1, ...ps.flatMap((p) => p.list.map((m) => Math.abs(m.pt))));
  const man = (v: number) => signed(v / 10000, 1);
  const by = new Map(ps.map((p) => [p.name, new Map(p.list.map((m) => [m.ym, m.pt]))]));
  return (
    <div className="pf-grid" tabIndex={0} role="region" aria-label="月ごとの収支の早見表">
      <table>
        <thead>
          <tr>
            <th>万pt</th>
            {ps.map((p) => (
              <th key={p.name} scope="col">
                {displayName(p.name)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {[...yms].reverse().map((ym) => {
            const vals = ps.map((p) => by.get(p.name)!.get(ym));
            const top = Math.max(...vals.filter((x): x is number => x !== undefined));
            return (
              <tr key={ym}>
                <th scope="row">{ym.slice(2).replace("-", "/")}</th>
                {vals.map((x, i) =>
                  x === undefined ? (
                    <td key={ps[i].name}>—</td>
                  ) : (
                    <td
                      key={ps[i].name}
                      className={x === top ? "best" : undefined}
                      style={{
                        background: `rgba(${x >= 0 ? "36, 99, 63" : "154, 47, 47"}, ${fx((Math.abs(x) / max) * 0.34, 3)})`,
                      }}
                    >
                      {man(x)}
                    </td>
                  ),
                )}
              </tr>
            );
          })}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">合計</th>
            {ps.map((p) => (
              <td key={p.name}>{man(p.total)}</td>
            ))}
          </tr>
        </tfoot>
      </table>
    </div>
  );
}

export function ProfitTab({ v }: { v: ViewData }) {
  if (!v.profits.length) return <Alert>収支データが登録されていません。</Alert>;
  const yms = [...new Set(v.profits.map((x) => x.ym))].sort();
  const first = yms[0],
    end = yms[yms.length - 1];
  const mr = memo(v, "monthlyRanks", () => monthlyRanks(recordsOf(v)));
  const last3 = new Set(yms.slice(-RECENT));
  const byName = new Map<string, ProfitMonth[]>();
  for (const m of profitMonthsWithGames(v.profits, mr))
    byName.set(m.name, [...(byName.get(m.name) ?? []), m]);
  const ps: P[] = profitPerGameStats(v.profits, mr).map((s) => {
    const list = byName.get(s.name)!;
    return {
      ...s,
      list,
      recent: list.filter((m) => last3.has(m.ym)).reduce((a, m) => a + m.pt, 0),
      bestYm: list.find((m) => m.pt === s.bestMonth)!.ym,
      worstYm: list.find((m) => m.pt === s.worstMonth)!.ym,
    };
  });
  const byTotal = competitionRank(ps, (p) => p.total, false);

  // いちばん新しい月が入る前の順位と比べる
  const prev = new Map(
    yms.length > 1
      ? competitionRank(
          ps
            .map((p) => ({ name: p.name, list: p.list.filter((m) => m.ym < end) }))
            .filter((p) => p.list.length)
            .map((p) => ({ name: p.name, t: p.list.reduce((a, m) => a + m.pt, 0) })),
          (p) => p.t,
          false,
        ).map((p) => [p.name, p.順位])
      : [],
  );
  const move = (p: P & { 順位: number }) => {
    const was = prev.get(p.name);
    if (was === undefined || was === p.順位) return null;
    const up = was > p.順位;
    return (
      <span className={`rl-move ${up ? "up" : "down"}`}>
        {up ? "▲" : "▼"}
        {Math.abs(was - p.順位)}
        <span className="sr"> (前の月は{was}位)</span>
      </span>
    );
  };

  const max = Math.max(1e-9, ...byTotal.map((p) => Math.abs(p.total)));
  const elig = ps.filter((p) => p.games >= MIN_GAMES);
  const tops: [string, ReturnType<typeof leader>, (b: number) => string, (w: P[]) => string][] = [
    ["通算トップ", leader(ps, (p) => p.total), (b) => signed(b), () => `${yms.length}か月の合計`],
    ["1か月の最高", leader(ps, (p) => p.bestMonth), (b) => signed(b), (w) => w.map((p) => p.bestYm).join("・")],
    ["1半荘あたりトップ", leader(elig, (p) => p.perGame), (b) => signed(b, 1), () => `${MIN_GAMES}打以上の人`],
    ["プラス月の割合トップ", leader(ps, (p) => p.plusRate), pc(0), (w) => w.length === 1 ? `${w[0].months}か月中${plusMonths(w[0])}か月` : `${w.length}人が同じ`],
  ];

  // 線の色は、順位が変わっても同じ人は同じ色になるよう、登録のある全員の名前の順で決める
  const everyone = [...new Set(v.profits.map((x) => x.name))].sort();
  const few = everyone.length <= COLORS.length;
  const raceOf = byTotal.slice(0, COLORS.length);
  const colorNames = few ? everyone : raceOf.map((p) => p.name).sort();
  const lines = raceOf.map((p) => {
    const pt = new Map(p.list.map((m) => [m.ym, m.pt]));
    return {
      name: displayName(p.name),
      color: COLORS[colorNames.indexOf(p.name)],
      cum: cumulative(yms.map((m) => pt.get(m) ?? 0)),
    };
  });
  const noGames = ps.filter((p) => p.games === 0);
  const grand = v.profits.reduce((a, x) => a + x.pt, 0);

  return (
    <>
      <dl className="pf-tops">
        {tops.map(([label, t, text, sub]) =>
          t ? (
            <div key={label}>
              <dt>{label}</dt>
              <dd className="who">
                {t.who.map((p) => (
                  <span key={p.name}>{displayName(p.name)}</span>
                ))}
              </dd>
              <dd className="num">{text(t.best)}</dd>
              <dd className="sub">{sub(t.who)}</dd>
            </div>
          ) : null,
        )}
      </dl>

      <h4>通算収支の順位</h4>
      <p className="caption">
        名前を押すと、月ごとの内訳が出ます。
        {yms.length > 1 && `▲▼は、${end} の収支が入る前からの順位の動きです。`}
      </p>
      <RankList
        items={byTotal.map((p) => ({
          name: p.name,
          rank: p.順位,
          value: signed(p.total),
          tone: p.total,
          bar: p.total / max,
          badge: move(p),
          sub: (
            <>
              <span>月平均 {signed(p.avg)}</span>
              {p.perGame !== null && <span>1半荘 {signed(p.perGame, 1)}</span>}
              <span>
                プラス月 {plusMonths(p)}/{p.months}
              </span>
            </>
          ),
          detail: <Detail p={p} />,
        }))}
      />

      <h4>項目ごとの順位</h4>
      <div className="pf-items">
        {Object.entries(SORTS)
          .filter(([k]) => k !== "通算収支")
          .map(([k, s]) => (
            <ItemTable key={k} title={k} s={s} ps={ps} />
          ))}
      </div>
      <p className="caption">
        1半荘あたり・平均着順・トップ率・ラス回避率は、{MIN_GAMES}打以上の人だけで順位を付けています。
      </p>
      {noGames.length > 0 && (
        <p className="caption">
          対局データが無い人: {noGames.map((p) => displayName(p.name)).join("、")}（打数や着順の項目には出ません）
        </p>
      )}

      {yms.length > 1 && (
        <>
          <h4>累計の推移</h4>
          <RaceChart months={yms} lines={lines} />
          {ps.length > raceOf.length && <p className="caption">通算収支の上位{raceOf.length}人を出しています。</p>}
        </>
      )}

      <h4>月ごとの早見表</h4>
      <MonthGrid ps={byTotal} yms={yms} />
      <p className="caption">
        単位は万pt（+1.5 は +15,000pt）。色が濃いほど大きな勝ち負けで、太い枠はその月のトップです。
      </p>

      <div className="pts">
        <span className="rankpt-pt">
          期間 <strong>{first} 〜 {end}</strong>
        </span>
        <span className="rankpt-pt">
          対象 <strong>{ps.length}</strong>人
        </span>
        <span className="rankpt-pt">
          合計 <strong>{signed(grand)}</strong> pt
        </span>
      </div>
      <p className="caption">
        収支のページで登録した月別の収支を集計しています。打数や着順は、収支が登録されている月の対局だけで数えます（月は朝9時切り替えの営業日）。
      </p>
    </>
  );
}
