// ランキングの1人1行の表示。順位・名前・大きな数字・補足を1つにまとめる (スマホで表を2つに割らずに済む)
import type { ReactNode } from "react";
import { displayName } from "@/lib/pine/logic";

export type RankItem = {
  name: string;
  rank: number;
  value: string;
  /** 数字の色 (収支だけ。プラスは緑・マイナスは赤) */
  tone?: number;
  sub?: ReactNode;
  badge?: ReactNode;
  detail?: ReactNode;
};

const MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };

function Line({ x }: { x: RankItem }) {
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
      {x.sub && <span className="rl-sub">{x.sub}</span>}
    </>
  );
}

export function RankList({ items }: { items: RankItem[] }) {
  return (
    <ol className="rl">
      {items.map((x) => (
        <li key={x.name} className={x.rank <= 3 ? "top" : undefined}>
          {x.detail ? (
            <details>
              <summary className="rl-line">
                <Line x={x} />
              </summary>
              <div className="rl-detail">{x.detail}</div>
            </details>
          ) : (
            <div className="rl-line">
              <Line x={x} />
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}
