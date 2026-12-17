// ランキングの中身 (Streamlit 版 page_ranking と同じタブ・同じ計算)
import { Fragment, type ReactNode } from "react";
import { displayName, type Game } from "@/lib/pine/logic";
import {
  allPlayerStats,
  buildRecords,
  competitionRank,
  computeRatings,
  DAN_TABLE,
  type PlayerStat,
  type PtEntry,
  type Rating,
  rankingPoints,
  recordsByName,
} from "@/lib/pine/stats";
import { loadView, memo, type ViewData } from "@/lib/pine/view-data";
import {
  ParamDateRange,
  ParamMulti,
  ParamNumber,
  ParamRadio,
  ParamSlider,
  ParamSelect,
  Tabs,
} from "../params";
import { Alert, DanBadge, Expander, FitTable, type Row, signed } from "../ui";
import { ratingsOf, recordsOf } from "@/lib/pine/view-stats";
import { fx } from "@/lib/pine/format";

type SP = Record<string, string | string[] | undefined>;
const str = (q: SP, k: string) =>
  typeof q[k] === "string" ? (q[k] as string) : "";
const MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };
const rankDisp = (n: number) => (MEDAL[n] ? `${MEDAL[n]} ${n}` : String(n));
const n = (r: PlayerStat, c: string) =>
  r[c] === null || r[c] === undefined ? null : Number(r[c]);

/** お客さん・スタッフを横に並べる */
export function Split<T>({
  g,
  s,
  render,
  titles = ["🧑‍🤝‍🧑 お客さん Top20", "👔 スタッフ Top20"],
  head = "h4",
}: {
  g: T;
  s: T;
  render: (x: T) => ReactNode;
  titles?: [string, string];
  head?: "h3" | "h4" | "strong";
}) {
  const H = head;
  return (
    <div className="split2">
      <div>
        <H>{titles[0]}</H>
        {render(g)}
      </div>
      <div>
        <H>{titles[1]}</H>
        {render(s)}
      </div>
    </div>
  );
}

const RMAP: Record<string, string> = {
  avg_rank: "平均着順",
  top_rate: "トップ率",
  second_rate: "2着率",
  last_avoid_rate: "ラス回避率",
  max_win_streak: "最長連勝",
  max_last_streak: "最長連続ラス",
  max_second_streak: "最長連続2着",
  max_last_avoid_streak: "最長連続ラス回避",
  max_no_top_streak: "最長連続トップ無し",
  three_win_count: "3連勝以上回数",
  four_win_count: "4連勝以上回数",
  five_win_count: "5連勝以上回数",
};

/** show_ranking_split と同じ表 */
function RankTable({
  rows,
  col,
  asc = false,
  fmt,
  excludeZero = false,
}: {
  rows: PlayerStat[];
  col: string;
  asc?: boolean;
  fmt?: (v: number) => string;
  excludeZero?: boolean;
}) {
  if (!rows.length) return <Alert>データなし</Alert>;
  const target = excludeZero ? rows.filter((r) => (n(r, col) ?? 0) > 0) : rows;
  if (!target.length) return <Alert>記録のあるプレイヤーがいません</Alert>;
  const res = competitionRank(target, (r) => n(r, col) ?? NaN, asc).filter(
    (r) => r.順位 <= 20,
  );
  const dateCol = `${col}_date`;
  return (
    <FitTable
      rows={res.map((r) => {
        if (col === "games")
          return {
            順位: r.順位,
            名前: r.name,
            打数: r.games,
            "平均/日": fx(Number(r.games_per_day), 1),
          };
        const o: Row = {
          順位: r.順位,
          名前: r.name,
          [RMAP[col] ?? col]: fmt ? fmt(n(r, col)!) : n(r, col),
          打数: r.games,
        };
        if (dateCol in r) o["達成期間"] = String(r[dateCol]);
        return o;
      })}
    />
  );
}

/** タイプ別・席別の平均着順 (規定打数はそのタイプ・席での打数) */
function SubAvg({
  g,
  s,
  avgCol,
  gamesCol,
  label,
  short,
  minGames = 10,
}: {
  g: PlayerStat[];
  s: PlayerStat[];
  avgCol: string;
  gamesCol: string;
  label: string;
  short: string;
  minGames?: number;
}) {
  return (
    <>
      <p>
        <strong>
          「{label}」{label.endsWith("席") ? "に座った" : "として打った"}
          時の平均着順ランキング
        </strong>{" "}
        (この{label.endsWith("席") ? "席" : "タイプ"}で{minGames}戦以上)
      </p>
      <Split
        g={g}
        s={s}
        render={(rows) => {
          if (!rows.length) return <Alert>データなし</Alert>;
          const f = rows.filter((r) => (n(r, gamesCol) ?? 0) >= minGames);
          if (!f.length)
            return (
              <Alert>
                「{label}」で{minGames}戦以上のプレイヤーがいません
              </Alert>
            );
          return (
            <FitTable
              rows={competitionRank(f, (r) => n(r, avgCol)!, true)
                .filter((r) => r.順位 <= 20)
                .map((r) => ({
                  順位: r.順位,
                  名前: r.name,
                  [`平均着順(${short})`]: fx(n(r, avgCol)!, 3),
                  [`${short}打数`]: n(r, gamesCol),
                }))}
            />
          );
        }}
      />
    </>
  );
}

