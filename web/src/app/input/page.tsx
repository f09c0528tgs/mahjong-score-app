import type { Metadata } from "next";
import { Suspense } from "react";
import { loadInputSnapshot } from "@/lib/pine/data";
import { InputApp } from "./input-app";
import "./input.css";

export const metadata: Metadata = { title: "ぱいんりばー 成績入力" };

// 入力アプリ。データは毎回データベースから読む (読んでいる間は「データ読込中...」)
export default function InputPage() {
  return (
    <Suspense
      fallback={
        <div className="ia">
          <main className="ia-main">
            <p className="caption">データ読込中...</p>
          </main>
        </div>
      }
    >
      <Loader />
    </Suspense>
  );
}

async function Loader() {
  let snap: Awaited<ReturnType<typeof loadInputSnapshot>>;
  try {
    snap = await loadInputSnapshot();
  } catch (e) {
    return <LoadError msg={e instanceof Error ? e.message : String(e)} />;
  }
  return <InputApp snap={snap} />;
}

function LoadError({ msg }: { msg: string }) {
  return (
    <div className="ia">
      <main className="ia-main">
        <div className="alert error">データを読めませんでした: {msg}</div>
      </main>
    </div>
  );
}
