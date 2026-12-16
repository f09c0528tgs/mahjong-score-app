import { Suspense } from "react";
import { TopNav } from "../ui";
import { Sheets } from "./sheets";

export const metadata = { title: "過去の着順表 | ぱいん成績管理" };

export default function SheetsPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  return (
    <>
      <TopNav current="/sheets" />
      <h1>過去の着順表</h1>
      <p className="caption">
        日付を選ぶと、その日の対局が紙の着順表と同じ形式で表示されます。
      </p>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Sheets sp={searchParams} />
      </Suspense>
    </>
  );
}
