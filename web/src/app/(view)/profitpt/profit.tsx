// 収支管理 (Streamlit 版 page_profit_pt と同じ)
import { displayName } from "@/lib/pine/logic";
import { fx, fxSigned } from "@/lib/pine/format";
import {
  competitionRank,
  monthlyRanks,
  PROFIT_RANK_MIN_GAMES,
  profitPerGameStats,
  type ProfitStat,
} from "@/lib/pine/stats";
import { loadView, memo, nameSheetInfo, type ViewData } from "@/lib/pine/view-data";
import { recordsOf } from "@/lib/pine/view-stats";
import { ProfitChart } from "../charts";
import { ParamName, ParamNumber, ParamSelect, Tabs } from "../params";
import { Alert, Expander, FitTable } from "../ui";

export type SP = Record<string, string | string[] | undefined>;
const str = (q: SP, k: string) => (typeof q[k] === "string" ? (q[k] as string) : "");
const num = (q: SP, k: string, def: number, min: number) => {
  const n = Math.trunc(Number(str(q, k)));
  return str(q, k) !== "" && Number.isFinite(n) && n >= min ? n : def;
};
const cmp = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);
const tone = (x: number) => (x > 0 ? "var(--green)" : x < 0 ? "var(--red)" : "var(--text-primary)");
const intSigned = (x: number) => fxSigned(x, 0);

// 打数が少ないと極端な値が出やすい項目。規定打数 (期間) に届いた人の中から1位を選ぶ
const MIN_GAMES_COLS = ["1半荘平均", "平均着順", "トップ率", "ラス回避率", "月あたり最高1半荘平均", "月あたり最低1半荘平均"];

const SORT_OPTS: Record<string, string> = {
  "1半荘平均": "1半荘あたりの収支 (期間の収支合計 ÷ 期間の打数)",
  平均着順: "着順の平均 (小さいほど良い)",
  トップ率: "1着を取った割合",
  ラス回避率: "3着にならなかった割合",
  月あたり最高1半荘平均: "1か月の1半荘平均がいちばん良かった月の値",
  月あたり最低1半荘平均: "1か月の1半荘平均がいちばん悪かった月の値",
  通算収支: "期間の収支の合計",
  月平均: "1か月あたりの収支",
  最高月: "いちばん勝った月の収支",
  プラス月率: "収支がプラスだった月の割合",
  打数: "期間の対局数",
};

/** 項目 → 並べる値 (無ければ null) */
const VAL: Record<string, (r: ProfitStat) => number | null> = {
  "1半荘平均": (r) => r.perGame,
  平均着順: (r) => r.avgRank,
  トップ率: (r) => r.topRate,
  ラス回避率: (r) => r.lastAvoid,
  月あたり最高1半荘平均: (r) => r.bestPG,
  月あたり最低1半荘平均: (r) => r.worstPG,
  通算収支: (r) => r.total,
  月平均: (r) => r.avg,
  最高月: (r) => r.bestMonth,
  最低月: (r) => r.worstMonth,
  プラス月率: (r) => r.plusRate,
  打数: (r) => r.games,
  月数: (r) => r.months,
};

const f1 = (x: number | null) => (x === null ? "—" : fxSigned(x, 1));
const fi = (x: number | null) => (x === null ? "—" : intSigned(x));
const pc = (x: number | null, d = 2) => (x === null ? "—" : `${fx(x * 100, d)}%`);
const withYm = (x: number | null, ym: string | null) => (x === null ? "—" : `${fxSigned(x, 1)} (${ym})`);
const TEXT: Record<string, (r: ProfitStat) => string> = {
  "1半荘平均": (r) => f1(r.perGame),
  平均着順: (r) => (r.avgRank === null ? "—" : fx(r.avgRank, 3)),
  トップ率: (r) => pc(r.topRate),
  ラス回避率: (r) => pc(r.lastAvoid),
  月あたり最高1半荘平均: (r) => withYm(r.bestPG, r.bestPGym),
  月あたり最低1半荘平均: (r) => withYm(r.worstPG, r.worstPGym),
  通算収支: (r) => fi(r.total),
  月平均: (r) => fi(r.avg),
  最高月: (r) => fi(r.bestMonth),
  最低月: (r) => fi(r.worstMonth),
  プラス月率: (r) => pc(r.plusRate, 0),
  打数: (r) => String(r.games),
  月数: (r) => String(r.months),
};

