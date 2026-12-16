import { Suspense } from "react";
import { TopNav } from "../ui";
import { Ranking } from "./ranking";

export const metadata = { title: "ランキング | ぱいん成績管理" };

export default function RankingPage({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  return (
    <>
      <TopNav current="/ranking" />
      <h1>ランキング</h1>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Ranking sp={searchParams} />
      </Suspense>
    </>
  );
}
