import { Suspense } from "react";
import { loadView } from "@/lib/pine/view-data";
import type { SP } from "../history/common";
import { Versus2 } from "../history/versus";
import { Alert, TopNav } from "../ui";

export const metadata = { title: "2人対戦データ | ぱいん成績管理" };

async function Body({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const v = await loadView();
  if (!v.games.length) return <Alert>データがありません</Alert>;
  return <Versus2 v={v} q={q} />;
}

export default function Versus2Page({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  return (
    <>
      <TopNav current="/versus2" />
      <h1>2人対戦データ</h1>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Body sp={searchParams} />
      </Suspense>
    </>
  );
}
