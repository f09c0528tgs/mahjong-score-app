"use client";

// 閲覧アプリの、押して動く共通の部品。選んだ値は URL (?period=…) に入れて、サーバーで画面を作り直す
// (Streamlit 版で選択を覚えていた session_state の代わり。URL を共有すると同じ画面が出る)
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { type ReactNode, useEffect, useState, useTransition } from "react";
import { NameSheet } from "@/app/input/name-sheet";

/** 読み込み中は、画面のいちばん上に細い帯を流す (選び直したあと、画面が変わるまでの間) */
export function usePendingBar(pending: boolean) {
  useEffect(() => {
    if (!pending) return;
    const el = document.documentElement;
    el.dataset.pending = String(Number(el.dataset.pending ?? 0) + 1);
    return () => {
      const n = Number(el.dataset.pending ?? 1) - 1;
      if (n > 0) el.dataset.pending = String(n);
      else delete el.dataset.pending;
    };
  }, [pending]);
}

export function useParam() {
  const router = useRouter();
  const path = usePathname();
  const sp = useSearchParams();
  const [pending, start] = useTransition();
  usePendingBar(pending);
  const set = (changes: Record<string, string | null>) => {
    const p = new URLSearchParams(sp.toString());
    for (const [k, v] of Object.entries(changes)) {
      if (v === null || v === "") p.delete(k);
      else p.set(k, v);
    }
    const q = p.toString();
    start(() => router.push(q ? `${path}?${q}` : path, { scroll: false }));
  };
  return { set, pending };
}

/** 選ぶ欄 (st.selectbox)。def を選ぶと URL から消す */
export function ParamSelect({
  label,
  name,
  value,
  options,
  def,
  labels,
}: {
  label: string;
  name: string;
  value: string;
  options: string[];
  def?: string;
  labels?: Record<string, string>;
}) {
  const { set, pending } = useParam();
  return (
    <label style={{ opacity: pending ? 0.6 : 1 }}>
      <div className="wlabel">{label}</div>
      <select
        value={value}
        onChange={(e) =>
          set({ [name]: e.target.value === def ? null : e.target.value })
        }
      >
        {options.map((o) => (
          <option key={o} value={o}>
            {labels?.[o] ?? o}
          </option>
        ))}
      </select>
    </label>
  );
}

/** 数を入れる欄 (st.number_input)。入れ終わったら (欄を離れたら) 反映 */
export function ParamNumber({
  label,
  name,
  value,
  def,
  min = 1,
  max,
}: {
  label: string;
  name: string;
  value: number;
  def: number;
  min?: number;
  max?: number;
}) {
  const { set, pending } = useParam();
  const [text, setText] = useState(String(value));
  const [shown, setShown] = useState(value);
  if (shown !== value) {
    setShown(value);
    setText(String(value));
  }
  const commit = () => {
    let n = Math.trunc(Number(text));
    if (!Number.isFinite(n)) n = value;
    n = Math.max(min, max ? Math.min(max, n) : n);
    setText(String(n));
    if (n !== value) set({ [name]: n === def ? null : String(n) });
  };
  return (
    <label style={{ opacity: pending ? 0.6 : 1 }}>
      <div className="wlabel">{label}</div>
      <input
        type="number"
        inputMode="numeric"
        min={min}
        max={max}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => e.key === "Enter" && commit()}
      />
    </label>
  );
}

/** つまみで数を選ぶ欄 (st.slider)。指を離したら反映 */
export function ParamSlider({
  label,
  name,
  value,
  def,
  min,
  max,
}: {
  label: string;
  name: string;
  value: number;
  def: number;
  min: number;
  max: number;
}) {
  const { set, pending } = useParam();
  const [cur, setCur] = useState(value);
  const [shown, setShown] = useState(value);
  if (shown !== value) {
    setShown(value);
    setCur(value);
  }
  const commit = () => {
    if (cur !== value) set({ [name]: cur === def ? null : String(cur) });
  };
  return (
    <label className="slider" style={{ opacity: pending ? 0.6 : 1 }}>
      <div className="wlabel">{label}</div>
      <div className="slider-val">{cur}</div>
      <input
        type="range"
        min={min}
        max={max}
        value={cur}
        onChange={(e) => setCur(Number(e.target.value))}
        onPointerUp={commit}
        onKeyUp={commit}
        onBlur={commit}
      />
      <div className="slider-ends">
        <span>{min}</span>
        <span>{max}</span>
      </div>
    </label>
  );
}

/** 期間 (開始日〜終了日) を選ぶ欄 (st.date_input の範囲) */
export function ParamDateRange({
  label,
  from,
  to,
  min,
  max,
  names = ["from", "to"],
}: {
  label: string;
  from: string;
  to: string;
  min: string;
  max: string;
  names?: [string, string];
}) {
  const { set, pending } = useParam();
  return (
    <div style={{ opacity: pending ? 0.6 : 1 }}>
      <div className="wlabel">{label}</div>
      <div className="date-range">
        <input
          type="date"
          aria-label="開始日"
          value={from}
          min={min}
          max={max}
          onChange={(e) =>
            e.target.value && set({ [names[0]]: e.target.value })
          }
        />
        <span>〜</span>
        <input
          type="date"
          aria-label="終了日"
          value={to}
          min={min}
          max={max}
          onChange={(e) =>
            e.target.value && set({ [names[1]]: e.target.value })
          }
        />
      </div>
    </div>
  );
}

