"""
名前を選ぶボトムシート (画面の下から出る一覧) の部品。main.py と ranking_view.py の両方が使う。
ここには画面の部品 (HTML / CSS / JS) だけを置く。登録と、選んだ名前の扱いは各アプリの name_picker() にある。
直すと両方のアプリの画面が変わるので、両方で確認すること。
アプリごとに変える言葉は data で渡す (省くと入力アプリの言葉になる):
  title = シートの見出し / placeholder = 未選択のときの文字 / clear_label = 選択を外すボタン / none_text = 見つからないときの文
"""

NAME_SHEET_HTML = """
<div class="field">
  <div class="label" id="label"></div>
  <button type="button" class="open" id="open" aria-haspopup="dialog"><span id="value"></span><span class="arrow" aria-hidden="true">▾</span></button>
</div>
<dialog class="sheet" id="sheet" aria-labelledby="title">
  <div class="panel">
    <div class="head" id="head">
      <div class="grip" aria-hidden="true"></div>
      <div class="head-row">
        <div class="title" id="title" tabindex="-1" autofocus></div>
        <button type="button" class="text-btn" id="clear">空席にする</button>
        <button type="button" class="text-btn" id="close" aria-label="閉じる">✕</button>
      </div>
    </div>
    <input class="search" id="search" type="text" placeholder="名前で絞り込む" aria-label="名前で絞り込む"
           autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="done">
    <div class="tabs" id="tabs" role="group" aria-label="タイプで絞り込む">
      <div class="tab-row" id="tab-row"></div>
      <div class="tab-row thumb" id="thumb" aria-hidden="true"></div>
    </div>
    <div class="pages" id="pages"></div>
  </div>
</dialog>
"""

