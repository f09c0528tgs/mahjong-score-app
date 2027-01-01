"use client";

// 累計収支の推移 (1人1本の線)。グラフを押すと、その月の順番と金額が下に出る
import { type PointerEvent, useState } from "react";

export type RaceLine = { name: string; color: string; cum: number[] };

const W = 400,
  H = 250,
  L = 46,
  R = 12,
  T = 12,
  B = 28;

function niceTicks(lo: number, hi: number) {
  const raw = (hi - lo) / 5 || 1;
  const p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= raw)!;
  const out: number[] = [];
  for (let k = Math.floor(lo / step); k * step < hi + step; k++)
    out.push(k * step);
  return out;
}
const man = (v: number) => (v === 0 ? "0" : `${Math.round(v / 100) / 100}万`);
const signed = (v: number) =>
  `${v < 0 ? "-" : "+"}${Math.abs(v).toLocaleString("en-US")}`;
const mon = (ym: string) => `${Number(ym.slice(5))}月`;

export function RaceChart({
  months,
  lines,
}: {
  months: string[];
  lines: RaceLine[];
}) {
  const last = months.length - 1;
  const [sel, setSel] = useState(last);
  const at = Math.min(sel, last);
  const all = lines.flatMap((l) => l.cum);
  const ticks = niceTicks(Math.min(0, ...all), Math.max(0, ...all));
  const lo = ticks[0],
    hi = ticks[ticks.length - 1];
  const x = (i: number) => L + (i / Math.max(1, last)) * (W - L - R);
  const y = (v: number) => T + ((hi - v) / (hi - lo)) * (H - T - B);
  const every = Math.ceil(months.length / 8);
  const pick = (e: PointerEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * W;
    setSel(
      Math.max(0, Math.min(last, Math.round(((px - L) / (W - L - R)) * last))),
    );
  };
  const order = [...lines].sort((a, b) => b.cum[at] - a.cum[at]);
  return (
    <div className="race">
      <svg
        className="chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`累計収支の推移 (${months[0]} から ${months[last]})`}
        onPointerDown={pick}
        onPointerMove={(e) => e.pointerType === "mouse" && pick(e)}
      >
        {ticks.map((v) => (
          <g key={v}>
            <line
              x1={L}
              x2={W - R}
              y1={y(v)}
              y2={y(v)}
              stroke={v === 0 ? "#7d8780" : "#d9dfda"}
            />
            <text x={L - 6} y={y(v) + 4} textAnchor="end">
              {man(v)}
            </text>
          </g>
        ))}
        {months.map((m, i) =>
          (last - i) % every === 0 ? (
            <text key={m} x={x(i)} y={H - 8} textAnchor="middle">
              {mon(m)}
            </text>
          ) : null,
        )}
        <line x1={x(at)} x2={x(at)} y1={T} y2={H - B} stroke="#56605a" strokeDasharray="3 3" />
        {lines.map((l) => (
          <g key={l.name}>
            <polyline
              fill="none"
              stroke={l.color}
              strokeWidth={2}
              strokeLinejoin="round"
              points={l.cum.map((v, i) => `${x(i)},${y(v)}`).join(" ")}
            />
            <circle cx={x(at)} cy={y(l.cum[at])} r={4.5} fill={l.color} stroke="#fbfbf7" strokeWidth={2} />
          </g>
        ))}
      </svg>
      <label className="race-month">
        <span>
          <strong>{months[at]}</strong> までの累計
        </span>
        <input
          type="range"
          min={0}
          max={last}
          value={at}
          aria-label="累計を見る月"
          aria-valuetext={months[at]}
          onChange={(e) => setSel(Number(e.target.value))}
        />
      </label>
      <ol className="race-legend">
        {order.map((l) => (
          <li key={l.name}>
            <i style={{ background: l.color }} aria-hidden="true" />
            <span>{l.name}</span>
            <b>{signed(l.cum[at])}</b>
          </li>
        ))}
      </ol>
    </div>
  );
}
