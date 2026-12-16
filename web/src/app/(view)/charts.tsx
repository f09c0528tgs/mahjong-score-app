// グラフ (Streamlit 版の altair のグラフと同じ形・色)。サーバーで SVG を作るだけ (動きは無し)
const W = 400;
const GRID = "#d9dfda";

function ticks(lo: number, hi: number, n = 5) {
  if (lo === hi) return [lo];
  const raw = (hi - lo) / n;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  const step =
    [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step)
    out.push(Math.round(v * 1e6) / 1e6);
  return out;
}
const fmt = (v: number) =>
  Math.abs(v) >= 10000
    ? `${v / 10000}万`
    : Math.abs(v) >= 1000
      ? v.toLocaleString("en-US")
      : String(v);

function extent(vals: number[], zero = true): [number, number] {
  let lo = Math.min(...vals),
    hi = Math.max(...vals);
  if (zero) {
    lo = Math.min(lo, 0);
    hi = Math.max(hi, 0);
  }
  if (lo === hi) hi = lo + 1;
  const t = ticks(lo, hi);
  return [Math.min(lo, t[0]), Math.max(hi, t[t.length - 1])];
}

/** 調子の推移: 各回の着順 (点) と移動平均 (線)。上ほど良い */
export function TrendChart({
  ranks,
  ma,
  label,
  line = false,
  xTitle = "直近からの経過",
  height = 240,
}: {
  ranks: number[];
  ma: number[];
  label: string;
  line?: boolean;
  xTitle?: string;
  height?: number;
}) {
  const H = height,
    L = 40,
    R = 10,
    T = 10,
    B = 34;
  const n = ranks.length;
  const x = (i: number) => L + (n <= 1 ? 0 : ((i - 1) / (n - 1)) * (W - L - R));
  const y = (v: number) => T + ((v - 0.7) / (3.3 - 0.7)) * (H - T - B); // 0.7 が上、3.3 が下
  const xt = ticks(1, n, 6).filter((v) => Number.isInteger(v));
  return (
    <svg
      className="chart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`直近${n}回の着順と${label}`}
    >
      {[1, 1.5, 2, 2.5, 3].map((v) => (
        <g key={v}>
          <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke={GRID} />
          <text x={L - 6} y={y(v) + 4} textAnchor="end">
            {v}
          </text>
        </g>
      ))}
      {xt.map((v) => (
        <text key={v} x={x(v)} y={H - B + 16} textAnchor="middle">
          {v}
        </text>
      ))}
      <text x={(L + W - R) / 2} y={H - 4} textAnchor="middle">
        {xTitle}
      </text>
      <text
        className="ax"
        x={9}
        y={(T + H - B) / 2}
        textAnchor="middle"
        transform={`rotate(-90 9 ${(T + H - B) / 2})`}
      >
        着順
      </text>
      {line && (
        <polyline
          fill="none"
          stroke="#1f4d3a"
          strokeWidth={2}
          points={ranks.map((r, i) => `${x(i + 1)},${y(r)}`).join(" ")}
        />
      )}
      {ranks.map((r, i) => (
        <circle
          key={i}
          cx={x(i + 1)}
          cy={y(r)}
          r={line ? 5 : 3.8}
          fill="#1f4d3a"
          opacity={line ? 1 : 0.55}
        >
          <title>{`${i + 1}回: ${r}着`}</title>
        </circle>
      ))}
      {ma.length > 0 && (
        <polyline
          fill="none"
          stroke="#274f85"
          strokeWidth={line ? 1.5 : 2.5}
          strokeDasharray={line ? "5 3" : undefined}
          points={ma.map((v, i) => `${x(i + 1)},${y(v)}`).join(" ")}
        />
      )}
    </svg>
  );
}

type Bar = { label: string; value: number; title?: string };

function barsLayout(
  items: Bar[],
  H: number,
  L: number,
  R: number,
  T: number,
  B: number,
) {
  const n = items.length;
  const band = (W - L - R) / Math.max(n, 1);
  const [lo, hi] = extent(items.map((b) => b.value));
  const y = (v: number) => T + ((hi - v) / (hi - lo)) * (H - T - B);
  return { band, lo, hi, y, cx: (i: number) => L + band * (i + 0.5) };
}

