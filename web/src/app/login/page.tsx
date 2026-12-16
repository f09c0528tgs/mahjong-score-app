import Link from "next/link";
import { Suspense } from "react";
import { LoginForm } from "./login-form";

async function Form({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  return <LoginForm next={next && next.startsWith("/") && !next.startsWith("//") ? next : "/staff"} />;
}

export default function LoginPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  return (
    <main className="page">
      <h1>スタッフ用ログイン</h1>
      <Suspense fallback={<p className="muted">読み込み中…</p>}>
        <Form searchParams={searchParams} />
      </Suspense>
      <p>
        <Link href="/">ホームへ戻る</Link>
      </p>
    </main>
  );
}
