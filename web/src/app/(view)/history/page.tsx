import { Suspense } from "react";
import { loadView } from "@/lib/pine/view-data";
import { Tabs } from "../params";
import { Alert, TopNav } from "../ui";
import type { SP } from "./common";
import { Overview } from "./overview";
import { Shop } from "./shop";
import { Versus2, Versus3 } from "./versus";

export const metadata = { title: "過去データ参照 | ぱいん成績管理" };

async function History({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const v = await loadView();
  if (!v.games.length) return <Alert>データがありません</Alert>;
  return (
    <Tabs
      labels={[
        "📈 期間統計・詳細検索",
        "🏪 店舗データ分析",
        "👥 2人対戦データ",
        "👥👤 3人対戦データ",
      ]}
      panels={[
        <div key="o" className="stats-stack">
          <Overview v={v} q={q} />
        </div>,
        <div key="s" className="stats-stack">
          <Shop v={v} q={q} />
        </div>,
        <div key="2" className="stats-stack">
          <Versus2 v={v} q={q} prefix="v2" />
        </div>,
        <div key="3" className="stats-stack">
          <Versus3 v={v} q={q} prefix="v3" />
        </div>,
      ]}
    />
  );
}

export default function HistoryPage({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  return (
    <>
      <TopNav current="/history" />
      <h1>過去データ参照</h1>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <History sp={searchParams} />
      </Suspense>
    </>
  );
}
