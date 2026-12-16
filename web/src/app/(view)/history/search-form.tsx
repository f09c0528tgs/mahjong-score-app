"use client";

// 詳細検索の条件 (日付・時間帯・プレイヤー)。「絞り込み」を押したときだけ URL に入れて検索する (Streamlit 版と同じ)
import { useState } from "react";
import { NameSheet } from "@/app/input/name-sheet";
import { type NameInfo, useParam } from "../params";
import { NONE, TIMES } from "./consts";


export function SearchForm({
  dates,
  info,
  date,
  time,
  player,
}: {
  dates: string[];
  info: NameInfo;
  date: string;
  time: string;
  player: string;
}) {
  const { set, pending } = useParam();
  const [d, setD] = useState(date);
  const [t, setT] = useState(time);
  const [p, setP] = useState(player);
  return (
    <div className="box stats-stack" style={{ opacity: pending ? 0.6 : 1 }}>
      <div className="cols3">
        <label>
          <div className="wlabel">📅 日付</div>
          <select value={d} onChange={(e) => setD(e.target.value)}>
            {[NONE, ...dates].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label>
          <div className="wlabel">⏰ 時間帯</div>
          <select value={t} onChange={(e) => setT(e.target.value)}>
            {TIMES.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <NameSheet
          label="👤 プレイヤー"
          value={p === NONE ? null : p}
          names={info.names}
          types={info.types}
          recent={info.recent}
          month={info.month}
          taken={{}}
          title="名前を選ぶ"
          placeholder={NONE}
          clearLabel="指定なしにする"
          onPick={(n) => setP(n || NONE)}
        />
      </div>
      <button
        type="button"
        className="btn primary"
        style={{ width: "100%" }}
        onClick={() =>
          set({
            d: d === NONE ? null : d,
            dt: t === "全日" ? null : t,
            p: p === NONE ? null : p,
          })
        }
      >
        🔍 絞り込み
      </button>
    </div>
  );
}