export async function Profit({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const v = await loadView();
  return (
    <>
      <Tabs
        labels={["📋 一覧", "🏆 収支ランキング"]}
        panels={[
          <div key="l" className="stats-stack">
            <List v={v} q={q} />
          </div>,
          <div key="r" className="stats-stack">
            <Ranking v={v} q={q} />
          </div>,
        ]}
      />
      <Expander title="ℹ️ データの設定について">
        <p>
          収支データは <strong><code>player_profits</code></strong> 表に保存されます。
        </p>
        <p>
          <strong>列構成</strong>: <code>名前 / 年月 / 収支pt / 備考</code>
        </p>
        <FitTable
          rows={[
            { 名前: "加藤", 年月: "2026-01", 収支pt: "10000", 備考: "" },
            { 名前: "加藤", 年月: "2026-02", 収支pt: "-2700", 備考: "" },
          ]}
        />
        <ul>
          <li>
            <strong>年月</strong> は <code>2026-01</code> 形式で保存されます
          </li>
          <li>
            <strong>収支pt</strong> はプラス/マイナスの整数
          </li>
          <li>表に直接書き込んでも、アプリ側に反映されます</li>
        </ul>
      </Expander>
    </>
  );
}

function List({ v, q }: { v: ViewData; q: SP }) {
  const rows = v.profits;
  if (!rows.length)
    return <Alert kind="info">収支データがまだありません。データベースの player_profits 表に登録してください。</Alert>;
  const names = [...new Set(rows.map((r) => r.name))].sort(cmp);
  const yms = [...new Set(rows.map((r) => r.ym))].sort(cmp).reverse();
  const ns = nameSheetInfo(v);
  const fName = names.includes(str(q, "pn")) ? str(q, "pn") : "";
  const fYm = yms.includes(str(q, "pym")) ? str(q, "pym") : "すべて";
  const d = rows.filter((r) => (!fName || r.name === fName) && (fYm === "すべて" || r.ym === fYm));
  const form = (
    <div className="cols2">
      <ParamName
        label="名前で絞る"
        name="pn"
        value={fName}
        info={{ names, types: {}, recent: ns.recent, month: ns.month }}
        placeholder="すべて"
        clearLabel="すべて表示"
        byType={false}
      />
      <ParamSelect label="年月で絞る" name="pym" value={fYm} options={["すべて", ...yms]} def="すべて" />
    </div>
  );
  if (!d.length)
    return (
      <>
        {form}
        <Alert kind="warning">条件に合うデータがありません</Alert>
      </>
    );
  const total = d.reduce((a, r) => a + r.pt, 0);
  const plus = d.filter((r) => r.pt > 0).length;
  const minus = d.filter((r) => r.pt < 0).length;
  const show = [...d].sort((a, b) => cmp(b.ym, a.ym) || cmp(a.name, b.name));
  const dg = [...d].sort((a, b) => cmp(a.ym, b.ym));
  const cum: number[] = [];
  for (const r of dg) cum.push((cum.length ? cum[cum.length - 1] : 0) + r.pt);
  return (
    <>
      {form}
      <div style={{ margin: "0.5rem 0 0.8rem" }}>
        <span className="rankpt-pt">
          合計 <strong style={{ color: tone(total) }}>{intSigned(total)}</strong> pt
        </span>{" "}
        <span className="rankpt-pt">
          件数 <strong>{d.length}</strong>
        </span>{" "}
        <span className="rankpt-pt">
          プラス <strong style={{ color: "var(--green)" }}>{plus}</strong> / マイナス{" "}
          <strong style={{ color: "var(--red)" }}>{minus}</strong>
        </span>
      </div>
      <FitTable rows={show.map((r) => ({ 名前: r.name, 年月: r.ym, 収支pt: intSigned(r.pt), 備考: r.memo }))} />
      {fName && d.length >= 2 && (
        <>
          <h4>📈 月別収支の推移</h4>
          <ProfitChart
            items={dg.map((r, i) => ({ label: r.ym, value: r.pt, title: `${r.ym}: ${r.pt} (累計 ${cum[i]})` }))}
            cum={cum}
          />
          <p className="caption">🟩 プラスの月 / 🟥 マイナスの月 / 🟤 累計の推移</p>
        </>
      )}
    </>
  );
}

function Ranking({ v, q }: { v: ViewData; q: SP }) {
  if (!v.profits.length) return <Alert kind="info">収支データがまだありません。</Alert>;
  const yms = [...new Set(v.profits.map((r) => r.ym))].sort(cmp);
  const from = yms.includes(str(q, "rfrom")) ? str(q, "rfrom") : yms[0];
  const to = yms.includes(str(q, "rto")) ? str(q, "rto") : yms[yms.length - 1];
  const sortKey = str(q, "rsort") in SORT_OPTS ? str(q, "rsort") : "1半荘平均";
  const minGames = num(q, "rmin", PROFIT_RANK_MIN_GAMES, 0);
  const minMonth = num(q, "rmm", 10, 1);
  const head = (
    <>
      <p className="caption">
        登録済みの収支を集計したランキングです。「1半荘平均」は、同じ月の対局データから打数を数えて「収支pt ÷
        打数」で出しています（月は朝9時切り替えの営業日で数えます）。
      </p>
      <div className="cols2">
        <ParamSelect label="開始月" name="rfrom" value={from} options={yms} def={yms[0]} />
        <ParamSelect label="終了月" name="rto" value={to} options={yms} def={yms[yms.length - 1]} />
      </div>
    </>
  );
  const d = v.profits.filter((r) => r.ym >= from && r.ym <= to);
  if (!d.length)
    return (
      <>
        {head}
        <Alert kind="warning">該当期間のデータがありません</Alert>
      </>
    );
  const mr = memo(v, "monthlyRanks", () => monthlyRanks(recordsOf(v)));
  const agg = profitPerGameStats(d, mr, minMonth);
  const val = VAL[sortKey];
  let show = agg;
  if (["1半荘平均", "平均着順", "トップ率", "ラス回避率"].includes(sortKey))
    show = show.filter((r) => val(r) !== null && r.games >= minGames);
  else if (sortKey.startsWith("月あたり")) {
    show = show.filter((r) => val(r) !== null);
    if (minGames > 0) show = show.filter((r) => r.games >= minGames);
  }
  const asc = sortKey === "平均着順"; // 平均着順だけは小さいほど良い
  const ranked = competitionRank(show, (r) => val(r)!, asc);
  // 並び替えに使った項目を名前のすぐ右に出す
  const cols = [sortKey, ...Object.keys(TEXT).filter((c) => c !== sortKey)];
  // 各項目でいちばん良い人 (表に出ている人の中で。同じ値なら全員)。打数・月数は成績ではないので付けない
  const best: Record<string, number | null> = {};
  for (const c of cols) {
    if (c === "打数" || c === "月数") continue;
    const vals = ranked
      .filter((r) => !MIN_GAMES_COLS.includes(c) || r.games >= minGames)
      .map((r) => VAL[c](r))
      .filter((x): x is number => x !== null);
    best[c] = vals.length ? (c === "平均着順" ? Math.min(...vals) : Math.max(...vals)) : null;
  }
  const isBest = (c: string, r: ProfitStat) =>
    best[c] !== undefined &&
    best[c] !== null &&
    VAL[c](r) === best[c] &&
    (!MIN_GAMES_COLS.includes(c) || r.games >= minGames);
  const noGames = agg.filter((r) => r.games === 0);
  const grand = d.reduce((a, r) => a + r.pt, 0);
  return (
    <>
      {head}
      <div className="cols-2-1-1">
        <ParamSelect label="並び替え" name="rsort" value={sortKey} options={Object.keys(SORT_OPTS)} def="1半荘平均" />
        <ParamNumber label="規定打数 (期間)" name="rmin" value={minGames} def={PROFIT_RANK_MIN_GAMES} min={0} />
        <ParamNumber label="月の規定打数" name="rmm" value={minMonth} def={10} min={1} />
      </div>
      <p className="caption">
        💡 {sortKey}: {SORT_OPTS[sortKey]}
      </p>
      {!ranked.length ? (
        <Alert kind="warning">条件に合う人がいません。規定打数を下げてみてください。</Alert>
      ) : (
        <>
          <div className="profit-rank" tabIndex={0} role="region" aria-label="収支ランキングの表">
            <table>
              <thead>
                <tr>
                  {["順位", "名前", ...cols].map((c) => (
                    <th key={c}>{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {ranked.map((r) => (
                  <tr key={r.name}>
                    <td>{r.順位}</td>
                    <th scope="row">{displayName(r.name)}</th>
                    {cols.map((c) =>
                      isBest(c, r) ? (
                        <td key={c} className="best">
                          <span aria-label="1位">👑</span> {TEXT[c](r)}
                        </td>
                      ) : (
                        <td key={c}>{TEXT[c](r)}</td>
                      ),
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="caption">
            👑 <strong>金色</strong>
            は、表に出ている人の中で、その項目の成績がいちばん良い人です（1半荘あたり・着順の項目は {minGames}
            打数以上の人から選びます）。表は横にスクロールできます。
          </p>
          <p className="caption">
            <strong>{sortKey}</strong> の{asc ? "小さい順" : "大きい順"}
            。収支の単位は pt。平均着順・トップ率・ラス回避率は、収支が登録されている月の対局だけで計算しています。月あたり最高・最低は{" "}
            {minMonth}打数以上の月だけで比べ、( ) はその月です。
          </p>
        </>
      )}
      {noGames.length > 0 && (
        <p className="caption">
          ⚠️ 収支は登録されているが、この期間の対局データが無い人が <strong>{noGames.length}人</strong> います (
          {noGames
            .slice(0, 5)
            .map((r) => displayName(r.name))
            .join("、")}
          {noGames.length > 5 ? " ほか" : ""})。1半荘平均は出せません。
        </p>
      )}
      <hr className="divider" />
      <div style={{ margin: "0.3rem 0" }}>
        <span className="rankpt-pt">
          📅 期間{" "}
          <strong>
            {from} 〜 {to}
          </strong>
        </span>{" "}
        <span className="rankpt-pt">
          👥 対象 <strong>{agg.length}</strong>人
        </span>{" "}
        <span className="rankpt-pt">
          合計 <strong style={{ color: grand > 0 ? "var(--green)" : "var(--red)" }}>{intSigned(grand)}</strong> pt
        </span>
      </div>
    </>
  );
}
