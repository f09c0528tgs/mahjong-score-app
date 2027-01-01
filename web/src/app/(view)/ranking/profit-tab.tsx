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
import { ParamNumber, ParamPresets, ParamSelect } from "../params";
import { Alert, FitTable, signed } from "../ui";
import { RaceChart } from "./race-chart";
import { RankList } from "./rank-list";

type SP = Record<string, string | string[] | undefined>;
const str = (q: SP, k: string) =>
  typeof q[k] === "string" ? (q[k] as string) : "";

// 人ごとの線の色。隣どうしが色覚の違いでも見分けられる並び (この順番で使う)
const COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const RECENT = 3;

type P = ProfitStat & {
  list: ProfitMonth[]; // 月の古い順
  recent: number; // 期間の最後の3か月の合計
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
};
const pc = (d: number) => (v: number) => `${fx(v * 100, d)}%`;
const SORTS: Record<string, Sort> = {
  通算収支: { val: (p) => p.total, text: (v) => signed(v), note: "期間の収支の合計", money: true },
  月平均: { val: (p) => p.avg, text: (v) => signed(v), note: "収支が登録されている1か月あたり", money: true },
  "1半荘あたり": { val: (p) => p.perGame, text: (v) => signed(v, 1), note: "収支の合計 ÷ 打数", money: true, rate: true },
  直近3か月: { val: (p) => p.recent, text: (v) => signed(v), note: "期間の最後の3か月の合計", money: true },
  プラス月の割合: { val: (p) => p.plusRate, text: pc(0), note: "収支がプラスだった月の割合" },
  最高月: { val: (p) => p.bestMonth, text: (v) => signed(v), note: "いちばん勝った月の収支", money: true },
  最低月: { val: (p) => p.worstMonth, text: (v) => signed(v), note: "いちばん負けた月の収支 (大きい人ほど大負けが少ない)", money: true },
  平均着順: { val: (p) => p.avgRank, text: (v) => fx(v, 3), note: "小さいほど良い", asc: true, rate: true },
  トップ率: { val: (p) => p.topRate, text: pc(2), note: "1着を取った割合", rate: true },
  ラス回避率: { val: (p) => p.lastAvoid, text: pc(2), note: "3着にならなかった割合", rate: true },
  打数: { val: (p) => p.games, text: (v) => v.toLocaleString("en-US"), note: "収支が登録されている月の対局数" },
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

export function ProfitTab({ v, q }: { v: ViewData; q: SP }) {
  if (!v.profits.length) return <Alert>収支データが登録されていません。</Alert>;
  const yms = [...new Set(v.profits.map((x) => x.ym))].sort();
  const first = yms[0],
    end = yms[yms.length - 1];
  const from = yms.includes(str(q, "pf")) ? str(q, "pf") : first;
  const to = yms.includes(str(q, "pt")) ? str(q, "pt") : end;
  const sort = Object.hasOwn(SORTS, str(q, "ps")) ? str(q, "ps") : "通算収支";
  const S = SORTS[sort];
  const minG = Math.max(1, Math.trunc(Number(str(q, "pmin"))) || PROFIT_RANK_MIN_GAMES);

  const range = (a: string, b: string) => ({
    on: from === a && to === b,
    set: { pf: a === first ? null : a, pt: b === end ? null : b },
  });
  const years = [...new Set(yms.map((m) => m.slice(0, 4)))];
  const presets = [
    { label: "全期間", ...range(first, end) },
    ...(years.length > 1
      ? years.reverse().map((y) => {
          const m = yms.filter((x) => x.startsWith(y));
          return { label: `${y}年`, ...range(m[0], m[m.length - 1]) };
        })
      : []),
    ...[6, 3].filter((k) => yms.length > k).map((k) => ({ label: `直近${k}か月`, ...range(yms[yms.length - k], end) })),
    ...(yms.length > 1 ? [{ label: `最新の月`, ...range(end, end) }] : []),
  ];
  const head = (
    <>
      <ParamPresets label="期間" items={presets} />
      <div className="cols2 keep">
        <ParamSelect label="開始月" name="pf" value={from} options={yms} def={first} />
        <ParamSelect label="終了月" name="pt" value={to} options={yms} def={end} />
      </div>
    </>
  );
  const d = v.profits.filter((x) => x.ym >= from && x.ym <= to);
  if (!d.length)
    return (
      <>
        {head}
        <Alert kind="warning">該当期間のデータがありません。開始月と終了月を確かめてください。</Alert>
      </>
    );

  const mr = memo(v, "monthlyRanks", () => monthlyRanks(recordsOf(v)));
  const inRange = yms.filter((m) => m >= from && m <= to);
  const last3 = new Set(inRange.slice(-RECENT));
  const byName = new Map<string, ProfitMonth[]>();
  for (const m of profitMonthsWithGames(d, mr))
    byName.set(m.name, [...(byName.get(m.name) ?? []), m]);
  const ps: P[] = profitPerGameStats(d, mr).map((s) => {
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

  // 期間の最後の月が入る前の順位と比べる (通算収支で並べているときだけ)
  const prev = new Map(
    inRange.length > 1
      ? competitionRank(
          ps
            .map((p) => ({ name: p.name, list: p.list.filter((m) => m.ym < to) }))
            .filter((p) => p.list.length)
            .map((p) => ({ name: p.name, t: p.list.reduce((a, m) => a + m.pt, 0) })),
          (p) => p.t,
          false,
        ).map((p) => [p.name, p.順位])
      : [],
  );
  const move = (p: P & { 順位: number }) => {
    const was = prev.get(p.name);
    if (sort !== "通算収支" || was === undefined || was === p.順位) return null;
    const up = was > p.順位;
    return (
      <span className={`rl-move ${up ? "up" : "down"}`}>
        {up ? "▲" : "▼"}
        {Math.abs(was - p.順位)}
        <span className="sr"> (前の月は{was}位)</span>
      </span>
    );
  };

  const show = ps.filter((p) => S.val(p) !== null && (!S.rate || p.games >= minG));
  const ranked = competitionRank(show, (p) => S.val(p)!, !!S.asc);
  const max = Math.max(1e-9, ...ranked.map((p) => Math.abs(S.val(p)!)));
  const hidden = S.rate ? ps.length - show.length : 0;

  const elig = ps.filter((p) => p.games >= minG);
  const tops: [string, ReturnType<typeof leader>, (b: number) => string, (w: P[]) => string][] = [
    ["通算トップ", leader(ps, (p) => p.total), (b) => signed(b), () => "期間の合計"],
    ["1か月の最高", leader(ps, (p) => p.bestMonth), (b) => signed(b), (w) => w.map((p) => p.bestYm).join("・")],
    ["1半荘あたりトップ", leader(elig, (p) => p.perGame), (b) => signed(b, 1), () => `${minG}打以上の人`],
    ["プラス月の割合トップ", leader(ps, (p) => p.plusRate), pc(0), (w) => w.length === 1 ? `${w[0].months}か月中${plusMonths(w[0])}か月` : `${w.length}人が同じ`],
  ];

  // 線の色は、期間や順位が変わっても同じ人は同じ色になるよう、登録のある全員の名前の順で決める
  const everyone = [...new Set(v.profits.map((x) => x.name))].sort();
  const few = everyone.length <= COLORS.length;
  const raceOf = byTotal.slice(0, COLORS.length);
  const colorNames = few ? everyone : raceOf.map((p) => p.name).sort();
  const lines = raceOf.map((p) => {
    const pt = new Map(p.list.map((m) => [m.ym, m.pt]));
    return {
      name: displayName(p.name),
      color: COLORS[colorNames.indexOf(p.name)],
      cum: cumulative(inRange.map((m) => pt.get(m) ?? 0)),
    };
  });
  const noGames = ps.filter((p) => p.games === 0);
  const grand = d.reduce((a, x) => a + x.pt, 0);

  return (
    <>
      {head}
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

      <h4>順位</h4>
      <div className={S.rate ? "cols2 keep" : undefined}>
        <ParamSelect label="並び替え" name="ps" value={sort} options={Object.keys(SORTS)} def="通算収支" />
        {S.rate && <ParamNumber label="規定打数" name="pmin" value={minG} def={PROFIT_RANK_MIN_GAMES} min={1} />}
      </div>
      <p className="caption">
        {sort}: {S.note}。名前を押すと、月ごとの内訳が出ます。
        {sort === "通算収支" && inRange.length > 1 && `▲▼は、${to} の収支が入る前からの順位の動きです。`}
      </p>
      {!ranked.length ? (
        <Alert kind="warning">表示できる人がいません。規定打数を下げてみてください。</Alert>
      ) : (
        <RankList
          items={ranked.map((p) => {
            const x = S.val(p)!;
            return {
              name: p.name,
              rank: p.順位,
              value: S.text(x),
              tone: S.money ? x : undefined,
              bar: S.asc ? null : x / max,
              badge: move(p),
              sub: [
                sort !== "通算収支" && `通算 ${signed(p.total)}`,
                sort === "通算収支" && `月平均 ${signed(p.avg)}`,
                sort !== "1半荘あたり" && p.perGame !== null && `1半荘 ${signed(p.perGame, 1)}`,
                sort !== "プラス月の割合" && `プラス月 ${plusMonths(p)}/${p.months}`,
              ]
                .filter((t): t is string => !!t)
                .slice(0, 3)
                .map((t) => <span key={t}>{t}</span>),
              detail: <Detail p={p} />,
            };
          })}
        />
      )}
      {hidden > 0 && (
        <p className="caption">{minG}打に届いていない {hidden}人は出していません。</p>
      )}
      {noGames.length > 0 && (
        <p className="caption">
          この期間の対局データが無い人: {noGames.map((p) => displayName(p.name)).join("、")}（打数や着順の項目には出ません）
        </p>
      )}

      {inRange.length > 1 && (
        <>
          <h4>累計の推移</h4>
          <RaceChart key={`${from}:${to}`} months={inRange} lines={lines} />
          {ps.length > raceOf.length && <p className="caption">通算収支の上位{raceOf.length}人を出しています。</p>}
        </>
      )}

      <h4>月ごとの早見表</h4>
      <MonthGrid ps={byTotal} yms={inRange} />
      <p className="caption">
        単位は万pt（+1.5 は +15,000pt）。色が濃いほど大きな勝ち負けで、太い枠はその月のトップです。
      </p>

      <div className="pts">
        <span className="rankpt-pt">
          期間 <strong>{from} 〜 {to}</strong>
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
