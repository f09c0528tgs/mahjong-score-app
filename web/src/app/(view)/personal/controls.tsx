"use client";

// 個人成績の、押して動く部品 (名前・期間・時間帯を選ぶ、タブ、個人記録の更新)
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { type ReactNode, useState, useTransition } from "react";
import { NameSheet } from "@/app/input/name-sheet";
import { updateMemberRecord } from "./actions";

/** URL の ?name=…&month=… を書き換えて画面を作り直す */
function useParam() {
  const router = useRouter();
  const path = usePathname();
  const sp = useSearchParams();
  const [pending, start] = useTransition();
  const set = (changes: Record<string, string | null>) => {
    const p = new URLSearchParams(sp.toString());
    for (const [k, v] of Object.entries(changes)) {
      if (v === null || v === "") p.delete(k);
      else p.set(k, v);
    }
    start(() => router.push(`${path}?${p.toString()}`, { scroll: false }));
  };
  return { set, pending };
}

export function PlayerPicker(props: { label: string; value: string; names: string[]; types: Record<string, string>; recent: string[]; month: string[] }) {
  const { set, pending } = useParam();
  return (
    <div style={{ opacity: pending ? 0.6 : 1 }}>
      <NameSheet
        {...props}
        taken={{}}
        canClear={false}
        title="名前を選ぶ"
        onPick={(n) => n && set({ name: n, month: null, time: null })}
      />
    </div>
  );
}

export function Filters({ months, month, time }: { months: string[]; month: string; time: string }) {
  const { set, pending } = useParam();
  return (
    <div className="field-row" style={{ opacity: pending ? 0.6 : 1 }}>
      <label>
        <div className="wlabel">📅 期間</div>
        <select value={month} onChange={(e) => set({ month: e.target.value === "全期間" ? null : e.target.value })}>
          {["全期間", ...months].map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
      </label>
      <label>
        <div className="wlabel">⏰ 時間帯</div>
        <select value={time} onChange={(e) => set({ time: e.target.value === "全日" ? null : e.target.value })}>
          {["全日", "9:00-21:00", "21:00-33:00(翌9:00)"].map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
      </label>
    </div>
  );
}

export function Tabs({ labels, panels }: { labels: string[]; panels: ReactNode[] }) {
  const [cur, setCur] = useState(0);
  return (
    <div>
      <div className="tabs-list" role="tablist">
        {labels.map((l, i) => (
          <button key={l} type="button" role="tab" aria-selected={i === cur} onClick={() => setCur(i)}>
            {l}
          </button>
        ))}
      </div>
      {panels.map((p, i) => (
        <div key={i} role="tabpanel" className="tabs-panel" hidden={i !== cur}>
          {p}
        </div>
      ))}
    </div>
  );
}

/** 個人記録の更新 (最大飜数・役満回数) */
export function RecordForm(props: { name: string; registered: boolean; maxHan: number; detail: string; date: string; yakuman: number }) {
  const router = useRouter();
  const [maxHan, setMaxHan] = useState(props.maxHan);
  const [detail, setDetail] = useState(props.detail);
  const [date, setDate] = useState(props.date);
  const [yakuman, setYakuman] = useState(props.yakuman);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [pending, start] = useTransition();
  return (
    <form
      className="stats-stack"
      onSubmit={(e) => {
        e.preventDefault();
        start(async () => {
          const r = await updateMemberRecord(props.name, maxHan, detail, date, yakuman);
          setMsg(r.ok ? { ok: true, text: r.message } : { ok: false, text: r.error });
          if (r.ok) router.refresh();
        });
      }}
    >
      <div className="cols2">
        <div className="stats-stack">
          <label>
            <div className="wlabel">最大飜数</div>
            <input type="number" min={0} value={maxHan} onChange={(e) => setMaxHan(Math.max(0, Number(e.target.value) || 0))} />
          </label>
          <label>
            <div className="wlabel">最大飜数詳細 (役名など)</div>
            <input type="text" value={detail} onChange={(e) => setDetail(e.target.value)} />
          </label>
          <label>
            <div className="wlabel">記録日 (例: 2026/02/20)</div>
            <input type="text" value={date} onChange={(e) => setDate(e.target.value)} />
          </label>
        </div>
        <label>
          <div className="wlabel">役満回数</div>
          <input type="number" min={0} value={yakuman} onChange={(e) => setYakuman(Math.max(0, Number(e.target.value) || 0))} />
        </label>
      </div>
      <div>
        <button type="submit" className="btn primary" disabled={pending}>
          💾 更新する
        </button>
      </div>
      {msg && <div className={`alert ${msg.ok ? "success" : "error"}`}>{msg.text}</div>}
    </form>
  );
}
