import Link from "next/link";
import { Suspense } from "react";
import { requireStaff } from "@/lib/staff";
import { logout } from "../login/actions";

// ログインの確認は、表示のたびに cookie を見るので Suspense の中で行う
async function StaffMenu() {
  await requireStaff("/staff");
  return (
    <>
      <ul className="list">
        {["成績を付ける", "今日の着順表", "集金", "締め", "消したデータ一覧", "新規登録"].map((t) => (
          <li key={t}>
            {t}
            <span className="soon">準備中</span>
          </li>
        ))}
      </ul>
      <form action={logout} style={{ marginTop: 16 }}>
        <button className="btn">ログアウト</button>
      </form>
    </>
  );
}

export default function StaffPage() {
  return (
    <main className="page">
      <h1>スタッフ用</h1>
      <Suspense fallback={<p className="muted">読み込み中…</p>}>
        <StaffMenu />
      </Suspense>
      <p>
        <Link href="/">ホームへ戻る</Link>
      </p>
    </main>
  );
}
