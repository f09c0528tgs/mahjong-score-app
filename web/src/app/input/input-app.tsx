"use client";

// 入力アプリの外枠: 上の帯・4つの画面の切り替え・トースト・12時の自動の1日締め
// 4つの画面はずっと作ったままにして、見えるものだけ出す (切り替えて戻っても入れかけの内容が残るように)
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, useTransition } from "react";
import type { Snapshot } from "@/lib/pine/data";
import { hhmm } from "@/lib/pine/logic";
import { autoClosePreviousDay } from "./actions";
import { AppCtx } from "./ctx";
import { PageInput } from "./page-input";
import { PagePast, PageRegister, PageToday } from "./pages";

const NAV_PAGES = ["成績を付ける", "今日の着順表", "過去の着順表", "新規登録"] as const;
type Toast = { id: number; msg: string };

export function InputApp({ snap }: { snap: Snapshot }) {
  const router = useRouter();
  const [page, setPage] = useState<(typeof NAV_PAGES)[number]>(NAV_PAGES[0]);
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [, startTransition] = useTransition();
  const seq = useRef(0);

  const toast = useCallback((msg: string) => {
    const id = ++seq.current;
    setToasts((t) => [...t, { id, msg }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4000);
  }, []);
  const refresh = useCallback(() => startTransition(() => router.refresh()), [router]);

  // 1日締めをしないまま次の日の12時を過ぎていたら、前の営業日の1日締めを自動で記録する
  useEffect(() => {
    autoClosePreviousDay().then(({ closed }) => {
      if (!closed) return;
      const [, m, d] = closed.split("-").map(Number);
      toast(`${m}/${d} の1日締めがまだだったので、12時で自動で1日締めをしました`);
      refresh();
    });
  }, [toast, refresh]);

  // ほかの端末の入力も見えるよう、画面に戻ったときと1分ごとに読み直す
  useEffect(() => {
    const onVis = () => document.visibilityState === "visible" && refresh();
    document.addEventListener("visibilitychange", onVis);
    const t = setInterval(() => document.visibilityState === "visible" && refresh(), 60_000);
    return () => {
      document.removeEventListener("visibilitychange", onVis);
      clearInterval(t);
    };
  }, [refresh]);

  return (
    <AppCtx.Provider value={{ snap, toast, refresh }}>
      <div className="ia">
        <div className="toasts" aria-live="polite">
          {toasts.map((t) => (
            <div className="toast" key={t.id}>
              ✅ {t.msg}
            </div>
          ))}
        </div>
        <main className={"ia-main" + (page === "成績を付ける" || page === "新規登録" ? "" : " wide")}>
          <div className="brand-bar">
            <span>ぱいんりばー 成績入力</span>
            <span>更新 {hhmm(snap.now)}</span>
          </div>
          <nav className="nav" aria-label="画面">
            {NAV_PAGES.map((p) => (
              <button type="button" key={p} className={p === page ? "on" : undefined} aria-pressed={p === page} onClick={() => setPage(p)}>
                {p}
              </button>
            ))}
          </nav>
          <div className="page-fade" hidden={page !== "成績を付ける"}>
            <PageInput />
          </div>
          <div className="page-fade" hidden={page !== "今日の着順表"}>
            <PageToday />
          </div>
          <div className="page-fade" hidden={page !== "過去の着順表"}>
            <PagePast active={page === "過去の着順表"} />
          </div>
          <div className="page-fade" hidden={page !== "新規登録"}>
            <PageRegister />
          </div>
        </main>
      </div>
    </AppCtx.Provider>
  );
}
