// 2人・3人の対戦データ (Streamlit 版 _page_history_versus_2 / _3 と同じ)
import { fx } from "@/lib/pine/format";
import { displayName, type Game, SEATS } from "@/lib/pine/logic";
import { allNames, nameSheetInfo, type ViewData } from "@/lib/pine/view-data";
import { type NameInfo, ParamName } from "../params";
import { Alert, FitTable, SectionTitle } from "../ui";
import { orderedGames, type SP, str } from "./common";

const MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };
const pctx = (a: number, b: number, d: number) => `${fx((a / b) * 100, d)}%`;

function nameInfo(v: ViewData): NameInfo {
  const ns = nameSheetInfo(v);
  return {
    names: allNames(v),
    types: ns.types,
    recent: ns.recent,
    month: ns.month,
  };
}

/** 違う人を1人ずつ選ぶ欄を横に並べる (ほかの欄で選んだ人は一覧に出さない) */
function Pickers({
  v,
  params,
  picked,
}: {
  v: ViewData;
  params: string[];
  picked: string[];
}) {
  const info = nameInfo(v);
  return (
    <div className={params.length === 2 ? "cols2" : "cols3"}>
      {params.map((p, i) => (
        <ParamName
          key={p}
          label={`👤 プレイヤー${i + 1}`}
          name={p}
          value={picked[i]}
          info={info}
          exclude={picked.filter((_, j) => j !== i && picked[j])}
        />
      ))}
    </div>
  );
}

/** 同卓した試合一覧 (新しい順。日時は2行、各席は「着順の印 + 名前」) */
function GameList({ games }: { games: Game[] }) {
  const d = [...games].sort((a, b) => (a.at > b.at ? -1 : a.at < b.at ? 1 : 0));
  const hasNote = d.some((g) => g.note.trim() !== "");
  return (
    <FitTable
      height={400}
      rows={d.map((g) => {
        const r: Record<string, string> = {
          日時: `${g.at.slice(2, 4)}/${g.at.slice(5, 7)}/${g.at.slice(8, 10)} ${g.at.slice(11, 16)}`,
          卓: String(g.table),
        };
        for (const s of SEATS)
          r[`${s}席`] =
            `${MEDAL[g.seats[s].rank] ?? ""}${displayName(g.seats[s].name)}`;
        if (hasNote) r["備考"] = g.note.trim();
        return r;
      })}
    />
  );
}

// 着順の分布の表は列が多いので、スマホではみ出さないよう2つに分けて出す (先頭のプレイヤー列は両方に付く)
const STAT_SPLIT = [["打数", "平均着順", "トップ率", "ラス回避率"], ["1着", "2着", "3着"]];

function statRow(name: string, rs: number[], d1: number) {
  const c = rs.length;
  const n = (k: number) => rs.filter((r) => r === k).length;
  return {
    プレイヤー: name,
    打数: c,
    平均着順: fx(rs.reduce((a, b) => a + b, 0) / c, 3),
    "1着": `${n(1)} (${pctx(n(1), c, d1)})`,
    "2着": `${n(2)} (${pctx(n(2), c, d1)})`,
    "3着": `${n(3)} (${pctx(n(3), c, d1)})`,
    トップ率: pctx(n(1), c, 2),
    ラス回避率: pctx(c - n(3), c, 2),
  };
}

function QuickStat({
  items,
}: {
  items: {
    cls?: string;
    label: string;
    value: React.ReactNode;
    small?: boolean;
  }[];
}) {
  return (
    <div className="quick-stat-bar">
      {items.map((x) => (
        <div key={x.label} className={`quick-stat-item ${x.cls ?? ""}`}>
          <div className="qs-label">{x.label}</div>
          <div
            className="qs-value"
            style={x.small ? { fontSize: "1.2rem" } : undefined}
          >
            {x.value}
          </div>
        </div>
      ))}
    </div>
  );
}
const unit = (t: string) => (
  <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}> {t}</span>
);

