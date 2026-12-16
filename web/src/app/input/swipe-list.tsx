"use client";

// 今日の記録の一覧。行を左にスワイプ (またはタップ) すると「直す」「消す」が出る (Streamlit 版の SWIPE_JS と同じ動き)
// 指の動きは、Streamlit 版と同じく画面の部品 (DOM) に直接つける
import { useEffect, useRef, useState } from "react";

export type SwipeRow = { gno: number; no: number; time: string; text: string; memo: string };
const OPEN = 144; // 開いたときにずらす幅 (ボタン2つ分)

export function SwipeList({ rows, selected, onAct }: { rows: SwipeRow[]; selected: number | null; onAct: (act: "fix" | "delete", gno: number) => void }) {
  const list = useRef<HTMLUListElement>(null);
  // 中身が変わったときだけ、行を作り直して上から少しずつずらして出す
  const sig = rows.map((r) => `${r.gno}:${r.text}:${r.memo}`).join("|");
  const [ver, setVer] = useState({ sig, n: 0 });
  if (ver.sig !== sig) setVer({ sig, n: ver.n + 1 });

  useEffect(() => {
    const ul = list.current;
    if (!ul) return;
    let openRow: HTMLElement | null = null;
    const timers = new Map<HTMLElement, number>();
    const front = (el: HTMLElement) => el.querySelector(".front") as HTMLElement;
    const close = (el: HTMLElement | null) => {
      if (!el) return;
      front(el).style.transform = "";
      el.classList.remove("open");
      el.classList.add("moving"); // 閉じる動き (0.2秒) が終わってから裏のボタンを隠す
      clearTimeout(timers.get(el));
      timers.set(el, window.setTimeout(() => el.classList.remove("moving"), 240));
    };
    const open = (el: HTMLElement) => {
      if (openRow && openRow !== el) close(openRow);
      clearTimeout(timers.get(el));
      el.classList.remove("moving");
      front(el).style.transform = `translateX(-${OPEN}px)`;
      el.classList.add("open");
      openRow = el;
    };
    const offs: (() => void)[] = [];
    for (const el of Array.from(ul.querySelectorAll<HTMLElement>(".row"))) {
      const fr = front(el);
      let x0: number | null = null, y0 = 0, dx = 0, base = 0, dragging = false, dragged = false;
      const down = (e: PointerEvent) => {
        x0 = e.clientX;
        y0 = e.clientY;
        dx = 0;
        dragging = false;
        base = el.classList.contains("open") ? -OPEN : 0;
      };
      const move = (e: PointerEvent) => {
        if (x0 === null) return;
        const mx = e.clientX - x0, my = e.clientY - y0;
        if (!dragging) {
          if (Math.abs(mx) < 8 || Math.abs(mx) < Math.abs(my)) {
            if (Math.abs(my) > 10) x0 = null; // 縦のスクロール
            return;
          }
          dragging = true;
          fr.classList.add("drag");
          el.classList.add("moving");
          clearTimeout(timers.get(el));
          fr.setPointerCapture(e.pointerId);
        }
        dx = mx;
        fr.style.transform = `translateX(${Math.max(-OPEN - 24, Math.min(0, base + dx))}px)`;
      };
      const end = () => {
        if (x0 === null) return;
        x0 = null;
        fr.classList.remove("drag");
        if (!dragging) return;
        if (base + dx < -OPEN / 2) open(el);
        else {
          close(el);
          if (openRow === el) openRow = null;
        }
        dragged = true;
        setTimeout(() => (dragged = false), 50);
      };
      const toggle = () => {
        if (dragged) return;
        if (el.classList.contains("open")) {
          close(el);
          openRow = null;
        } else open(el);
      };
      const key = (e: KeyboardEvent) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          toggle();
        }
      };
      fr.addEventListener("pointerdown", down);
      fr.addEventListener("pointermove", move);
      fr.addEventListener("pointerup", end);
      fr.addEventListener("pointercancel", end);
      fr.addEventListener("click", toggle);
      fr.addEventListener("keydown", key);
      offs.push(() => {
        fr.removeEventListener("pointerdown", down);
        fr.removeEventListener("pointermove", move);
        fr.removeEventListener("pointerup", end);
        fr.removeEventListener("pointercancel", end);
        fr.removeEventListener("click", toggle);
        fr.removeEventListener("keydown", key);
      });
    }
    return () => {
      offs.forEach((f) => f());
      timers.forEach((t) => clearTimeout(t));
    };
  }, [ver.n]);

  // 選んだ行の色 (クラスは画面の部品に直接つける。React が作り直すと開いた状態が消えるため)。選び直したら開いた行は閉じる
  useEffect(() => {
    for (const el of Array.from(list.current?.querySelectorAll<HTMLElement>(".row") ?? [])) {
      el.classList.toggle("sel", Number(el.dataset.gno) === selected);
      el.classList.remove("open", "moving");
      (el.querySelector(".front") as HTMLElement).style.transform = "";
    }
  }, [selected, ver.n]);

  return (
    <div>
      <div className="hint">行を左にスワイプ（またはタップ）すると「直す」「消す」が出ます</div>
      <ul className="swipe" ref={list}>
        {rows.map((r, i) => (
          <li key={`${ver.n}-${r.gno}`} data-gno={r.gno} className="row rise" style={{ animationDelay: `${Math.min(i, 10) * 35}ms` }}>
            <div className="acts">
              <button type="button" className="fix" onClick={() => onAct("fix", r.gno)}>
                直す
              </button>
              <button type="button" className="del" onClick={() => onAct("delete", r.gno)}>
                消す
              </button>
            </div>
            <div className="front" role="button" tabIndex={0} aria-label={`${r.no}回目 ${r.time} ${r.text}。押すと直す・消すが出ます`}>
              <span className="no">
                {r.no}回目<small>{r.time}</small>
              </span>
              <span className="txt">
                {r.text}
                {r.memo && <span className="memo">{r.memo}</span>}
              </span>
              <span className="chev" aria-hidden="true">
                ‹
              </span>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
