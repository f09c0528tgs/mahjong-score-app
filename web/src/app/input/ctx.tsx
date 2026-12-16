"use client";

// 入力アプリ全体で使うもの: データ一式・トースト (上から下りてくるお知らせ)・データの読み直し
import { createContext, useContext } from "react";
import type { Snapshot } from "@/lib/pine/data";

export type Ctx = {
  snap: Snapshot;
  toast: (msg: string) => void;
  /** 書き込んだあとに最新のデータを読み直す */
  refresh: () => void;
};

export const AppCtx = createContext<Ctx | null>(null);
export const useApp = () => useContext(AppCtx)!;

/** 型 { ok, error } の返事を受け取り、失敗なら例外にする */
export function must<T extends { ok: boolean }>(r: T): Extract<T, { ok: true }> {
  if (!r.ok) throw new Error((r as unknown as { error: string }).error);
  return r as Extract<T, { ok: true }>;
}
export const errText = (e: unknown) => (e instanceof Error ? e.message : String(e));