export function Versus2({
  v,
  q,
  prefix = "",
}: {
  v: ViewData;
  q: SP;
  prefix?: string;
}) {
  const params = [`${prefix}p1`, `${prefix}p2`];
  const [p1, p2] = params.map((k) => str(q, k));
  const head = (
    <>
      <SectionTitle icon="👥">2人を選択</SectionTitle>
      <p className="caption">選択した2人が同卓した試合のデータを表示します</p>
      <Pickers v={v} params={params} picked={[p1, p2]} />
    </>
  );
  if (!p1 || !p2)
    return (
      <>
        {head}
        <Alert>☝️ 2人を選択してください</Alert>
      </>
    );
  const vs = orderedGames(v).filter((g) => {
    const ns = SEATS.map((s) => g.seats[s].name);
    return ns.includes(p1) && ns.includes(p2);
  });
  if (!vs.length)
    return (
      <>
        {head}
        <Alert kind="warning">
          「{displayName(p1)}」と「{displayName(p2)}」が同卓した試合はありません
        </Alert>
      </>
    );
  const r1s: number[] = [];
  const r2s: number[] = [];
  let w1 = 0;
  let w2 = 0;
  for (const g of vs) {
    const a = SEATS.find((s) => g.seats[s].name === p1);
    const b = SEATS.find((s) => g.seats[s].name === p2);
    const r1 = a ? g.seats[a].rank : 0;
    const r2 = b ? g.seats[b].rank : 0;
    if (r1 > 0 && r2 > 0) {
      r1s.push(r1);
      r2s.push(r2);
      if (r1 < r2) w1++;
      else if (r1 > r2) w2++;
    }
  }
  const total = r1s.length;
  if (!total)
    return (
      <>
        {head}
        <Alert kind="warning">有効なデータがありません</Alert>
      </>
    );
  const mx = [0, 1, 2].map(() => [0, 0, 0]);
  r1s.forEach((a, i) => {
    const b = r2s[i];
    if (a >= 1 && a <= 3 && b >= 1 && b <= 3) mx[a - 1][b - 1]++;
  });
  const n1 = displayName(p1),
    n2 = displayName(p2);
  return (
    <>
      {head}
      <QuickStat
        items={[
          {
            cls: "blue",
            label: "同卓回数",
            value: (
              <>
                {total}
                {unit("回")}
              </>
            ),
          },
          {
            cls: "green",
            label: `${n1} 直接対決 勝`,
            value: (
              <>
                {w1}
                {unit("回")}
              </>
            ),
          },
          {
            cls: "red",
            label: `${n2} 直接対決 勝`,
            value: (
              <>
                {w2}
                {unit("回")}
              </>
            ),
          },
          { label: `${n1} 勝率`, value: pctx(w1, total, 1), small: true },
        ]}
      />
      <SectionTitle icon="📊">着順の分布</SectionTitle>
      <FitTable rows={[statRow(p1, r1s, 1), statRow(p2, r2s, 1)]} split={STAT_SPLIT} />
      <SectionTitle icon="⚔️">直接対決の内訳</SectionTitle>
      <p className="caption">
        {n1} の着順 × {n2} の着順 (同卓した全試合)
      </p>
      <div
        className="fit-wrap"
        style={{ display: "flex", justifyContent: "center" }}
      >
        <table
          className="stats-table"
          style={{ width: "auto", margin: "0 auto" }}
        >
          <thead>
            <tr>
              <th rowSpan={2} style={{ background: "var(--bg-card2)" }} />
              <th
                colSpan={3}
                style={{
                  background: "var(--accent-soft)",
                  color: "var(--accent)",
                }}
              >
                {n2} 着順
              </th>
            </tr>
            <tr>
              <th>1着</th>
              <th>2着</th>
              <th>3着</th>
            </tr>
          </thead>
          <tbody>
            {[0, 1, 2].map((i) => (
              <tr key={i}>
                <th
                  style={{
                    background: "var(--accent-soft)",
                    color: "var(--accent)",
                  }}
                >
                  {n1}
                  <br />
                  {i + 1}着
                </th>
                {[0, 1, 2].map((j) => (
                  <td
                    key={j}
                    style={
                      i === j
                        ? {
                            background: "rgba(20,40,30,0.02)",
                            color: "var(--text-muted)",
                          }
                        : i < j
                          ? {
                              background: "var(--green-soft)",
                              color: "var(--green)",
                            }
                          : {
                              background: "var(--red-soft)",
                              color: "var(--red)",
                            }
                    }
                  >
                    {mx[i][j]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="caption">
        🟢 緑のセル: {n1} が {n2} より上位 ／ 🔴 赤のセル: {n2} が {n1} より上位
      </p>
      <hr />
      <SectionTitle icon="📋">同卓した試合一覧</SectionTitle>
      <GameList games={vs} />
    </>
  );
}

function permutations<T>(a: T[]): T[][] {
  if (a.length <= 1) return [a];
  return a.flatMap((x, i) =>
    permutations([...a.slice(0, i), ...a.slice(i + 1)]).map((p) => [x, ...p]),
  );
}

export function Versus3({
  v,
  q,
  prefix = "",
}: {
  v: ViewData;
  q: SP;
  prefix?: string;
}) {
  const params = [`${prefix}p1`, `${prefix}p2`, `${prefix}p3`];
  const ps = params.map((k) => str(q, k));
  const head = (
    <>
      <SectionTitle icon="👥">3人を選択</SectionTitle>
      <p className="caption">
        選択した3人が同卓(=この3人が席を埋めた)試合のデータを表示します
      </p>
      <Pickers v={v} params={params} picked={ps} />
    </>
  );
  if (!ps.every(Boolean))
    return (
      <>
        {head}
        <Alert>☝️ 3人を選択してください</Alert>
      </>
    );
  const target = new Set(ps);
  const vs = orderedGames(v).filter((g) => {
    const ns = new Set(SEATS.map((s) => g.seats[s].name));
    return ns.size === target.size && [...ns].every((n) => target.has(n));
  });
  if (!vs.length)
    return (
      <>
        {head}
        <Alert kind="warning">
          「{displayName(ps[0])}」「{displayName(ps[1])}」「{displayName(ps[2])}
          」の3人だけで同卓した試合はありません
        </Alert>
      </>
    );
  const ranks = new Map(ps.map((p) => [p, [] as number[]]));
  const wins = new Map(ps.map((p) => [p, 0]));
  const lasts = new Map(ps.map((p) => [p, 0]));
  const pat = new Map(permutations(ps).map((p) => [p.join("\u0000"), 0]));
  for (const g of vs) {
    const byRank: Record<number, string> = {};
    for (const s of SEATS) {
      const { name, rank } = g.seats[s];
      if (!ranks.has(name) || rank < 1 || rank > 3) continue;
      ranks.get(name)!.push(rank);
      if (rank === 1) wins.set(name, wins.get(name)! + 1);
      if (rank === 3) lasts.set(name, lasts.get(name)! + 1);
      byRank[rank] = name;
    }
    if (byRank[1] && byRank[2] && byRank[3]) {
      const k = [byRank[1], byRank[2], byRank[3]].join("\u0000");
      if (pat.has(k)) pat.set(k, pat.get(k)! + 1);
    }
  }
  const total = vs.length;
  const maxOf = (m: Map<string, number>) =>
    ps.reduce((a, p) => (m.get(p)! > m.get(a)! ? p : a), ps[0]);
  const topP = maxOf(wins),
    lastP = maxOf(lasts);
  const patRows = [...pat]
    .sort((a, b) => b[1] - a[1])
    .map(([k, c]) => {
      const [a, b, cc] = k.split("\u0000");
      return {
        "🥇 1着": displayName(a),
        "🥈 2着": displayName(b),
        "🥉 3着": displayName(cc),
        回数: c,
        割合: pctx(c, total, 1),
      };
    });
  return (
    <>
      {head}
      <QuickStat
        items={[
          {
            cls: "blue",
            label: "同卓回数",
            value: (
              <>
                {total}
                {unit("回")}
              </>
            ),
          },
          {
            cls: "green",
            label: "最多トップ",
            value: (
              <span style={{ fontSize: "1rem" }}>
                {displayName(topP)}
                <br />
                <span
                  style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}
                >
                  {wins.get(topP)}回
                </span>
              </span>
            ),
          },
          {
            cls: "red",
            label: "最多ラス",
            value: (
              <span style={{ fontSize: "1rem" }}>
                {displayName(lastP)}
                <br />
                <span
                  style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}
                >
                  {lasts.get(lastP)}回
                </span>
              </span>
            ),
          },
        ]}
      />
      <SectionTitle icon="📊">3人の成績</SectionTitle>
      <FitTable
        rows={ps
          .filter((p) => ranks.get(p)!.length)
          .map((p) => statRow(p, ranks.get(p)!, 1))}
        split={STAT_SPLIT}
      />
      <SectionTitle icon="🎯">着順パターン</SectionTitle>
      <p className="caption">3人のうち誰が何着だったかの集計 (全{total}試合)</p>
      <FitTable rows={patRows} />
      <hr />
      <SectionTitle icon="📋">同卓した試合一覧</SectionTitle>
      <GameList games={vs} />
    </>
  );
}