/** 「Xの次にX」の確率 (show_streak_prob_ranking) */
function ProbTable({
  rows,
  rate,
  samples,
  label,
  empty,
  minSamples = 10,
}: {
  rows: PlayerStat[];
  rate: string;
  samples: string;
  label: string;
  empty: string;
  minSamples?: number;
}) {
  if (!rows.length) return <Alert>データなし</Alert>;
  const f = rows.filter(
    (r) => n(r, rate) !== null && (n(r, samples) ?? 0) >= minSamples,
  );
  if (!f.length)
    return (
      <Alert>
        {empty}が{minSamples}以上のプレイヤーがいません
      </Alert>
    );
  return (
    <FitTable
      rows={competitionRank(f, (r) => n(r, rate)!, false)
        .filter((r) => r.順位 <= 20)
        .map((r) => {
          const o: Row = {
            順位: r.順位,
            名前: r.name,
            [label]: `${fx(n(r, rate)!, 2)}%`,
            "分子/分母": `${Math.trunc((n(r, rate)! / 100) * n(r, samples)! + 0.5)}/${n(r, samples)}`,
          };
          if (samples !== "five_win_samples") o["打数"] = r.games;
          return o;
        })}
    />
  );
}

function Best100({ rows }: { rows: PlayerStat[] }) {
  const valid = rows.filter((r) => n(r, "best100_avg") !== null);
  if (!valid.length)
    return <Alert>100半荘以上打っているプレイヤーがいません</Alert>;
  const res = competitionRank(valid, (r) => n(r, "best100_avg")!, true).filter(
    (r) => r.順位 <= 20,
  );
  return (
    <table className="stats-table" style={{ width: "100%" }}>
      <thead>
        <tr>
          <th style={{ width: 50 }}>順位</th>
          <th style={{ textAlign: "left" }}>名前</th>
          <th style={{ width: 75 }}>平均着順</th>
          <th style={{ width: 75 }}>1着数</th>
          <th style={{ width: 75 }}>トップ率</th>
          <th className="best-period" style={{ textAlign: "left" }}>期間 (対局番号 / 日時)</th>
        </tr>
      </thead>
      <tbody>
        {res.map((r) => (
          <tr key={r.name}>
            <td style={{ fontWeight: 800, fontSize: "inherit" }}>
              {rankDisp(r.順位)}
            </td>
            <td
              style={{
                textAlign: "left",
                fontWeight: 600,
                fontSize: "inherit",
              }}
            >
              {displayName(r.name)}
              {/* スマホでは「期間」の列を出さず、名前の下に小さく出す */}
              <div className="best-period-sub">
                {String(r.best100_start).slice(0, 10).replaceAll("-", "/")} 〜{" "}
                {String(r.best100_end).slice(0, 10).replaceAll("-", "/")}
              </div>
            </td>
            <td
              style={{
                color: r.順位 <= 3 ? "var(--accent)" : "var(--text-primary)",
                fontWeight: 900,
                fontSize: "inherit",
              }}
            >
              {fx(n(r, "best100_avg")!, 3)}
            </td>
            <td style={{ fontSize: "inherit" }}>
              {r.best100_first}
              <span className="best-sub" style={{ color: "var(--text-muted)", fontSize: "0.7rem" }}>
                {" "}
                / 2着{r.best100_second} / 3着{r.best100_third}
              </span>
            </td>
            <td
              style={{
                color: "var(--green)",
                fontWeight: 700,
                fontSize: "inherit",
              }}
            >
              {fx(n(r, "best100_top_rate")!, 1)}%
            </td>
            <td className="best-period" style={{ textAlign: "left", fontSize: "inherit" }}>
              <div style={{ fontSize: "0.85rem", lineHeight: 1.35 }}>
                <div style={{ fontWeight: 600 }}>
                  📅 {String(r.best100_start).slice(0, 10).replaceAll("-", "/")}{" "}
                  〜 {String(r.best100_end).slice(0, 10).replaceAll("-", "/")}
                </div>
                <div
                  style={{
                    color: "var(--text-muted)",
                    fontSize: "0.75rem",
                    fontWeight: 400,
                  }}
                >
                  第{r.best100_start_idx}戦目 〜 第{r.best100_end_idx}戦目 / 全
                  {r.games}戦中
                </div>
              </div>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// ===== ランキングPT総合 =====
export function PtBreakdown({ e }: { e: PtEntry }) {
  if (!e.breakdown.length)
    return <div className="caption">ランクイン項目なし</div>;
  return (
    <div className="rankpt-breakdown">
      {e.breakdown.map((b) => (
        <div
          key={b.label}
          className={`rankpt-bd-row tier-${["", "gold", "silver", "bronze"][b.pos] ?? "plain"}`}
        >
          <span className="rankpt-bd-rankbadge">
            {MEDAL[b.pos] ? `${MEDAL[b.pos]} ${b.pos}位` : `${b.pos}位`}
          </span>
          <span className="rankpt-bd-item">{b.label}</span>
          <span className="rankpt-bd-score">{b.value}</span>
          <span className="rankpt-bd-pt">+{b.pt}</span>
        </div>
      ))}
      <div className="rankpt-bd-total">
        <span className="rankpt-bd-total-label">
          {e.breakdown.length} 項目でランクイン
        </span>
        <span className="rankpt-bd-total-pt">
          {e.total}
          <span className="rankpt-bd-total-unit">pt</span>
        </span>
      </div>
    </div>
  );
}

const PT_ITEMS = [
  "📊 打数",
  "🥇 平均着順",
  "👑 トップ率",
  "🛡 ラス回避率",
  "🔥 最長連勝",
  "🛡️ 最長連続ラス回避",
  "⭐ 5連勝以上回数",
  "🌟 ベスト100半荘",
];

/** ランキングPTの説明 (8項目と順位別ポイント) */
export function PtInfo({ title }: { title: string }) {
  return (
    <div className="rankpt-info-panel">
      <div className="rankpt-section-title">{title}</div>
      <div className="rankpt-items">
        {PT_ITEMS.map((x) => (
          <span key={x} className="rankpt-item">
            {x}
          </span>
        ))}
      </div>
      <div className="rankpt-divider" />
      <div className="rankpt-section-title">💎 順位別ポイント</div>
      <div className="pts">
        <span className="rankpt-pt pt-gold">
          🥇 1位 <strong>10pt</strong>
        </span>
        <span className="rankpt-pt pt-silver">
          🥈 2位 <strong>7pt</strong>
        </span>
        <span className="rankpt-pt pt-bronze">
          🥉 3位 <strong>5pt</strong>
        </span>
        <span className="rankpt-pt">
          4位 <strong>3pt</strong>
        </span>
        <span className="rankpt-pt">
          5位 <strong>2pt</strong>
        </span>
        <span className="rankpt-pt">
          6〜10位 <strong>1pt</strong>
        </span>
      </div>
    </div>
  );
}

/** ランキングPTの上位 (押すと内訳) */
export function PtList({ list, n }: { list: PtEntry[]; n: number }) {
  return (
    <>
      {list.slice(0, n).map((e, i) => (
        <Expander
          key={e.name}
          title={`${MEDAL[i + 1] ?? i + 1}　${displayName(e.name)}　—　${e.total}pt`}
        >
          <PtBreakdown e={e} />
        </Expander>
      ))}
    </>
  );
}

function PtTab({ v, minGames }: { v: ViewData; minGames: number }) {
  const all = memo(v, "rankStats:all", () =>
    allPlayerStats(recordsByName(recordsOf(v))),
  );
  const pt = memo(v, `rankPt:${minGames}`, () => rankingPoints(all, minGames));
  return (
    <>
      <PtInfo title="📋 集計対象の8項目" />
      <p className="caption">
        上の8項目それぞれで順位を判定し、獲得ポイントを合計します。お客さん/スタッフは別々に集計。
      </p>
      <Split
        g={pt.guest}
        s={pt.staff}
        render={(list) =>
          !list.length ? (
            <Alert>データなし</Alert>
          ) : (
            <PtList list={list} n={20} />
          )
        }
      />
      <Expander title="ℹ️ 集計条件の詳細">
        <p>
          <strong>各項目の集計条件</strong>:
        </p>
        <table className="md-table">
          <thead>
            <tr>
              <th>項目</th>
              <th>ソート</th>
              <th>集計条件</th>
            </tr>
          </thead>
          <tbody>
            {[
              ["📊 打数", "多い順", "1戦以上"],
              ["🥇 平均着順", "良い順(小さい順)", `${minGames}戦以上`],
              ["👑 トップ率", "高い順", `${minGames}戦以上`],
              ["🛡 ラス回避率", "高い順", `${minGames}戦以上`],
              ["🔥 最長連勝", "多い順", "制限なし"],
              ["🛡️ 最長連続ラス回避", "多い順", "制限なし"],
              ["⭐ 5連勝以上回数", "多い順", "制限なし"],
              ["🌟 ベスト100半荘", "良い順(小さい順)", "100戦以上"],
            ].map(([a, b, c]) => (
              <tr key={a}>
                <td>{a}</td>
                <td>{b}</td>
                <td>
                  {c.includes("戦以上") && c !== "1戦以上" ? (
                    <strong>{c}</strong>
                  ) : (
                    c
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          ※
          レーティング・段位は専用タブがあるため、ランキングPTの集計には含めません。
        </p>
        <p>
          <strong>その他</strong>:
        </p>
        <ul>
          <li>11位以下は 0pt (ポイントなし)</li>
          <li>
            <strong>お客さん / スタッフ</strong> は別カテゴリで集計
            (混ざりません)
          </li>
          <li>
            規定打数はページ上部の欄で変更できます (現在:{" "}
            <strong>{minGames}戦</strong>)
          </li>
          <li>
            1項目で獲得できる最大は 10pt、8項目すべて1位なら理論値{" "}
            <strong>80pt</strong>
          </li>
        </ul>
      </Expander>
    </>
  );
}

// ===== 通算収支 =====
function ProfitTab({ v, q }: { v: ViewData; q: SP }) {
  if (!v.profits.length) return <Alert>収支データが登録されていません。</Alert>;
  const yms = [...new Set(v.profits.map((x) => x.ym))].sort();
  const from = yms.includes(str(q, "pf")) ? str(q, "pf") : yms[0];
  const to = yms.includes(str(q, "pt")) ? str(q, "pt") : yms[yms.length - 1];
  const sorts = ["通算収支", "月平均", "1半荘あたり"];
  const sort = sorts.includes(str(q, "ps")) ? str(q, "ps") : "通算収支";
  const minG = Math.max(1, Math.min(200, Number(str(q, "pmin")) || 20));
  const controls = (
    <div className="cols3">
      <ParamSelect
        label="開始月"
        name="pf"
        value={from}
        options={yms}
        def={yms[0]}
      />
      <ParamSelect
        label="終了月"
        name="pt"
        value={to}
        options={yms}
        def={yms[yms.length - 1]}
      />
      <ParamSelect
        label="並び替え"
        name="ps"
        value={sort}
        options={sorts}
        def="通算収支"
      />
    </div>
  );
  const d = v.profits.filter((x) => x.ym >= from && x.ym <= to);
  const caption = (
    <p className="caption">
      収支管理で登録した月別収支ptの集計。プラスは獲得、マイナスは支払いです。「1半荘あたり」は同じ期間の対局データから打数を集計して算出しています。
    </p>
  );
  if (!d.length)
    return (
      <>
        {caption}
        {controls}
        <Alert kind="warning">該当期間のデータがありません</Alert>
      </>
    );
  // 名前ごとに集計 (Streamlit 版の groupby は名前の順)
  const by = new Map<
    string,
    { total: number; months: Set<string>; max: number; min: number }
  >();
  for (const x of d) {
    const a = by.get(x.name) ?? {
      total: 0,
      months: new Set<string>(),
      max: -Infinity,
      min: Infinity,
    };
    a.total += x.pt;
    a.months.add(x.ym);
    a.max = Math.max(a.max, x.pt);
    a.min = Math.min(a.min, x.pt);
    by.set(x.name, a);
  }
  // 同じ期間 (暦の月) の打数
  const games = new Map<string, number>();
  for (const g of v.games) {
    const ym = g.at.slice(0, 7);
    if (ym < from || ym > to) continue;
    for (const s of ["A", "B", "C"] as const) {
      const { name, rank } = g.seats[s];
      if (name && [1, 2, 3].includes(rank))
        games.set(name, (games.get(name) ?? 0) + 1);
    }
  }
  const agg = [...by.keys()].sort().map((name) => {
    const a = by.get(name)!;
    const g = games.get(name) ?? 0;
    const avg = Math.round(a.total / a.months.size);
    return {
      name,
      total: a.total,
      months: a.months.size,
      max: a.max,
      min: a.min,
      avg,
      games: g,
      per: g > 0 ? a.total / g : null,
    };
  });
  let show = agg;
  if (sort === "1半荘あたり")
    show = agg.filter((x) => x.per !== null && x.games >= minG);
  const key = (x: (typeof agg)[number]) =>
    sort === "通算収支" ? x.total : sort === "月平均" ? x.avg : x.per!;
  const noGames = agg.filter((x) => x.games === 0);
  const grand = d.reduce((a, x) => a + x.pt, 0);
  return (
    <>
      {caption}
      {controls}
      {sort === "1半荘あたり" && (
        <ParamSlider
          label="規定打数 (この打数未満は非表示)"
          name="pmin"
          value={minG}
          def={20}
          min={1}
          max={200}
        />
      )}
      {!show.length ? (
        <Alert kind="warning">表示できるデータがありません</Alert>
      ) : (
        <>
          <FitTable
            rows={competitionRank(show, key, false).map((x) => ({
              順位: x.順位,
              名前: x.name,
              通算収支: signed(x.total),
              月平均: signed(x.avg),
              "1半荘あたり": x.per === null ? "—" : signed(x.per, 1),
              打数: x.games,
              月数: x.months,
              最高月: signed(x.max),
              最低月: signed(x.min),
            }))}
            keyCols={2}
            split={[
              ["通算収支", "月平均", "1半荘あたり"],
              ["打数", "月数", "最高月", "最低月"],
            ]}
          />
          <p className="caption">
            💡 <strong>{sort}</strong> の大きい順に並べています。単位はすべて
            pt。
          </p>
        </>
      )}
      {noGames.length > 0 && (
        <p className="caption">
          ⚠️ 収支は登録されているが、この期間の対局データが無い人が{" "}
          <strong>{noGames.length}人</strong> います (
          {noGames
            .slice(0, 5)
            .map((x) => displayName(x.name))
            .join("、")}
          {noGames.length > 5 ? " ほか" : ""}
          )。「1半荘あたり」での並び替え時は除外されます。
        </p>
      )}
      <div className="pts">
        <span className="rankpt-pt">
          📅 期間{" "}
          <strong>
            {from} 〜 {to}
          </strong>
        </span>
        <span className="rankpt-pt">
          👥 対象 <strong>{agg.length}</strong>人
        </span>
        <span className="rankpt-pt">
          合計{" "}
          <strong
            style={{
              color:
                grand > 0
                  ? "var(--green)"
                  : grand < 0
                    ? "var(--red)"
                    : undefined,
            }}
          >
            {signed(grand)}
          </strong>{" "}
          pt
        </span>
      </div>
    </>
  );
}

// ===== レーティング・段位 =====
const R_MODES = ["全期間 (累積)", "月末時点 (累積)", "月別 (選択月のみ)"];
type RRow = {
  name: string;
  rate: number;
  games: number;
  danIdx: number;
  danPt: number;
};

function RatingPeriod({
  v,
  q,
  p,
  months,
}: {
  v: ViewData;
  q: SP;
  p: string;
  months: string[];
}): { ui: ReactNode; rows: RRow[] | null } {
  const mode = R_MODES.includes(str(q, `${p}_mode`))
    ? str(q, `${p}_mode`)
    : R_MODES[0];
  let right: ReactNode;
  let ratings: Map<string, Rating> | null = null;
  if (mode === R_MODES[0]) {
    right = (
      <p>
        <em>全期間の累積で計算します</em>
      </p>
    );
    ratings = ratingsOf(v).ratings;
  } else if (mode === R_MODES[1]) {
    const m = months.includes(str(q, `${p}_m`)) ? str(q, `${p}_m`) : months[0];
    right = (
      <ParamSelect
        label="🕐 何月末時点までを集計するか"
        name={`${p}_m`}
        value={m}
        options={months}
        def={months[0]}
      />
    );
    ratings = memo(
      v,
      `ratingUntil:${m}`,
      () =>
        computeRatings(v.games.filter((g) => g.at.slice(0, 7) <= m)).ratings,
    );
  } else {
    const raw = str(q, `${p}_ms`);
    const sel =
      raw === "-"
        ? []
        : raw
          ? raw.split(",").filter((x) => months.includes(x))
          : [months[0]];
    const sorted = [...sel].sort();
    const contiguous =
      sorted.length > 0 &&
      monthsBetween(sorted[0], sorted[sorted.length - 1]) === sorted.length;
    right = (
      <>
        <ParamMulti
          label="📆 集計する月を選択 (複数可)"
          name={`${p}_ms`}
          values={sel}
          options={months}
        />
        {!sel.length ? (
          <Alert kind="warning">月を1つ以上選択してください</Alert>
        ) : contiguous ? (
          <p>
            📊{" "}
            <strong>
              {sorted[0]} 〜 {sorted[sorted.length - 1]}
            </strong>{" "}
            の期間で計算
          </p>
        ) : (
          <p>
            📊 選択された <strong>{sel.length}ヶ月分</strong> で計算
            (不連続選択)
          </p>
        )}
      </>
    );
    // 月を選んでいないときは全期間 (Streamlit 版と同じ)
    const set = new Set(sel);
    ratings = sel.length
      ? memo(
          v,
          `ratingMonths:${sorted.join(",")}`,
          () =>
            computeRatings(v.games.filter((g) => set.has(g.at.slice(0, 7))))
              .ratings,
        )
      : ratingsOf(v).ratings;
  }
  const ui = (
    <div className="field-row">
      <div>
        <ParamRadio
          name={`${p}_mode`}
          value={mode}
          options={R_MODES}
          def={R_MODES[0]}
        />
        <p className="caption" style={{ marginTop: "0.4rem" }}>
          <strong>全期間</strong>: 現時点までの累積レート
          <br />
          <strong>月末時点</strong>: 選んだ月末までの累積レート
          <br />
          <strong>月別</strong>: 選んだ月(複数選択可)の対局だけで再計算
        </p>
      </div>
      <div className="stats-stack">{right}</div>
    </div>
  );
  const rows = [...ratings].map(([name, r]) => ({
    name,
    rate: Math.round(r.rate * 100) / 100,
    games: r.games,
    danIdx: r.danIdx,
    danPt: r.danPt,
  }));
  return { ui, rows };
}

function monthsBetween(a: string, b: string) {
  const [ay, am] = a.split("-").map(Number),
    [by, bm] = b.split("-").map(Number);
  return (by - ay) * 12 + (bm - am) + 1;
}

function RatingTable({ rows }: { rows: RRow[] }) {
  if (!rows.length) return <Alert>データなし</Alert>;
  // レートは表示の精度 (小数1桁) で同じ順位にする
  const res = competitionRank(
    rows,
    (r) => Math.round(r.rate * 10) / 10,
    false,
  ).filter((r) => r.順位 <= 20);
  return (
    <table className="stats-table" style={{ width: "100%" }}>
      <thead>
        <tr>
          <th style={{ width: 50 }}>順位</th>
          <th style={{ textAlign: "left" }}>名前</th>
          <th style={{ width: 70 }}>段位</th>
          <th style={{ width: 90 }}>レート</th>
          <th style={{ width: 60 }}>打数</th>
        </tr>
      </thead>
      <tbody>
        {res.map((r) => (
          <tr key={r.name}>
            <td style={{ fontWeight: 800, fontSize: "inherit" }}>
              {rankDisp(r.順位)}
            </td>
            <td
              style={{
                textAlign: "left",
                fontWeight: 600,
                fontSize: "inherit",
              }}
            >
              {displayName(r.name)}
            </td>
            <td>
              <DanBadge
                name={DAN_TABLE[r.danIdx][0]}
                color={DAN_TABLE[r.danIdx][2]}
                size="small"
              />
            </td>
            <td
              style={{
                fontWeight: 900,
                color: r.順位 <= 3 ? "var(--accent)" : "var(--text-primary)",
                fontSize: "1rem",
              }}
            >
              R{fx(r.rate, 1)}
            </td>
            <td style={{ color: "var(--text-muted)", fontSize: "inherit" }}>
              {r.games}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function DanTable({ rows }: { rows: RRow[] }) {
  if (!rows.length) return <Alert>データなし</Alert>;
  const res = competitionRank(
    rows,
    (r) => r.danIdx * 1000000 + r.danPt,
    false,
  ).filter((r) => r.順位 <= 20);
  return (
    <table className="stats-table" style={{ width: "100%" }}>
      <thead>
        <tr>
          <th style={{ width: 50 }}>順位</th>
          <th style={{ textAlign: "left" }}>名前</th>
          <th style={{ width: 80 }}>段位</th>
          <th style={{ width: 90 }}>段位pt</th>
          <th style={{ width: 60 }}>打数</th>
        </tr>
      </thead>
      <tbody>
        {res.map((r) => {
          const [dn, , col] = DAN_TABLE[r.danIdx];
          const up =
            r.danIdx + 1 < DAN_TABLE.length ? DAN_TABLE[r.danIdx + 1][1] : 0;
          return (
            <tr key={r.name}>
              <td style={{ fontWeight: 800, fontSize: "inherit" }}>
                {rankDisp(r.順位)}
              </td>
              <td
                style={{
                  textAlign: "left",
                  fontWeight: 600,
                  fontSize: "inherit",
                }}
              >
                {displayName(r.name)}
              </td>
              <td>
                <DanBadge name={dn} color={col} size="small" />
              </td>
              <td style={{ color: col, fontWeight: 700, fontSize: "inherit" }}>
                {fx(r.danPt, 1)} / {up}
              </td>
              <td style={{ color: "var(--text-muted)", fontSize: "inherit" }}>
                {r.games}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

// ===== 最大飜数・役満回数 =====
function MemberTable({
  v,
  cat,
  col,
}: {
  v: ViewData;
  cat: "guest" | "staff";
  col: "最大飜数" | "役満回数";
}) {
  const list = v.members
    .filter(
      (m) => (m.name.toLowerCase().endsWith("s") ? "staff" : "guest") === cat,
    )
    .map((m) => ({
      名前: m.name,
      最大飜数: m.maxHan,
      役満回数: m.yakuman,
      最大飜数詳細: m.maxHanDetail,
      最大飜数記録日: m.maxHanOn,
    }))
    .filter((m) => m[col] > 0);
  if (!list.length) return <Alert>データなし</Alert>;
  const res = competitionRank(list, (m) => m[col], false).filter(
    (m) => m.順位 <= 20,
  );
  return (
    <FitTable
      rows={res.map((m) =>
        col === "最大飜数"
          ? {
              順位: m.順位,
              名前: m.名前,
              最大飜数: m.最大飜数,
              最大飜数詳細: m.最大飜数詳細,
              最大飜数記録日: m.最大飜数記録日,
            }
          : { 順位: m.順位, 名前: m.名前, 役満回数: m.役満回数 },
      )}
    />
  );
}

function DanSystem() {
  return (
    <Expander title="📖 レーティング・段位システムの詳細">
      <h4>📐 レーティング計算式</h4>
      <ul>
        <li>
          <strong>1着</strong>: +30 pt / <strong>2着</strong>: −10 pt /{" "}
          <strong>3着</strong>: −17 pt (基本)
        </li>
        <li>
          <strong>卓平均補正</strong>:{" "}
          <code>(他プレイヤー平均レート − 自レート) ÷ 40</code> (上限±5pt)
          <ul>
            <li>
              強い相手に勝つと大きく上がり、弱い相手に負けると大きく下がります
            </li>
            <li>
              3人麻雀では自分を除いた2人の平均を使うので、真のゼロサム性が保たれます
            </li>
          </ul>
        </li>
        <li>
          <strong>調整係数</strong>: 対局数が増えるほど小さくなり、350戦からは
          0.3 で固定
        </li>
        <li>
          初期レート <strong>R1500</strong> から始まります
        </li>
      </ul>
      <h4>🏅 段位表</h4>
      <p className="caption">
        着順ポイント: 1着 <strong>+30</strong> / 2着 <strong>-3</strong> / 3着{" "}
        <strong>-15</strong> (全段位共通)
      </p>
      <table className="stats-table" style={{ width: "100%" }}>
        <thead>
          <tr>
            <th>段位</th>
            <th>到達pt (累積)</th>
          </tr>
        </thead>
        <tbody>
          {DAN_TABLE.map(([dn, th, col]) => (
            <tr key={dn}>
              <td>
                <DanBadge name={dn} color={col} size="small" />
              </td>
              <td style={{ color: col, fontWeight: 700, fontSize: "inherit" }}>
                {th > -9999 ? `${th >= 0 ? "+" : ""}${th}` : "初期"} pt
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </Expander>
  );
}

export async function Ranking({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const v = await loadView();
  if (!v.games.length) return <Alert>データがありません</Alert>;
  const dates = v.games.map((g) => g.date ?? "").filter(Boolean);
  const minDate = dates.reduce((a, b) => (b < a ? b : a)),
    maxDate = dates.reduce((a, b) => (b > a ? b : a));
  const months = memo(v, "calMonths", () =>
    [...new Set(v.games.map((g) => g.at.slice(0, 7)))].sort().reverse(),
  );
  const periods = ["全期間", "カスタム期間", ...months];
  const period = periods.includes(str(q, "period"))
    ? str(q, "period")
    : "全期間";
  const minGames = Math.max(1, Math.trunc(Number(str(q, "min"))) || 100);
  const from = /^\d{4}-\d{2}-\d{2}$/.test(str(q, "from"))
    ? str(q, "from")
    : minDate;
  const to = /^\d{4}-\d{2}-\d{2}$/.test(str(q, "to")) ? str(q, "to") : maxDate;

  const head = (
    <>
      <div className="field-row wide-first">
        <ParamSelect
          label="📅 集計期間"
          name="period"
          value={period}
          options={periods}
          def="全期間"
        />
        <ParamNumber
          label="規定打数"
          name="min"
          value={minGames}
          def={100}
          min={1}
        />
      </div>
      {period === "カスタム期間" && (
        <ParamDateRange
          label="📅 期間を指定"
          from={from}
          to={to}
          min={minDate}
          max={maxDate}
        />
      )}
    </>
  );

  const pick = (g: Game) =>
    period === "全期間"
      ? true
      : period === "カスタム期間"
        ? !!g.date && g.date >= from && g.date <= to
        : g.at.slice(0, 7) === period;
  const pkey = period === "カスタム期間" ? `custom:${from}:${to}` : period;
  const filtered = period === "全期間" ? v.games : v.games.filter(pick);
  if (!filtered.length)
    return (
      <>
        {head}
        <Alert kind="warning">指定された期間のデータはありません</Alert>
      </>
    );
  const stats = memo(v, `rankStats:${pkey}`, () =>
    allPlayerStats(
      recordsByName(
        period === "全期間" ? recordsOf(v) : buildRecords(filtered),
      ),
    ),
  );
  if (!stats.length)
    return (
      <>
        {head}
        <Alert kind="warning">集計できるデータがありません</Alert>
      </>
    );
  const g = stats.filter((r) => r.cat === "guest" && r.games >= minGames);
  const s = stats.filter((r) => r.cat === "staff" && r.games >= minGames);
  if (!g.length && !s.length)
    return (
      <>
        {head}
        <Alert kind="warning">
          打数 {minGames} 回以上のプレイヤーがいません。
        </Alert>
      </>
    );

  const split = (
    col: string,
    asc = false,
    fmt?: (v: number) => string,
    excludeZero = false,
  ) => (
    <Split
      g={g}
      s={s}
      render={(rows) => (
        <RankTable
          rows={rows}
          col={col}
          asc={asc}
          fmt={fmt}
          excludeZero={excludeZero}
        />
      )}
    />
  );
  const f0 = (x: number) => fx(x, 0),
    f3 = (x: number) => fx(x, 3),
    p3 = (x: number) => `${fx(x, 3)}%`;
  const ratingSplit = (p: string, Table: typeof RatingTable) => {
    const { ui, rows } = RatingPeriod({ v, q, p, months });
    const all = rows ?? [];
    const gr = all.filter(
      (r) => !r.name.toLowerCase().endsWith("s") && r.games >= minGames,
    );
    const sr = all.filter(
      (r) => r.name.toLowerCase().endsWith("s") && r.games >= minGames,
    );
    return (
      <>
        {ui}
        <Split g={gr} s={sr} render={(x) => <Table rows={x} />} />
      </>
    );
  };
  const cap = (t: ReactNode) => <p className="caption">{t}</p>;

  const tabs: [string, ReactNode][] = [
    ["🏆 ランキングPT総合", <PtTab key="pt" v={v} minGames={minGames} />],
    ["💴 通算収支", <ProfitTab key="pf" v={v} q={q} />],
    [
      "🏅 レーティング",
      <>
        {cap(
          "勝つほど、そして強い人に勝つほど大きく上がります。1着 +30 / 2着 −10 / 3着 −17 が基本pt。レート差による補正は上限±5pt。",
        )}
        {ratingSplit("r", RatingTable)}
      </>,
    ],
    [
      "🎖️ 段位",
      <>
        {cap("段位が高い順で表示。同段位内は段位ptの多い順です。")}
        {ratingSplit("d", DanTable)}
      </>,
    ],
    ["📊 打数", split("games")],
    ["🥇 平均着順", split("avg_rank", true, f3)],
    [
      "🎯 平均着順(ルール別)",
      <>
        {cap(
          "プレイヤーが打った時のルール(タイプ)別の平均着順。各タイプで規定打数以上のプレイヤーのみ表示。",
        )}
        <Tabs
          labels={["🟦 A客", "🟪 AS", "🟨 B客", "🟩 BS"]}
          panels={["A客", "AS", "B客", "BS"].map((t) => (
            <SubAvg
              key={t}
              g={g}
              s={s}
              avgCol={`avg_rank_${t}`}
              gamesCol={`games_${t}`}
              label={t}
              short={t}
            />
          ))}
        />
      </>,
    ],
    [
      "💺 平均着順(席別)",
      <>
        {cap(
          "プレイヤーがどの席に座ったかで平均着順を集計。各席で10戦以上のプレイヤーのみ表示。",
        )}
        <Tabs
          labels={["🅰️ A席", "🅱️ B席", "🇨 C席"]}
          panels={["A", "B", "C"].map((t) => (
            <SubAvg
              key={t}
              g={g}
              s={s}
              avgCol={`avg_rank_seat_${t}`}
              gamesCol={`games_seat_${t}`}
              label={`${t}席`}
              short={`${t}席`}
            />
          ))}
        />
      </>,
    ],
    ["👑 トップ率", split("top_rate", false, p3)],
    ["🥈 2着率", split("second_rate", false, p3)],
    ["🛡 ラス回避率", split("last_avoid_rate", false, p3)],
    [
      "🔥 最長連勝",
      <>
        {cap("時系列で1着を連続で取った歴代最長回数。")}
        {split("max_win_streak", false, f0, true)}
      </>,
    ],
    [
      "💀 最長連続ラス",
      <>
        {cap(
          "時系列で3着(ラス)を連続で取った歴代最長回数。少ないほど良い指標ですが、多いと目立ちます。",
        )}
        {split("max_last_streak", false, f0, true)}
      </>,
    ],
    [
      "😐 最長連続2着",
      <>
        {cap("時系列で2着を連続で取った歴代最長回数。")}
        {split("max_second_streak", false, f0, true)}
      </>,
    ],
    [
      "🛡️ 最長連続ラス回避",
      <>
        {cap(
          "1着または2着を連続で取った歴代最長回数(=ラスを回避し続けた連続回数)。安定感の指標。",
        )}
        {split("max_last_avoid_streak", false, f0, true)}
      </>,
    ],
    [
      "😑 最長連続トップ無し",
      <>
        {cap(
          "2着または3着を連続で取った歴代最長回数(=1着を取れなかった連続回数)。多いほど「トップ運が無い期間」があったことを表す。",
        )}
        {split("max_no_top_streak", false, f0, true)}
      </>,
    ],
    [
      "🎊 3連勝以上回数",
      <>
        {cap(
          "3連勝以上を達成した回数(1つの連勝ストリークにつき1回カウント)。4連勝・5連勝も1回としてカウント。",
        )}
        {split("three_win_count", false, f0, true)}
      </>,
    ],
    [
      "✨ 4連勝以上回数",
      <>
        {cap(
          "4連勝以上を達成した回数(1つの連勝ストリークにつき1回カウント)。5連勝も1回カウント。",
        )}
        {split("four_win_count", false, f0, true)}
      </>,
    ],
    [
      "⭐ 5連勝以上回数",
      <>
        {cap("5連勝以上を達成した回数(1つの連勝ストリークにつき1回カウント)。")}
        {split("five_win_count", false, f0, true)}
      </>,
    ],
    [
      "🌠 5連勝以上確率",
      <>
        {cap(
          <>
            <strong>5連勝以上を達成した回数 ÷ 打数</strong>
            (50戦以上のプレイヤーのみ表示)。打数あたりどれだけ大型連勝を決めたかの指標。
          </>,
        )}
        <Split
          g={g}
          s={s}
          render={(x) => (
            <ProbTable
              rows={x}
              rate="five_win_rate"
              samples="five_win_samples"
              label="5連勝以上確率"
              empty="打数"
              minSamples={50}
            />
          )}
        />
      </>,
    ],
    [
      "🔁 連勝確率",
      <>
        {cap(
          "トップを取った直後の半荘で再度トップを取った確率(サンプル数10以上のプレイヤーのみ表示)。",
        )}
        <Split
          g={g}
          s={s}
          render={(x) => (
            <ProbTable
              rows={x}
              rate="top_after_top_rate"
              samples="top_after_top_samples"
              label="連勝確率"
              empty="トップ数"
            />
          )}
        />
      </>,
    ],
    [
      "🔄 連続2着率",
      <>
        {cap(
          "2着を取った直後の半荘で再度2着を取った確率(サンプル数10以上のプレイヤーのみ表示)。",
        )}
        <Split
          g={g}
          s={s}
          render={(x) => (
            <ProbTable
              rows={x}
              rate="second_after_second_rate"
              samples="second_after_second_samples"
              label="連続2着率"
              empty="2着数"
            />
          )}
        />
      </>,
    ],
    [
      "☠️ 連続ラス率",
      <>
        {cap(
          "ラス(3着)を取った直後の半荘で再度ラスを取った確率(サンプル数10以上のプレイヤーのみ表示)。多いと「連ラス」しがちなプレイヤー。",
        )}
        <Split
          g={g}
          s={s}
          render={(x) => (
            <ProbTable
              rows={x}
              rate="last_after_last_rate"
              samples="last_after_last_samples"
              label="連続ラス率"
              empty="ラス数"
            />
          )}
        />
      </>,
    ],
    [
      "🌟 ベスト100半荘",
      <>
        {cap(
          <>
            各プレイヤーが<strong>連続100半荘</strong>
            でもっとも良い平均着順を出した期間を抽出。100半荘未満のプレイヤーは非表示です。
          </>,
        )}
        <Split g={g} s={s} render={(x) => <Best100 rows={x} />} />
      </>,
    ],
    [
      "💥 最大飜数",
      <Split
        key="mh"
        g="guest"
        s="staff"
        render={(c) => (
          <MemberTable v={v} cat={c as "guest" | "staff"} col="最大飜数" />
        )}
      />,
    ],
    [
      "🀅 役満回数",
      <Split
        key="ym"
        g="guest"
        s="staff"
        render={(c) => (
          <MemberTable v={v} cat={c as "guest" | "staff"} col="役満回数" />
        )}
      />,
    ],
  ];

  return (
    <>
      {head}
      <Tabs
        labels={tabs.map((t) => t[0])}
        panels={tabs.map((t) => (
          <Fragment key={t[0]}>{t[1]}</Fragment>
        ))}
      />
      <DanSystem />
    </>
  );
}
