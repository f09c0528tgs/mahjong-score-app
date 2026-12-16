import Link from "next/link";
import { Suspense } from "react";
import { hhmm } from "@/lib/pine/logic";
import { allNames, loadView, nameSheetInfo } from "@/lib/pine/view-data";
import { dailyNo, type SP, str } from "../history/common";
import { Alert } from "../ui";
import { EditForm } from "./edit-form";

export const metadata = { title: "データ修正・削除 | ぱいん成績管理" };

/** 戻り先は、このアプリの中のページだけ (外のサイトへは飛ばさない) */
const safeBack = (b: string) => (b.startsWith("/") && !b.startsWith("//") ? b : "/");

async function Edit({ sp }: { sp: Promise<SP> }) {
  const q = await sp;
  const back = safeBack(str(q, "back"));
  const id = Number(str(q, "id"));
  const home = (
    <Link className="btn" href="/">
      🏠 ホームに戻る
    </Link>
  );
  if (!str(q, "id") || !Number.isInteger(id))
    return (
      <>
        <Alert kind="error">編集対象が選択されていません</Alert>
        {home}
      </>
    );
  const v = await loadView();
  const g = v.games.find((x) => x.id === id);
  if (!g)
    return (
      <>
        <Alert kind="error">データが見つかりません（削除された可能性があります）</Alert>
        {home}
      </>
    );
  const info = nameSheetInfo(v);
  const names = allNames(v);
  return (
    <>
      <div className="input-status-bar">
        <span className="isb-main">
          📝 編集中: No.{g.id}（{g.table}卓 この日の{dailyNo(v).get(g.id)}回目）
        </span>
        <span className="isb-sub">
          💾 保存済み ／ 卓: {g.table} ／ 時刻: {hhmm(g.at) || "-"}
        </span>
      </div>
      <Alert kind="info">📌 「更新する」「削除する」を押すと、すぐにデータベースに反映されます。</Alert>
      <EditForm
        key={`${g.id}:${v.key}`}
        game={g}
        back={back}
        info={{ names, types: info.types, recent: info.recent, month: info.month }}
      />
    </>
  );
}

export default function EditPage({ searchParams }: { searchParams: Promise<SP> }) {
  return (
    <>
      <h1>データ修正・削除</h1>
      <Suspense fallback={<div className="skel" aria-label="読み込み中" />}>
        <Edit sp={searchParams} />
      </Suspense>
    </>
  );
}
