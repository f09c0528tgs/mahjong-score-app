import { Suspense } from "react";
import { TopNav } from "../ui";
import { Personal } from "./personal";

export const metadata = { title: "個人成績 | ぱいん成績管理" };

export default function PersonalPage({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  return (
    <>
      <TopNav current="/personal" />
      <h1>個人成績</h1>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Personal sp={searchParams} />
      </Suspense>
    </>
  );
}
