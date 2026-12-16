import { Suspense } from "react";
import { TopNav } from "../ui";
import { Monthly } from "./monthly";

export const metadata = { title: "月間成績 | ぱいん成績管理" };

export default function MonthlyPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  return (
    <>
      <TopNav current="/monthly" />
      <h1>月間成績</h1>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Monthly sp={searchParams} />
      </Suspense>
    </>
  );
}
