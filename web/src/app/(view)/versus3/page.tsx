import { Suspense } from "react";
import { loadView } from "@/lib/pine/view-data";
import type { SP } from "../history/common";
import { Versus3 } from "../history/versus";
import { Alert, TopNav } from "../ui";

export const metadata = { title: "3人対戦データ | ぱいん成績管理" };

async function Body({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const v = await loadView();
  if (!v.games.length) return <Alert>データがありません</Alert>;
  return <Versus3 v={v} q={q} />;
}

export default function Versus3Page({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  return (
    <>
      <TopNav current="/versus3" />
      <h1>3人対戦データ</h1>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Body sp={searchParams} />
      </Suspense>
    </>
  );
}
