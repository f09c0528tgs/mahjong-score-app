// 個人成績の中身 (Streamlit 版 page_personal と同じ並び・同じ計算)
import { type Game, displayName, SEATS, type Seat } from "@/lib/pine/logic";
import {
  afterRate,
  allPlayerStats,
  currentStreak,
  DAN_TABLE,
  maxStreak,
  monthlyRanks,
  PROFIT_RANK_MIN_GAMES,
  profitMonthsWithGames,
  profitPerGameStats,
  ratingInfo,
  type HistEntry,
  type RatingInfo,
  recordsByName,
  top5Items,
} from "@/lib/pine/stats";
import {
  allNames,
  loadView,
  memo,
  nameSheetInfo,
  typesFor,
  type ViewData,
} from "@/lib/pine/view-data";
import { ratingsOf, recordsOf } from "@/lib/pine/view-stats";
import { BarChart, ProfitChart, TrendChart } from "../charts";
import {
  Alert,
  DanBadge,
  Expander,
  FitTable,
  plusMinusColor,
  RankTile,
  type Row,
  SectionTitle,
  signed,
} from "../ui";
import { Filters, PlayerPicker, RecordForm, Tabs } from "./controls";
import { fx } from "@/lib/pine/format";

const WD = ["月", "火", "水", "木", "金", "土", "日"];
const MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };
const pyWeekday = (date: string) =>
  (new Date(date + "T00:00:00Z").getUTCDay() + 6) % 7;
const cnt = (a: number[], r: number) => a.filter((x) => x === r).length;
const avg = (a: number[]) => a.reduce((x, y) => x + y, 0) / a.length;
const p = (a: number, b: number, d = 2) => `${fx((a / b) * 100, d)}%`;

function statsOf(v: ViewData) {
  return memo(v, "top5stats", () =>
    allPlayerStats(recordsByName(recordsOf(v)), ratingsOf(v).ratings),
  );
}

