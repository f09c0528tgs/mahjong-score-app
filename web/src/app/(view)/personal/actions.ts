"use server";

import { query } from "@/lib/db";
import { displayName } from "@/lib/pine/logic";

type Result = { ok: true; message: string } | { ok: false; error: string };

/** 個人記録 (最大飜数・役満回数) を更新する (Streamlit 版の「個人記録の更新」と同じ) */
export async function updateMemberRecord(name: string, maxHan: number, detail: string, date: string, yakuman: number): Promise<Result> {
  try {
    const rows = await query<{ id: number }>("SELECT id FROM members WHERE name = ?", [name]);
    if (!rows.length) return { ok: false, error: "メンバー登録されていません。入力アプリの「新規登録」から登録してください。" };
    // 記録日は「2026/02/20」「2026-2-20」「2026年2月20日」などを受け付ける。空なら記録日なし
    let on: string | null = null;
    const t = date.normalize("NFKC").trim();
    if (t) {
      const m = /^(\d{4})\D+(\d{1,2})\D+(\d{1,2})\D*$/.exec(t);
      const d = m ? new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])) : null;
      if (!m || !d || d.getUTCMonth() !== +m[2] - 1 || d.getUTCDate() !== +m[3])
        return { ok: false, error: "記録日は「2026/02/20」のように書いてください" };
      on = `${m[1]}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
    }
    await query("UPDATE members SET max_han = ?, max_han_detail = ?, max_han_on = ?, yakuman_count = ? WHERE id = ?", [
      Math.max(0, Math.trunc(maxHan) || 0), detail.trim(), on, Math.max(0, Math.trunc(yakuman) || 0), rows[0].id,
    ]);
    return { ok: true, message: `✅ ${displayName(name)}さんの記録を更新しました！` };
  } catch (e) {
    return { ok: false, error: `更新できませんでした: ${e instanceof Error ? e.message : String(e)}` };
  }
}