/** 名前の情報 (名前を選ぶボトムシート用) */
export type NameInfo = {
  names: string[];
  types: Record<string, string>;
  recent: string[];
  month: string[];
};

/** 名前を選ぶ欄 (name_picker)。選んだ名前は URL に入れる。exclude はほかの欄で選んだ人 (一覧に出さない) */
export function ParamName({
  label,
  name,
  value,
  info,
  exclude = [],
  placeholder,
  clearLabel = "選択を外す",
  byType,
}: {
  label: string;
  name: string;
  value: string;
  info: NameInfo;
  exclude?: string[];
  placeholder?: string;
  clearLabel?: string;
  byType?: boolean;
}) {
  const { set, pending } = useParam();
  return (
    <div style={{ opacity: pending ? 0.6 : 1 }}>
      <NameSheet
        label={label}
        value={value || null}
        names={info.names.filter((n) => !exclude.includes(n))}
        types={info.types}
        recent={info.recent}
        month={info.month}
        taken={{}}
        title="名前を選ぶ"
        placeholder={placeholder}
        clearLabel={clearLabel}
        byType={byType}
        onPick={(n) => set({ [name]: n || null })}
      />
    </div>
  );
}

/** 1つ選ぶボタン (st.radio) */
export function ParamRadio({
  name,
  value,
  options,
  def,
}: {
  name: string;
  value: string;
  options: string[];
  def: string;
}) {
  const { set, pending } = useParam();
  return (
    <div
      className="radio"
      role="radiogroup"
      style={{ opacity: pending ? 0.6 : 1 }}
    >
      {options.map((o) => (
        <label key={o}>
          <input
            type="radio"
            checked={o === value}
            onChange={() => set({ [name]: o === def ? null : o })}
          />
          {o}
        </label>
      ))}
    </div>
  );
}

/** よく使う選び方を1回で決めるボタン (期間の「直近3か月」など)。set は URL の値で、null は元に戻す */
export function ParamPresets({
  label,
  items,
}: {
  label: string;
  items: { label: string; on: boolean; set: Record<string, string | null> }[];
}) {
  const { set, pending } = useParam();
  return (
    <div style={{ opacity: pending ? 0.6 : 1 }}>
      <div className="wlabel">{label}</div>
      <div className="chips">
        {items.map((x) => (
          <button
            type="button"
            key={x.label}
            aria-pressed={x.on}
            onClick={() => set(x.set)}
          >
            {x.label}
          </button>
        ))}
      </div>
    </div>
  );
}

/** 複数選ぶ欄 (st.multiselect)。押すと付け外し */
export function ParamMulti({
  label,
  name,
  values,
  options,
}: {
  label: string;
  name: string;
  values: string[];
  options: string[];
}) {
  const { set, pending } = useParam();
  const on = new Set(values);
  return (
    <div style={{ opacity: pending ? 0.6 : 1 }}>
      <div className="wlabel">{label}</div>
      <div className="chips">
        {options.map((o) => (
          <button
            type="button"
            key={o}
            aria-pressed={on.has(o)}
            onClick={() => {
              const next = on.has(o)
                ? values.filter((x) => x !== o)
                : [...values, o];
              set({ [name]: next.length ? next.join(",") : "-" });
            }}
          >
            {o}
          </button>
        ))}
      </div>
    </div>
  );
}

/** タブ (st.tabs)。選んだタブは、画面を作り直しても覚えている */
export function Tabs({
  labels,
  panels,
}: {
  labels: string[];
  panels: ReactNode[];
}) {
  const [cur, setCur] = useState(0);
  // 一度開いたタブだけを画面に作る (最初から全部作ると、ランキングでは部品が約9,000個になり、スマホで重い)。
  // 中身はもう届いているので、初めて開くタブもすぐ出る。開いたタブは残すので、中で選んだものも消えない
  const [opened, setOpened] = useState<Set<number>>(() => new Set([0]));
  const open = (i: number) => {
    setCur(i);
    if (!opened.has(i)) setOpened(new Set(opened).add(i));
  };
  return (
    <div>
      <div className="tabs-list" role="tablist">
        {labels.map((l, i) => (
          <button
            key={l}
            type="button"
            role="tab"
            aria-selected={i === cur}
            onClick={() => open(i)}
          >
            {l}
          </button>
        ))}
      </div>
      {panels.map((p, i) =>
        opened.has(i) || i === cur ? (
          <div key={i} role="tabpanel" className="tabs-panel" hidden={i !== cur}>
            {p}
          </div>
        ) : null,
      )}
    </div>
  );
}
