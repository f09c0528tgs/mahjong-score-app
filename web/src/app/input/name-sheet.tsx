"use client";

// 名前を選ぶボトムシート (Streamlit 版 name_sheet.py と同じ見た目・動き)。
// 押すと画面の下から一覧が出る。上から 今日打った人 → 直近1ヶ月で打った人 → (線) → 最近打っていない人。
// タイプのバーを押す・なぞる、または一覧を左右にスライドするとタイプで絞り込める。上の部分を下に引っぱると閉じる。
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { displayNames, TYPE_BUTTON_ORDER, TYPE_LABELS } from "@/lib/pine/logic";
import "./name-sheet.css";

// 全角/半角・大文字/小文字・ひらがな/カタカナ・空白の違いを無視して比べる
const norm = (t: string) =>
  t.normalize("NFKC").toLowerCase().replace(/\s+/g, "").replace(/[ァ-ヶ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60));

const ALL_TABS = [{ type: "", label: "すべて" }, ...TYPE_BUTTON_ORDER.map((t) => ({ type: t as string, label: TYPE_LABELS[t] }))];

export function NameSheet(props: {
  label: string;
  value: string | null;
  names: string[];
  types: Record<string, string>;
  recent: string[];
  month: string[];
  taken: Record<string, string>;
  canClear?: boolean;
  title?: string; // シートの見出し (無ければ「〇〇の名前」)
  placeholder?: string; // 選んでいないときの文字 (無ければ「名前を選択」)
  clearLabel?: string; // 選択を外すボタンの文字 (無ければ「空席にする」)
  byType?: boolean; // false ならタイプの絞り込みを出さない (「すべて」だけ)
  onPick: (name: string | null) => void;
}) {
  const { label, value, names, types, taken, canClear = true, onPick } = props;
  const TABS = props.byType === false ? ALL_TABS.slice(0, 1) : ALL_TABS;
  const title = props.title ?? `${label}の名前`;
  const sheet = useRef<HTMLDialogElement>(null);
  const pages = useRef<HTMLDivElement>(null);
  const tabs = useRef<HTMLDivElement>(null);
  const thumb = useRef<HTMLDivElement>(null);
  const [q, setQ] = useState("");
  const [cur, setCur] = useState(0);
  const [drag, setDrag] = useState(0);
  // 名前の一覧は、シートを開いている間だけ作る (閉じている間も作ると、3席×5タイプ×全員で部品が数千個になり、
  // 入力画面のどのボタンを押しても重くなる)
  const [shown, setShown] = useState(false);
  const disp = useMemo(() => displayNames(names), [names]);
  const d = (n: string) => disp[n] ?? n;
  const known = useMemo(() => new Set(names), [names]);
  const recent = props.recent.filter((n) => known.has(n));
  const month = props.month.filter((n) => known.has(n));

  const last = TABS.length - 1;
  const pos = () => {
    const p = pages.current;
    return Math.min(last, Math.max(0, p && p.clientWidth ? p.scrollLeft / p.clientWidth : 0));
  };
  const mark = () => {
    thumb.current?.style.setProperty("--pos", String(pos()));
    setCur(Math.round(pos()));
  };
  const goTo = (i: number) => {
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    pages.current?.scrollTo({ left: i * (pages.current?.clientWidth ?? 0), behavior: calm ? "auto" : "smooth" });
  };

  // キーボードが出たら、その上にシートを置き直す (iPhone は画面の高さが変わらないため)
  const fit = useCallback(() => {
    const vv = window.visualViewport;
    const el = sheet.current;
    if (!vv || !el) return;
    el.style.setProperty("--kb", Math.max(0, window.innerHeight - vv.height - vv.offsetTop) + "px");
    el.style.setProperty("--vvh", vv.height - 12 + "px");
  }, []);
  const open = () => {
    setQ("");
    const el = sheet.current!;
    el.style.transform = "";
    fit();
    window.visualViewport?.addEventListener("resize", fit);
    window.visualViewport?.addEventListener("scroll", fit);
    setShown(true);
    el.showModal();
  };
  // 一覧ができてから、いつも「すべて」のいちばん上から始める
  useEffect(() => {
    if (!shown) return;
    if (pages.current) pages.current.scrollLeft = 0;
    toTop();
    mark();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [shown]);
  const close = () => sheet.current?.close();
  const toTop = () => {
    for (const pg of Array.from(pages.current?.children ?? [])) (pg as HTMLElement).scrollTop = 0;
  };
  const pick = (name: string) => {
    close();
    if (name === (value ?? "")) return;
    onPick(name || null);
  };
  useEffect(() => {
    const el = sheet.current;
    if (!el) return;
    const onClose = () => {
      setShown(false);
      window.visualViewport?.removeEventListener("resize", fit);
      window.visualViewport?.removeEventListener("scroll", fit);
    };
    el.addEventListener("close", onClose);
    return () => el.removeEventListener("close", onClose);
  }, [fit]);

  // バーは押しても、指でなぞっても切り替わる
  const dragTab = useRef<number | null>(null);
  const tabAt = (x: number) => {
    const r = tabs.current!.getBoundingClientRect();
    return Math.min(last, Math.max(0, Math.floor(((x - r.left) / r.width) * TABS.length)));
  };
  // 上の部分を下に引っぱると閉じる
  const startY = useRef<number | null>(null);

  const nq = norm(q);
  const hits = nq ? names.filter((n) => norm(n).includes(nq)) : names;
  const today = new Set(recent);
  const monthOnly = month.filter((n) => !today.has(n));
  const active = [...recent, ...monthOnly];
  const activeSet = new Set(active);

  const group = (title: string, list: string[], line = false) =>
    list.length ? (
      <div key={title}>
        <div className={"group" + (line ? " rest" : "")}>{title}</div>
        <div className="names">
          {list.map((n) => (
            <button
              type="button"
              key={n}
              className={"name" + (n === value ? " selected" : "")}
              aria-pressed={n === value ? true : undefined}
              onClick={() => pick(n)}
            >
              {d(n)}
              {taken[n] && <small>{taken[n]}で選択中</small>}
            </button>
          ))}
        </div>
      </div>
    ) : null;

  const counts = TABS.map((tab) => hits.filter((n) => !tab.type || types[n] === tab.type).length);

  return (
    <div className="ns">
      <div className="field">
        <div className="label">{label}</div>
        <button
          type="button"
          className={"open" + (value ? "" : " empty")}
          aria-haspopup="dialog"
          aria-label={`${label} ${value ? d(value) : (props.placeholder ?? "名前を選択")}`}
          onClick={open}
        >
          <span>{value ? d(value) : (props.placeholder ?? "名前を選択")}</span>
          <span className="arrow" aria-hidden="true">
            ▾
          </span>
        </button>
      </div>
      <dialog
        className="sheet"
        ref={sheet}
        aria-label={title}
        onClick={(e) => {
          if (e.target === sheet.current) close(); // 外側 (暗いところ) をタップ
        }}
        style={drag ? { transform: `translateY(${drag}px)` } : undefined}
      >
        <div className="panel">
          <div
            className="head"
            onPointerDown={(e) => {
              if ((e.target as HTMLElement).closest("button")) return;
              startY.current = e.clientY;
              e.currentTarget.setPointerCapture(e.pointerId);
            }}
            onPointerMove={(e) => {
              if (startY.current !== null) setDrag(Math.max(0, e.clientY - startY.current));
            }}
            onPointerUp={(e) => {
              if (startY.current === null) return;
              const moved = e.clientY - startY.current;
              startY.current = null;
              setDrag(0);
              if (moved > 80) close();
            }}
            onPointerCancel={() => {
              startY.current = null;
              setDrag(0);
            }}
          >
            <div className="grip" aria-hidden="true" />
            <div className="head-row">
              <div className="title" tabIndex={-1} autoFocus>
                {title}
              </div>
              {canClear && value && (
                <button type="button" className="text-btn" onClick={() => pick("")}>
                  {props.clearLabel ?? "空席にする"}
                </button>
              )}
              <button type="button" className="text-btn" aria-label="閉じる" onClick={close}>
                ✕
              </button>
            </div>
          </div>
          <input
            className="search"
            type="text"
            placeholder="名前で絞り込む"
            aria-label="名前で絞り込む"
            autoComplete="off"
            autoCapitalize="off"
            spellCheck={false}
            enterKeyHint="done"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              toTop();
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.nativeEvent.isComposing) (e.target as HTMLInputElement).blur();
            }}
          />
          <div
            className="tabs"
            ref={tabs}
            role="group"
            aria-label="タイプで絞り込む"
            onPointerDown={(e) => {
              dragTab.current = tabAt(e.clientX);
              e.currentTarget.setPointerCapture(e.pointerId);
              goTo(dragTab.current);
            }}
            onPointerMove={(e) => {
              if (dragTab.current === null || tabAt(e.clientX) === dragTab.current) return;
              dragTab.current = tabAt(e.clientX);
              goTo(dragTab.current);
            }}
            onPointerUp={() => (dragTab.current = null)}
            onPointerCancel={() => (dragTab.current = null)}
          >
            <div className="tab-row">
              {TABS.map((t, i) => (
                <button type="button" className="tab" key={t.label} aria-pressed={i === cur} onClick={() => goTo(i)}>
                  {t.label}
                  <small>{counts[i]}人</small>
                </button>
              ))}
            </div>
            <div className="tab-row thumb" ref={thumb} aria-hidden="true" style={{ ["--n" as string]: TABS.length }}>
              {TABS.map((t, i) => (
                <div className="tab" key={t.label}>
                  {t.label}
                  <small>{counts[i]}人</small>
                </div>
              ))}
            </div>
          </div>
          <div className="pages" ref={pages} onScroll={mark}>
            {shown && TABS.map((tab, i) => {
              const list = hits.filter((n) => !tab.type || types[n] === tab.type);
              const shown = new Set(list);
              const on = (n: string) => shown.has(n);
              const rest = list.filter((n) => !activeSet.has(n));
              const line = rest.length < list.length; // 線の上に誰もいなければ、線は引かない
              return (
                <div className="page" key={tab.label} aria-hidden={i !== cur} inert={i !== cur}>
                  {nq ? (
                    <>
                      {group("見つかった人", active.filter(on))}
                      {group("最近打っていない人", rest, line)}
                      {!hits.length && <div className="none">見つかりません。初めての人は「新規登録」で登録してください。</div>}
                      {hits.length > 0 && !list.length && (
                        <div className="none">
                          {tab.label}には見つかりません。ほかのタイプに {hits.length}人 います。
                        </div>
                      )}
                    </>
                  ) : (
                    <>
                      {group("今日打った人", recent.filter(on))}
                      {group("直近1ヶ月で打った人", monthOnly.filter(on))}
                      {group(active.length ? "最近打っていない人" : "全員", rest, line)}
                      {!list.length && <div className="none">{tab.label}の人はいません。</div>}
                    </>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </dialog>
    </div>
  );
}