NAME_SHEET_CSS = """
* { box-sizing: border-box; }
button, input { font-family: inherit; -webkit-tap-highlight-color: transparent; }
.field, .sheet { font-family: "Zen Kaku Gothic New", "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans JP", Meiryo, sans-serif; color: #1d2320; }
.label { font-size: 14px; margin-bottom: 4px; }
.open {
    width: 100%; min-height: 48px; padding: 8px 14px; display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: #fbfbf7; color: #1d2320; border: 1px solid #cfd5cf; border-radius: 10px;
    font-size: 16px; font-weight: 700; text-align: left; cursor: pointer; overflow-wrap: anywhere;
}
.open.empty { color: #56605a; font-weight: 400; }
.open:active { background: #eef1ec; }
.arrow { color: #56605a; flex: none; }
button:focus-visible, .search:focus-visible { outline: 2px solid #1f4d3a; outline-offset: 1px; }

.sheet {
    position: fixed; inset: auto 0 var(--kb, 0px) 0; margin: 0 auto; padding: 0; border: none;
    width: 100%; max-width: 560px; height: min(78dvh, var(--vvh, 100dvh)); max-height: none;
    background: #eceee9; border-radius: 18px 18px 0 0; overflow: hidden;
}
.sheet[open] { animation: up 0.2s ease-out; }
.sheet::backdrop { background: rgba(29,35,32, 0.45); }
@keyframes up { from { transform: translateY(100%); } to { transform: translateY(0); } }
@media (prefers-reduced-motion: reduce) { .sheet[open] { animation: none; } }
.panel { height: 100%; display: flex; flex-direction: column; padding: 0 16px; }
.head { flex: none; touch-action: none; padding: 8px 0; }
.grip { width: 40px; height: 5px; border-radius: 99px; background: #9aa59d; margin: 0 auto 6px; }
.head-row { display: flex; align-items: center; gap: 8px; }
.title { flex: 1; font-size: 17px; font-weight: 800; outline: none; }
.text-btn {
    min-height: 44px; min-width: 44px; padding: 0 12px; border: none; border-radius: 10px; cursor: pointer;
    background: #d3d9d3; color: #1d2320; font-size: 14px; font-weight: 700;
}
.text-btn[hidden] { display: none; }
/* 16px より小さいと iPhone で入力時に画面が拡大される */
.search {
    flex: none; width: 100%; height: 48px; padding: 0 14px; margin-bottom: 8px; font-size: 16px;
    background: #fbfbf7; color: #1d2320; border: 1px solid #9aa59d; border-radius: 10px;
}
.search::placeholder { color: #56605a; opacity: 1; }
/* タイプの切り替えバー。白文字・緑の層 (.thumb) を同じ位置に重ね、見える範囲 (clip-path) だけを
   一覧のスライドに合わせて動かす。動いている途中でも、文字はどの位置でも読める */
.tabs {
    flex: none; position: relative; margin-bottom: 6px; border-radius: 12px; overflow: hidden;
    background: #d3d9d3; touch-action: none; user-select: none; -webkit-user-select: none;
}
.tab-row { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); }
.tab-row.thumb {
    position: absolute; inset: 0; pointer-events: none; background: #1f4d3a;
    clip-path: inset(3px calc(100% - (var(--pos, 0) + 1) * 100% / var(--n, 5) + 3px) 3px calc(var(--pos, 0) * 100% / var(--n, 5) + 3px) round 9px);
}
.tab {
    min-height: 48px; padding: 4px 0; border: none; border-radius: 12px; background: none; color: #1d2320; cursor: pointer;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    font-family: inherit; font-size: clamp(11px, 3.2vw, 14px); font-weight: 800; line-height: 1.3; white-space: nowrap; letter-spacing: -0.03em;
}
.tab small { font-size: 12px; font-weight: 700; letter-spacing: 0; }
.tab:focus-visible { outline-offset: -3px; }
.thumb .tab { color: #ffffff; }

/* タイプごとの一覧を横に並べ、左右にスライドすると1枚ずつ止まる */
.pages {
    flex: 1; min-height: 0; display: flex; overflow-x: auto; overflow-y: hidden;
    scroll-snap-type: x mandatory; overscroll-behavior: contain; scrollbar-width: none;
}
.pages::-webkit-scrollbar { display: none; }
.page {
    flex: 0 0 100%; min-width: 0; overflow-y: auto; overscroll-behavior-y: contain; -webkit-overflow-scrolling: touch;
    scroll-snap-align: start; scroll-snap-stop: always;
    padding: 2px 2px calc(16px + env(safe-area-inset-bottom));
}
.group { font-size: 13px; font-weight: 800; color: #56605a; margin: 10px 0 6px; }
.group:first-child { margin-top: 2px; }
/* ここから下は、最近打っていない人 */
.group.rest { margin-top: 18px; padding-top: 12px; border-top: 2px solid #717c74; }
.names { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.name {
    min-height: 52px; padding: 6px 10px; border: 2px solid transparent; border-radius: 12px; cursor: pointer;
    background: #fbfbf7; color: #1d2320; font-size: 16px; font-weight: 700; line-height: 1.3; overflow-wrap: anywhere;
}
.name:active { background: #eef1ec; }
.name.selected { background: #1f4d3a; border-color: #8fbfa6; color: #ffffff; }
.name small { display: block; font-size: 12px; font-weight: 700; color: #56605a; }
.name.selected small { color: #ffffff; }
.none { padding: 24px 0; text-align: center; font-size: 15px; color: #56605a; line-height: 1.7; }
"""