function XLabels({
  items,
  cx,
  H,
  B,
  band,
}: {
  items: Bar[];
  cx: (i: number) => number;
  H: number;
  B: number;
  band: number;
}) {
  const every = Math.max(
    1,
    Math.ceil(items.length / Math.floor((W - 60) / 20)),
  );
  return (
    <>
      {items.map((b, i) =>
        i % every === 0 ? (
          <text
            key={i}
            x={cx(i)}
            y={H - B + 8}
            textAnchor="end"
            transform={`rotate(-45 ${cx(i)} ${H - B + 8})`}
            style={{ fontSize: band < 22 ? 9 : 10 }}
          >
            {b.label}
          </text>
        ) : null,
      )}
    </>
  );
}

/** 月別収支 (棒・左の目盛り) と累計 (線・右の目盛り) */
export function ProfitChart({ items, cum }: { items: Bar[]; cum: number[] }) {
  const H = 260,
    L = 62,
    R = 58,
    T = 12,
    B = 54;
  const { band, lo, hi, y, cx } = barsLayout(items, H, L, R, T, B);
  const [clo, chi] = extent(cum, false);
  const y2 = (v: number) => T + ((chi - v) / (chi - clo || 1)) * (H - T - B);
  return (
    <svg
      className="chart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="月別収支と累計の推移"
    >
      {ticks(lo, hi).map((v) => (
        <g key={v}>
          <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke={GRID} />
          <text x={L - 6} y={y(v) + 4} textAnchor="end">
            {fmt(v)}
          </text>
        </g>
      ))}
      {ticks(clo, chi).map((v) => (
        <text key={v} x={W - R + 6} y={y2(v) + 4}>
          {fmt(v)}
        </text>
      ))}
      {items.map((b, i) => (
        <rect
          key={i}
          x={cx(i) - band * 0.4}
          width={band * 0.8}
          y={Math.min(y(b.value), y(0))}
          height={Math.abs(y(b.value) - y(0))}
          rx={3}
          fill={b.value >= 0 ? "#24633f" : "#9a2f2f"}
        >
          <title>{b.title ?? `${b.label}: ${b.value}`}</title>
        </rect>
      ))}
      <polyline
        fill="none"
        stroke="#1f4d3a"
        strokeWidth={2.5}
        points={cum.map((v, i) => `${cx(i)},${y2(v)}`).join(" ")}
      />
      {cum.map((v, i) => (
        <circle key={i} cx={cx(i)} cy={y2(v)} r={3.5} fill="#1f4d3a" />
      ))}
      <XLabels items={items} cx={cx} H={H} B={B} band={band} />
      <text
        className="ax"
        x={9}
        y={(T + H - B) / 2}
        textAnchor="middle"
        transform={`rotate(-90 9 ${(T + H - B) / 2})`}
      >
        月別収支 (pt)
      </text>
      <text
        className="ax"
        x={W - 6}
        y={(T + H - B) / 2}
        textAnchor="middle"
        transform={`rotate(90 ${W - 6} ${(T + H - B) / 2})`}
      >
        累計 (pt)
      </text>
    </svg>
  );
}

/** 棒グラフ (プラスは緑・マイナスは赤) */
export function BarChart({
  items,
  yLabel,
  height = 220,
  color,
}: {
  items: Bar[];
  yLabel: string;
  height?: number;
  color?: string;
}) {
  const H = height,
    L = 50,
    R = 10,
    T = 12,
    B = 54;
  const { band, lo, hi, y, cx } = barsLayout(items, H, L, R, T, B);
  return (
    <svg
      className="chart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={yLabel}
    >
      {ticks(lo, hi).map((v) => (
        <g key={v}>
          <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke={GRID} />
          <text x={L - 6} y={y(v) + 4} textAnchor="end">
            {fmt(v)}
          </text>
        </g>
      ))}
      {items.map((b, i) => (
        <rect
          key={i}
          x={cx(i) - band * 0.4}
          width={band * 0.8}
          y={Math.min(y(b.value), y(0))}
          height={Math.abs(y(b.value) - y(0))}
          rx={3}
          fill={color ?? (b.value >= 0 ? "#24633f" : "#9a2f2f")}
        >
          <title>{b.title ?? `${b.label}: ${b.value}`}</title>
        </rect>
      ))}
      <XLabels items={items} cx={cx} H={H} B={B} band={band} />
      <text
        className="ax"
        x={9}
        y={(T + H - B) / 2}
        textAnchor="middle"
        transform={`rotate(-90 9 ${(T + H - B) / 2})`}
      >
        {yLabel}
      </text>
    </svg>
  );
}
