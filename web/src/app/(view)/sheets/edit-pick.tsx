"use client";

// 「この回を修正」: 表の「回」の番号で選んで、修正の画面を開く
import Link from "next/link";
import { useState } from "react";

export function EditPick({
  label,
  options,
  back,
}: {
  label: string;
  options: { id: number; text: string }[];
  back: string;
}) {
  const [pick, setPick] = useState("");
  return (
    <div className="edit-pick">
      <label>
        <div className="wlabel">{label}</div>
        <select value={pick} onChange={(e) => setPick(e.target.value)}>
          <option value="" disabled>
            修正する回を選ぶ
          </option>
          {options.map((o) => (
            <option key={o.id} value={o.id}>
              {o.text}
            </option>
          ))}
        </select>
      </label>
      {pick ? (
        <Link
          className="btn"
          href={`/edit?id=${pick}&back=${encodeURIComponent(back)}`}
        >
          ✏️ この回を修正
        </Link>
      ) : (
        <button type="button" className="btn" disabled>
          ✏️ この回を修正
        </button>
      )}
    </div>
  );
}