// ===== レート・段位カード (render_rating_card) =====
function RatingCard({ r }: { r: RatingInfo }) {
  const cur = DAN_TABLE[r.danIdx][1];
  const show = r.next > 0 && r.next > cur;
  const progress = show
    ? Math.max(0, Math.min(100, ((r.danPt - cur) / (r.next - cur)) * 100))
    : 100;
  const remaining = show ? Math.max(0, r.next - r.danPt) : 0;
  const c = r.danColor;
  return (
    <div
      style={{
        background: `linear-gradient(135deg, var(--bg-card) 0%, ${c}15 100%)`,
        border: `1px solid ${c}`,
        borderRadius: "var(--radius)",
        padding: "1rem 1.3rem",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "1rem",
          flexWrap: "wrap",
          marginBottom: "0.7rem",
        }}
      >
        <div>
          <DanBadge name={r.danName} color={c} size="large" />
        </div>
        <div style={{ flex: 1 }}>
          <div
            style={{
              fontSize: "0.7rem",
              color: "var(--text-muted)",
              letterSpacing: "0.08em",
              fontWeight: 600,
            }}
          >
            レート
          </div>
          <div
            style={{
              fontSize: "1.8rem",
              fontWeight: 900,
              color: c,
              lineHeight: 1,
            }}
          >
            R{fx(r.rate, 1)}
          </div>
        </div>
        <div
          style={{
            textAlign: "right",
            color: "var(--text-muted)",
            fontSize: "0.85rem",
          }}
        >
          対局数
          <br />
          <span
            style={{
              fontSize: "1.1rem",
              color: "var(--text-primary)",
              fontWeight: 700,
            }}
          >
            {r.games}
          </span>{" "}
          戦
        </div>
      </div>
      <div
        style={{
          background: "rgba(20,40,30,0.04)",
          borderRadius: 6,
          height: 8,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${progress}%`,
            height: "100%",
            background: `linear-gradient(90deg, ${c} 0%, ${c}aa 100%)`,
          }}
        />
      </div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          marginTop: 5,
          fontSize: "0.75rem",
          color: "var(--text-muted)",
        }}
      >
        <span>
          累積pt: {fx(r.danPt, 0)}
          {show ? ` / ${r.next}` : ""}
        </span>
        <span>
          {show ? `昇段まで ${Math.trunc(remaining)} pt` : "最上位段位"}
        </span>
      </div>
    </div>
  );
}

// ===== 直近10戦のレーティング変動 (render_recent_rating_history) =====
function RatingHistory({
  name,
  hist,
}: {
  name: string;
  hist: HistEntry[] | undefined;
}) {
  if (!hist?.length)
    return <Alert>「{displayName(name)}」の対局履歴がありません</Alert>;
  const h = hist.slice(-10).reverse();
  const n = h.length;
  const total = h.reduce((a, x) => a + x.delta, 0);
  const plus = h.filter((x) => x.delta > 0).length,
    minus = h.filter((x) => x.delta < 0).length;
  const box = { borderLeft: "1px solid var(--border)", paddingLeft: "1.2rem" };
  const lab = { fontSize: "0.7rem", color: "var(--text-muted)" };
  return (
    <>
      <div
        style={{
          background: "var(--bg-card)",
          border: "1px solid var(--border)",
          borderRadius: "var(--radius)",
          padding: "0.9rem 1.2rem",
          display: "flex",
          gap: "1.5rem",
          flexWrap: "wrap",
          alignItems: "center",
        }}
      >
        <div>
          <div style={{ ...lab, letterSpacing: "0.05em" }}>直近{n}戦の変動</div>
          <div
            style={{
              fontSize: "1.6rem",
              fontWeight: 900,
              color: plusMinusColor(total),
              lineHeight: 1.1,
            }}
          >
            {total > 0 ? "+" : ""}
            {fx(total, 1)}
          </div>
        </div>
        <div style={box}>
          <div style={lab}>平均変動</div>
          <div style={{ fontSize: "1.1rem", fontWeight: 700 }}>
            {total / n > 0 ? "+" : ""}
            {fx(total / n, 2)}pt/戦
          </div>
        </div>
        <div style={box}>
          <div style={lab}>平均着順</div>
          <div style={{ fontSize: "1.1rem", fontWeight: 700 }}>
            {fx(avg(h.map((x) => x.rank)), 2)}
          </div>
        </div>
        <div style={box}>
          <div style={lab}>プラス / マイナス</div>
          <div style={{ fontSize: "1rem", fontWeight: 700 }}>
            <span style={{ color: "var(--green)" }}>{plus}戦</span>
            <span style={{ color: "var(--text-muted)" }}> / </span>
            <span style={{ color: "var(--red)" }}>{minus}戦</span>
          </div>
        </div>
        <div style={box}>
          <div style={lab}>トップ数</div>
          <div
            style={{
              fontSize: "1.1rem",
              fontWeight: 700,
              color: "var(--accent)",
            }}
          >
            {h.filter((x) => x.rank === 1).length}回
          </div>
        </div>
      </div>
      <div className="rk-caption">直近{n}回の着順（右が新しい）</div>
      <div className="rk-row">
        {[...h].reverse().map((x, i) => (
          <RankTile key={i} rank={x.rank} />
        ))}
      </div>
      <table
        className="stats-table"
        style={{ width: "100%", fontSize: "0.85rem" }}
      >
        <thead>
          <tr>
            <th>回・着順</th>
            <th style={{ textAlign: "left" }}>対戦相手 (レート)</th>
            <th>変動</th>
            <th>段位</th>
          </tr>
        </thead>
        <tbody>
          {h.map((x, i) => {
            const bg =
              x.delta > 0
                ? "rgba(47,122,82,0.05)"
                : x.delta < 0
                  ? "rgba(178,59,59,0.05)"
                  : "transparent";
            const td = {
              background: bg,
              padding: "6px 4px",
              fontSize: "inherit",
            };
            const dan = DAN_TABLE[x.endDan];
            return (
              <tr key={x.id}>
                <td style={td}>
                  <div
                    style={{
                      color: "var(--text-muted)",
                      fontSize: "0.72rem",
                      lineHeight: 1.3,
                      fontWeight: 400,
                    }}
                  >
                    #{i + 1}
                    <br />
                    {x.at.slice(5, 7)}/{x.at.slice(8, 10)}
                    <br />
                    {x.at.slice(11, 16)}
                  </div>
                  <RankTile rank={x.rank} />
                </td>
                <td style={{ ...td, textAlign: "left", padding: 6 }}>
                  {x.opps.map((o) => (
                    <span key={o.name} style={{ display: "block" }}>
                      <RankTile rank={o.rank} small />{" "}
                      <span style={{ fontWeight: 600 }}>
                        {displayName(o.name)}
                      </span>{" "}
                      <span
                        style={{
                          color: "var(--text-muted)",
                          fontSize: "0.8rem",
                          fontWeight: 400,
                        }}
                      >
                        (R{fx(o.rate, 0)})
                      </span>
                    </span>
                  ))}
                </td>
                <td style={td}>
                  <div
                    style={{
                      fontWeight: 900,
                      color: plusMinusColor(x.delta),
                      fontSize: "1rem",
                    }}
                  >
                    {x.delta > 0 ? "+" : ""}
                    {fx(x.delta, 1)}
                  </div>
                  <div
                    style={{
                      color: "var(--text-muted)",
                      fontSize: "0.72rem",
                      whiteSpace: "nowrap",
                      fontWeight: 400,
                    }}
                  >
                    R{fx(x.start, 0)}→
                    <strong style={{ color: "var(--text-primary)" }}>
                      R{fx(x.end, 0)}
                    </strong>
                  </div>
                </td>
                <td style={td}>
                  {x.endDan > x.startDan
                    ? "⬆"
                    : x.endDan < x.startDan
                      ? "⬇"
                      : ""}
                  <span
                    style={{
                      color: dan[2],
                      fontWeight: 700,
                      fontSize: "0.85rem",
                    }}
                  >
                    {dan[0]}
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </>
  );
}

// ===== TOP5 =====
function Top5({ v, name }: { v: ViewData; name: string }) {
  const res = top5Items(statsOf(v), name, 5, 30);
  if (!res || !res.items.length)
    return (
      <Alert>
        「{displayName(name)}
        」さんがTOP5にランクインしている項目はありません(規定打数30戦以上)
      </Alert>
    );
  const items = [...res.items].sort(
    (a, b) =>
      a.pos - b.pos || (a.label < b.label ? -1 : a.label > b.label ? 1 : 0),
  );
  const counts = [1, 2, 3].map(
    (r) => res.items.filter((x) => x.pos === r).length,
  );
  return (
    <>
      <p className="caption">
        「{displayName(name)}」さんが
        <strong>{res.cat === "staff" ? "スタッフ" : "お客さん"}</strong>
        部門で上位5位以内にランクインしている項目です (規定打数30戦以上)
      </p>
      <table className="stats-table" style={{ width: "100%" }}>
        <thead>
          <tr>
            <th style={{ width: 60 }}>順位</th>
            <th style={{ textAlign: "left" }}>ランキング項目</th>
            <th>記録</th>
            <th style={{ width: 110 }}>エントリ数</th>
          </tr>
        </thead>
        <tbody>
          {items.map((it) => {
            const c =
              it.pos === 1
                ? "var(--accent)"
                : it.pos === 2
                  ? "var(--text-primary)"
                  : it.pos === 3
                    ? "var(--red)"
                    : "var(--text-muted)";
            const bg = it.pos === 1 ? "rgba(31,77,58,0.08)" : undefined;
            return (
              <tr key={it.label}>
                <td
                  style={{
                    background: bg,
                    fontWeight: 900,
                    color: c,
                    fontSize: "1.1rem",
                  }}
                >
                  {MEDAL[it.pos] ?? ""} {it.pos}位
                </td>
                <td
                  style={{
                    background: bg,
                    textAlign: "left",
                    fontWeight: 600,
                    fontSize: "inherit",
                  }}
                >
                  {it.label}
                </td>
                <td
                  style={{
                    background: bg,
                    fontWeight: 700,
                    color: c,
                    fontSize: "inherit",
                  }}
                >
                  {it.value}
                </td>
                <td
                  style={{
                    background: bg,
                    color: "var(--text-muted)",
                    fontSize: "0.85rem",
                  }}
                >
                  {it.pos} / {it.total}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {counts.some((c) => c > 0) && (
        <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>
          合計 {res.items.length} 項目でTOP5入り — 内訳:{" "}
          {counts.map((c, i) =>
            c > 0 ? (
              <span
                key={i}
                style={{ marginRight: "1.2rem", fontSize: "0.95rem" }}
              >
                {MEDAL[i + 1]} <strong>{c}</strong>項目
              </span>
            ) : null,
          )}
        </div>
      )}
    </>
  );
}

// ===== 着順の帯 (着順分布・着席率) =====
function Bands({
  title,
  parts,
  height,
}: {
  title: string;
  parts: {
    pct: number;
    bg: string;
    big: string;
    small: string;
    minW?: boolean;
  }[];
  height: number;
}) {
  return (
    <div>
      <div
        style={{
          fontSize: "0.8rem",
          color: "var(--text-muted)",
          marginBottom: "0.4rem",
          fontWeight: 600,
        }}
      >
        {title}
      </div>
      <div
        style={{
          display: "flex",
          height,
          borderRadius: 8,
          overflow: "hidden",
          border: "1px solid var(--border)",
          fontWeight: 800,
          fontSize: "0.8rem",
        }}
      >
        {parts.map((x, i) => (
          <div
            key={i}
            style={{
              width: `${Math.max(x.pct, 0.1)}%`,
              background: x.bg,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#fff",
              whiteSpace: "nowrap",
              overflow: "hidden",
              minWidth: x.minW && x.pct > 0 ? 40 : 0,
            }}
          >
            {x.pct >= 14 ? x.big : x.pct >= (x.minW ? 8 : 7) ? x.small : ""}
          </div>
        ))}
      </div>
    </div>
  );
}

type Mine = { g: Game; seat: Seat; rank: number; type: string };

export async function Personal({
  sp,
}: {
  sp: Promise<Record<string, string | string[] | undefined>>;
}) {
  const q = await sp;
  const v = await loadView();
  if (!v.games.length) return <Alert>データがありません</Alert>;
  const names = allNames(v);
  if (!names.length) return <Alert>メンバーが登録されていません</Alert>;
  const want = typeof q.name === "string" ? q.name : "";
  const name = names.includes(want) ? want : names[0];
  const info = nameSheetInfo(v);
  const known = new Set(names);

  const { ratings, history } = ratingsOf(v);
  const rinfo = ratingInfo(ratings.get(name));

  const picker = (
    <PlayerPicker
      label="👤 プレイヤーを選択"
      value={name}
      names={names}
      types={typesFor(v, names)}
      recent={info.recent.filter((n) => known.has(n))}
      month={info.month.filter((n) => known.has(n))}
    />
  );
  const head = (
    <>
      {picker}
      {rinfo && <RatingCard r={rinfo} />}
      <Expander title="📈 直近10戦のレーティング変動 (対戦相手・段位変化)">
        <RatingHistory name={name} hist={history.get(name)} />
      </Expander>
      <Expander title="🏆 TOP5にランクインしている項目" open>
        <Top5 v={v} name={name} />
      </Expander>
    </>
  );

  const mineAll = v.games.filter((g) =>
    SEATS.some((s) => g.seats[s].name === name),
  );
  if (!mineAll.length)
    return (
      <>
        {head}
        <Alert kind="warning">
          「{displayName(name)}」さんの対局データはありません
        </Alert>
      </>
    );
  const months = [...new Set(mineAll.map((g) => g.at.slice(0, 7)))]
    .sort()
    .reverse();
  const month =
    typeof q.month === "string" && months.includes(q.month)
      ? q.month
      : "全期間";
  const time =
    q.time === "9:00-21:00" || q.time === "21:00-33:00(翌9:00)"
      ? q.time
      : "全日";
  const hour = (g: Game) => Number(g.at.slice(11, 13));
  const filtered = mineAll.filter(
    (g) =>
      (month === "全期間" || g.at.slice(0, 7) === month) &&
      (time === "全日" ||
        (time === "9:00-21:00"
          ? hour(g) >= 9 && hour(g) <= 20
          : !(hour(g) >= 9 && hour(g) <= 20))),
  );
  const filters = <Filters months={months} month={month} time={time} />;
  if (!filtered.length)
    return (
      <>
        {head}
        {filters}
        <Alert kind="warning">選択した条件のデータはありません</Alert>
      </>
    );

  // ---- 集計 ----
  const mine: Mine[] = [];
  for (const g of filtered) {
    const s = SEATS.find((x) => g.seats[x].name === name)!;
    if (g.seats[s].rank)
      mine.push({
        g,
        seat: s,
        rank: g.seats[s].rank,
        type: g.seats[s].type.trim(),
      });
  }
  if (!mine.length)
    return (
      <>
        {head}
        {filters}
        <Alert kind="warning">着順データが見つかりません</Alert>
      </>
    );
  const ranks = mine.map((m) => m.rank);
  const played = new Set(mine.map((m) => m.g.date!));
  const seatR: Record<string, number[]> = { A: [], B: [], C: [] };
  const typeR: Record<string, number[]> = { A客: [], AS: [], B客: [], BS: [] };
  const wdR: number[][] = WD.map(() => []);
  const wdD: Set<string>[] = WD.map(() => new Set());
  const monthly = new Map<string, { ranks: number[]; dates: Set<string> }>();
  const compat = new Map<string, { count: number; score: number }>();
  for (const m of mine) {
    seatR[m.seat].push(m.rank);
    if (m.type in typeR) typeR[m.type].push(m.rank);
    if (m.g.date) {
      const wd = pyWeekday(m.g.date);
      wdR[wd].push(m.rank);
      wdD[wd].add(m.g.date);
    }
    const ym = m.g.at.slice(0, 7);
    if (!monthly.has(ym)) monthly.set(ym, { ranks: [], dates: new Set() });
    monthly.get(ym)!.ranks.push(m.rank);
    monthly.get(ym)!.dates.add(m.g.date!);
    for (const s of SEATS) {
      if (s === m.seat) continue;
      const o = m.g.seats[s];
      if (!o.name || !o.rank) continue;
      const c = compat.get(o.name) ?? { count: 0, score: 0 };
      c.count++;
      c.score += o.rank - m.rank;
      compat.set(o.name, c);
    }
  }
  const games = ranks.length;
  const [c1, c2, c3] = [1, 2, 3].map((r) => cnt(ranks, r));

  // 時系列 (時刻 → 番号の順)
  const seq = [...mine].sort((a, b) =>
    a.g.at < b.g.at ? -1 : a.g.at > b.g.at ? 1 : a.g.id - b.g.id,
  );
  const seqR = seq.map((m) => m.rank);
  const seqD = seq.map((m) => m.g.date ?? "");
  const maxWin = maxStreak(seqR, seqD, (r) => r === 1);
  const maxAvoid = maxStreak(seqR, seqD, (r) => r === 1 || r === 2);
  const maxLast = maxStreak(seqR, seqD, (r) => r === 3);
  const curWin = currentStreak(seqR, seqD, (r) => r === 1);
  const curAvoid = currentStreak(seqR, seqD, (r) => r === 1 || r === 2);
  const curLast = currentStreak(seqR, seqD, (r) => r === 3);
  const [topAfter, topN] = afterRate(seqR, seqD, 1);
  const [lastAfter, lastN] = afterRate(seqR, seqD, 3);
  const lastR = seqR[seqR.length - 1];
  const mood =
    curWin >= 2 ? (
      <>
        🔥 <strong style={{ color: "var(--accent)" }}>{curWin}連勝中</strong>
      </>
    ) : curLast >= 2 ? (
      <>
        💀 <strong style={{ color: "var(--red)" }}>{curLast}連続ラス中</strong>
      </>
    ) : curAvoid >= 3 ? (
      <>
        🛡️{" "}
        <strong style={{ color: "var(--green)" }}>
          {curAvoid}連続ラス回避中
        </strong>
      </>
    ) : (
      <>
        直近は {MEDAL[lastR] ?? ""} {lastR}着
      </>
    );

  const disp = displayName(name);
  const rowsOf = (
    label: string,
    key: string,
    rs: number[],
    extra: Row = {},
    d = 2,
  ): Row => ({
    [label]: key,
    打数: rs.length,
    ...extra,
    平均着順: fx(avg(rs), 3),
    トップ率: p(cnt(rs, 1), rs.length, d),
    ラス回避率: p(rs.length - cnt(rs, 3), rs.length, d),
  });
  const seatTotal = seatR.A.length + seatR.B.length + seatR.C.length;
  const [sa, sb, sc] = SEATS.map((s) => (seatR[s].length / seatTotal) * 100);

  // ---- 収支 ----
  const myProfits = v.profits
    .filter((x) => x.name === name)
    .sort((a, b) => (a.ym < b.ym ? -1 : 1));

  return (
    <>
      {head}
      {filters}
      <SectionTitle icon="📊">
        {disp} さん — {month}
      </SectionTitle>
      <div className="stats-stack">
        <table className="stats-table">
          <thead>
            <tr>
              <th>総回数</th>
              <th>稼働日数</th>
              <th>平均着順</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>{games} 回</td>
              <td>{played.size} 日</td>
              <td style={{ color: "var(--accent)" }}>{fx(avg(ranks), 3)}</td>
            </tr>
          </tbody>
        </table>
        <table className="stats-table">
          <thead>
            <tr>
              <th>トップ率</th>
              <th>ラス回避率</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td style={{ color: "var(--green)" }}>{p(c1, games, 3)}</td>
              <td style={{ color: "var(--blue)" }}>
                {p(games - c3, games, 3)}
              </td>
            </tr>
          </tbody>
        </table>
        <table className="stats-table">
          <thead>
            <tr>
              <th>🥇 1着</th>
              <th>🥈 2着</th>
              <th>🥉 3着</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              {[c1, c2, c3].map((c, i) => (
                <td key={i}>
                  {c}
                  <span className="stats-sub">{p(c, games)}</span>
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <div>
        <Bands
          title="着順分布"
          height={38}
          parts={[
            {
              pct: (c1 / games) * 100,
              bg: "linear-gradient(135deg,#1f4d3a,#173b2c)",
              big: `🥇${p(c1, games)}`,
              small: p(c1, games, 1),
              minW: true,
            },
            {
              pct: (c2 / games) * 100,
              bg: "linear-gradient(135deg,#274f85,#22477a)",
              big: `🥈${p(c2, games)}`,
              small: p(c2, games, 1),
              minW: true,
            },
            {
              pct: (c3 / games) * 100,
              bg: "linear-gradient(135deg,#9a2f2f,#842828)",
              big: `🥉${p(c3, games)}`,
              small: p(c3, games, 1),
              minW: true,
            },
          ]}
        />
        <div
          style={{
            display: "flex",
            gap: "1rem",
            marginTop: "0.4rem",
            fontSize: "0.78rem",
            color: "var(--text-muted)",
            flexWrap: "wrap",
          }}
        >
          {[
            [c1, "🥇 1着", "var(--accent)"],
            [c2, "🥈 2着", "#274f85"],
            [c3, "🥉 3着", "#9a2f2f"],
          ].map(([c, l, col]) => (
            <span key={l as string}>
              {l}{" "}
              <strong style={{ color: col as string }}>
                {p(c as number, games)}
              </strong>{" "}
              <span>({c}回)</span>
            </span>
          ))}
        </div>
      </div>
      <div className="stats-stack">
        <table className="stats-table">
          <thead>
            <tr>
              <th>現在の調子</th>
              <th>🔥 最長連勝</th>
              <th>🔁 連勝確率</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>{mood}</td>
              <td style={{ color: "var(--accent)", fontWeight: 800 }}>
                {maxWin} 連勝
              </td>
              <td>
                {topAfter !== null ? `${fx(topAfter, 1)}%` : "—"}
                <span className="stats-sub">
                  {topAfter !== null ? `${topN}回中` : "データ不足"}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        <table className="stats-table">
          <thead>
            <tr>
              <th>🛡️ 最長連続ラス回避</th>
              <th>💀 最長連続ラス</th>
              <th>☠️ 連続ラス率</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td style={{ color: "var(--green)", fontWeight: 800 }}>
                {maxAvoid} 連続
              </td>
              <td style={{ color: "var(--red)", fontWeight: 800 }}>
                {maxLast} 連続
              </td>
              <td>
                {lastAfter !== null ? `${fx(lastAfter, 1)}%` : "—"}
                <span className="stats-sub">
                  {lastAfter !== null ? `${lastN}回中` : "データ不足"}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <Expander title="🪑 席別成績">
        <div>
          <Bands
            title="どの席に座ったか (着席率)"
            height={34}
            parts={[
              {
                pct: sa,
                bg: "linear-gradient(135deg,#274f85,#22477a)",
                big: `A席 ${fx(sa, 2)}%`,
                small: `${fx(sa, 0)}%`,
              },
              {
                pct: sb,
                bg: "linear-gradient(135deg,#8f4718,#7a3c14)",
                big: `B席 ${fx(sb, 2)}%`,
                small: `${fx(sb, 0)}%`,
              },
              {
                pct: sc,
                bg: "linear-gradient(135deg,#24633f,#1e5236)",
                big: `C席 ${fx(sc, 2)}%`,
                small: `${fx(sc, 0)}%`,
              },
            ]}
          />
          <div
            style={{
              display: "flex",
              gap: "1rem",
              marginTop: "0.4rem",
              fontSize: "0.78rem",
              color: "var(--text-muted)",
              flexWrap: "wrap",
            }}
          >
            {(
              [
                ["🟦 A席", sa, "#274f85", "A"],
                ["🟧 B席", sb, "#8f4718", "B"],
                ["🟩 C席", sc, "#24633f", "C"],
              ] as const
            ).map(([l, x, col, s]) => (
              <span key={s}>
                {l} <strong style={{ color: col }}>{fx(x, 2)}%</strong>{" "}
                <span>({seatR[s].length}戦)</span>
              </span>
            ))}
          </div>
        </div>
        <FitTable
          rows={SEATS.filter((s) => seatR[s].length).map((s) => {
            const rs = seatR[s],
              c = rs.length;
            return {
              席: `${s}席`,
              打数: c,
              着席率: p(c, seatTotal),
              平均着順: fx(avg(rs), 3),
              トップ率: p(cnt(rs, 1), c),
              ラス回避率: p(c - cnt(rs, 3), c),
              "1着": `${cnt(rs, 1)} (${p(cnt(rs, 1), c)})`,
              "2着": `${cnt(rs, 2)} (${p(cnt(rs, 2), c)})`,
              "3着": `${cnt(rs, 3)} (${p(cnt(rs, 3), c)})`,
            };
          })}
          split={[
            ["打数", "着席率", "平均着順", "トップ率", "ラス回避率"],
            ["1着", "2着", "3着"],
          ]}
        />
      </Expander>

      <Expander title="🎯 ルール(タイプ)別成績">
        {Object.values(typeR).some((x) => x.length) ? (
          <FitTable
            rows={Object.entries(typeR)
              .filter(([, rs]) => rs.length)
              .map(([t, rs]) => ({
                ...rowsOf("タイプ", t, rs, {}, 1),
                "1着": cnt(rs, 1),
                "2着": cnt(rs, 2),
                "3着": cnt(rs, 3),
              }))}
            split={[
              ["打数", "平均着順", "トップ率", "ラス回避率"],
              ["1着", "2着", "3着"],
            ]}
          />
        ) : (
          <Alert>タイプ別データがありません</Alert>
        )}
      </Expander>

      <Expander title="📆 曜日別成績">
        {wdR.some((x) => x.length) ? (
          <>
            <FitTable
              rows={WD.map((w, i) => ({ w, i, rs: wdR[i] }))
                .filter((x) => x.rs.length)
                .map(({ w, i, rs }) => ({
                  ...rowsOf("曜日", w, rs, { 稼働日数: wdD[i].size }),
                  "1着": `${cnt(rs, 1)} (${p(cnt(rs, 1), rs.length, 1)})`,
                  "2着": `${cnt(rs, 2)} (${p(cnt(rs, 2), rs.length, 1)})`,
                  "3着": `${cnt(rs, 3)} (${p(cnt(rs, 3), rs.length, 1)})`,
                }))}
              split={[
                ["打数", "稼働日数", "平均着順", "トップ率", "ラス回避率"],
                ["1着", "2着", "3着"],
              ]}
            />
            {(() => {
              const best = wdR
                .map((rs, i) => ({ i, a: rs.length ? avg(rs) : Infinity }))
                .reduce((a, b) => (b.a < a.a ? b : a));
              return (
                <p className="caption">
                  💡 最も平均着順が良い曜日: <strong>{WD[best.i]}曜日</strong> (
                  {fx(best.a, 3)})
                </p>
              );
            })()}
          </>
        ) : (
          <Alert>曜日別データがありません</Alert>
        )}
      </Expander>

      {(monthly.size > 1 || month === "全期間") && (
        <Expander title="📅 月別成績">
          <FitTable
            rows={[...monthly.keys()]
              .sort()
              .reverse()
              .map((ym) => {
                const { ranks: rs, dates } = monthly.get(ym)!;
                return {
                  ...rowsOf("年月", ym, rs, { 稼働日数: dates.size }),
                  "1着": `${cnt(rs, 1)} (${p(cnt(rs, 1), rs.length, 1)})`,
                  "2着": `${cnt(rs, 2)} (${p(cnt(rs, 2), rs.length, 1)})`,
                  "3着": `${cnt(rs, 3)} (${p(cnt(rs, 3), rs.length, 1)})`,
                };
              })}
            split={[
              ["打数", "稼働日数", "平均着順", "トップ率", "ラス回避率"],
              ["1着", "2着", "3着"],
            ]}
          />
        </Expander>
      )}

      {myProfits.length > 0 && (
        <ProfitSection v={v} name={name} rows={myProfits} />
      )}

      <hr className="divider" />
      <SectionTitle icon="🔍">詳細分析</SectionTitle>
      <Tabs
        labels={[
          "📈 調子の推移",
          "🎲 卓・同卓人数",
          "⏰ 時間帯別",
          "🏅 自己ベスト",
        ]}
        panels={[
          <Trend key="t" seqR={seqR} />,
          <Tables key="b" mine={mine} compat={compat} />,
          <DayNight key="d" mine={mine} />,
          <Best
            key="s"
            mine={mine}
            maxWin={maxWin}
            maxAvoid={maxAvoid}
            maxLast={maxLast}
          />,
        ]}
      />

      <hr className="divider" />
      <SectionTitle icon="📅">稼働日</SectionTitle>
      <FitTable
        rows={[...played]
          .sort()
          .reverse()
          .map((d) => ({ 日付: d }))}
        height={300}
      />

      {compat.size > 0 && (
        <>
          <hr className="divider" />
          <SectionTitle icon="🤝">対戦相手データ (TOP5)</SectionTitle>
          <div className="cols3">
            {(
              [
                [
                  "👬 同卓回数",
                  "同卓回数",
                  (a: Cmp, b: Cmp) => b.同卓回数 - a.同卓回数,
                ],
                [
                  "💖 相性が良い",
                  "相性スコア",
                  (a: Cmp, b: Cmp) => b.相性スコア - a.相性スコア,
                ],
                [
                  "💀 相性が悪い",
                  "相性スコア",
                  (a: Cmp, b: Cmp) => a.相性スコア - b.相性スコア,
                ],
              ] as const
            ).map(([t, col, cmp]) => (
              <div key={t}>
                <b>{t}</b>
                <FitTable
                  rows={[...compat]
                    .map(([n, d]) => ({
                      名前: n,
                      同卓回数: d.count,
                      相性スコア: d.score,
                    }))
                    .sort(cmp)
                    .slice(0, 5)}
                  cols={["名前", col]}
                />
              </div>
            ))}
          </div>
        </>
      )}

      <hr className="divider" />
      <Expander title="🀄 個人記録の更新">
        <MemberRecord v={v} name={name} />
      </Expander>
    </>
  );
}
type Cmp = { 名前: string; 同卓回数: number; 相性スコア: number };

function MemberRecord({ v, name }: { v: ViewData; name: string }) {
  const m = v.members.find((x) => x.name === name);
  return (
    <>
      {m && (
        <div className="cols3">
          <div>
            <div className="metric-label">最大飜数</div>
            <div className="metric-value">{m.maxHan} 飜</div>
            {m.maxHanDetail && (
              <div className="metric-delta">↑ {m.maxHanDetail}</div>
            )}
          </div>
          <div>
            <div className="metric-label">役満回数</div>
            <div className="metric-value">{m.yakuman} 回</div>
          </div>
          {m.maxHanOn && (
            <div>
              <div className="metric-label">記録日</div>
              <div className="metric-value">{m.maxHanOn}</div>
            </div>
          )}
        </div>
      )}
      <RecordForm
        key={`${name}|${m?.maxHan}|${m?.maxHanDetail}|${m?.maxHanOn}|${m?.yakuman}`}
        name={name}
        registered={!!m}
        maxHan={m?.maxHan ?? 0}
        detail={m?.maxHanDetail ?? ""}
        date={m?.maxHanOn ?? ""}
        yakuman={m?.yakuman ?? 0}
      />
    </>
  );
}

// ===== 収支 =====
function ProfitSection({
  v,
  name,
  rows,
}: {
  v: ViewData;
  name: string;
  rows: ViewData["profits"];
}) {
  const total = rows.reduce((a, x) => a + x.pt, 0);
  const months = rows.length;
  const avgM = total / months;
  let best = rows[0],
    worst = rows[0];
  for (const x of rows) {
    if (x.pt > best.pt) best = x;
    if (x.pt < worst.pt) worst = x;
  }
  const mr = memo(v, "monthlyRanks", () => monthlyRanks(recordsOf(v)));
  const all = memo(v, "profitStatsAll", () =>
    profitPerGameStats(v.profits, mr),
  );
  const me = all.find((x) => x.name === name);
  const elig = all.filter(
    (x) => x.games >= PROFIT_RANK_MIN_GAMES && x.perGame !== null,
  );
  const fpt = (x: number | null, d = 1) => (x === null ? "−" : signed(x, d));
  const fpc = (x: number | null) => (x === null ? "−" : `${fx(x * 100, 1)}%`);
  const mg = profitMonthsWithGames(rows, mr);
  const dg = rows.map((x, i) => ({
    ...x,
    cum: rows.slice(0, i + 1).reduce((a, y) => a + y.pt, 0),
    m: mg.find((y) => y.ym === x.ym),
  }));
  const g1 = mg.filter((x) => x.perGame !== null);
  const hasNote = rows.some((x) => x.memo.trim());
  return (
    <>
      <hr className="divider" />
      <SectionTitle icon="💴">収支</SectionTitle>
      <div className="stats-stack">
        <table className="stats-table">
          <thead>
            <tr>
              <th>通算収支</th>
              <th>登録月数</th>
              <th>月平均</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td
                style={{
                  color: plusMinusColor(total),
                  fontWeight: 900,
                  fontSize: "1.15rem",
                }}
              >
                {signed(total)} pt
              </td>
              <td>{months} ヶ月</td>
              <td style={{ color: plusMinusColor(avgM), fontWeight: 800 }}>
                {signed(Math.round(avgM))} pt
              </td>
            </tr>
          </tbody>
        </table>
        <table className="stats-table">
          <thead>
            <tr>
              <th>プラス月 / マイナス月</th>
              <th>最高の月</th>
              <th>最低の月</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <span style={{ color: "var(--green)", fontWeight: 800 }}>
                  {rows.filter((x) => x.pt > 0).length}
                </span>
                <span style={{ color: "var(--text-muted)" }}> / </span>
                <span style={{ color: "var(--red)", fontWeight: 800 }}>
                  {rows.filter((x) => x.pt < 0).length}
                </span>
              </td>
              <td>
                {best.ym}
                <br />
                <span style={{ color: "var(--green)", fontWeight: 800 }}>
                  {signed(best.pt)}
                </span>
              </td>
              <td>
                {worst.ym}
                <br />
                <span style={{ color: "var(--red)", fontWeight: 800 }}>
                  {signed(worst.pt)}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        {me && (
          <>
            <table className="stats-table">
              <thead>
                <tr>
                  <th>1半荘平均</th>
                  <th>打数</th>
                  <th>
                    月あたり最高
                    <br />
                    1半荘平均
                  </th>
                  <th>
                    月あたり最低
                    <br />
                    1半荘平均
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>
                    <span
                      style={{
                        color: plusMinusColor(me.perGame),
                        fontWeight: 900,
                        fontSize: "1.15rem",
                      }}
                    >
                      {fpt(me.perGame)} pt
                    </span>
                    <br />
                    <span
                      style={{ color: "var(--text-muted)", fontSize: "0.8rem" }}
                    >
                      {me.games >= PROFIT_RANK_MIN_GAMES &&
                      me.perGame !== null &&
                      elig.length
                        ? `${elig.length}人中 ${elig.filter((x) => x.perGame! > me.perGame!).length + 1}位`
                        : `順位なし（${PROFIT_RANK_MIN_GAMES}打未満）`}
                    </span>
                  </td>
                  <td>{me.games.toLocaleString("en-US")} 打</td>
                  <td>
                    {me.bestPGym ?? "−"}
                    <br />
                    <span
                      style={{
                        color: plusMinusColor(me.bestPG),
                        fontWeight: 800,
                      }}
                    >
                      {fpt(me.bestPG)}
                    </span>
                  </td>
                  <td>
                    {me.worstPGym ?? "−"}
                    <br />
                    <span
                      style={{
                        color: plusMinusColor(me.worstPG),
                        fontWeight: 800,
                      }}
                    >
                      {fpt(me.worstPG)}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
            <table className="stats-table">
              <thead>
                <tr>
                  <th>平均着順</th>
                  <th>トップ率</th>
                  <th>ラス回避率</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td style={{ fontWeight: 800 }}>
                    {me.avgRank === null ? "−" : fx(me.avgRank, 3)}
                  </td>
                  <td style={{ fontWeight: 800 }}>{fpc(me.topRate)}</td>
                  <td style={{ fontWeight: 800 }}>{fpc(me.lastAvoid)}</td>
                </tr>
              </tbody>
            </table>
          </>
        )}
      </div>
      {me && (
        <p className="caption">
          1半荘平均＝収支 ÷
          打数。打数と着順は、収支が登録されている月の対局だけで数えています。月あたり最高・最低は、その月の打数が10打以上の月だけで比べます。店内順位は収支が登録されている人のうち、
          {PROFIT_RANK_MIN_GAMES}打以上の人の中での順位です。
        </p>
      )}
      <Expander title="📈 月別収支の推移">
        {dg.length >= 2 && (
          <>
            <ProfitChart
              items={dg.map((x) => ({
                label: x.ym,
                value: x.pt,
                title: `${x.ym}: ${x.pt} (累計 ${x.cum})`,
              }))}
              cum={dg.map((x) => x.cum)}
            />
            <p className="caption">
              🟩 プラスの月 / 🟥 マイナスの月 / 🟤 累計の推移
            </p>
            {g1.length >= 2 && (
              <>
                <BarChart
                  yLabel="月別 1半荘平均 (pt)"
                  items={g1.map((x) => ({
                    label: x.ym,
                    value: Math.round(x.perGame! * 10) / 10,
                    title: `${x.ym}: ${fx(Math.round(x.perGame! * 10) / 10, 1)} (${x.games}打)`,
                  }))}
                />
                <p className="caption">
                  月ごとの1半荘平均（その月の収支 ÷ その月の打数）
                </p>
              </>
            )}
          </>
        )}
        <FitTable
          rows={[...dg].reverse().map((x) => {
            const n = x.m?.games ?? 0;
            const r: Row = {
              年月: x.ym,
              収支pt: signed(x.pt),
              打数: n,
              "1半荘平均": x.m?.perGame == null ? "−" : signed(x.m.perGame, 1),
              平均着順:
                n === 0
                  ? "−"
                  : fx((x.m!.c1 + 2 * x.m!.c2 + 3 * x.m!.c3) / n, 2),
              累計: signed(x.cum),
            };
            if (hasNote) r["備考"] = x.memo;
            return r;
          })}
          split={
            hasNote
              ? [["収支pt", "打数", "1半荘平均", "平均着順", "累計"], ["備考"]]
              : undefined
          }
        />
      </Expander>
    </>
  );
}

// ===== 詳細分析のタブ =====
function Trend({ seqR }: { seqR: number[] }) {
  if (seqR.length < 10)
    return <Alert>データが少ないため表示できません (10戦以上必要)</Alert>;
  const win = Math.min(20, Math.max(5, Math.floor(seqR.length / 5)));
  const recent = seqR.length > 100 ? seqR.slice(-100) : seqR;
  const ma = recent.map(
    (_, i) =>
      Math.round(avg(recent.slice(Math.max(0, i - win + 1), i + 1)) * 1000) /
      1000,
  );
  const half = Math.floor(seqR.length / 2);
  const fh = half >= 5 ? avg(seqR.slice(0, half)) : 0,
    sh = half >= 5 ? avg(seqR.slice(half)) : 0;
  const diff = fh - sh;
  return (
    <>
      <p className="caption">
        直近の着順を時系列で見て、調子の波を確認します。
      </p>
      <TrendChart ranks={recent} ma={ma} label={`移動平均(${win}戦)`} />
      <p className="caption">
        🟤 各対局の着順 / 🔵 移動平均 (下にあるほど好調)
      </p>
      {half >= 5 && (
        <div className="pts">
          <span className="rankpt-pt">
            前半 <strong>{fx(fh, 3)}</strong>
          </span>
          <span className="rankpt-pt">
            後半 <strong>{fx(sh, 3)}</strong>
          </span>
          <span className="rankpt-pt">
            傾向{" "}
            <strong>
              {diff > 0.05
                ? "📈 上向き"
                : diff < -0.05
                  ? "📉 下向き"
                  : "➡️ 横ばい"}
            </strong>
          </span>
        </div>
      )}
    </>
  );
}

function Tables({
  mine,
  compat,
}: {
  mine: Mine[];
  compat: Map<string, { count: number; score: number }>;
}) {
  const tbl = new Map<number, number[]>();
  for (const m of mine)
    if ([1, 2, 3].includes(m.rank)) {
      const list = tbl.get(m.g.table);
      if (list) list.push(m.rank);
      else tbl.set(m.g.table, [m.rank]);
    }
  const tot = [...tbl.values()].reduce((a, x) => a + x.length, 0);
  return (
    <>
      <p className="caption">どの卓でよく打っているか、同卓した相手の広さ。</p>
      {tbl.size > 0 && (
        <FitTable
          rows={[...tbl]
            .sort((a, b) => b[1].length - a[1].length)
            .map(([t, rs]) => ({
              卓: t ? `${t}卓` : "不明",
              打数: rs.length,
              使用率: p(rs.length, tot),
              平均着順: fx(avg(rs), 3),
              トップ率: p(cnt(rs, 1), rs.length),
            }))}
        />
      )}
      <div className="pts">
        <span className="rankpt-pt">
          👥 対戦した人数 <strong>{compat.size}</strong>人
        </span>
        <span className="rankpt-pt">
          🀄 のべ同卓{" "}
          <strong>
            {[...compat.values()].reduce((a, d) => a + d.count, 0)}
          </strong>
          回
        </span>
      </div>
    </>
  );
}

function DayNight({ mine }: { mine: Mine[] }) {
  const day: number[] = [],
    night: number[] = [];
  for (const m of mine) {
    if (![1, 2, 3].includes(m.rank)) continue;
    const h = Number(m.g.at.slice(11, 13));
    (h >= 9 && h <= 20 ? day : night).push(m.rank);
  }
  if (!day.length && !night.length)
    return <Alert>時間情報のあるデータがありません</Alert>;
  const total = day.length + night.length;
  const card = (label: string, rs: number[], accent: string) =>
    rs.length ? (
      <div
        key={label}
        style={{
          background: "var(--bg-card)",
          border: `1px solid ${accent}`,
          borderLeft: `4px solid ${accent}`,
          borderRadius: 10,
          padding: "0.8rem 1rem",
        }}
      >
        <div
          style={{
            fontSize: "0.82rem",
            color: "var(--text-muted)",
            fontWeight: 700,
          }}
        >
          {label}
        </div>
        <div
          style={{
            fontSize: "1.8rem",
            fontWeight: 900,
            color: accent,
            lineHeight: 1.2,
          }}
        >
          {fx(avg(rs), 3)}
        </div>
        <div
          style={{
            fontSize: "0.72rem",
            color: "var(--text-muted)",
            marginBottom: "0.4rem",
          }}
        >
          平均着順
        </div>
        <div style={{ fontSize: "0.8rem" }}>
          {rs.length}戦{" "}
          <span style={{ color: "var(--text-muted)" }}>
            ({p(rs.length, total, 1)})
          </span>
        </div>
        <div
          style={{
            fontSize: "0.78rem",
            color: "var(--text-muted)",
            marginTop: "0.3rem",
          }}
        >
          🥇{cnt(rs, 1)} 🥈{cnt(rs, 2)} 🥉{cnt(rs, 3)}
          <br />
          トップ率{" "}
          <strong style={{ color: accent }}>
            {p(cnt(rs, 1), rs.length)}
          </strong>{" "}
          / ラス回避率{" "}
          <strong style={{ color: accent }}>
            {p(rs.length - cnt(rs, 3), rs.length)}
          </strong>
        </div>
      </div>
    ) : (
      <Alert key={label}>{label} のデータなし</Alert>
    );
  let msg = "";
  if (day.length && night.length) {
    const da = avg(day),
      na = avg(night),
      diff = Math.abs(da - na);
    msg =
      diff < 0.03
        ? "💡 昼夜での成績差はほとんどありません"
        : `💡 ${da < na ? "☀️ 昼" : "🌙 夜"} の方が平均着順が ${fx(diff, 3)} 良い`;
  }
  return (
    <>
      <p className="caption">
        昼 (9:00-21:00) と 夜 (21:00-翌9:00) で成績に差があるかを比較します。
      </p>
      <div className="cols2">
        {card("☀️ 昼 (9:00-21:00)", day, "var(--accent)")}
        {card("🌙 夜 (21:00-翌9:00)", night, "var(--accent2)")}
      </div>
      {msg && <p className="caption">{msg}</p>}
    </>
  );
}

function Best({
  mine,
  maxWin,
  maxAvoid,
  maxLast,
}: {
  mine: Mine[];
  maxWin: number;
  maxAvoid: number;
  maxLast: number;
}) {
  const days = new Map<string, number[]>();
  for (const m of mine)
    if ([1, 2, 3].includes(m.rank) && m.g.date) {
      const list = days.get(m.g.date);
      if (list) list.push(m.rank);
      else days.set(m.g.date, [m.rank]);
    }
  const valid = [...days].filter(([, rs]) => rs.length >= 5);
  const card = (label: string, d: string, rs: number[], color: string) => (
    <div
      key={label}
      style={{
        background: "var(--bg-card)",
        border: `1px solid ${color}`,
        borderLeft: `4px solid ${color}`,
        borderRadius: 10,
        padding: "0.7rem 1rem",
        marginBottom: "0.5rem",
      }}
    >
      <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
        {label}
      </div>
      <div style={{ fontSize: "1.05rem", fontWeight: 800 }}>
        {d.replaceAll("-", "/")} ({WD[pyWeekday(d)]})
      </div>
      <div
        style={{
          fontSize: "0.8rem",
          color: "var(--text-muted)",
          marginTop: "0.2rem",
        }}
      >
        {rs.length}戦 / 平均着順{" "}
        <strong style={{ color }}>{fx(avg(rs), 3)}</strong> / 🥇{cnt(rs, 1)} 🥈
        {cnt(rs, 2)} 🥉{cnt(rs, 3)}
      </div>
    </div>
  );
  let bestD: [string, number[]] | null = null,
    worstD: [string, number[]] | null = null,
    mostD: [string, number[]] | null = null;
  for (const e of valid) {
    if (!bestD || avg(e[1]) < avg(bestD[1])) bestD = e;
    if (!worstD || avg(e[1]) > avg(worstD[1])) worstD = e;
  }
  for (const e of days) if (!mostD || e[1].length > mostD[1].length) mostD = e;
  return (
    <>
      <p className="caption">これまでの記録の中でのベスト・ワースト。</p>
      {bestD && worstD && mostD && (
        <div>
          {card("🌟 ベストな日 (5戦以上)", bestD[0], bestD[1], "var(--accent)")}
          {card(
            "💀 ワーストな日 (5戦以上)",
            worstD[0],
            worstD[1],
            "var(--red)",
          )}
          {card("🔥 最も打った日", mostD[0], mostD[1], "var(--accent2)")}
        </div>
      )}
      <div className="pts">
        <span className="rankpt-pt">
          🔥 最長連勝 <strong>{maxWin}</strong>
        </span>
        <span className="rankpt-pt">
          🛡️ 最長ラス回避 <strong>{maxAvoid}</strong>
        </span>
        <span className="rankpt-pt">
          💀 最長連続ラス <strong>{maxLast}</strong>
        </span>
        <span className="rankpt-pt">
          📅 1日最多 <strong>{mostD ? mostD[1].length : 0}</strong>戦
        </span>
      </div>
    </>
  );
}
