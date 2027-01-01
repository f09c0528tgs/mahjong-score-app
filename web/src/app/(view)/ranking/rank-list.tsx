// ランキングの1人1行の表示。順位・名前・大きな数字・長さを比べる棒・補足を1つにまとめる (スマホで表を2つに割らずに済む)
import type { ReactNode } from "react";
import { displayName } from "@/lib/pine/logic";

export type RankItem = {
  name: string;
  rank: number;
  value: string;
  /** 棒の長さ (0〜1)。マイナスは左へ伸ばす。無ければ棒を出さない */
  bar?: number | null;
  /** 数字の色 (収支だけ。プラスは緑・マイナスは赤) */
  tone?: number;
  sub?: ReactNode;
  badge?: ReactNode;
  detail?: ReactNode;
};

const MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };

function Bar({ bar, both }: { bar: number; both: boolean }) {
  const w = Math.min(1, Math.abs(bar)) * (both ? 50 : 100);
  const left = both ? (bar < 0 ? 50 - w : 50) : 0;
  return (
    <span className={`rl-bar${both ? " both" : ""}`} aria-hidden="true">
      <i
        className={bar < 0 ? "neg" : undefined}
        style={{ left: `${left}%`, width: `${w}%` }}
      />
    </span>
  );
}

function Line({ x, both }: { x: RankItem; both: boolean }) {
  return (
    <>
      <span className="rl-rank">
        {MEDAL[x.rank] ? (
          <span role="img" aria-label={`${x.rank}位`}>
            {MEDAL[x.rank]}
          </span>
        ) : (
          x.rank
        )}
      </span>
      <span className="rl-name">
        {displayName(x.name)}
        {x.badge}
      </span>
      <span
        className={`rl-value${x.tone === undefined || x.tone === 0 ? "" : x.tone > 0 ? " plus" : " minus"}`}
      >
        {x.value}
      </span>
      {x.bar !== undefined && x.bar !== null && <Bar bar={x.bar} both={both} />}
      {x.sub && <span className="rl-sub">{x.sub}</span>}
    </>
  );
}

export function RankList({ items }: { items: RankItem[] }) {
  // マイナスの人がいるときは、まん中を0にする
  const both = items.some((x) => (x.bar ?? 0) < 0);
  return (
    <ol className="rl">
      {items.map((x) => (
        <li key={x.name} className={x.rank <= 3 ? "top" : undefined}>
          {x.detail ? (
            <details>
              <summary className="rl-line">
                <Line x={x} both={both} />
              </summary>
              <div className="rl-detail">{x.detail}</div>
            </details>
          ) : (
            <div className="rl-line">
              <Line x={x} both={both} />
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}
