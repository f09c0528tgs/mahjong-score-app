// 閲覧アプリの画面の部品 (Streamlit 版 main.py の section_title / show_table / st.expander などと同じ見た目)
import Link from "next/link";
import type { ReactNode } from "react";
import { displayName } from "@/lib/pine/logic";
import { fx, fxSigned } from "@/lib/pine/format";

export const NAV_ITEMS: [string, string, string][] = [
  ["🏠", "ホーム", "/"],
  ["👤", "個人", "/personal"],
  ["📊", "データ", "/history"],
  ["🏆", "順位", "/ranking"],
  ["📅", "月間PT", "/monthly"],
  ["📆", "着順表", "/sheets"],
  ["💴", "収支", "/profitpt"],
];

/** 上部ナビ (ホーム以外)。今いるページは押せない札にする */
export function TopNav({ current }: { current: string }) {
  return (
    <nav className="topnav" aria-label="ページ">
      {NAV_ITEMS.map(([icon, label, href]) =>
        href === current ? (
          <span key={href} className="cur" aria-current="page">
            {icon} {label}
          </span>
        ) : (
          <Link key={href} href={href}>
            {icon} {label}
          </Link>
        ),
      )}
    </nav>
  );
}

export function SectionTitle({
  icon,
  children,
}: {
  icon: string;
  children: ReactNode;
}) {
  return (
    <div className="section-title">
      <span className="section-icon">{icon}</span>
      {children}
    </div>
  );
}

export function Expander({
  title,
  open = false,
  children,
}: {
  title: ReactNode;
  open?: boolean;
  children: ReactNode;
}) {
  return (
    <details className="exp" open={open}>
      <summary>{title}</summary>
      <div className="exp-body">{children}</div>
    </details>
  );
}

export function Alert({
  kind = "info",
  children,
}: {
  kind?: "info" | "warning" | "error" | "success";
  children: ReactNode;
}) {
  return <div className={`alert ${kind}`}>{children}</div>;
}

export function RankTile({
  rank,
  small = false,
}: {
  rank: number;
  small?: boolean;
}) {
  if (![1, 2, 3].includes(rank)) return null;
  return (
    <span className={`rk rk${rank}${small ? " sm" : ""}`} title={`${rank}着`}>
      {rank}
    </span>
  );
}

export function DanBadge({
  name,
  color,
  size = "normal",
}: {
  name: string;
  color: string;
  size?: "large" | "small" | "normal";
}) {
  const [fs, pad, rad] =
    size === "large"
      ? ["1.15rem", "5px 14px", "8px"]
      : size === "small"
        ? ["0.75rem", "2px 8px", "4px"]
        : ["0.9rem", "3px 10px", "6px"];
  return (
    <span
      style={{
        background: `${color}22`,
        color,
        border: `1px solid ${color}`,
        padding: pad,
        borderRadius: rad,
        fontWeight: 800,
        fontSize: fs,
        letterSpacing: "0.03em",
        display: "inline-block",
      }}
    >
      {name}
    </span>
  );
}

// ===== はみ出さない表 (show_table) =====
export type Cell = string | number | null | undefined | boolean;
export type Row = Record<string, Cell>;

const NUMLIKE =
  /^[+\-−]?[\d,]+(\.\d+)?\s*(%|pt|回|戦|日|打|半荘|連勝|連続)?(\s*\(.*\))?$/;
const SUBPAREN = /^(\S+)\s+\((.+)\)$/;
const isNameCol = (c: string) =>
  c.includes("名前") ||
  c.includes("プレイヤー") ||
  c.includes("相手") ||
  /^[ABC]さん$/.test(c);
const isEmpty = (v: Cell) =>
  v === null || v === undefined || (typeof v === "number" && Number.isNaN(v));

function isNumCol(vals: Cell[]) {
  const live = vals.filter((v) => !isEmpty(v));
  if (live.length && live.every((v) => typeof v === "number")) return true;
  const s = live
    .map((v) => String(v).trim())
    .filter((x) => !["", "−", "-", "—"].includes(x));
  return s.length > 0 && s.every((x) => NUMLIKE.test(x));
}

function cell(v: Cell): ReactNode {
  if (isEmpty(v)) return "−";
  if (typeof v === "boolean") return v ? "○" : "";
  if (typeof v === "number")
    return Number.isInteger(v)
      ? String(v)
      : fx(v, 3).replace(/0+$/, "").replace(/\.$/, "");
  const t = String(v);
  const m = SUBPAREN.exec(t);
  if (m && NUMLIKE.test(m[1]))
    return (
      <>
        {m[1]}
        <span className="fit-sub">({m[2]})</span>
      </>
    );
  return t;
}

function OneTable({ rows, cols }: { rows: Row[]; cols: string[] }) {
  const num = Object.fromEntries(
    cols.map((c) => [c, isNumCol(rows.map((r) => r[c]))]),
  );
  return (
    <table className="fit-table">
      <thead>
        <tr>
          {cols.map((c) => (
            <th key={c}>{c}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i}>
            {cols.map((c) => {
              const v = r[c];
              return (
                <td key={c} className={num[c] ? "num" : "txt"}>
                  {!num[c] && isNameCol(c) && typeof v === "string"
                    ? displayName(v)
                    : cell(v)}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** 表。split で列のグループごとに分けて出す (それぞれの先頭に、元の表の先頭 keyCols 列を付ける)。height で縦スクロール */
export function FitTable({
  rows,
  cols,
  split,
  keyCols = 1,
  height,
}: {
  rows: Row[];
  cols?: string[];
  split?: string[][];
  keyCols?: number;
  height?: number;
}) {
  if (!rows.length) return <p className="caption">データがありません</p>;
  const all = cols ?? Object.keys(rows[0]);
  const keys = all.slice(0, keyCols);
  const parts = split
    ? split.map((g) => [
        ...keys,
        ...g.filter((c) => all.includes(c) && !keys.includes(c)),
      ])
    : [all];
  const style = height
    ? { maxHeight: height, overflowY: "auto" as const }
    : undefined;
  return (
    <>
      {parts.map((p, i) => (
        <div className="fit-wrap" style={style} key={i}>
          <OneTable rows={rows} cols={p} />
        </div>
      ))}
    </>
  );
}

// ===== 書式 =====
export const f = (v: number, d: number) => fx(v, d);
export const pct = (a: number, b: number, d = 2) => `${fx((a / b) * 100, d)}%`;
export const signed = (v: number, d = 0) => fxSigned(v, d);
export const plusMinusColor = (v: number | null | undefined) =>
  v === null || v === undefined || Number.isNaN(v)
    ? "var(--text-primary)"
    : v > 0
      ? "var(--green)"
      : v < 0
        ? "var(--red)"
        : "var(--text-primary)";