NAME_SHEET_JS = """
// 全角/半角・大文字/小文字・ひらがな/カタカナ・空白の違いを無視して比べる
const norm = (t) => t.normalize("NFKC").toLowerCase().replace(/\\s+/g, "")
    .replace(/[\\u30a1-\\u30f6]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60));

export default function (component) {
    const { data, parentElement, setTriggerValue } = component;
    const $ = (id) => parentElement.querySelector("#" + id);
    const sheet = $("sheet"), search = $("search"), openBtn = $("open"), head = $("head");
    const tabs = $("tabs"), tabRow = $("tab-row"), thumb = $("thumb"), pages = $("pages");
    const vv = window.visualViewport;

    const placeholder = data.placeholder || "名前を選択";
    // 画面に出す名前 (かっこの中の読みがなを除いたもの。無ければ名前そのまま)。絞り込みは元の名前 (読みがなでも探せる)
    const disp = (name) => (data.disp && data.disp[name]) || name;
    const showValue = (name) => {
        $("value").textContent = name ? disp(name) : placeholder;
        openBtn.classList.toggle("empty", !name);
        openBtn.setAttribute("aria-label", data.label + " " + (name ? disp(name) : placeholder));
    };
    const pick = (name) => {
        sheet.close();
        if (name === (data.value || "")) return;
        showValue(name);
        setTriggerValue("picked", { name });
    };
    const addGroup = (page, title, names, line) => {
        if (!names.length) return;
        const h = document.createElement("div");
        h.className = "group" + (line ? " rest" : "");
        h.textContent = title;
        const grid = document.createElement("div");
        grid.className = "names";
        for (const n of names) {
            const b = document.createElement("button");
            b.type = "button";
            b.className = "name" + (n === data.value ? " selected" : "");
            b.textContent = disp(n);
            if (n === data.value) b.setAttribute("aria-pressed", "true");
            if (data.taken[n]) {
                const s = document.createElement("small");
                s.textContent = data.taken[n] + "で選択中";
                b.appendChild(s);
            }
            b.onclick = () => pick(n);
            grid.appendChild(b);
        }
        page.append(h, grid);
    };
    const addNone = (page, text) => {
        const d = document.createElement("div");
        d.className = "none";
        d.textContent = text;
        page.appendChild(d);
    };
    const draw = () => {
        const q = norm(search.value);
        const hits = q ? data.names.filter((n) => norm(n).includes(q)) : data.names;
        // 上から 今日打った人 → 直近1ヶ月で打った人 → (線) → 最近打っていない人
        const today = new Set(data.recent);
        const month = data.month.filter((n) => !today.has(n));
        const active = [...data.recent, ...month];
        const activeSet = new Set(active);
        data.tabs.forEach((tab, i) => {
            const page = pages.children[i];
            const ok = (n) => !tab.type || data.types[n] === tab.type;
            const names = hits.filter(ok);
            for (const row of [tabRow, thumb]) row.children[i].lastChild.textContent = names.length + "人";
            page.replaceChildren();
            const shown = new Set(names);
            const on = (n) => shown.has(n);
            const rest = names.filter((n) => !activeSet.has(n));
            const line = rest.length < names.length;   // 線の上に誰もいなければ、線は引かない
            if (q) {
                addGroup(page, "見つかった人", active.filter(on));
                addGroup(page, "最近打っていない人", rest, line);
                if (!hits.length) addNone(page, data.none_text || "見つかりません。初めての人は「新規登録」タブで登録してください。");
                else if (!names.length) addNone(page, tab.label + "には見つかりません。ほかのタイプに " + hits.length + "人 います。");
            } else {
                addGroup(page, "今日打った人", data.recent.filter(on));
                addGroup(page, "直近1ヶ月で打った人", month.filter(on));
                addGroup(page, active.length ? "最近打っていない人" : "全員", rest, line);
                if (!names.length) addNone(page, tab.label + "の人はいません。");
            }
        });
        mark(true);
    };

    // ---- タイプの切り替え: 今どの一覧が見えているかは、横スクロールの位置だけで決める ----
    const last = data.tabs.length - 1;
    const pos = () => Math.min(last, Math.max(0, pages.clientWidth ? pages.scrollLeft / pages.clientWidth : 0));
    let current = -1;
    const mark = (force) => {
        thumb.style.setProperty("--pos", pos());
        const i = Math.round(pos());
        if (i === current && !force) return;
        current = i;
        [...tabRow.children].forEach((t, j) => t.setAttribute("aria-pressed", String(j === i)));
        // 見えていない一覧の名前には、Tab キーや読み上げで移動しないように
        [...pages.children].forEach((pg, j) => {
            pg.setAttribute("aria-hidden", String(j !== i));
            pg.querySelectorAll("button").forEach((b) => { b.tabIndex = j === i ? 0 : -1; });
        });
    };
    const goTo = (i) => {
        const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        pages.scrollTo({ left: i * pages.clientWidth, behavior: calm ? "auto" : "smooth" });
    };
    if (pages.children.length !== data.tabs.length) {
        thumb.style.setProperty("--n", data.tabs.length);
        for (const row of [tabRow, thumb]) {
            row.replaceChildren(...data.tabs.map((tab) => {
                const t = document.createElement(row === tabRow ? "button" : "div");
                if (row === tabRow) t.type = "button";
                t.className = "tab";
                t.append(tab.label, document.createElement("small"));
                return t;
            }));
        }
        pages.replaceChildren(...data.tabs.map(() => {
            const pg = document.createElement("div");
            pg.className = "page";
            return pg;
        }));
    }
    pages.onscroll = () => mark(false);
    [...tabRow.children].forEach((t, i) => { t.onclick = () => goTo(i); });   // キーボード・読み上げ用
    // バーは押しても、指でなぞっても切り替わる
    let dragTab = null;
    const tabAt = (x) => {
        const r = tabs.getBoundingClientRect();
        return Math.min(last, Math.max(0, Math.floor((x - r.left) / r.width * data.tabs.length)));
    };
    tabs.onpointerdown = (e) => {
        dragTab = tabAt(e.clientX);
        tabs.setPointerCapture(e.pointerId);
        goTo(dragTab);
    };
    tabs.onpointermove = (e) => {
        if (dragTab === null || tabAt(e.clientX) === dragTab) return;
        dragTab = tabAt(e.clientX);
        goTo(dragTab);
    };
    tabs.onpointerup = tabs.onpointercancel = () => { dragTab = null; };
    const toTop = () => { for (const pg of pages.children) pg.scrollTop = 0; };

    // キーボードが出たら、その上にシートを置き直す (iPhone は画面の高さが変わらないため)
    const fit = () => {
        if (!vv || !sheet.isConnected) return;
        sheet.style.setProperty("--kb", Math.max(0, window.innerHeight - vv.height - vv.offsetTop) + "px");
        sheet.style.setProperty("--vvh", (vv.height - 12) + "px");
    };

    $("label").textContent = data.label;
    $("title").textContent = data.title || data.label + "の名前";
    $("clear").textContent = data.clear_label || "空席にする";
    tabs.hidden = data.tabs.length < 2;   // 絞り込むタイプが無いときは、バーを出さない
    $("clear").hidden = !(data.can_clear && data.value);
    showValue(data.value);
    if (sheet.open) draw();

    openBtn.onclick = () => {
        search.value = "";
        draw();
        sheet.style.transform = "";
        fit();
        if (vv) { vv.onresize = fit; vv.onscroll = fit; }
        sheet.showModal();
        pages.scrollLeft = 0;   // いつも「すべて」から始める
        toTop();
        mark(true);
    };
    sheet.onclose = () => { if (vv) { vv.onresize = null; vv.onscroll = null; } };
    sheet.onclick = (e) => { if (e.target === sheet) sheet.close(); };   // 外側 (暗いところ) をタップ
    search.oninput = () => { draw(); toTop(); };
    search.onkeydown = (e) => { if (e.key === "Enter" && !e.isComposing) search.blur(); };
    $("close").onclick = () => sheet.close();
    $("clear").onclick = () => pick("");

    // 上の部分を下に引っぱると閉じる
    let startY = null;
    head.onpointerdown = (e) => {
        if (e.target.closest("button")) return;
        startY = e.clientY;
        head.setPointerCapture(e.pointerId);
    };
    head.onpointermove = (e) => {
        if (startY !== null) sheet.style.transform = "translateY(" + Math.max(0, e.clientY - startY) + "px)";
    };
    head.onpointerup = (e) => {
        if (startY === null) return;
        const moved = e.clientY - startY;
        startY = null;
        sheet.style.transform = "";
        if (moved > 80) sheet.close();
    };
    head.onpointercancel = () => { startY = null; sheet.style.transform = ""; };
}
"""
