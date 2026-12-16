import { Suspense } from "react";
import { TopNav } from "../ui";
import { Profit, type SP } from "./profit";

export const metadata = { title: "収支管理 | ぱいん成績管理" };

export default function ProfitPage({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  return (
    <>
      <TopNav current="/profitpt" />
      <h1>収支管理</h1>
      <p className="caption">
        プレイヤーごとの月別収支(pt)を閲覧します。プラスは獲得、マイナスは支払いです。登録・修正はデータベースの{" "}
        <code>player_profits</code> 表に直接書き込んでください。
      </p>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Profit sp={searchParams} />
      </Suspense>
    </>
  );
}
