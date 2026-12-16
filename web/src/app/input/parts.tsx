"use client";

// 入力アプリの小さな部品: 離れたキー (タイプ・着順)、ゲーム代バックのピル、保存ボタン、着順の入れ替えの決まり
import { useEffect, useRef, useState } from "react";
import { MEMO_OPTIONS, NOTE_DISCOUNTS, type Seat, SEATS, TYPE_BUTTON_ORDER, TYPE_LABELS } from "@/lib/pine/logic";

export type Ranks = Record<Seat, number | null>;
export const NO_RANKS: Ranks = { A: null, B: null, C: null };

/**
 * ある席の着順を選んだとき:
 * - 同じ着順がほかの席に付いていたら、その席と入れ替える (重複でエラーにしない)
 * - 2人の着順が決まったら、残りの1人に残りの着順を自動で入れる
 * 選んでいる着順をもう一度押すと外れる
 */
export function changeRank(prev: Ranks, seat: Seat, picked: number): Ranks {
  const next = { ...prev };
  const nv = prev[seat] === picked ? null : picked;
  next[seat] = nv;
  if (nv !== null) for (const t of SEATS) if (t !== seat && prev[t] === nv) next[t] = prev[seat];
  const filled = SEATS.filter((x) => next[x] !== null);
  if (filled.length === 2 && new Set(filled.map((x) => next[x])).size === 2) {
    const empty = SEATS.find((x) => next[x] === null)!;
    next[empty] = [1, 2, 3].find((r) => !filled.some((x) => next[x] === r))!;
  }
  return next;
}

export function TypeSeg({ value, onChange }: { value: string; onChange: (t: string) => void }) {
  return (
    <div className="seg types" role="group">
      {TYPE_BUTTON_ORDER.map((t) => (
        <button type="button" key={t} className={value === t ? "on" : undefined} aria-pressed={value === t} onClick={() => onChange(t)}>
          {TYPE_LABELS[t]}
        </button>
      ))}
    </div>
  );
}

export function RankRow({ label, value, onPick }: { label: string; value: number | null; onPick: (r: number) => void }) {
  return (
    <div className="rank-row">
      <div className="wlabel">{label}</div>
      <div className="seg ranks" role="group" aria-label={label}>
        {[1, 2, 3].map((r) => (
          <button type="button" key={r} className={value === r ? `on r${r}` : undefined} aria-pressed={value === r} onClick={() => onPick(r)}>
            {r}着
          </button>
        ))}
      </div>
    </div>
  );
}

export function MemoPills({ label, value, onChange }: { label: string; value: string[]; onChange: (v: string[]) => void }) {
  return (
    <div>
      <div className="wlabel">{label}</div>
      <div className="seg memo" role="group" aria-label={label}>
        {MEMO_OPTIONS.map((m) => {
          const on = value.includes(m);
          return (
            <button
              type="button"
              key={m}
              className={on ? "on" : undefined}
              aria-pressed={on}
              onClick={() => onChange(on ? value.filter((x) => x !== m) : MEMO_OPTIONS.filter((x) => x === m || value.includes(x)))}
            >
              {m}
              <br />−{NOTE_DISCOUNTS[m]}枚
            </button>
          );
        })}
      </div>
    </div>
  );
}

/** 保存ボタン (押すと沈み、保存が終わるまで中でリングが回る。保存できた直後は 1.2秒 ✓「保存しました」) */
export function SaveButton(props: { label: string; help: string; light?: boolean; busy: boolean; disabled: boolean; doneAt: number | null; onPress: () => void }) {
  const [done, setDone] = useState(false);
  const seen = useRef<number | null>(null);
  useEffect(() => {
    if (!props.doneAt || seen.current === props.doneAt) return;
    seen.current = props.doneAt;
    setDone(true);
    const t = setTimeout(() => setDone(false), 1200);
    return () => clearTimeout(t);
  }, [props.doneAt]);
  const cls = ["save", props.light && "light", props.busy && "busy", done && !props.busy && "done"].filter(Boolean).join(" ");
  return (
    <button
      type="button"
      className={cls}
      title={props.help}
      disabled={props.busy || done || props.disabled}
      aria-busy={props.busy}
      onTouchStart={() => {}}
      onClick={props.onPress}
    >
      <span className="face">
        <span className="ring" aria-hidden="true" />
        <svg className="check-mark" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M5 12.5l4.5 4.5L19 7.5" />
        </svg>
        <span aria-live="polite">{props.busy ? "保存中…" : done ? "保存しました" : props.label}</span>
      </span>
    </button>
  );
}

/** 押すと確認を出す欄などで使う「保存中…」付きのボタン */
export function ActBtn(props: { children: React.ReactNode; onClick: () => void | Promise<void>; primary?: boolean; keycap?: string; disabled?: boolean; title?: string }) {
  const [busy, setBusy] = useState(false);
  return (
    <button
      type="button"
      className={["btn", props.primary && "primary", props.keycap && `keycap ${props.keycap}`].filter(Boolean).join(" ")}
      disabled={busy || props.disabled}
      title={props.title}
      onClick={async () => {
        setBusy(true);
        try {
          await props.onClick();
        } finally {
          setBusy(false);
        }
      }}
    >
      {busy ? "保存中…" : props.children}
    </button>
  );
}
