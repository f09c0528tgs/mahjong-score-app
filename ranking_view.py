"""
ぱいんりばー 成績入力・着順表 専用アプリ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3画面のシンプルな入力・閲覧アプリ:
  1. 📝 成績を付ける    - 対局結果を入力 (名前→タイプ自動選択・連続入力対応)
  2. 📋 今日の着順表    - 今日の対局を紙の着順表風に表示
  3. 📆 過去の着順表    - 日付を選んで過去の着順表を表示
"""

import bisect
from html import escape as html_escape
import re
import time
import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta, timezone, time as dt_time
from name_sheet import NAME_SHEET_HTML, NAME_SHEET_CSS, NAME_SHEET_JS

JST = timezone(timedelta(hours=9), 'JST')


def now_jst():
    """JST の現在時刻 (タイムゾーン情報なし)。サーバーがUTCでもずれないようにする。"""
    return datetime.now(JST).replace(tzinfo=None)


def _html(s):
    """
    st.markdown に渡す HTML を安全化する (メインアプリと同じ)。
    行頭4スペース以上はコードブロック扱いになるので、改行とインデントを除去する。
    """
    if not s:
        return ""
    return re.sub(r"\n\s*", "", s)

# ==========================================
# 1. ページ設定
# ==========================================
st.set_page_config(
    page_title="ぱいんりばー 成績入力",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# --- 新しいアプリへの移転 (2026-12-17〜) ---
# 成績の入力は新しいアプリ (MySQL + Next.js) の入力画面に移った。こちらはお知らせだけを出し、
# 読み込み・保存はしない (まちがってスプレッドシートに入力しないように。スプレッドシートは控えとして残す)。
# 新しい入力画面は合言葉つきのリンクで開くので、ここにはアドレスを出さない。
st.markdown("""
<div style="max-width:480px;margin:3rem auto;padding:1.6rem 1.4rem;background:#fbfbf7;border:1px solid #c3cbc4;
  border-radius:12px;color:#1d2320;text-align:center;font-family:sans-serif;">
  <div style="font-size:1.25rem;font-weight:800;margin-bottom:0.6rem;">成績の入力は新しいアプリに移りました</div>
  <div style="font-size:0.95rem;line-height:1.7;">こちらには入力しないでください。<br>お店から届いた「スタッフ用のリンク」から、新しい入力画面を開いてください。</div>
</div>
""", unsafe_allow_html=True)
st.stop()

CUSTOM_CSS = """
<style>
/* ==========================================================
   デザイン: 「平らなキー」(卓の緑 × 牌の白 × 明るい灰緑の背景。2026-12-03〜)
   - Streamlit のテーマ (config.toml はメインアプリと共通のダーク) に左右されないよう、
     画面に出る部品の色はすべてここで固定している。
   - 文字と背景のコントラスト比は 4.5 以上を目安にする。
   ========================================================== */
:root {
    --bg-main: #eceee9;      /* 画面の背景 */
    --bg-card: #f4f5f1;      /* カード */
    --key: #fbfbf7;          /* 平らなキー */
    --key-press: #eef1ec;
    --border: #cfd5cf;
    --text-primary: #1d2320; /* 本文 (背景とのコントラスト比 約13) */
    --text-muted: #56605a;   /* 補足 (約5.6) */
    --brown: #1f4d3a;        /* 主ボタン「保存して次へ」 */
    --brown-active: #2f6b52; /* 選ばれているキー・チップ */
    --brown-ring: #8fbfa6;
    --taupe: #d3d9d3;        /* 控えめなボタン */
    --accent: #2f6b52;
    --radius: 12px;
    --mono: "SF Mono", "Menlo", "Roboto Mono", "Consolas", monospace;
}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: var(--bg-main) !important;
}
.stApp {
    color: var(--text-primary) !important;
    font-family: "Zen Kaku Gothic New", "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans JP", Meiryo, sans-serif !important;
}
#MainMenu, header, footer {visibility: hidden;}
.stDeployButton {display: none;}
h1, h2, h3, h4 { color: var(--text-primary) !important; font-weight: 800 !important; letter-spacing: 0.02em !important; }
.stApp p, .stApp li, .stApp label, .stApp span { color: inherit; }
[data-testid="stMarkdownContainer"] { color: var(--text-primary); }

/* ---------- 画面の切り替え (上の4つのピル。以前のタブと同じ見た目) ---------- */
.st-key-nav_area { max-width: 560px; }
.st-key-nav_area [data-testid="stButtonGroup"] div:has(> button) { flex-wrap: nowrap !important; gap: 5px !important; }
.st-key-nav_area [data-testid="stButtonGroup"] button {
    flex: 1 1 auto !important; min-width: 0 !important; min-height: 36px !important;
    background: var(--key) !important; color: var(--text-primary) !important;
    border: 1px solid var(--border) !important; border-radius: 999px !important;
    padding: 0.35rem 0.2rem !important; box-shadow: none !important; transition: none !important;
}
.st-key-nav_area [data-testid="stButtonGroup"] button > div { min-width: 0 !important; }
.st-key-nav_area [data-testid="stButtonGroup"] button p {
    font-weight: 700 !important; white-space: nowrap !important; overflow: visible !important; text-overflow: clip !important;
    font-size: clamp(0.62rem, 2.95vw, 0.9rem) !important; letter-spacing: -0.02em;
}
.st-key-nav_area button[data-testid="stBaseButton-segmented_controlActive"] {
    background: var(--brown) !important; color: #ffffff !important; border-color: var(--brown) !important;
}
.st-key-nav_area button[data-testid="stBaseButton-segmented_controlActive"] * { color: #ffffff !important; }

/* ---------- タブ: 平らな丸いピル ---------- */
[data-baseweb="tab-list"] { gap: 6px !important; border-bottom: none !important; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none !important; }
button[role="tab"] {
    background: var(--key) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border) !important;
    border-radius: 999px !important;
    font-weight: 700 !important;
    padding: 0.45rem 1rem !important;
    transition: none !important;   /* 背景だけ遅れて切り替わると一瞬読めなくなる */
}
button[role="tab"] * { color: inherit !important; }
button[role="tab"][aria-selected="true"] {
    background: var(--brown) !important;
    color: #ffffff !important;
    border-color: var(--brown) !important;
}

/* ---------- ボタン: 平らなキー ---------- */
.stButton button {
    background: var(--key) !important;
    color: var(--text-primary) !important;
    border: 1px solid transparent !important;
    border-radius: var(--radius) !important;
    font-weight: 700 !important;
    box-shadow: 0 1px 0 rgba(20,40,30,0.06) !important;
    transition: background 0.1s !important;
    min-height: 48px !important;
}
.stButton button * { color: inherit !important; }
.stButton button:hover { background: #ffffff !important; border-color: var(--border) !important; }
.stButton button:active { background: var(--key-press) !important; }
.stButton button[kind="primary"] {
    background: var(--brown) !important;
    color: #ffffff !important;
    font-weight: 800 !important;
}
.stButton button[kind="primary"]:hover { background: #173b2c !important; }
/* ゲーム代を集める・集める・やめる: 下に側面のある「キー」にして、押すと沈む (押したのが分かるように) */
.st-key-fee_start button, .st-key-fee_do button, .st-key-fee_cancel button {
    border: 2px solid var(--brown) !important;
    box-shadow: 0 5px 0 #0f2a1f !important;
    transform: translateY(0);
    transition: transform 0.12s ease-out, box-shadow 0.12s ease-out, background 0.1s !important;
    margin-bottom: 5px;
    -webkit-tap-highlight-color: transparent;
    touch-action: manipulation;
}
.st-key-fee_start button { color: var(--brown) !important; font-weight: 800 !important; }
.st-key-fee_cancel button { border-color: #9aa59d !important; box-shadow: 0 5px 0 #9aa59d !important; }
.st-key-fee_start button:active, .st-key-fee_do button:active, .st-key-fee_cancel button:active {
    transform: translateY(5px);
    box-shadow: 0 0 0 #0f2a1f !important;
    transition-duration: 0.03s !important;
}
.st-key-fee_start button:active { background: #dfe9e2 !important; }
.st-key-fee_do button:active { background: #173b2c !important; }
/* 使えない状態: 読める濃さを保ちつつ、点線枠で「まだ押せない」と分かるように */
.stButton button:disabled, .stButton button[kind="primary"]:disabled {
    background: var(--taupe) !important;
    color: #47514b !important;
    border: 1px dashed #9aa59d !important;
    box-shadow: none !important; cursor: not-allowed !important;
}
.stButton button:disabled * { color: #47514b !important; }

/* ---------- タイプ・着順のボタン (segmented control) を「離れた平らなキー」に ---------- */
[data-testid="stElementContainer"]:has(> [data-testid="stButtonGroup"]) { width: 100% !important; }
[data-testid="stButtonGroup"], [data-testid="stButtonGroup"] > div {
    width: 100% !important; max-width: none !important; gap: 8px !important; flex-wrap: wrap !important;
}
button[data-testid^="stBaseButton-segmented_control"] {
    /* width="stretch" だとボタン1つが幅100%になり縦に積まれるので、同じ行で等分する (入りきらないときだけ折り返す) */
    flex: 1 1 0 !important; width: auto !important; min-width: fit-content !important;
    min-height: 46px !important;
    padding: 0 0.5rem !important;
    border-radius: var(--radius) !important;
    margin: 0 !important;
    font-size: 0.95rem !important;
    transition: none !important;
}
button[data-testid="stBaseButton-segmented_control"] {
    background: var(--key) !important;
    color: var(--text-primary) !important;
    border: 1px solid transparent !important;
    box-shadow: 0 1px 0 rgba(20,40,30,0.06) !important;
}
button[data-testid="stBaseButton-segmented_control"] * { color: var(--text-primary) !important; }
button[data-testid="stBaseButton-segmented_controlActive"] {
    background: var(--brown-active) !important;
    border: 2px solid var(--brown-ring) !important;
    color: #ffffff !important;
    font-weight: 800 !important;
}
button[data-testid="stBaseButton-segmented_controlActive"] * { color: #ffffff !important; }
button[data-testid^="stBaseButton-segmented_control"]:disabled {
    background: var(--taupe) !important; border: 1px dashed #9aa59d !important; opacity: 1 !important;
}
button[data-testid^="stBaseButton-segmented_control"]:disabled * { color: #47514b !important; }
/* 備考の選択 (st.pills): 平らなキー。選んだものは卓の緑 */
button[data-testid^="stBaseButton-pills"] {
    border-radius: 999px !important; min-height: 40px !important; padding: 0 0.9rem !important;
    transition: none !important;
}
button[data-testid="stBaseButton-pills"] {
    background: var(--key) !important; color: var(--text-primary) !important;
    border: 1px solid var(--border) !important;
}
button[data-testid="stBaseButton-pills"] * { color: var(--text-primary) !important; }
button[data-testid="stBaseButton-pillsActive"] {
    background: var(--brown-active) !important; border: 2px solid var(--brown-ring) !important;
    color: #ffffff !important; font-weight: 800 !important;
}
button[data-testid="stBaseButton-pillsActive"] * { color: #ffffff !important; }

/* タイプの4つのボタン (成績を付ける・まちがいを直す・新規登録): 文字の長さに関係なく同じ幅に */
[class*="st-key-sel_type_"] .stButtonGroup div:has(> button),
[class*="st-key-fix_"][class*="_type_"] .stButtonGroup div:has(> button),
.st-key-reg_type .stButtonGroup div:has(> button) { flex-wrap: nowrap !important; gap: 6px !important; }
[class*="st-key-sel_type_"] .stButtonGroup button,
[class*="st-key-fix_"][class*="_type_"] .stButtonGroup button,
.st-key-reg_type .stButtonGroup button { flex: 1 1 0 !important; min-width: 0 !important; padding: 0 0.15rem !important; }
/* 選んだボタンは枠が2pxなので、まだのボタンも2px (透明) にして幅をそろえる */
[class*="st-key-sel_type_"] button[data-testid="stBaseButton-segmented_control"],
[class*="st-key-fix_"][class*="_type_"] button[data-testid="stBaseButton-segmented_control"],
.st-key-reg_type button[data-testid="stBaseButton-segmented_control"] { border: 2px solid transparent !important; }
[class*="st-key-sel_type_"] .stButtonGroup button p,
[class*="st-key-fix_"][class*="_type_"] .stButtonGroup button p,
.st-key-reg_type .stButtonGroup button p { font-size: clamp(0.72rem, 3.4vw, 0.95rem) !important; white-space: nowrap !important; letter-spacing: -0.02em; }
/* ゲーム代バック (備考) の3つのボタン: 同じ幅で横いっぱいに。狭い画面では文字を2行に折り返す */
[class*="st-key-memo_"] .stButtonGroup, [class*="st-key-fix_"][class*="_memo"] .stButtonGroup { width: 100% !important; max-width: none !important; }
[class*="st-key-memo_"] .stButtonGroup div:has(> button),
[class*="st-key-fix_"][class*="_memo"] .stButtonGroup div:has(> button) {
    display: flex !important; flex: 1 1 100% !important; width: 100% !important; max-width: none !important;
    flex-wrap: nowrap !important; gap: 8px !important;
}
[class*="st-key-memo_"] .stButtonGroup button, [class*="st-key-fix_"][class*="_memo"] .stButtonGroup button {
    flex: 1 1 0 !important; min-width: 0 !important; min-height: 48px !important; margin: 0 !important;
    padding: 0.2rem 0.35rem !important; border-radius: var(--radius) !important; white-space: normal !important;
}
[class*="st-key-memo_"] .stButtonGroup button p, [class*="st-key-fix_"][class*="_memo"] .stButtonGroup button p {
    white-space: normal !important; line-height: 1.25 !important; font-size: 0.88rem !important; text-align: center;
    word-break: keep-all !important; overflow-wrap: normal !important;   /* 折り返すのは「東１終了」と「−1枚」の間だけ */
}
/* 着順の欄: 枠で囲んだカード。席ごとに線で区切り、席と名前を太く */
.st-key-rank_area {
    background: #e4efe7; border: 3px solid #1f4d3a; border-radius: 16px;
    box-shadow: 0 4px 0 #0f2a1f;
    padding: 0.7rem 0.9rem 0.9rem; gap: 0 !important; margin: 0.4rem 0 0.8rem;
}
.st-key-rank_area .step-label { margin: 0 0 0.25rem; align-items: center; }
.st-key-rank_area .step-label b {
    font-size: 0.95rem; color: #ffffff; background: #1f4d3a; padding: 0.1rem 0.7rem; border-radius: 999px;
    white-space: nowrap; flex-shrink: 0;
}
.st-key-rank_area .step-label { gap: 0.5rem; }
.st-key-rank_area .step-label span { color: #2f4a3c; text-align: right; }
.st-key-rank_area .stElementContainer:has(.stButtonGroup) {
    border-top: 1px solid #b9cdbf; padding-top: 0.5rem; margin-top: 0.5rem; width: 100% !important;
}
/* 3つの着順キーは同じ幅で、枠の左右いっぱいに (左に寄らないように) */
.st-key-rank_area .stButtonGroup, .st-key-fix_rank_area .stButtonGroup { width: 100% !important; max-width: none !important; }
.st-key-rank_area .stButtonGroup div:has(> button), .st-key-fix_rank_area .stButtonGroup div:has(> button) {
    display: flex !important; flex: 1 1 100% !important; width: 100% !important; max-width: none !important; flex-wrap: nowrap !important;
}
.st-key-rank_area .stButtonGroup button, .st-key-fix_rank_area .stButtonGroup button { flex: 1 1 0 !important; min-width: 0 !important; }
.st-key-rank_area [data-testid="stWidgetLabel"] p {
    font-size: 0.95rem !important; font-weight: 800 !important; color: #1d2320 !important;
}
/* 着順のキーはさらに大きく (テンキーのような押しやすさ) */
.st-key-rank_area button[data-testid^="stBaseButton-segmented_control"],
.st-key-fix_rank_area button[data-testid^="stBaseButton-segmented_control"] { min-height: 64px !important; }
.st-key-rank_area button[data-testid^="stBaseButton-segmented_control"] p,
.st-key-fix_rank_area button[data-testid^="stBaseButton-segmented_control"] p {
    font-size: 1.1rem !important; font-weight: 800 !important;
}
/* 着順のキー: 選んだ着順は「牌」の形 (白い面 + 下に緑の牌の背。1着=赤 2着=青 3着=黒)。まだのキーは平らな灰緑 */
.st-key-rank_area button[data-testid="stBaseButton-segmented_control"],
.st-key-fix_rank_area button[data-testid="stBaseButton-segmented_control"] {
    background: #e3e7e2 !important; box-shadow: none !important; border: 1px solid #cfd5cf !important;
}
.st-key-rank_area button[data-testid="stBaseButton-segmented_controlActive"],
.st-key-fix_rank_area button[data-testid="stBaseButton-segmented_controlActive"] {
    background: #fbfbf7 !important; border: 1px solid #c3cbc4 !important;
    box-shadow: 0 5px 0 #2f6b52 !important; transform: translateY(-3px);
}
.st-key-rank_area button[data-testid="stBaseButton-segmented_controlActive"]:nth-child(1) *,
.st-key-fix_rank_area button[data-testid="stBaseButton-segmented_controlActive"]:nth-child(1) * { color: #b3261e !important; }
.st-key-rank_area button[data-testid="stBaseButton-segmented_controlActive"]:nth-child(2) *,
.st-key-fix_rank_area button[data-testid="stBaseButton-segmented_controlActive"]:nth-child(2) * { color: #23507a !important; }
.st-key-rank_area button[data-testid="stBaseButton-segmented_controlActive"]:nth-child(3) *,
.st-key-fix_rank_area button[data-testid="stBaseButton-segmented_controlActive"]:nth-child(3) * { color: #1d2320 !important; }
.st-key-rank_area button[data-testid^="stBaseButton-segmented_controlActive"] p { font-weight: 900 !important; }

/* 着順の牌 (選手チップの中など)。メインアプリの .rk と同じ */
.rk {
    display: inline-flex; align-items: center; justify-content: center; width: 1.45em; height: 1.9em;
    border-radius: 4px; background: #fbfbf7; border: 1px solid #c3cbc4; box-shadow: 0 2px 0 #2f6b52;
    font-weight: 900; line-height: 1; margin: 0 2px 2px 0; vertical-align: middle; font-family: inherit;
}
.rk1 { color: #b3261e !important; } .rk2 { color: #23507a !important; } .rk3 { color: #1d2320 !important; }

/* ---------- 入力欄 (名前・卓番・日付・備考) ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="input"] input, [data-baseweb="textarea"], textarea,
.stNumberInput > div, .stTextInput > div {
    background: var(--key) !important;
    color: var(--text-primary) !important;
    border-color: var(--border) !important;
    border-radius: 10px !important;
}
[data-baseweb="select"] *, [data-baseweb="input"] input, textarea {
    color: var(--text-primary) !important;
    -webkit-text-fill-color: var(--text-primary) !important;
}
[data-baseweb="select"] svg { fill: var(--text-muted) !important; color: var(--text-muted) !important; }
input::placeholder, textarea::placeholder {
    color: #5f6862 !important; -webkit-text-fill-color: #5f6862 !important; opacity: 1 !important;
}
[data-baseweb="select"] [id$="placeholder"], [data-baseweb="select"] div[aria-hidden="true"] {
    color: #5f6862 !important; -webkit-text-fill-color: #5f6862 !important;
}
input:disabled, textarea:disabled {
    color: #525c56 !important; -webkit-text-fill-color: #525c56 !important; opacity: 1 !important;
}
button[data-testid^="stNumberInputStep"] {
    background: var(--bg-card) !important; color: var(--text-primary) !important; border: none !important;
}
button[data-testid^="stNumberInputStep"] svg { color: inherit !important; fill: currentColor !important; }
button[data-testid^="stNumberInputStep"]:disabled { color: #8b948d !important; }
/* 入力欄の見出し */
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * {
    color: var(--text-muted) !important; opacity: 1 !important; font-weight: 700 !important;
}
/* プルダウンの候補一覧 (画面の外側に出る部品なので個別に) */
[data-baseweb="popover"] ul, [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] {
    background: #fdfdfa !important;
}
[data-baseweb="popover"] li, [data-baseweb="popover"] [role="option"] {
    background: #fdfdfa !important; color: var(--text-primary) !important;
}
[data-baseweb="popover"] li *, [data-baseweb="popover"] [role="option"] * { color: var(--text-primary) !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] [role="option"][aria-selected="true"],
[data-baseweb="popover"] li[aria-selected="true"] { background: #dfeae2 !important; }
/* カレンダー (日付) */
[data-baseweb="calendar"], [data-baseweb="calendar"] > div, [data-baseweb="datepicker"] {
    background: #fdfdfa !important; color: var(--text-primary) !important;
}
[data-baseweb="calendar"] * { color: var(--text-primary) !important; }
[data-baseweb="calendar"] [aria-selected="true"], [data-baseweb="calendar"] [aria-selected="true"] * {
    color: #ffffff !important;
}
[data-baseweb="calendar"] [aria-selected="true"]::after { background: var(--brown) !important; border-color: var(--brown) !important; }

/* 折りたたみ (日時・備考) */
[data-testid="stExpander"] details {
    background: var(--bg-card) !important; border: 1px solid var(--border) !important; border-radius: var(--radius) !important;
}
[data-testid="stExpander"] summary { background: transparent !important; color: var(--text-primary) !important; }
[data-testid="stExpander"] summary *, [data-testid="stExpander"] summary svg {
    color: var(--text-primary) !important; fill: var(--text-primary) !important;
}
[data-testid="stCheckbox"] *, [data-testid="stRadio"] label * { color: var(--text-primary) !important; }

/* 補足文字 */
.stCaption, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {
    color: var(--text-muted) !important; opacity: 1 !important;
}

/* お知らせ枠: 淡い色の背景 × 濃い文字 (テーマに関係なく固定) */
.stAlert { border-radius: var(--radius) !important; }
[data-testid="stAlertContainer"] { opacity: 1 !important; border-radius: var(--radius) !important; border: 1px solid var(--border) !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"])    { background: #e4ebf2 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { background: #e3eee5 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { background: #f5ead2 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"])   { background: #f5e0dd !important; }
[data-testid="stAlertContentInfo"], [data-testid="stAlertContentInfo"] * { color: #1f3a55 !important; }
[data-testid="stAlertContentSuccess"], [data-testid="stAlertContentSuccess"] * { color: #1c4a31 !important; }
[data-testid="stAlertContentWarning"], [data-testid="stAlertContentWarning"] * { color: #573f0c !important; }
[data-testid="stAlertContentError"], [data-testid="stAlertContentError"] * { color: #74221c !important; }
hr { border-color: var(--border) !important; }

/* 保存などの結果のトースト: 画面の上の中央に、上から下りてくる (Streamlit の標準は右上) */
[data-testid="stToastContainer"] {
    top: calc(12px + env(safe-area-inset-top, 0px)) !important; left: 0 !important; right: 0 !important; bottom: auto !important;
    width: 100% !important; margin: 0 !important; padding: 0 12px !important; box-sizing: border-box !important;
    align-items: center !important; pointer-events: none;
}
[data-testid="stToast"] {
    width: 100% !important; max-width: 480px !important; margin: 0 0 8px !important; box-sizing: border-box !important;
    background: #e3eee5 !important; color: #1c4a31 !important;
    border: 1px solid #24633f !important; border-radius: var(--radius) !important;
    box-shadow: 0 8px 24px rgba(29,35,32, 0.28) !important; pointer-events: auto;
    animation: toast-down 0.3s ease-out;
}
[data-testid="stToast"] * { color: #1c4a31 !important; }
[data-testid="stToast"] p { font-size: 15px !important; font-weight: 700 !important; line-height: 1.5 !important; overflow-wrap: anywhere; }
@keyframes toast-down { from { transform: translateY(calc(-100% - 24px)); } to { transform: translateY(0); } }
@media (prefers-reduced-motion: reduce) { [data-testid="stToast"] { animation: none; } }

/* ---------- 上のカード (モックの「合計」の枠) ---------- */
.sum-card {
    display: flex; justify-content: space-between; align-items: baseline; gap: 0.5rem;
    background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 0.7rem 1rem; margin-bottom: 0.6rem;
}
.sum-label { font-size: 0.85rem; color: var(--text-muted); font-weight: 700; }
.sum-value { font-family: var(--mono); font-size: 1.15rem; color: var(--text-primary); font-weight: 600; white-space: nowrap; }
.sum-value small { font-size: 0.72rem; color: var(--text-muted); }

/* ---------- 選手チップ ---------- */
/* minmax(0, 1fr): ただの 1fr だと、長い名前の席だけ幅が広がる */
.chips { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 0.15rem 0 0.5rem; }
.chip {
    position: relative; background: var(--key); border-radius: var(--radius);
    padding: 0.5rem 0.3rem 0.45rem; text-align: center; min-height: 58px;
    box-shadow: 0 1px 0 rgba(20,40,30,0.06); border: 2px solid transparent;
}
.chip-seat { font-size: 0.66rem; color: var(--text-muted); font-weight: 700; letter-spacing: 0.05em; }
.chip-name { font-size: 0.92rem; font-weight: 800; color: var(--text-primary); line-height: 1.25;
             overflow: hidden; overflow-wrap: anywhere;   /* 長い名前は2行まで。入らない分は「…」 */
             display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
.chip-sub { font-family: var(--mono); font-size: 0.78rem; color: var(--text-muted); margin-top: 1px; }
.chip.empty .chip-name { color: #5f6862; font-weight: 700; }
.chip.done { background: #dde2dd; }
.chip.active { background: var(--brown-active); border-color: var(--brown-ring); }
.chip.active .chip-seat, .chip.active .chip-name, .chip.active .chip-sub { color: #ffffff; }
.chip .chip-check { position: absolute; top: 4px; right: 8px; font-size: 0.75rem; color: var(--text-muted); }
.chip.active .chip-check { color: #ffffff; }
.chip.active::before {
    content: ""; position: absolute; top: -5px; left: 50%; transform: translateX(-50%);
    width: 8px; height: 8px; border-radius: 50%; background: var(--brown-ring);
}

/* ---------- 卓 (2卓以上のとき) ---------- */
.stApp .tbl-tag, .stApp .tbl-tag * { color: #ffffff !important; }
.tbl-tag {
    display: inline-block; color: #ffffff; font-weight: 800; font-size: 0.8rem;
    padding: 0.1rem 0.55rem; border-radius: 999px; line-height: 1.5; white-space: nowrap;
}
.table-now { display: flex; align-items: center; gap: 0.4rem; height: 100%; padding-top: 1.9rem; }
.table-now span { font-size: 0.85rem; color: var(--text-muted); font-weight: 700; }
.sum-others { margin-top: 0.3rem; font-size: 0.72rem; color: var(--text-muted); }
.sum-others .tbl-tag { font-size: 0.68rem; padding: 0 0.45rem; }
.bar-target { display: flex; align-items: center; gap: 0.4rem; margin-bottom: 0.35rem;
              font-size: 0.78rem; color: var(--text-muted); font-weight: 700; }
.bar-target span:last-child { color: var(--text-muted); }
.st-key-table_pick_area button[data-testid^="stBaseButton-segmented_control"] { min-height: 44px !important; }
.tbl-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 8px; margin-bottom: 0.6rem; }
.tbl-card { background: var(--key); border: 1px solid var(--border); border-radius: var(--radius); padding: 0.5rem 0.7rem; }
.tbl-card-name { font-weight: 800; font-size: 0.9rem; color: var(--text-primary); }
.tbl-card-num { font-family: var(--mono); font-size: 1.3rem; font-weight: 700; color: var(--text-primary); }
.tbl-card-sub { font-size: 0.72rem; color: var(--text-muted); }

/* 小さな見出し (モックの「うえの の素点  3ケタで自動送り」) */
.step-label { display: flex; justify-content: space-between; align-items: baseline; margin: 0.35rem 0 0.1rem; }
.step-label b { font-size: 0.9rem; color: var(--text-primary); }
.step-label span { font-size: 0.75rem; color: var(--text-muted); }

/* ---------- 下に固定する操作ボタン ---------- */
/* Streamlit は st.container を同じ高さの stLayoutWrapper で包むので、固定 (sticky) はその外側に付ける */
[data-testid="stLayoutWrapper"]:has(> .st-key-action_bar) {
    position: sticky !important; bottom: 0; z-index: 50;
}
.st-key-action_bar {
    background: var(--bg-main);
    padding: 0.5rem 0 0.6rem;
    box-shadow: 0 -8px 12px -8px rgba(20,40,30,0.18);
}
.st-key-action_bar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 8px !important; }
.st-key-action_bar [data-testid="stColumn"] { min-width: 0 !important; }
.st-key-action_bar .stButton button { min-height: 52px !important; padding: 0 0.25rem !important; }
/* 狭い画面では「保存して空席に」が収まるように小さくする。SAVE_BTN_CSS の .face も同じ大きさにすること */
.st-key-action_bar .stButton button p {
    font-size: clamp(11px, 3.6vw, 14.4px) !important; line-height: 1.2 !important; white-space: nowrap !important;
}

/* 計算中に Streamlit が部品を薄くするのを止める (保存中のリングが見えにくくなるため) */
.st-key-action_bar [data-testid="stElementContainer"] { opacity: 1 !important; }

/* ---------- 画面の切り替え (フェード)。タブを切り替えると中身がふわっと出る ---------- */
/* transform を使うと下に固定した操作ボタン (sticky) などがずれるので、透明度だけを動かす */
@keyframes pine-fade { from { opacity: 0; } to { opacity: 1; } }
[data-baseweb="tab-panel"],
.st-key-page_input, .st-key-page_today, .st-key-page_past, .st-key-page_register { animation: pine-fade 0.22s ease-out; }

/* ---------- 取り消し付きスナックバー (保存した直後、画面の下の操作ボタンのすぐ上に浮かせて出す) ---------- */
/* 保存して空席にすると上の欄が縮んで画面の位置がずれるので、流れに置かず画面に固定する (下の部品も動かない) */
.st-key-undo_bar {
    position: fixed !important; left: 12px; right: 12px; bottom: calc(124px + env(safe-area-inset-bottom));
    z-index: 60; width: auto !important; max-width: 536px; margin: 0 auto;
    display: flex !important; flex-direction: row !important; align-items: center; gap: 8px !important;
    background: #1d2320; color: #ffffff; border-radius: 12px; padding: 6px 6px 6px 14px !important;
    box-shadow: 0 6px 18px rgba(29,35,32,0.35); max-height: 120px; overflow: hidden;
    animation: snack-in 0.25s ease-out, snack-out 0.35s ease-in var(--snack-left, 10s) forwards;
}
.st-key-undo_bar > div { width: auto !important; }
.st-key-undo_bar > div:first-child { flex: 1 1 auto; min-width: 0; }
.st-key-undo_bar > div:last-child { flex: none; }
.st-key-undo_bar .snack-text { color: #ffffff; font-size: 0.86rem; line-height: 1.35; }
.st-key-undo_bar .snack-text small { display: block; color: #dfe5e0; font-size: 0.74rem; }
.st-key-undo_bar .stButton button {
    background: transparent !important; color: #ffd98a !important; border: 1px solid #ffd98a !important;
    min-height: 40px !important; padding: 0 0.9rem !important; font-weight: 800 !important; white-space: nowrap;
}
.st-key-undo_bar .stButton button p { color: #ffd98a !important; font-weight: 800 !important; }
@keyframes snack-in { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@keyframes snack-out { to { opacity: 0; visibility: hidden; } }
/* エラーが出たら、気づくように左右に小さく揺らす (出た瞬間の1回だけ) */
@keyframes pine-shake {
    0%, 100% { transform: none; } 20% { transform: translateX(-6px); } 40% { transform: translateX(5px); }
    60% { transform: translateX(-3px); } 80% { transform: translateX(2px); }
}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { animation: pine-shake 0.4s ease-in-out; }
@media (prefers-reduced-motion: reduce) {
    [data-baseweb="tab-panel"] { animation: none; }
    .st-key-undo_bar { animation: snack-out 0.01s linear var(--snack-left, 10s) forwards; }
    [data-testid="stAlertContainer"] { animation: none !important; }
}

/* ---------- サマリバッジ (着順表タブ) ---------- */
.summary-badge {
    display: inline-flex; align-items: center; gap: 0.4rem;
    background: var(--key); border: 1px solid var(--border);
    padding: 0.35rem 0.8rem; border-radius: 999px;
    font-size: 0.82rem; color: var(--text-primary); margin: 0.2rem 0.4rem 0.2rem 0;
}
.summary-badge strong { color: var(--brown); font-weight: 900; font-family: var(--mono); }

/* ===== 紙の着順表 (paper-sheet) ===== */
.paper-wrap {
    background: var(--key);
    border-radius: var(--radius);
    padding: 0.35rem;
    overflow-x: auto;
    margin: 0 0 0.8rem;
    border: 1px solid var(--border);
}
.paper-table {
    border-collapse: collapse;
    width: 100%;
    table-layout: fixed;   /* 列の幅を名前の長さに左右されずにそろえる (回の列は40px、A・B・C席は残りを3等分) */
    max-width: 460px;
    font-family: "Zen Kaku Gothic New", sans-serif;
    background: #fffdf9;
}
.paper-table th, .paper-table td {
    border: 1px solid #d8cfc6;
    text-align: center;
    color: #1f1a18;
    padding: 1px 4px;
    font-size: 0.82rem;
    line-height: 1.5;
}
.paper-table thead th {
    background: #ede6df;
    font-weight: 800;
    font-size: 0.72rem;
    color: #3a302b;
    padding: 2px 4px;
}
.paper-table .col-no {
    background: #f1ebe5; font-weight: 700; width: 40px; color: #4a403b;
    font-size: 0.68rem; line-height: 1.2; padding: 1px 2px;
}
/* 回の番号の下の時刻 (記録した時刻) */
.paper-table .no-time {
    display: block; font-family: var(--mono); font-size: 0.6rem; font-weight: 500; color: #56605a; letter-spacing: -0.02em;
}
.paper-table .seat-head-A, .paper-table .seat-head-B, .paper-table .seat-head-C { width: auto; }
.paper-table .name-row td {
    font-weight: 800; font-size: 0.8rem; background: #f7f2ec;
    border-top: 2px solid #9b8a7a;
    padding: 3px 4px;
    line-height: 1.2;
}
.paper-table .name-type {
    font-size: 0.6rem; color: #4f3f2c; margin-left: 2px; white-space: nowrap;
    background: #ece2d6; padding: 0 3px; border-radius: 3px;
    vertical-align: middle;
}
.paper-table .rank1 { color: #a6362a; font-weight: 900; }
.paper-table .rank-cell { font-weight: 700; font-size: 0.9rem; font-family: var(--mono); }
.paper-table .gamecount-row td {
    background: #f1ebe5; font-weight: 700; font-size: 0.74rem; color: #4a403b;
    padding: 3px 4px;
}
.paper-table .empty-cell { color: #a99d95; }
/* ゲーム代の区切り行 (たたみ式。1行目を押すと A・B の表が右寄せで開く) */
.paper-table .fee-row td {
    background: #f6eee3; text-align: left; padding: 4px 8px;
    border-top: 3px solid #a67c52; border-bottom: 3px solid #a67c52;
}
.paper-table .fee-fold > summary {
    list-style: none; cursor: pointer; display: flex; align-items: center; justify-content: space-between;
    gap: 4px; flex-wrap: wrap; min-height: 28px;
}
.paper-table .fee-fold > summary::-webkit-details-marker { display: none; }
.paper-table .fee-head { font-size: 0.76rem; font-weight: 800; color: #3b2a1a; white-space: nowrap; }
.paper-table .fee-total { color: #a6362a; font-size: 0.95rem; font-family: var(--mono); }
.paper-table .fee-games { font-size: 0.64rem; color: #5a4632; font-weight: 700; margin-left: 4px; }
.paper-table .fee-right { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; margin-left: auto; }
.paper-table .fee-status { font-size: 0.64rem; font-weight: 800; padding: 1px 5px; border-radius: 4px; }
.paper-table .fee-status.done { background: #1f4d3a; color: #ffffff; }
.paper-table .fee-status.open { background: #8a3c13; color: #ffffff; }
.paper-table .fee-more { font-size: 0.64rem; font-weight: 700; color: #3f4a43; }
.paper-table .fee-more::after { content: " ▸"; }
.paper-table .fee-fold[open] .fee-more::after { content: " ▾"; }
.paper-table .fee-detail {
    font-size: 0.74rem; color: #46382a; line-height: 1.45; margin-top: 4px;
    display: flex; flex-direction: column; align-items: flex-end;
}
.paper-table .fee-detail .ab-table { width: auto; max-width: 100%; margin: 0; }
.paper-table .fee-detail .ab-note { text-align: right; }
/* 中間締めの位置の赤い線 */
.paper-table .mid-row td {
    background: #fbefee !important; color: #9a2f2f; font-weight: 800; font-size: 0.74rem;
    border-top: 3px solid #9a2f2f; border-bottom: 3px solid #9a2f2f; padding: 3px 6px; text-align: center;
}
.paper-table .mid-row span { font-weight: 600; font-size: 0.66rem; margin-left: 4px; }
/* 名前は途中で折り返さない (「（」の前だけ折り返せる)。タイプは名前に続けて、入りきらなければ下の行へ */
.paper-table .name-row td { word-break: keep-all; overflow-wrap: normal; }
.paper-table .name-txt { word-break: keep-all; overflow-wrap: anywhere; }
/* ゲーム代の行の中の A・B の表: 着順表 (.paper-table) の枠線・背景を引き継がないようにする */
.paper-table .fee-row .ab-table td, .paper-table .fee-row .ab-table th {
    border: 1px solid var(--border); background-color: var(--key); padding: 2px 4px; line-height: 1.2;
}
.paper-table .fee-row .ab-table td { text-align: right; padding-top: 0.55rem !important; }
.paper-table .fee-row .ab-table .ab-tag { font-size: 0.52rem; }
/* 集金済みの区切り: 回の行・名前の行・ゲーム代の行を灰緑にして、未集金の回と分ける */
.paper-table > tbody > tr.paid > td { background: #dde4de !important; }
.paper-table > tbody > tr.paid > .rank-cell { color: #56625a; }
.paper-table > tbody > tr.paid > .rank1 { color: #a4564e; }
.paper-table > tbody > tr.fee-row.paid > td { background: #d3dfd6 !important; border-bottom-color: #1f4d3a; border-top-color: #1f4d3a; }
.paper-table .fee-row .ab-table thead th { background: var(--bg-card); text-align: center; padding: 1px; font-size: 0.62rem; line-height: 1.1; }
.paper-table .fee-row .ab-table thead th:first-child { width: 2.2em; }
.paper-table .fee-row .ab-table thead th.ab-corner b { font-size: 0.85rem; display: inline; margin-left: 2px; }
.paper-table .fee-row .ab-table tbody th { text-align: center; font-size: 0.8rem; }
.paper-table .fee-row .ab-table td small { font-size: 0.56rem; }
.paper-table .fee-row .ab-table .ab-zero { font-size: 0.75rem; }
.paper-table .fee-row .ab-note { font-size: 0.64rem; margin-top: 2px; line-height: 1.3; }
.paper-table .fee-row .ab-table tr.ab-a th { background: #f6e1dd; }
.paper-table .fee-row .ab-table tr.ab-b th { background: #dfe8f3; }
.paper-table .fee-row .ab-table tr.ab-q th { background: var(--bg-card); }
.paper-table .fee-row .ab-table td b { font-size: 0.9rem; }

.paper-title {
    font-weight: 800; font-size: 0.9rem; color: #1d2320;
    padding: 0.25rem 0.7rem; background: var(--key); border-radius: 8px 8px 0 0;
    border: 1px solid var(--border); border-bottom: none;
    display: inline-block; margin-top: 0.5rem;
}

/* ---------- ゲーム代の欄 ---------- */
.fee-line {
    display: flex; justify-content: space-between; gap: 0.5rem;
    font-size: 0.86rem; padding: 0.2rem 0; border-bottom: 1px dotted var(--border); color: var(--text-primary);
}
.fee-line b { font-family: var(--mono); }
.paper-table .memo-tag {
    display: block; font-size: 0.55rem; font-weight: 800; line-height: 1.2; color: #ffffff;
    background: #9a2f2f; border-radius: 3px; padding: 0 2px; margin: 1px auto 0; width: fit-content;
    font-family: "Zen Kaku Gothic New", sans-serif;
}
.memo-total {
    font-size: 0.8rem; color: #9a2f2f; font-weight: 700; margin-top: -0.2rem;
}

/* ---------- 新規登録 ---------- */
.reg-list { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius); padding: 0.2rem 0.8rem; }
.reg-item { display: flex; gap: 0.6rem; align-items: baseline; padding: 0.35rem 0; border-bottom: 1px dotted var(--border); }
.reg-item:last-child { border-bottom: none; }
.reg-name { font-weight: 800; color: var(--text-primary); flex: 1; }
.reg-type { font-size: 0.78rem; font-weight: 700; color: var(--brown); }
.reg-date { font-size: 0.75rem; color: var(--text-muted); font-family: var(--mono); }

/* ---------- まちがいを直す (中間締めを後から入れる欄も同じ枠) ---------- */
.st-key-fix_box, [class*="st-key-mid_ins_box_"] {
    background: var(--bg-card); border: 2px solid var(--brown); border-radius: var(--radius);
    padding: 0.6rem 0.8rem 0.8rem;
}
.fix-head { font-weight: 900; font-size: 1rem; color: var(--text-primary); display: flex; justify-content: space-between; }
.fix-head span { font-size: 0.78rem; color: var(--text-muted); font-weight: 700; }

/* ---------- 消した回を元に戻す ---------- */
.restore-item { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 0.5rem 0.7rem; margin: 0.4rem 0 0.25rem; }
.restore-when { font-size: 0.78rem; font-weight: 800; color: var(--text-muted); }
.restore-names { font-weight: 800; color: var(--text-primary); margin: 0.15rem 0; word-break: break-all; }
.restore-note { font-size: 0.74rem; color: var(--text-muted); }

/* ---------- 中間締め・1日締め (タイプ別のトップ回数) ---------- */
.close-card {
    background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 0.6rem 0.8rem 0.7rem; margin-bottom: 0.6rem;
}
.close-card.done { border-left: 6px solid var(--brown); }
.close-head { display: flex; justify-content: space-between; align-items: baseline; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.4rem; }
.close-title { font-weight: 900; font-size: 1.05rem; color: var(--text-primary); }
.close-status { font-size: 0.78rem; color: var(--text-muted); font-weight: 700; }
/* 締めの表が2つ以上あるときの、表の上の見出し (中間締めまで・中間締めのあと など) */
.ab-part { display: flex; justify-content: space-between; font-size: 0.8rem; font-weight: 800; color: var(--text-primary); margin: 0.6rem 0 0.25rem; }
.ab-part:first-of-type { margin-top: 0.1rem; }
.ab-part span { font-size: 0.72rem; color: var(--text-muted); font-weight: 700; }

/* ---------- 余白・見出し ---------- */
[data-testid="stMainBlockContainer"] { padding-top: 1rem !important; padding-bottom: 2rem !important; max-width: 560px !important; }
h1 { font-size: 1.35rem !important; line-height: 1.3 !important; margin: 0.1rem 0 0.4rem !important; padding: 0 !important; }
h3 { font-size: 1rem !important; line-height: 1.35 !important; margin-top: 0.6rem !important; padding-bottom: 0 !important; color: var(--text-muted) !important; }
.brand-bar { display: flex; justify-content: space-between; font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.4rem; }

/* タッチ端末: 押した後もボタンの色が変わったまま残る (hover が残る) のを防ぐ */
@media (hover: none) {
    .stButton button:hover { background: var(--key) !important; border-color: transparent !important; }
    .stButton button[kind="primary"]:hover { background: var(--brown) !important; }
}

@media (max-width: 640px) {
    [data-testid="stMainBlockContainer"] {
        padding-top: 0.6rem !important; padding-left: 0.8rem !important; padding-right: 0.8rem !important;
    }
    [data-testid="stVerticalBlock"] { gap: 0.55rem !important; }
    h1 { font-size: 1.2rem !important; }
    /* 下の操作ボタンなどは横に並べたまま */
    .st-key-action_bar [data-testid="stHorizontalBlock"],
    .st-key-fee_confirm [data-testid="stHorizontalBlock"],
    .st-key-fix_btns [data-testid="stHorizontalBlock"],
    .st-key-fix_del_btns [data-testid="stHorizontalBlock"],
    .st-key-close_confirm [data-testid="stHorizontalBlock"],
    .st-key-close_btns [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 8px !important; }
    .st-key-action_bar [data-testid="stColumn"],
    .st-key-fee_confirm [data-testid="stColumn"],
    .st-key-fix_btns [data-testid="stColumn"],
    .st-key-fix_del_btns [data-testid="stColumn"],
    .st-key-close_confirm [data-testid="stColumn"],
    .st-key-close_btns [data-testid="stColumn"] { flex: 1 1 0 !important; width: auto !important; min-width: 0 !important; }
    button[role="tab"] { padding: 0.4rem 0.75rem !important; }
}

/* ---------- 着順表の段組み (iPad・PC) ----------
   着順表は紙と同じく20回ずつの列 (.paper-block) に分けてある。1列目の上→下→2列目の上→下…の順。
   スマホでは縦1本につなげて (2つ目からの見出しは隠す)、幅のある画面では同じ幅の列を左から右へ並べる。
   入力画面 (.st-key-page_input) はスマホ幅のまま真ん中に置く。 */
.paper-wrap .paper-table { max-width: none; margin: 0 !important; }
@media (max-width: 699px) {
    .paper-block + .paper-block thead { display: none; }
}
@media (min-width: 700px) {
    [data-testid="stMainBlockContainer"] { max-width: 1240px !important; }
    .st-key-page_input, .st-key-page_register { max-width: 560px; width: 100%; margin: 0 auto; }
    .st-key-close_area_today, .st-key-close_area_past { max-width: 600px; }
    /* 列の下をそろえる: 同じ段の列は同じ高さにし、短い列の下は紙の色で埋める (以前は短い列の下に大きな空白ができてガタガタに見えた) */
    .paper-cols { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); align-items: stretch; gap: 12px; margin-bottom: 10px; }
    .paper-block { background: #fffdf9; border: 1px solid #d8cfc6; }
    .paper-block > .paper-table { border-style: hidden; }
    .paper-wrap .paper-foot { max-width: 560px; }
}

/* ---------- 締めの一覧 (締めるとき・締めたあとに画面の上に重ねて出す) ---------- */
[data-testid="stDialog"] [role="dialog"] { background: var(--bg-main) !important; color: var(--text-primary) !important; }
[data-testid="stDialog"] [role="dialog"] h2, [data-testid="stDialog"] [role="dialog"] [aria-label="Close"] svg { color: var(--text-primary) !important; }
.cdlg-lead { font-size: 0.95rem; margin-bottom: 0.6rem; color: var(--text-primary); }
.cdlg-grid { display: grid; grid-template-columns: 1fr; gap: 0 12px; align-items: start; }
@media (min-width: 700px) { .cdlg-grid { grid-template-columns: 1fr 1fr; } }
/* 「中間締めまで」「中間締めのあと」は同じ高さ (縦に並ぶスマホでも、行の高さを 1fr でそろえる) */
.cdlg-pair { display: grid; grid-template-columns: 1fr; grid-auto-rows: 1fr; gap: 0.6rem 12px; margin-bottom: 0.6rem; }
.cdlg-pair > .close-card { margin-bottom: 0; }
@media (min-width: 700px) { .cdlg-pair { grid-template-columns: 1fr 1fr; } }
.cdlg-sub { font-size: 0.72rem; font-weight: 700; color: var(--text-muted); margin-top: 0.6rem; }
.cdlg-open { color: #8a3c13; }
/* A を上の段、B を下の段にした表 (お店の締めの表と同じ形) */
.ab-table { width: 100%; border-collapse: collapse; table-layout: fixed; background: var(--key); }
.ab-table th, .ab-table td { border: 1px solid var(--border); padding: 0.35rem 0.3rem; text-align: right; color: var(--text-primary); white-space: nowrap; }
.ab-table thead th { font-size: 0.7rem; font-weight: 700; color: var(--text-muted); text-align: center; line-height: 1.25; background: var(--bg-card); white-space: normal; padding: 0.3rem 0.1rem; }
.ab-table thead th:first-child { width: 2.8em; }
/* 左上の角: 合計トップ数 */
.ab-table thead th.ab-corner { color: var(--text-primary); font-size: 0.66rem; line-height: 1.1; }
.ab-table thead th.ab-corner b { display: block; font-family: var(--mono); font-size: 1.15rem; font-weight: 800; }
.ab-table tbody th { text-align: center; font-size: 1.05rem; font-weight: 900; }
.ab-table tr.ab-a th { background: #f6e1dd; color: #7a2a22; }
.ab-table tr.ab-b th { background: #dfe8f3; color: #23507a; }
.ab-table tr.ab-q th { background: var(--bg-card); font-size: 0.8rem; }
.ab-table td b { font-family: var(--mono); font-size: 1.3rem; font-weight: 800; }
.ab-table td small { font-size: 0.68rem; margin-left: 1px; color: var(--text-muted); }
.ab-table td.ab-fee b { color: var(--brown); }
.ab-table td.ab-back b { color: #9a2f2f; }
.ab-table .ab-zero { font-family: var(--mono); color: var(--text-muted); }
/* マスの左上の薄い見出し (A客・AS・A代 など) */
.ab-table td { position: relative; padding-top: 0.75rem !important; }
.ab-table .ab-tag {
    position: absolute; left: 3px; top: 1px; font-size: 0.58rem; font-weight: 700; line-height: 1;
    color: #8f9a92; font-family: "Zen Kaku Gothic New", sans-serif; letter-spacing: -0.02em;
}
.ab-note { font-size: 0.72rem; color: #9a2f2f; margin-top: 0.35rem; }
.ab-note-as { color: var(--text-muted); }
.ab-table thead th.ab-as-head { font-size: 0.6rem; letter-spacing: -0.04em; }
/* Aスタッフゲームバックは A の段だけ。B の段のマスは使わない */
.ab-table td.ab-na { background: repeating-linear-gradient(135deg, var(--bg-card) 0 6px, var(--border) 6px 7px); }
/* 締める前の [やめる] [締める] は、着順表を下まで見ている間も画面の下に出しておく */
[data-testid="stLayoutWrapper"]:has(> .st-key-close_confirm) {
    position: sticky !important; bottom: 0; z-index: 5;
    background: var(--bg-main); padding: 8px 0 calc(8px + env(safe-area-inset-bottom, 0px)); border-top: 1px solid var(--border);
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ==========================================
# 2. 定数
# ==========================================
SHEET_SCORE = "score"
SHEET_MEMBER = "members"
# ゲーム代の集金記録 (着順表の区切り)。1行 = 1回の集金。
# LastGameNo = その集金に含めた最後の対局の GameNo。卓ごとに、前回の集金の次の局からここまでが1区切り。
SHEET_FEE = "fee_collections"
FEE_COLS = ["日時", "TableNo", "LastGameNo", "枚数", "内訳"]
# 中間締め・1日締めの記録。1行 = 1回の締め。種類は CLOSE_MID / CLOSE_DAY。
# LastGameNo = 締めた時点でのその日の最後の対局の GameNo (全卓共通)。それ以下の GameNo の対局が締めに入る。
# トップ回数は画面では毎回対局データから計算し直す。シートの「回数」「A客」… は記録用。
SHEET_CLOSE = "day_closings"
# 操作の記録 (メインアプリと共通)。入力アプリでは回の訂正・削除を書く
SHEET_LOG = "logs"
LOG_COLS = ["日時", "操作", "GameNo", "詳細"]
CLOSE_COLS = ["日時", "論理日付", "種類", "LastGameNo", "回数", "A客", "B客", "AS", "BS", "不明"]
# 消した回の控え (2026-12-08〜)。消す直前に、その行を丸ごとここに写してから消す。「消した回を元に戻す」はここから戻す。
# 列は 削除日時・削除の詳細 + score と同じ列 (DELETED_COLS は EXPECTED_COLS の後で決める)。両アプリが書く。無ければ自動で作る
SHEET_DELETED = "deleted_scores"
LOG_RESTORE = "復活"   # logs の「操作」。詳細に「元の番号 N」を入れ、戻したかどうかはこれで判断する
CLOSE_MID = "中間締め"
CLOSE_DAY = "1日締め"

# ゲーム代: トップを取った人が、自分のタイプに応じた枚数を払う (メインアプリの GAME_FEE_TABLE と同じ値)
GAME_FEE_TABLE = {"A客": 3, "B客": 4, "AS": 1, "BS": 1}

# 備考と、それによるゲーム代の値引き (枚)。備考は複数選べる。保存するときは「、」でつなぐ (例: "東１終了、５連勝〜")。
# 複数あれば値引きは足し算。文字 (全角数字・「〜」) を変えないこと。
# ※ メインアプリ (main.py) の NOTE_DISCOUNTS / _normalize_note / note_tags / note_discount と同じ。片方を直したらもう片方も直すこと。
NOTE_DISCOUNTS = {"東１終了": 1, "２人飛ばし": 2, "５連勝〜": 5}
MEMO_OPTIONS = list(NOTE_DISCOUNTS)
MEMO_SEP = "、"
# 着順表の印に使う短い名前
NOTE_SHORT = {"東１終了": "東１", "２人飛ばし": "２飛", "５連勝〜": "５連"}


def _normalize_note(note):
    """備考の表記ゆれをそろえる (半角数字→全角、「~」「～」→「〜」、「東発終了」「東初終了」→「東１終了」)"""
    text = str(note or "")
    text = text.translate(str.maketrans("0123456789~～", "０１２３４５６７８９〜〜"))
    return text.replace("東発終了", "東１終了").replace("東初終了", "東１終了")


def note_tags(note):
    """備考に含まれている値引きの項目 (NOTE_DISCOUNTS の順)"""
    text = _normalize_note(note)
    return [t for t in NOTE_DISCOUNTS if t in text]


def note_discount(note):
    """備考による値引きの合計 (枚。複数あれば足す)"""
    return sum(NOTE_DISCOUNTS[t] for t in note_tags(note))

EXPECTED_COLS = [
    "GameNo", "TableNo", "SetNo", "日時", "備考",
    "Aさん", "Aタイプ", "A着順",
    "Bさん", "Bタイプ", "B着順",
    "Cさん", "Cタイプ", "C着順"
]
DELETED_COLS = ["削除日時", "削除の詳細"] + EXPECTED_COLS

TYPE_OPTIONS = ["A客", "AS", "B客", "BS"]
# 入力画面のボタンの並びと表示名 (保存する値は A客/B客/AS/BS のまま)
TYPE_BUTTON_ORDER = ["A客", "B客", "AS", "BS"]
TYPE_LABELS = {"A客": "A客", "B客": "B客", "AS": "Aスタッフ", "BS": "Bスタッフ"}
RANK_OPTIONS = [1, 2, 3]

# ==========================================
# 3. データ読み書き
# ==========================================
# --- 接続 ---
# st-gsheets-connection (st.connection) は、読み書きのたびに「スプレッドシートを開く → シートを探す → 読む」で
# 3回通信し、保存はシート全体を消して書き直す。遅いので、このアプリは gspread を直接使う。
#   - 接続とシート情報は使い回す (st.cache_resource)
#   - 表示用の読み込みは score / members / fee_collections を1回の通信でまとめて取る (values_batch_get)
#   - 成績の保存は「末尾に1行追記」(append_row)。他の行には触らないので、他端末の入力を消すこともない
# 接続情報は今までどおり .streamlit/secrets.toml の [connections.gsheets] を使う。

class SheetMissing(Exception):
    """シートが存在しない"""


def _is_sheet_missing(err):
    """gspread の WorksheetNotFound はメッセージがシート名だけなので、例外の型で判定する"""
    if isinstance(err, SheetMissing):
        return True
    return any(c.__name__ == "WorksheetNotFound" for c in type(err).__mro__)


def _status_code(err):
    resp = getattr(err, "response", None)
    return getattr(resp, "status_code", None)


def _with_retry(fn, write=False):
    """
    通信が混み合ったとき (429) や Google 側の一時エラー (5xx) なら、少し待ってやり直す。
    書き込みは「実は成功していた」のに二重に書くのを避けるため、確実に受け付けられていない 429 のときだけやり直す。
    """
    for i in range(3):
        try:
            return fn()
        except Exception as e:
            code = _status_code(e)
            retryable = code == 429 or (not write and code is not None and code >= 500)
            if i < 2 and retryable:
                time.sleep(1.0 * (i + 1))
                continue
            raise


@st.cache_resource(show_spinner=False)
def _get_spreadsheet():
    """スプレッドシートへの接続 (アプリ全体で使い回す)"""
    import gspread
    info = dict(st.secrets["connections"]["gsheets"])
    target = info.pop("spreadsheet", None)
    folder_id = info.pop("worksheet", None)
    if info.get("type") != "service_account":
        raise RuntimeError("secrets.toml の [connections.gsheets] にサービスアカウントの設定が必要です（保存に必要）")
    client = gspread.service_account_from_dict(info)
    if str(target).startswith("http"):
        return client.open_by_url(target)
    return client.open(target, folder_id=folder_id) if folder_id else client.open(target)


@st.cache_resource(show_spinner=False)
def _sheet_meta():
    """シート (Worksheet) と、各シートの見出し行の使い回し用"""
    return {"ws": {}, "titles": None, "header": {}}


def _sheet_titles(refresh=False):
    meta = _sheet_meta()
    if refresh or meta["titles"] is None:
        wss = _with_retry(lambda: _get_spreadsheet().worksheets())
        meta["titles"] = [w.title for w in wss]
        meta["ws"].update({w.title: w for w in wss})
    return meta["titles"]


def _get_ws(name):
    """シートを返す。無ければ (他端末で作られた可能性があるので一度だけ確認し直してから) SheetMissing"""
    meta = _sheet_meta()
    if name not in meta["ws"]:
        if name not in _sheet_titles(refresh=True):
            raise SheetMissing(name)
    return meta["ws"][name]


def _values_to_df(values, keep_row=False):
    """シートの値 (2次元リスト) を DataFrame に。1行目が見出し。空行は除く。keep_row なら _row (シート上の行番号) を付ける"""
    if not values:
        return pd.DataFrame()
    header = [str(h).strip() for h in values[0]]
    width = len(header)
    rows, row_nos = [], []
    for n, r in enumerate(values[1:], start=2):
        r = (list(r) + [""] * width)[:width]
        if any(str(c).strip() for c in r):
            rows.append(r)
            row_nos.append(n)
    df = pd.DataFrame(rows, columns=header)
    df = df.loc[:, [c != "" for c in df.columns]]
    df = df.loc[:, ~df.columns.duplicated()]
    if keep_row:
        df["_row"] = row_nos
    return df


def _batch_read(names, keep_row=False):
    """複数のシートを1回の通信で読む。存在しないシートは空の DataFrame。"""
    titles = _sheet_titles()
    exist = [n for n in names if n in titles]
    out = {n: pd.DataFrame() for n in names}
    if exist:
        res = _with_retry(lambda: _get_spreadsheet().values_batch_get([f"'{n}'" for n in exist]))
        for n, vr in zip(exist, res.get("valueRanges", [])):
            out[n] = _values_to_df(vr.get("values", []), keep_row=keep_row)
    return out


# --- 表示用の読み込みの使い回し (2026-12-05〜 速くするため) ---
# 以前は st.cache_data で、呼ぶたびに全データの複製を作っていた (1回の画面の更新で20回以上。データが多いと重い)。
# 今は読み込んだ表を1か所 (_data_store) に置いて全端末で共通に使い、そこから作る表 (成績の整形・メンバー一覧など) も
# 「どの読み込みから作ったか (ver)」と一緒に覚えておく (_memo)。読み直したら (ver が変われば) 作り直す。
# ※ _fetch_all() が返す表は共有なので、書き換えないこと (書き換えるときは .copy() してから)。
_READ_TTL = 60   # 秒。これより古ければ読み直す (以前の cache_data(ttl=60) と同じ)
_SHEETS_SHOWN = [SHEET_SCORE, SHEET_MEMBER, SHEET_FEE, SHEET_CLOSE]


@st.cache_resource(show_spinner=False)
def _data_store():
    import threading
    return {"lock": threading.Lock(), "data": None, "time": 0.0, "ver": 0, "memo": {}}


def _fetch_all():
    """表示用: 成績・メンバー・集金記録・締めの記録をまとめて1回の通信で読む (60秒使い回す)"""
    store = _data_store()
    with store["lock"]:
        if store["data"] is None or time.time() - store["time"] > _READ_TTL:
            data = _batch_read(_SHEETS_SHOWN)
            store["data"], store["time"] = data, time.time()
            store["ver"] += 1
            store["memo"] = {}
        return store["data"]


def clear_cache():
    """次の表示で読み直す (保存・修正のあとに呼ぶ)"""
    store = _data_store()
    with store["lock"]:
        store["data"] = None
        store["memo"] = {}


def _memo(key, build):
    """いま使っている読み込み結果から作る表を使い回す。読み直したら作り直す"""
    _get_all_or_stop()
    store = _data_store()
    ver = store["ver"]
    hit = store["memo"].get(key)
    if hit is not None and hit[0] == ver:
        return hit[1]
    val = build()
    if store["ver"] == ver:
        store["memo"][key] = (ver, val)
    return val


def _patch_score_after_append(values, nos_before):
    """
    1回分を追記したあと、読み直さずに手元の成績の表へその行を足す (全データの読み直しを省いて速くする)。
    追記の直前に読んだ GameNo の列 (nos_before) が手元の表と同じとき (= ほかの端末の追記・修正が無いとき) だけ。
    違えば読み直す (clear_cache)。
    """
    store = _data_store()
    with store["lock"]:
        data = store["data"]
        ok = data is not None and SHEET_SCORE in data and not data[SHEET_SCORE].empty
        if ok:
            df = data[SHEET_SCORE]
            cached = pd.to_numeric(df["GameNo"], errors="coerce") if "GameNo" in df.columns else None
            ok = (cached is not None and len(cached) == len(nos_before)
                  and sorted(cached.dropna().astype(int)) == sorted(nos_before.dropna().astype(int)))
        if not ok:
            store["data"] = None
            store["memo"] = {}
            return
        header = _header(SHEET_SCORE)
        row = {h: ("" if v is None else str(v)) for h, v in zip(header, values)}
        new = pd.DataFrame([[row.get(c, "") for c in df.columns]], columns=df.columns)
        data = dict(data)
        data[SHEET_SCORE] = pd.concat([df, new], ignore_index=True)
        store["data"] = data
        store["ver"] += 1
        store["memo"] = {}


def _get_all_or_stop():
    try:
        return _fetch_all()
    except Exception as e:
        st.error(f"スプレッドシートを読み込めませんでした。少し待ってから「再読み込み」を押してください。（{type(e).__name__}: {e}）")
        if st.button("🔄 再読み込み", key="reload_err"):
            clear_cache()
            st.rerun()
        st.stop()


def parse_datetime_mixed(s):
    """
    「日時」の列を日時に変換する。1件ずつ形を判断する。
    pd.to_datetime は列の最初の値で形を決めるので、「2026-11-09 22:00」(分まで) と
    「2026-11-21 18:53:54」(秒まで。入力アプリが保存する形) が混ざると、形の違う方が読めず
    NaT になる (= その対局がどの日にも入らず、画面から消える)。format="mixed" で避ける。
    ※ メインアプリ (main.py) と入力アプリ (ranking_view.py) に同じ関数がある。片方を直したらもう片方も直すこと。
    """
    try:
        return pd.to_datetime(s, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        # format="mixed" が使えない古い pandas のとき: 1件ずつ変換する
        return pd.Series([pd.to_datetime(x, errors="coerce") for x in s], index=s.index)


# --- 論理日付 (営業日) の決め方 ---
# 営業日は朝9時で切り替わる。ただし前の日の「1日締め」がまだなら、9:00〜12:00 の対局は前の日のまま。
# (例: 12/4 8:55 と 9:10 に終わった対局は、1日締めの前ならどちらも 12/3 の対局)
# 締めを押し忘れても、12:00 を過ぎた対局は新しい日になる。前の日に対局が無ければ持ち越さない。
# 1日締めの日時より後に終わった対局は新しい日。9時より前でも、1日締めをしたらその時点で次の日に切り替わる (2026-12-05〜)。
# 締めと同じ分の回は、締めたときの LastGameNo より後の番号なら締めたあととする (シートの日時は分までしか読めず、前の日に入ってしまうため)。
# ※ メインアプリ (main.py) と入力アプリ (ranking_view.py) に同じものがある。片方を直したらもう片方も直すこと。
LOGICAL_DAY_HOUR = 9      # 営業日の切り替え時刻
LOGICAL_CARRY_HOURS = 3   # 1日締めの前なら、切り替えから何時間までの対局を前の日に入れるか (9:00〜12:00)
CLOSE_DAY_KIND = "1日締め"


class CloseTimes(dict):
    """{論理日付(date): 1日締めの日時}。last_no に {論理日付: 締めたときの LastGameNo} も持つ"""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.last_no = {}


def close_times_by_date(df_close):
    """day_closings の表から {論理日付(date): 1日締めの日時} を作る。同じ日が2つあれば早い方"""
    out = CloseTimes()
    if df_close is None or len(df_close) == 0:
        return out
    d = df_close.copy()
    d.columns = d.columns.astype(str).str.strip()
    if not {"日時", "論理日付", "種類"} <= set(d.columns):
        return out
    d = d[d["種類"].fillna("").astype(str).str.strip() == CLOSE_DAY_KIND]
    if d.empty:
        return out
    dates = pd.to_datetime(d["論理日付"].astype(str).str.strip().str.lstrip("'"), errors="coerce")
    times = parse_datetime_mixed(d["日時"].astype(str).str.strip())
    nos = (pd.to_numeric(d["LastGameNo"], errors="coerce") if "LastGameNo" in d.columns
           else pd.Series([None] * len(d), index=d.index))
    for ld, t, n in zip(dates, times, nos):
        if pd.isna(ld) or pd.isna(t):
            continue
        k = ld.date()
        if k not in out or t < out[k]:
            out[k] = t
            if pd.isna(n):
                out.last_no.pop(k, None)
            else:
                out.last_no[k] = int(n)
    return out


def _is_after_close(t, no, day, close_times):
    """
    日時 t・GameNo no の対局が、day の1日締めより後か。基本は時刻で比べる。
    ただしシートの日時は分までしか読めないことがある (例: 8:47:03 に締めたあとの回が 8:47 と読める) ので、
    締めと同じ分の回は、締めたときの LastGameNo より大きい番号なら「締めたあと」とする。
    (番号だけで決めないのは、昔の対局を後からまとめて入れた行は番号が新しくても日時が古いため)
    """
    ct = close_times.get(day)
    if ct is None:
        return False
    if ct <= t:
        return True
    last = getattr(close_times, "last_no", {}).get(day)
    if last is None or no is None or pd.isna(no) or int(no) <= 0:
        return False
    return t >= ct.floor("min") and int(no) > last


def _carry_info(dt_objs):
    """(切り替え前の日付, 持ち越し候補か, 対局のあった日の集合)"""
    shifted = pd.Series(pd.to_datetime(dt_objs, errors="coerce")) - timedelta(hours=LOGICAL_DAY_HOUR)
    base = shifted.dt.date.tolist()
    carry = (shifted.dt.hour < LOGICAL_CARRY_HOURS).fillna(False).tolist()
    open_days = {b for b, c in zip(base, carry) if not c and b is not None and not pd.isna(b)}
    return base, carry, open_days


def _carried_date(t, base, open_days, close_times, no=None):
    """持ち越し候補の対局 (日時 t・GameNo no) の論理日付"""
    prev = base - timedelta(days=1)
    if prev not in open_days:
        return base
    if _is_after_close(t, no, prev, close_times):
        return base
    return prev


def _after_close(t, d, close_times, no=None):
    """その日 (d) の1日締めより後なら、次の日にする (締めたら9時を待たずに日付を切り替える)"""
    for _ in range(3):
        if not _is_after_close(t, no, d, close_times):
            break
        d = d + timedelta(days=1)
    return d


def compute_logical_dates(dt_objs, close_times, game_nos=None):
    """
    日時Obj の列から論理日付の列 (date) を作る。close_times は close_times_by_date() の結果。
    game_nos (GameNo の列) を渡すと、1日締めの前か後かを番号でも確かめる。
    """
    close_times = close_times or {}
    base, carry, open_days = _carry_info(dt_objs)
    times = list(dt_objs)
    nos = list(game_nos) if game_nos is not None else [None] * len(times)
    out = [(_carried_date(t, b, open_days, close_times, n) if c else b)
           for t, b, c, n in zip(times, base, carry, nos)]
    if close_times:
        out = [(_after_close(t, d, close_times, n) if d in close_times else d)
               for t, d, n in zip(times, out, nos)]
    return pd.Series(out, index=dt_objs.index, dtype=object)


def logical_date_at(t, dt_objs, close_times):
    """時刻 t (JST, タイムゾーン無し) の論理日付。dt_objs は今までの対局の日時Obj"""
    close_times = close_times or {}
    t = pd.Timestamp(t)
    shifted = t - timedelta(hours=LOGICAL_DAY_HOUR)
    d = shifted.date()
    if shifted.hour < LOGICAL_CARRY_HOURS and dt_objs is not None and len(dt_objs) > 0:
        _, _, open_days = _carry_info(dt_objs)
        d = _carried_date(t, d, open_days, close_times)
    return _after_close(t, d, close_times)


def process_score_df(df, close_times=None):
    """close_times: close_times_by_date() の結果 (1日締めの日時。論理日付を決めるのに使う)"""
    if df is None or df.empty:
        return pd.DataFrame(columns=EXPECTED_COLS + ["日時Obj", "論理日付"])
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()
    missing = [c for c in EXPECTED_COLS if c not in df.columns]
    if missing:
        return None
    numeric_cols = ["GameNo", "TableNo", "SetNo", "A着順", "B着順", "C着順"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    df = df.fillna("")
    if "日時" in df.columns:
        df["日時Obj"] = parse_datetime_mixed(df["日時"])
        df["日時Obj"] = df["日時Obj"].fillna(pd.Timestamp("1900-01-01"))
        df["論理日付"] = compute_logical_dates(df["日時Obj"], close_times, df["GameNo"])
    return df


def load_close_times():
    """1日締めの日時 {論理日付: 日時} (表示用、使い回す)"""
    return _memo("close_times", lambda: close_times_by_date(_get_all_or_stop()[SHEET_CLOSE]))


def load_score_data():
    """整形した成績の表 (表示用)。整形は読み込みごとに1回だけ行い、複製を返す (呼んだ側が書き換えてもよいように)"""
    processed = _memo("score", lambda: process_score_df(_get_all_or_stop()[SHEET_SCORE], load_close_times()))
    if processed is None:
        clear_cache()
        processed = _memo("score", lambda: process_score_df(_get_all_or_stop()[SHEET_SCORE], load_close_times()))
    if processed is None:
        st.error("スプレッドシートの列名が想定と異なります。管理者に連絡してください。")
        st.stop()
    return processed.copy()


def load_last_played_types():
    """各プレイヤーが最後の対局で使ったタイプ (使い回す)"""
    return _memo("last_types", lambda: get_last_played_types(load_score_data()))

_ZEN2HAN = str.maketrans("ＡＢＣＳａｂｃｓ０１２３４５６７８９", "ABCSabcs0123456789")


def _normalize_play_type(tp):
    """
    タイプ表記のゆれを吸収して A客 / AS / B客 / BS のいずれかに正規化する。該当しなければ None。
    メインアプリ (main.py) の同名関数と同じルール。片方を直したらもう片方も直すこと。
    """
    if tp is None:
        return None
    s = str(tp).strip()
    if not s:
        return None
    s = s.translate(_ZEN2HAN).replace(" ", "").replace("　", "").upper()
    s = re.sub(r"[（(].*?[)）]", "", s)
    if not s:
        return None
    if s in ("A客", "A", "AK", "ACLIENT"):
        return "A客"
    if s in ("B客", "B", "BK", "BCLIENT"):
        return "B客"
    if s in ("AS", "ASTAFF", "Aスタッフ".upper()):
        return "AS"
    if s in ("BS", "BSTAFF", "Bスタッフ".upper()):
        return "BS"
    if s.startswith("A") and s.endswith("S"):
        return "AS"
    if s.startswith("B") and s.endswith("S"):
        return "BS"
    if s.startswith("A"):
        return "A客"
    if s.startswith("B"):
        return "B客"
    return None


def _guess_type_from_name(name):
    """
    名前末尾の記号からタイプを推測する (最後の手段)。
    末尾 'BS' → BS、末尾 's'/'S' → AS (スタッフ扱い)、末尾 'B' → B客、それ以外 → A客
    """
    n = str(name).strip().translate(_ZEN2HAN).upper()
    if n.endswith("BS"):
        return "BS"
    if n.endswith("S"):
        return "AS"
    if n.endswith("B"):
        return "B客"
    return "A客"


def load_members():
    """
    メンバー一覧と、メンバーシートに書かれたタイプ (正規化済み) を取得 (使い回す。複製を返す)。
    Returns: (names: list, member_type: dict 名前→タイプ。タイプ欄が空・読めない人は入らない)
    """
    names, member_type = _memo("members", _load_members_build)
    return list(names), dict(member_type)


def _load_members_build():
    df = _get_all_or_stop()[SHEET_MEMBER]
    if df.empty or "名前" not in df.columns:
        return [], {}
    df = df.fillna("")
    names = []
    member_type = {}
    has_type_col = "タイプ" in df.columns
    for _, row in df.iterrows():
        name = str(row["名前"]).strip()
        if not name or name in names:
            continue
        names.append(name)
        if has_type_col:
            t = _normalize_play_type(row["タイプ"])
            if t:
                member_type[name] = t
    return names, member_type


def get_last_played_types(df_score):
    """成績データから、各プレイヤーが最後の対局で使ったタイプを返す (名前→タイプ)"""
    if df_score is None or df_score.empty:
        return {}
    parts = []
    for seat in ["A", "B", "C"]:
        parts.append(pd.DataFrame({
            "t": df_score["日時Obj"] if "日時Obj" in df_score.columns else range(len(df_score)),
            "g": df_score["GameNo"],
            "name": df_score[f"{seat}さん"].astype(str).str.strip(),
            "type": df_score[f"{seat}タイプ"].astype(str),
        }))
    long = pd.concat(parts, ignore_index=True)
    norm = {v: _normalize_play_type(v) for v in long["type"].unique()}
    long["type"] = long["type"].map(norm)
    long = long[(long["name"] != "") & long["type"].notna()]
    long = long.sort_values(["t", "g"]).drop_duplicates("name", keep="last")
    return dict(zip(long["name"], long["type"]))


def resolve_player_type(name, member_type, last_types):
    """
    名前からタイプを決める。優先順: メンバーシートのタイプ → 前回の対局のタイプ → 名前から推測
    Returns: (type, 出どころの説明)
    """
    if name in member_type:
        return member_type[name], "メンバー登録"
    if name in last_types:
        return last_types[name], "前回の対局"
    return _guess_type_from_name(name), "名前から推測"

def _header(name, refresh=False):
    """シートの見出し行 (使い回す)"""
    meta = _sheet_meta()
    if refresh or name not in meta["header"]:
        ws = _get_ws(name)
        meta["header"][name] = [str(h).strip() for h in _with_retry(lambda: ws.row_values(1))]
    return meta["header"][name]


def _append(name, row_dict, cols):
    """シートの末尾に1行追記する (見出しの並びに合わせる)。日付などはスプレッドシートの手入力と同じ扱い (USER_ENTERED)"""
    ws = _get_ws(name)
    header = _header(name)
    if any(c not in header for c in cols):
        header = _header(name, refresh=True)
        missing = [c for c in cols if c not in header]
        if missing:
            raise RuntimeError(f"'{name}' シートに列が見つかりません: {missing}")
    values = [row_dict.get(h, "") for h in header]
    _with_retry(lambda: ws.append_row(values, value_input_option="USER_ENTERED", table_range="A1"),
                write=True)
    return values


def append_score_row(row_dict):
    """
    score シートの末尾に1行追記する。GameNo は保存直前に GameNo 列だけ読んで (最大値+1) 決める。
    シート全体を書き直さないので、他端末で入力された行を消すことはない。
    Returns: (ok, game_no or None, err or None)
    """
    try:
        ws = _get_ws(SHEET_SCORE)
        header = _header(SHEET_SCORE)
        if "GameNo" not in header:
            header = _header(SHEET_SCORE, refresh=True)
        col = header.index("GameNo") + 1
        nos = pd.to_numeric(pd.Series(_with_retry(lambda: ws.col_values(col))[1:], dtype=object), errors="coerce")
        game_no = int(nos.max()) + 1 if nos.notna().any() else 1
        new_row = dict(row_dict)
        new_row["GameNo"] = game_no
        values = _append(SHEET_SCORE, new_row, EXPECTED_COLS)
        # 全データを読み直さず、手元の表に足すだけにする (ほかの端末の変更があったときは読み直す)
        _patch_score_after_append(values, nos)
        return True, game_no, None
    except Exception as e:
        return False, None, f"{type(e).__name__}: {e}"


def _write_log(action, game_no, detail):
    """logs シートに1行追記する (メインアプリと同じ形)。失敗しても本体の処理は止めない"""
    try:
        _append(SHEET_LOG, {"日時": now_jst().strftime("%Y-%m-%d %H:%M:%S"), "操作": action,
                            "GameNo": int(game_no), "詳細": detail}, LOG_COLS)
    except Exception:
        pass


def _find_score_row(game_no):
    """score シートで GameNo が game_no の行番号 (1始まり) を最新の状態から探す。1行だけ見つかったときだけ返す"""
    ws = _get_ws(SHEET_SCORE)
    header = _header(SHEET_SCORE, refresh=True)
    col = header.index("GameNo") + 1
    nos = pd.to_numeric(pd.Series(_with_retry(lambda: ws.col_values(col))[1:], dtype=object), errors="coerce")
    hits = [i + 2 for i, v in enumerate(nos) if v == int(game_no)]
    if len(hits) != 1:
        raise RuntimeError(f"GameNo {game_no} の行が{'見つかりません' if not hits else '2つ以上あります'}"
                           "（ほかの端末やメインアプリで変更された可能性があります。再読み込みしてください）")
    return ws, header, hits[0]


def update_score_row(game_no, changes, detail):
    """
    score シートの1回分を、変わった列のセルだけ書き換える (行全体やシート全体は書き直さない)。
    changes = {列名: 新しい値}。Returns: (ok, err)
    """
    try:
        from gspread.utils import rowcol_to_a1
        ws, header, r = _find_score_row(game_no)
        missing = [c for c in changes if c not in header]
        if missing:
            raise RuntimeError(f"'{SHEET_SCORE}' シートに列が見つかりません: {missing}")
        data = [{"range": rowcol_to_a1(r, header.index(c) + 1), "values": [[v]]} for c, v in changes.items()]
        if data:
            _with_retry(lambda: ws.batch_update(data, value_input_option="USER_ENTERED"), write=True)
        _write_log("修正", game_no, detail)
        clear_cache()
        return True, None
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def delete_score_row(game_no, detail, keep=True):
    """
    score シートから1回分 (1行) を消す。Returns: (ok, err)
    keep なら、消す前にその行を丸ごと deleted_scores に写す (後で「消した回を元に戻す」から戻せるように)。
    写せなかったときは消さない。保存の取り消し (入力欄に戻すので控えは要らない) は keep=False
    """
    try:
        ws, header, r = _find_score_row(game_no)
        if keep:
            vals = _with_retry(lambda: ws.row_values(r))
            copy = {h: (vals[i] if i < len(vals) else "") for i, h in enumerate(header)}
            copy.update({"削除日時": now_jst().strftime("%Y-%m-%d %H:%M:%S"), "削除の詳細": detail})
            _ensure_sheet(SHEET_DELETED, DELETED_COLS)
            _append(SHEET_DELETED, copy, DELETED_COLS)
        _with_retry(lambda: ws.delete_rows(r), write=True)
        _write_log("削除", game_no, detail)
        clear_cache()
        return True, None
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _clean_fee_df(df):
    """集金記録を整形 (列をそろえ、数値化)"""
    if df is None or df.empty:
        return pd.DataFrame(columns=FEE_COLS)
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()
    for c in FEE_COLS:
        if c not in df.columns:
            df[c] = ""
    keep = FEE_COLS + (["_row"] if "_row" in df.columns else [])
    df = df[keep]
    df["TableNo"] = pd.to_numeric(df["TableNo"], errors="coerce")
    df["LastGameNo"] = pd.to_numeric(df["LastGameNo"], errors="coerce")
    df = df.dropna(subset=["TableNo", "LastGameNo"])
    df["TableNo"] = df["TableNo"].astype(int)
    df["LastGameNo"] = df["LastGameNo"].astype(int)
    df["枚数"] = pd.to_numeric(df["枚数"], errors="coerce").fillna(0).astype(int)
    df["日時"] = df["日時"].fillna("").astype(str)
    df["内訳"] = df["内訳"].fillna("").astype(str)
    return df.reset_index(drop=True)


def load_fee_collections():
    """集金記録 (表示用、60秒キャッシュ)。シートがまだ無ければ空。"""
    return _memo("fees", lambda: _clean_fee_df(_get_all_or_stop()[SHEET_FEE])).copy()


def _read_score_and_fee_fresh():
    """保存直前用: 成績と集金記録を最新で (1回の通信で) 読む。fee には _row (シート上の行番号) が付く"""
    _sheet_titles(refresh=True)   # 他端末で fee_collections が作られていても拾えるように
    got = _batch_read([SHEET_SCORE, SHEET_FEE, SHEET_CLOSE], keep_row=True)
    close_times = close_times_by_date(got[SHEET_CLOSE])
    df_score = process_score_df(got[SHEET_SCORE].drop(columns="_row", errors="ignore"), close_times)
    if df_score is None:
        raise RuntimeError("成績シートの列名が想定と異なります")
    return df_score, _clean_fee_df(got[SHEET_FEE]), close_times


def _ensure_sheet(name, cols):
    """シートが無ければ作る (見出し行つき)。fee_collections / day_closings で使う"""
    try:
        return _get_ws(name)
    except SheetMissing:
        pass
    try:
        ws = _with_retry(lambda: _get_spreadsheet().add_worksheet(title=name, rows=200, cols=len(cols)),
                         write=True)
    except Exception as e:
        # 同時に他端末が作った場合など
        if name in _sheet_titles(refresh=True):
            return _get_ws(name)
        raise RuntimeError(
            f"'{name}' シートを自動で作れませんでした。スプレッドシートに '{name}' シートを作り、"
            f"1行目に [{', '.join(cols)}] と入れてください。（{type(e).__name__}: {e}）")
    _with_retry(lambda: ws.update([cols], "A1"), write=True)
    meta = _sheet_meta()
    meta["ws"][name] = ws
    meta["header"][name] = list(cols)
    if meta["titles"] is not None and name not in meta["titles"]:
        meta["titles"].append(name)
    return ws


def _ensure_fee_sheet():
    return _ensure_sheet(SHEET_FEE, FEE_COLS)


# --- 消した回を元に戻す (2026-12-08〜) ---
_LOG_DEL_RE = re.compile(r"^入力アプリ (\d+)卓 (\d+)回目: (.*?)(?: 理由: (.*))?$")   # 理由は 2026-12-05〜
_SEAT_TXT_RE = re.compile(r"^([ABC])席 (.*)\(([^()]*)\) (\d)着$")


def _parse_game_text(text):
    """_game_text() で書いた文字から1回分 (名前・タイプ・着順・備考) を読み戻す。読めなければ None"""
    row = {"備考": ""}
    for part in str(text).split(" / "):
        part = part.strip()
        if part.startswith("備考 "):
            row["備考"] = part[3:].strip()
            continue
        m = _SEAT_TXT_RE.match(part)
        if not m:
            return None
        s = m.group(1)
        row[f"{s}さん"], row[f"{s}タイプ"], row[f"{s}着順"] = m.group(2).strip(), m.group(3).strip(), int(m.group(4))
    return row if all(f"{s}さん" in row for s in SEATS) else None


def _restored_times(logs):
    """logs の「復活」から {元の番号: [戻した日時, …]}"""
    out = {}
    if logs is None or logs.empty or "操作" not in logs.columns:
        return out
    lg = logs[logs["操作"].astype(str).str.strip() == LOG_RESTORE]
    for d, t in zip(lg.get("詳細", pd.Series(dtype=object)), parse_datetime_mixed(lg["日時"])):
        m = re.search(r"元の番号 (\d+)", str(d))
        if m:
            out.setdefault(int(m.group(1)), []).append(t)
    return out


def _was_restored(restored, orig, deleted_at):
    """消した後に「復活」の記録があれば戻してある"""
    return any(pd.notna(x) and (pd.isna(deleted_at) or x >= deleted_at) for x in restored.get(int(orig), []))


def load_deleted_games(df_all, table_no, today=None, limit=15):
    """
    この卓の、消したまま戻していない回 (新しく消した順)。最新を読む (画面を開いたときだけ呼ぶ)。
    today (論理日付) を渡すと、その営業日に消した回だけにする (消した時刻の論理日付で判断。2026-12-08〜)。
    - deleted_scores の控え: 消したときの中身がそのまま残っている
    - 控えを取り始める前 (2026-12-08 より前) に入力アプリで消した回: logs の文字から読み戻す。
      日時が残っていないので、その卓で1つ前の番号の回の日時・セットで代わりにする (estimated)
    保存の取り消しで消した回は出さない (入力欄に戻してあるので)。
    """
    _sheet_titles(refresh=True)
    got = _batch_read([SHEET_DELETED, SHEET_LOG])
    dels, logs = got[SHEET_DELETED], got[SHEET_LOG]
    restored = _restored_times(logs)
    out, kept = [], []
    if not dels.empty and "GameNo" in dels.columns:
        for d, t in zip(dels.to_dict("records"), parse_datetime_mixed(dels["削除日時"])):
            no = pd.to_numeric(d.get("GameNo"), errors="coerce")
            if pd.isna(no):
                continue
            kept.append((int(no), t))
            if pd.to_numeric(d.get("TableNo"), errors="coerce") != table_no or _was_restored(restored, no, t):
                continue
            out.append({"orig": int(no), "deleted_at": t, "estimated": False, "detail": str(d.get("削除の詳細", "")),
                        "row": {c: d.get(c, "") for c in EXPECTED_COLS}})
    if not logs.empty and "操作" in logs.columns:
        lg = logs[logs["操作"].astype(str).str.strip() == "削除"]
        sc = df_all[df_all["TableNo"] == table_no] if not df_all.empty else df_all
        for d, t in zip(lg.to_dict("records"), parse_datetime_mixed(lg["日時"])):
            m = _LOG_DEL_RE.match(str(d.get("詳細", "")))
            no = pd.to_numeric(d.get("GameNo"), errors="coerce")
            if not m or pd.isna(no) or int(m.group(1)) != table_no:
                continue
            no = int(no)
            # 控えがある (控えを取り始めてから消した) 回は上で出している
            if any(k == no and (pd.isna(t) or pd.isna(kt) or abs((kt - t).total_seconds()) < 600) for k, kt in kept):
                continue
            if _was_restored(restored, no, t):
                continue
            row = _parse_game_text(m.group(3))
            if row is None:
                continue
            ref = None
            if not sc.empty:
                before, after = sc[sc["GameNo"] < no], sc[sc["GameNo"] > no]
                if not before.empty:
                    ref = before.loc[before["GameNo"].idxmax()]
                elif not after.empty:
                    ref = after.loc[after["GameNo"].idxmin()]
            when = ref["日時Obj"] if ref is not None and pd.notna(ref.get("日時Obj")) else t
            row.update({"GameNo": no, "TableNo": table_no,
                        "SetNo": ref["SetNo"] if ref is not None and pd.notna(ref.get("SetNo")) else 1,
                        "日時": when.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(when) else ""})
            out.append({"orig": no, "deleted_at": t, "estimated": True, "detail": str(d.get("詳細", "")),
                        "row": {c: row.get(c, "") for c in EXPECTED_COLS}})
    if today is not None:
        dts = df_all["日時Obj"] if not df_all.empty and "日時Obj" in df_all.columns else None
        ct = load_close_times()
        out = [e for e in out if pd.notna(e["deleted_at"]) and logical_date_at(e["deleted_at"], dts, ct) == today]
    out.sort(key=lambda e: e["deleted_at"] if pd.notna(e["deleted_at"]) else pd.Timestamp.min, reverse=True)
    return out[:limit]


def restore_deleted_game(entry, table_no):
    """
    消した回を score の末尾に1行追記して戻す。番号は元の GameNo (もう使われていれば 最大+1)。
    logs に「復活」(詳細に「元の番号 N」) を書く。これが戻した印なので、書けなかったときはそう伝える。
    Returns: (ok, game_no, err, warn)
    """
    try:
        _sheet_titles(refresh=True)
        logs = _batch_read([SHEET_LOG])[SHEET_LOG]
        if _was_restored(_restored_times(logs), entry["orig"], entry["deleted_at"]):
            return False, None, "この回はもう戻してあります（ほかの端末で戻した可能性があります）", None
        ws = _get_ws(SHEET_SCORE)
        header = _header(SHEET_SCORE, refresh=True)
        col = header.index("GameNo") + 1
        nos = pd.to_numeric(pd.Series(_with_retry(lambda: ws.col_values(col))[1:], dtype=object), errors="coerce")
        no = int(entry["orig"]) if not (nos == int(entry["orig"])).any() else int(nos.max()) + 1
        row = dict(entry["row"])
        row["GameNo"] = no
        _append(SHEET_SCORE, row, EXPECTED_COLS)
        warn = None
        try:
            _append(SHEET_LOG, {"日時": now_jst().strftime("%Y-%m-%d %H:%M:%S"), "操作": LOG_RESTORE, "GameNo": no,
                                "詳細": f"入力アプリ {int(table_no)}卓 元の番号 {int(entry['orig'])}: {_game_text(row)}"
                                        + ("（日時は推定）" if entry.get("estimated") else "")}, LOG_COLS)
        except Exception as e:
            warn = f"戻しましたが、記録 (logs) に書けませんでした。もう一度「元に戻す」を押さないでください（{e}）"
        clear_cache()
        return True, no, None, warn
    except Exception as e:
        return False, None, f"{type(e).__name__}: {e}", None


def collect_game_fee(table_no):
    """
    指定卓のゲーム代を集める (= 着順表に区切りを入れる)。
    他の端末の入力を取りこぼさないよう、成績も集金記録も最新を読み直してから計算し、集金記録に1行追記する。
    Returns: (ok, message, fee_info or None)
    """
    try:
        df_score, fees, close_times = _read_score_and_fee_fresh()
        df_open = get_open_section_games(df_score, fees, table_no, get_today_logical_date(df_score, close_times))
        if df_open.empty:
            return False, "前回の集金のあとの対局がありません", None
        info = calc_game_fee(df_open)
        new_row = {
            "日時": now_jst().strftime("%Y-%m-%d %H:%M:%S"),
            "TableNo": int(table_no),
            "LastGameNo": int(df_open["GameNo"].max()),
            "枚数": info["total"],
            "内訳": fee_breakdown_text(info),
        }
        _ensure_fee_sheet()
        _append(SHEET_FEE, new_row, FEE_COLS)
        clear_cache()
        return True, None, info
    except Exception as e:
        return False, f"{type(e).__name__}: {e}", None


def undo_last_fee_collection(table_no, target_date):
    """指定卓の、指定日の最後の集金 (区切り) を1行削除して取り消す。対局データには触らない。"""
    try:
        df_score, fees, _ = _read_score_and_fee_fresh()
        day_nos = set(df_score.loc[(df_score["論理日付"] == target_date)
                                   & (df_score["TableNo"] == int(table_no)), "GameNo"])
        cand = fees[(fees["TableNo"] == int(table_no)) & fees["LastGameNo"].isin(day_nos)]
        if cand.empty:
            return False, "取り消せる集金がありません"
        row_no = int(cand.loc[cand["LastGameNo"].idxmax(), "_row"])
        ws = _get_ws(SHEET_FEE)
        _with_retry(lambda: ws.delete_rows(row_no), write=True)
        clear_cache()
        return True, None
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _clean_close_df(df):
    """締めの記録を整形。論理日付は date に、LastGameNo は int に"""
    if df is None or df.empty:
        return pd.DataFrame(columns=CLOSE_COLS)
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()
    for c in CLOSE_COLS:
        if c not in df.columns:
            df[c] = ""
    keep = CLOSE_COLS + (["_row"] if "_row" in df.columns else [])
    df = df[keep]
    df["LastGameNo"] = pd.to_numeric(df["LastGameNo"], errors="coerce")
    df["論理日付"] = pd.to_datetime(df["論理日付"].astype(str).str.strip().str.lstrip("'"), errors="coerce").dt.date
    df["種類"] = df["種類"].fillna("").astype(str).str.strip()
    df = df.dropna(subset=["LastGameNo", "論理日付"])
    df = df[df["種類"].isin([CLOSE_MID, CLOSE_DAY])]
    df["LastGameNo"] = df["LastGameNo"].astype(int)
    df["日時"] = df["日時"].fillna("").astype(str)
    return df.reset_index(drop=True)


def load_closings():
    """締めの記録 (表示用、60秒キャッシュ)。シートがまだ無ければ空。"""
    return _memo("closings", lambda: _clean_close_df(_get_all_or_stop()[SHEET_CLOSE])).copy()


def get_day_closings(closings, target_date):
    """指定日の締め {種類: 記録(dict)}。同じ種類が2行あれば後のもの"""
    out = {}
    if closings is None or closings.empty:
        return out
    for rec in closings[closings["論理日付"] == target_date].to_dict("records"):
        out[rec["種類"]] = rec
    return out


def count_tops(df_games):
    """対局群で、各タイプが何回トップ (1着) を取ったか。Returns: {"games", "tops": {タイプ: 回数}, "unknown"}"""
    tops = {t: 0 for t in TYPE_BUTTON_ORDER}
    unknown = 0
    for _, row in df_games.iterrows():
        for seat in ["A", "B", "C"]:
            try:
                rk = int(float(row.get(f"{seat}着順", 0)))
            except (TypeError, ValueError):
                rk = 0
            if rk != 1:
                continue
            t = _normalize_play_type(row.get(f"{seat}タイプ", ""))
            if t in tops:
                tops[t] += 1
            else:
                unknown += 1
    return {"games": len(df_games), "tops": tops, "unknown": unknown}


def _read_score_and_close_fresh():
    """保存直前用: 成績と締めの記録を最新で読む。締めには _row (シート上の行番号) が付く"""
    _sheet_titles(refresh=True)
    got = _batch_read([SHEET_SCORE, SHEET_CLOSE], keep_row=True)
    close_times = close_times_by_date(got[SHEET_CLOSE])
    df_score = process_score_df(got[SHEET_SCORE].drop(columns="_row", errors="ignore"), close_times)
    if df_score is None:
        raise RuntimeError("成績シートの列名が想定と異なります")
    return df_score, _clean_close_df(got[SHEET_CLOSE]), close_times


def do_closing(kind, target_date=None, at=None):
    """
    今日の中間締め / 1日締めを記録する (day_closings に1行追記)。
    他の端末の入力を取りこぼさないよう、成績も締めの記録も最新を読み直してから決める。
    target_date / at を渡すと、その営業日を、その日時で締めたことにする (12時の自動の1日締め用)。
    Returns: (ok, message, counts or None)
    """
    try:
        df_score, closings, close_times = _read_score_and_close_fresh()
        today = target_date or get_today_logical_date(df_score, close_times)
        done = get_day_closings(closings, today)
        if kind in done:
            return False, f"今日の{kind}はもう済んでいます（ほかの端末で押された可能性があります）", None
        if kind == CLOSE_MID and CLOSE_DAY in done:
            return False, "今日はもう1日締めが済んでいます", None
        df_day = get_games_by_date(df_score, today)
        if df_day.empty:
            return False, "今日の対局がまだありません", None
        last_no = int(df_day["GameNo"].max())
        c = count_tops(df_day)
        new_row = {
            "日時": (at or now_jst()).strftime("%Y-%m-%d %H:%M:%S"),
            "論理日付": "'" + today.isoformat(),   # 文字のまま保存する (日付に変換されないように)
            "種類": kind,
            "LastGameNo": last_no,
            "回数": c["games"],
            **{t: c["tops"][t] for t in TYPE_BUTTON_ORDER},
            "不明": c["unknown"],
        }
        _ensure_sheet(SHEET_CLOSE, CLOSE_COLS)
        _append(SHEET_CLOSE, new_row, CLOSE_COLS)
        clear_cache()
        return True, None, c
    except Exception as e:
        return False, f"{type(e).__name__}: {e}", None


def _mid_when(target_date, t):
    """中間締めを後から入れるときの時刻。9時より前はその営業日の次の暦日 (夜中)。その分の最後 (59秒) にする"""
    d = target_date + timedelta(days=1) if t.hour < LOGICAL_DAY_HOUR else target_date
    return pd.Timestamp(datetime.combine(d, t.replace(second=59, microsecond=0)))


def _mid_scope(df_day, when):
    """
    時刻 when までに記録した回で中間締めにしたときの (LastGameNo, 中間締めまでの回)。
    締めの区切りは GameNo なので、when までの回の最大の GameNo 以下を全部入れる (画面の締めの表と同じ数え方)
    """
    if df_day.empty or "日時Obj" not in df_day.columns:
        return None, df_day.iloc[0:0]
    sel = df_day[df_day["日時Obj"] <= when]
    if sel.empty:
        return None, df_day.iloc[0:0]
    last_no = int(pd.to_numeric(sel["GameNo"], errors="coerce").max())
    return last_no, df_day[pd.to_numeric(df_day["GameNo"], errors="coerce") <= last_no]


def insert_mid_closing(target_date, when):
    """
    中間締めをし忘れた日に、選んだ時刻 (when) で中間締めを後から入れる (day_closings に1行追記。日時 = when)。
    1日締めが済んでいる日にも入れられる (1日締めより前の時刻だけ)。Returns: (ok, message, counts or None)
    """
    try:
        df_score, closings, _ = _read_score_and_close_fresh()
        done = get_day_closings(closings, target_date)
        if CLOSE_MID in done:
            return False, "この日の中間締めはもう入っています（ほかの端末で入れた可能性があります）", None
        day = done.get(CLOSE_DAY)
        if day:
            day_t = parse_datetime_mixed(pd.Series([str(day["日時"])])).iloc[0]
            if pd.notna(day_t) and when >= day_t:
                return False, f"1日締め（{day_t:%H:%M}）より前の時刻にしてください", None
        last_no, scope = _mid_scope(get_games_by_date(df_score, target_date), when)
        if last_no is None:
            return False, "この時刻までに記録した回がありません", None
        c = count_tops(scope)
        new_row = {
            "日時": when.strftime("%Y-%m-%d %H:%M:%S"),
            "論理日付": "'" + target_date.isoformat(),
            "種類": CLOSE_MID,
            "LastGameNo": last_no,
            "回数": c["games"],
            **{t: c["tops"][t] for t in TYPE_BUTTON_ORDER},
            "不明": c["unknown"],
        }
        _ensure_sheet(SHEET_CLOSE, CLOSE_COLS)
        _append(SHEET_CLOSE, new_row, CLOSE_COLS)
        clear_cache()
        return True, None, c
    except Exception as e:
        return False, f"{type(e).__name__}: {e}", None


# --- 12時の自動の1日締め (2026-12-10〜) ---
# 1日締めをしないまま次の日の12時を過ぎると、日付は強制的に切り替わる (LOGICAL_CARRY_HOURS)。そのときに、前の営業日の
# 1日締めも自動で記録する。日時は切り替わった時刻 (次の日の 12:00:00) にするので、どの対局の日付も変わらない
# (12時より前の対局は前の日のまま、12時より後は次の日)。だれかが入力アプリを開いたときに確かめて記録する
# (アプリを開くまでは記録されないが、日付の決まりは同じなので、どちらの画面の日付も変わらない)。
AUTO_CLOSE_HOUR = LOGICAL_DAY_HOUR + LOGICAL_CARRY_HOURS   # 12時
AUTO_CLOSE_LOOKBACK_DAYS = 3   # これより前の日は自動で締めない (締めの仕組みを入れる前の日を締めないように)


@st.cache_resource(show_spinner=False)
def _auto_close_state():
    import threading
    return {"lock": threading.Lock(), "tried": set()}


def _is_auto_close(rec):
    """自動の1日締めか (日時がちょうど 12:00:00)"""
    t = parse_datetime_mixed(pd.Series([str(rec.get("日時", "")).strip()])).iloc[0]
    return pd.notna(t) and (t.hour, t.minute, t.second) == (AUTO_CLOSE_HOUR, 0, 0)


def auto_close_previous_day():
    """
    1日締めがまだの、いちばん新しい前の営業日 (今日より前で対局のある日) を、次の日の12時を過ぎていれば自動で締める。
    同じ日は1つのサーバーで1回だけ試す (失敗したら、次にアプリを起動し直すまで試さない)。
    Returns: 締めた日 (date) か None
    """
    try:
        df = load_score_data()
        if df.empty:
            return None
        today = get_today_logical_date(df)
        days = df.loc[df["論理日付"] < today, "論理日付"]
        if days.empty:
            return None
        d = max(days)
        if (today - d).days > AUTO_CLOSE_LOOKBACK_DAYS or CLOSE_DAY in get_day_closings(load_closings(), d):
            return None
        at = datetime.combine(d + timedelta(days=1), dt_time(AUTO_CLOSE_HOUR, 0))
        if now_jst() < at:
            return None
        state = _auto_close_state()
        with state["lock"]:
            if d in state["tried"]:
                return None
            state["tried"].add(d)
            ok, _, _ = do_closing(CLOSE_DAY, target_date=d, at=at)
        return d if ok else None
    except Exception:
        return None


def undo_closing(kind, target_date):
    """指定日の締めを1行削除して取り消す。対局データには触らない。"""
    try:
        _, closings, _ = _read_score_and_close_fresh()
        cand = closings[(closings["論理日付"] == target_date) & (closings["種類"] == kind)]
        if cand.empty:
            return False, "取り消せる締めがありません"
        row_no = int(cand["_row"].max())
        ws = _get_ws(SHEET_CLOSE)
        _with_retry(lambda: ws.delete_rows(row_no), write=True)
        clear_cache()
        return True, None
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


# ==========================================
# 4. 日付・集計ヘルパー
# ==========================================
def get_today_logical_date(df_score=None, close_times=None):
    """
    今の論理日付 (営業日)。9時を過ぎても、前の日の1日締めがまだなら12時までは前の日 (compute_logical_dates と同じ決まり)。
    df_score / close_times を渡さなければ表示用 (60秒キャッシュ) のデータを使う。
    """
    if df_score is None:
        df_score = load_score_data()
    if close_times is None:
        close_times = load_close_times()
    dts = df_score["日時Obj"] if "日時Obj" in df_score.columns else None
    return logical_date_at(now_jst(), dts, close_times)

def get_games_by_date(df, target_date):
    """指定した論理日付の対局を返す (卓・SetNo・GameNo順)"""
    if df is None or df.empty:
        return pd.DataFrame()
    df_day = df[df["論理日付"] == target_date].copy()
    if df_day.empty:
        return df_day
    sort_keys = [k for k in ["TableNo", "SetNo", "GameNo"] if k in df_day.columns]
    if sort_keys:
        df_day = df_day.sort_values(sort_keys).reset_index(drop=True)
    return df_day

def calc_game_fee(df_games):
    """
    対局群のゲーム代を計算する。トップ (1着) を取った人が、自分のタイプの枚数を払う。
    備考 (東１終了・２人飛ばし・５連勝〜) があれば、その局の分を値引きする (メインアプリと同じ)。
    Returns: {"games": 対局数, "lines": [(タイプ, トップ回数, 1回の枚数, 小計)],
              "discounts": [(備考, 回数, 1回の値引き, 値引き小計)], "gross": 値引き前, "discount": 値引き合計,
              "total": 値引き後の合計枚数, "unknown": タイプ不明のトップ回数}
    """
    tops = {t: 0 for t in TYPE_BUTTON_ORDER}
    unknown = 0
    disc_count = {t: 0 for t in NOTE_DISCOUNTS}
    for _, row in df_games.iterrows():
        for tag in note_tags(row.get("備考", "")):
            disc_count[tag] += 1
        for seat in ["A", "B", "C"]:
            try:
                rk = int(float(row.get(f"{seat}着順", 0)))
            except (TypeError, ValueError):
                rk = 0
            if rk != 1:
                continue
            t = _normalize_play_type(row.get(f"{seat}タイプ", ""))
            if t in tops:
                tops[t] += 1
            else:
                unknown += 1
    lines = [(t, tops[t], GAME_FEE_TABLE[t], tops[t] * GAME_FEE_TABLE[t])
             for t in TYPE_BUTTON_ORDER if tops[t] > 0]
    discounts = [(t, disc_count[t], NOTE_DISCOUNTS[t], disc_count[t] * NOTE_DISCOUNTS[t])
                 for t in NOTE_DISCOUNTS if disc_count[t] > 0]
    gross = sum(l[3] for l in lines)
    discount = sum(d[3] for d in discounts)
    return {"games": len(df_games), "lines": lines, "discounts": discounts,
            "gross": gross, "discount": discount, "total": gross - discount, "unknown": unknown}


def fee_breakdown_text(info, sep="、"):
    """例: 'A客トップ 2回×3枚=6枚、Aスタッフトップ 1回×1枚=1枚'"""
    parts = [f"{TYPE_LABELS[t]}トップ {n}回×{unit}枚={sub}枚" for t, n, unit, sub in info["lines"]]
    parts += [f"値引き {t} {n}回×{unit}枚=−{sub}枚" for t, n, unit, sub in info.get("discounts", [])]
    if info.get("unknown"):
        parts.append(f"タイプ不明のトップ {info['unknown']}回（0枚で計算）")
    return sep.join(parts)


def get_fee_cuts(fees, table_no):
    """指定卓の区切り (集金) を LastGameNo の昇順で返す"""
    if fees is None or fees.empty:
        return []
    f = fees[fees["TableNo"] == int(table_no)].sort_values("LastGameNo")
    return f.to_dict("records")


def get_open_section_games(df_score, fees, table_no, target_date):
    """指定卓・指定日の対局のうち、まだゲーム代を集めていないもの (最後の区切りより後)"""
    df_day = get_games_by_date(df_score, target_date)
    if df_day.empty:
        return df_day
    df_tbl = df_day[df_day["TableNo"] == int(table_no)]
    cuts = get_fee_cuts(fees, table_no)
    if cuts:
        df_tbl = df_tbl[df_tbl["GameNo"] > cuts[-1]["LastGameNo"]]
    return df_tbl.sort_values("GameNo").reset_index(drop=True)


def get_next_game_no(df):
    if df is None or df.empty or "GameNo" not in df.columns:
        return 1
    max_no = pd.to_numeric(df["GameNo"], errors='coerce').fillna(0).max()
    return int(max_no) + 1

def get_available_dates(df):
    """対局が存在する論理日付のリストを新しい順で返す"""
    if df is None or df.empty or "論理日付" not in df.columns:
        return []
    dates = sorted([d for d in df["論理日付"].unique() if d and d != date(1900, 1, 1)], reverse=True)
    return dates


# ==========================================
# 5. 紙の着順表を描画する (写真の形式を再現)
# ==========================================
def render_paper_sheet(df_day, target_date, fees=None, side_by_side=False):
    """
    指定日の対局を「紙の着順表」風に表示する。
    卓ごとに、各局の実際の着席メンバーを正確に表示。
    メンバーが変わったタイミングで名前行を挿入する。
    ゲーム代を集めたところで区切り、区切りごとにゲーム代の枚数と内訳を出す。
    """
    if df_day.empty:
        st.info("この日の対局データはありません。")
        return

    tables = sorted(df_day["TableNo"].unique()) if "TableNo" in df_day.columns else [1]
    # side_by_side: 卓を横に並べる (締めの一覧用。スマホでは Streamlit が縦に並べ直す)
    per_row = min(len(tables), 3) if side_by_side else 1
    if per_row == 1:
        for table_no in tables:
            _render_one_sheet(df_day, table_no, fees)
        return
    for i in range(0, len(tables), per_row):
        for place, table_no in zip(st.columns(per_row), tables[i:i + per_row]):
            with place:
                _render_one_sheet(df_day, table_no, fees)


def _render_one_sheet(df_day, table_no, fees):
    """1卓分 (見出し + 着順表)"""
    df_tbl = df_day[df_day["TableNo"] == table_no].copy()
    if not df_tbl.empty:
        st.markdown(_html(f'<div class="paper-title" style="border-top: 4px solid {table_color(table_no)};">'
                          f'{table_mark(table_no)} {int(table_no)}卓</div>'), unsafe_allow_html=True)
        _render_table(df_tbl, get_fee_cuts(fees, table_no))


def _hhmm(text):
    """「2026-12-05 6:30:12」なども読めるように、日時の文字から 時:分 を取り出す (読めなければ空)"""
    t = pd.to_datetime(str(text).strip(), errors="coerce")
    return "" if pd.isna(t) else t.strftime("%H:%M")


def _fee_row_html(info, cut, df_sec, first_no=None, last_no=None):
    """
    区切りの最後に入れる「ゲーム代」の行 (2026-12-05〜 たたみ式)。
    1行目に「ゲーム代 N枚・何回目〜何回目・集金済 時刻・内訳」。押すと、締めと同じ A・B の2段の表が右寄せで開く。
    集金済みの区切りは最初たたんでおき、未集金の区切りだけ最初から開いておく。
    """
    if cut is not None:
        status = f'<span class="fee-status done">集金済 {_hhmm(cut.get("日時", ""))}</span>'
    else:
        status = '<span class="fee-status open">未集金</span>'
    span = f"{first_no}〜{last_no}回" if first_no is not None and last_no is not None else f"{info['games']}回"
    detail = _ab_table_html(df_sec, as_back=False, compact=True)
    return (
        f'<tr class="fee-row{" paid" if cut is not None else ""}"><td colspan="4">'
        f'<details class="fee-fold"{"" if cut is not None else " open"}><summary>'
        f'<span class="fee-head">ゲーム代 <b class="fee-total">{info["total"]}枚</b>'
        f'<span class="fee-games">{span}</span></span>'
        f'<span class="fee-right">{status}<span class="fee-more">内訳</span></span></summary>'
        f'<div class="fee-detail">{detail}</div></details>'
        '</td></tr>'
    )


def _mid_row_html(rec):
    """中間締めの位置に入れる赤い線の行"""
    return (f'<tr class="mid-row"><td colspan="4">中間締め {_hhmm(rec.get("日時", ""))}'
            f'<span>（ここまで{int(rec.get("回数", 0) or 0)}回・全卓）</span></td></tr>')


def display_name(nm):
    """
    画面に出す名前。かっこの中 (読みがな) は出さない (例: 「錦織（にしきおり）s」→「錦織s」)。データの名前はそのまま。
    ※ メインアプリ (main.py) と入力アプリ (ranking_view.py) に同じ関数がある。片方を直したらもう片方も直すこと。
    """
    s = str(nm)
    out = re.sub(r"\s*[（(][^（()）]*[）)]\s*", "", s).strip()
    return out or s


def display_names(names):
    """
    名前を選ぶ一覧に渡す {名前: 画面に出す名前}。かっこの中を除くと同じになってしまう人どうし
    (例: 「井出（いで）」と「井出（いでた）」) は区別できるよう、元の名前のまま出す。
    ※ メインアプリ (main.py) と入力アプリ (ranking_view.py) に同じ関数がある。片方を直したらもう片方も直すこと。
    """
    names = [str(n) for n in names]
    short = {n: display_name(n) for n in names}
    count = {}
    for v in short.values():
        count[v] = count.get(v, 0) + 1
    return {n: v for n, v in short.items() if v != n and count[v] == 1}


def _name_cell_html(nm, tp):
    """
    着順表の名前のマス。名前はかっこの中 (読みがな) を除いて出す (display_name)。タイプは名前の後ろ。
    列の幅は名前の長さに関係なくそろえてある (CSS の table-layout: fixed) ので、長い名前はマスの中で折り返す。
    ※ メインアプリ (main.py) と入力アプリ (ranking_view.py) に同じ関数がある。片方を直したらもう片方も直すこと。
    """
    nm = html_escape(display_name(nm))
    type_disp = f'<span class="name-type">{html_escape(tp)}</span>' if tp else ""
    return f'<td><span class="name-txt">{nm}</span>{type_disp}</td>'


def _time_html(t):
    """着順表の「回」の欄に出す時刻 (例: 14:05)。日時が読めない回は出さない"""
    if t is None or pd.isna(t) or t.year <= 1900:
        return ""
    return f'<span class="no-time">{t.strftime("%H:%M")}</span>'


PAPER_CHUNK = 20   # 着順表の1列の回数。紙の着順表と同じく、左の列を上から下まで埋めてから次の列へ進む


def _split_chunks(items, size=PAPER_CHUNK):
    """items を先頭から size 個ずつの列に分ける (最後の列だけ短くなる)。入力が増えても前の列は動かない"""
    return [items[i:i + size] for i in range(0, len(items), size)]


def _paper_html(blocks, foot=""):
    """
    着順表の列を並べる。幅のある画面 (iPad・PC) では左から右へ同じ幅で並べ (CSS の .paper-cols)、
    スマホでは縦に1本につなげて見せる。どちらも 1列目の上 → 下 → 2列目の上 → 下 … の順に読む。
    """
    inner = "".join(f'<div class="paper-block">{b}</div>' for b in blocks)
    return f'<div class="paper-wrap"><div class="paper-cols">{inner}</div>{foot}</div>'


def _sheet_order(df_tbl, cuts=None):
    """
    着順表に出す順に並べる。_sec = 区切り番号 (この回より前にある集金の数)、_no = 表の「回」の番号。
    同じ区切り・同じセットの中は時刻順 (後から日時を指定して入れた回も正しい位置に)。同じ時刻なら入力順 (GameNo)
    """
    cut_nos = [int(c["LastGameNo"]) for c in (cuts or [])]
    df_tbl = df_tbl.copy()
    df_tbl["_sec"] = [bisect.bisect_left(cut_nos, int(g)) for g in df_tbl["GameNo"]]
    sort_keys = ["_sec"] + [k for k in ["SetNo", "日時Obj", "GameNo"] if k in df_tbl.columns]
    df_tbl = df_tbl.sort_values(sort_keys, kind="stable").reset_index(drop=True)
    df_tbl["_no"] = range(1, len(df_tbl) + 1)
    return df_tbl


def _render_table(df_tbl, cuts=None):
    """
    1卓分の着順表を描画。
    各局の実際のメンバーを表示し、メンバーが変わったら名前行を差し込む。
    名前抜けを防ぐため、局ごとに実データを参照する。
    cuts (集金の区切り) があれば、区切りごとにゲーム代の行を入れる。
    """
    cuts = cuts or []
    cut_nos = [int(c["LastGameNo"]) for c in cuts]

    df_tbl = _sheet_order(df_tbl, cuts)

    # 中間締めの位置 (締めは全卓共通の GameNo。この卓で、締めに入る回のうち表で一番下の回のあとに線を引く)
    mid_rec, mid_after = None, None
    try:
        if not df_tbl.empty and "論理日付" in df_tbl.columns:
            mid_rec = get_day_closings(load_closings(), df_tbl["論理日付"].iloc[0]).get(CLOSE_MID)
    except Exception:
        mid_rec = None
    if mid_rec is not None:
        inside = [i for i, g in enumerate(df_tbl["GameNo"]) if int(g) <= int(mid_rec["LastGameNo"])]
        if inside:   # 締めのあとに回が無いときも、最後の回の下に線を引く (どこまで締めたか分かるように)
            mid_after = int(df_tbl["GameNo"].iloc[inside[-1]])

    thead = ('<thead><tr><th class="col-no">回</th><th class="seat-head-A">A席</th>'
             '<th class="seat-head-B">B席</th><th class="seat-head-C">C席</th></tr></thead>')

    # 1回ごとに (区切り番号, メンバー, 名前行, 着順行, この回のあとに入れるゲーム代の行) を作り、20回ずつの列に分ける
    totals = {"done": 0, "open": 0}
    entries = []
    game_idx = 0
    for sec, df_sec in df_tbl.groupby("_sec", sort=True):
        n_sec = len(df_sec)
        for i, (_, row) in enumerate(df_sec.iterrows()):
            game_idx += 1
            cur_names, cur_types, cur_ranks = {}, {}, {}
            for seat in ["A", "B", "C"]:
                cur_names[seat] = str(row.get(f"{seat}さん", "")).strip()
                cur_types[seat] = str(row.get(f"{seat}タイプ", "")).strip()
                try:
                    cur_ranks[seat] = int(float(row.get(f"{seat}着順", 0)))
                except (TypeError, ValueError):
                    cur_ranks[seat] = 0

            # 名前かタイプが前の回と変わったら名前行を出し直す (同じ人でも途中でタイプを変えたら分かるように)
            members = tuple(cur_names[x] for x in "ABC") + tuple(cur_types[x] for x in "ABC")
            paid = sec < len(cuts)   # 集金済みの区切りの回は色を変える (どこまで集めたか分かるように)
            pcls = " paid" if paid else ""
            name_html = f'<tr class="name-row{pcls}"><td class="col-no"></td>'
            for seat in ["A", "B", "C"]:
                name_html += _name_cell_html(cur_names[seat] or "-", cur_types[seat])
            name_html += '</tr>'

            # 着順行 (回の番号はその日・その卓での連番。内部用の GameNo は出さない)。番号の下に記録の時刻
            row_html = f'<tr class="{pcls.strip()}"><td class="col-no">{game_idx}{_time_html(row.get("日時Obj"))}</td>'
            for seat in ["A", "B", "C"]:
                rk = cur_ranks[seat]
                if rk == 1:
                    tags = note_tags(row.get("備考", ""))
                    mark = "".join(f'<span class="memo-tag">{NOTE_SHORT[t]}−{NOTE_DISCOUNTS[t]}</span>' for t in tags)
                    row_html += f'<td class="rank-cell rank1">1{mark}</td>'
                elif rk in [2, 3]:
                    row_html += f'<td class="rank-cell">{rk}</td>'
                else:
                    row_html += '<td class="empty-cell">·</td>'
            row_html += '</tr>'

            if i == 0:
                sec_first = game_idx
            fee_html = ""
            if i == n_sec - 1:   # 区切りの最後の回のあとにゲーム代の行
                info = calc_game_fee(df_sec)
                cut = cuts[sec] if sec < len(cuts) else None
                totals["done" if cut is not None else "open"] += info["total"]
                fee_html = _fee_row_html(info, cut, df_sec, sec_first, game_idx)
            if mid_after is not None and int(row["GameNo"]) == mid_after:
                fee_html += _mid_row_html(mid_rec)   # ゲーム代の行があれば、そのあとに線
            entries.append((sec, members, name_html, row_html, fee_html))

    blocks = []
    for col in _split_chunks(entries):
        body, prev_sec, prev_members = "", None, None   # 列の最初と区切りのあとは名前行を出し直す
        for sec, members, name_html, row_html, fee_html in col:
            if sec != prev_sec:
                prev_members = None
                prev_sec = sec
            if members != prev_members:
                body += name_html
                prev_members = members
            body += row_html + fee_html
        blocks.append(f'<table class="paper-table">{thead}<tbody>{body}</tbody></table>')

    # この日の合計
    total = totals["done"] + totals["open"]
    foot = (f'<table class="paper-table paper-foot"><tbody><tr class="gamecount-row"><td class="col-no">計</td>'
            f'<td colspan="3" style="text-align:left;padding-left:8px;">この卓のゲーム代 合計 <strong>{total}枚</strong>')
    if totals["open"]:
        foot += f'（集金済 {totals["done"]}枚・未集金 {totals["open"]}枚）'
    foot += '</td></tr></tbody></table>'

    html = _paper_html(blocks, foot)
    st.markdown(html, unsafe_allow_html=True)


# ==========================================
# 6. 成績を付けるページ
# ==========================================
SEATS = ["A", "B", "C"]
SEAT_LABELS = {"A": "A席", "B": "B席", "C": "C席"}
TYPE_SHORT = {"A客": "A客", "B客": "B客", "AS": "AS", "BS": "BS"}

# 卓ごとの色 (2卓以上立ったとき、どの卓に入力しているか一目で分かるように)。
# 印の色と、カード・着順表の見出しの色をそろえている。文字色(白)とのコントラスト比 4.5 以上。
TABLE_MARKS = ["🔵", "🟠", "🟢", "🟣", "🔴", "🟤", "⚫", "🟡"]
TABLE_COLORS = ["#3f6597", "#a85a1f", "#2f7449", "#7c4593", "#a83a3a", "#6b4a2f", "#3d3d3d", "#8a6d00"]


def table_mark(t):
    return TABLE_MARKS[(int(t) - 1) % len(TABLE_MARKS)]


def table_color(t):
    return TABLE_COLORS[(int(t) - 1) % len(TABLE_COLORS)]


def table_tag_html(t, extra=""):
    return f'<span class="tbl-tag" style="background:{table_color(t)}">{int(t)}卓{extra}</span>'


# ---------- 名前を選ぶボトムシート ----------
# 開閉・絞り込みはブラウザの中だけで行い (通信なし)、名前を選んだときだけ Python に知らせる。
# <dialog> の showModal() は必ず最前面に出るので、下に固定した操作ボタンにも隠れない。
# 画面の部品 (HTML / CSS / JS) は name_sheet.py にあり、メインアプリと共通。
_name_sheet = st.components.v2.component("pine_name_sheet", html=NAME_SHEET_HTML, css=NAME_SHEET_CSS, js=NAME_SHEET_JS)


def name_picker(label, names, state_key, name_types, recent=(), month=(), taken=None, can_clear=True):
    """
    名前の欄 (押すとボトムシートが開く)。選んだ名前は session_state[state_key] に入る (空席なら None)。
    state_key はウィジェットのキーではないので、いつ書き換えてもよく、その値がそのまま画面に出る。
    name_types = {名前: タイプ} (シートの中でタイプごとに絞り込むため。無い人は名前から推測)
    recent = いちばん上に出す人 (今日打った人)、month = その次に出す人 (直近1ヶ月で打った人。recent と重なってよい)。
    どちらにもいない人は、線を引いてその下に出す。
    taken = {名前: ほかの席} (印を付けるだけで、選ぶことはできる)
    """
    ss = st.session_state
    comp_key = f"sheet_{state_key}"

    def _on_pick():
        picked = ss[comp_key].picked
        if picked:
            ss[state_key] = picked["name"] or None

    value = ss.get(state_key)
    known = set(names)
    _name_sheet(
        key=comp_key, on_picked_change=_on_pick,
        data={"label": label, "value": value, "names": list(names), "disp": display_names(names),
              "types": {n: name_types.get(n) or _guess_type_from_name(n) for n in names},
              "tabs": [{"type": "", "label": "すべて"}] + [{"type": t, "label": TYPE_LABELS[t]} for t in TYPE_BUTTON_ORDER],
              "recent": [n for n in recent if n in known], "month": [n for n in month if n in known],
              "taken": taken or {}, "can_clear": can_clear},
    )
    return value


# ---------- 「保存して次へ」「保存して空席に」ボタン (押すと沈み、保存が終わるまで中でリングが回る) ----------
SAVE_BTN_HTML = """
<button type="button" class="save" id="save">
  <span class="face"><span class="ring" aria-hidden="true"></span><svg class="check" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg><span id="text" aria-live="polite"></span></span>
</button>
"""

SAVE_BTN_CSS = """
/* 全体で52px (「クリア」と同じ)。上の面 (.face) 47px + 下に見える側面 5px。押すと面が側面の分だけ沈む */
.save {
    display: block; width: 100%; height: 52px; padding: 0 0 5px; border: none; border-radius: 12px; cursor: pointer;
    background: #0f2a1f; color: #ffffff; touch-action: manipulation;
    -webkit-tap-highlight-color: transparent; user-select: none; -webkit-user-select: none;
    font-family: "Zen Kaku Gothic New", "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans JP", Meiryo, sans-serif;
}
.face {
    height: 47px; display: flex; align-items: center; justify-content: center; gap: 8px; border-radius: 12px;
    background: #1f4d3a; font-size: clamp(11px, 3.6vw, 14.4px); font-weight: 800; line-height: 1.2; white-space: nowrap;
    transition: transform 0.12s ease-out;
}
.save:active:not(:disabled) .face, .save.busy .face { transform: translateY(5px); background: #173b2c; transition-duration: 0.03s; }
.save:focus-visible { outline: 2px solid #1f4d3a; outline-offset: 2px; }
/* 白いキー (保存して空席に)。緑の「保存して次へ」と見分けられるように */
.save.light { background: #9aa59d; color: #1d2320; }
.save.light .face { background: #fbfbf7; font-weight: 700; }
.save.light:active:not(:disabled) .face, .save.light.busy .face { background: #eef1ec; }
.save.light .ring { border-color: rgba(31,77,58, 0.3); border-top-color: #1f4d3a; }
/* まだ押せないとき: ほかのボタンと同じ点線枠で、平らにする (保存できた直後の ✓ の間は元の色のまま) */
.save:disabled:not(.busy):not(.done) { padding: 0; background: #d3d9d3; color: #47514b; border: 1px dashed #9aa59d; cursor: not-allowed; }
.save:disabled:not(.busy):not(.done) .face { height: 50px; background: none; }
.save.done { cursor: default; }
.save.busy { cursor: progress; }
.ring {
    display: none; flex: none; box-sizing: border-box; width: 20px; height: 20px; border-radius: 50%;
    border: 3px solid rgba(255, 255, 255, 0.35); border-top-color: #ffffff; animation: spin 0.8s linear infinite;
}
.save.busy .ring { display: block; }
@keyframes spin { to { transform: rotate(360deg); } }
/* 保存できた直後: ✓ を線で描く */
.check { display: none; flex: none; width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 3;
         stroke-linecap: round; stroke-linejoin: round; stroke-dasharray: 24; stroke-dashoffset: 24; }
.save.done .check { display: block; animation: draw 0.35s ease-out 0.05s forwards; }
.save.done .ring { display: none; }
@keyframes draw { to { stroke-dashoffset: 0; } }
@media (prefers-reduced-motion: reduce) {
    .face { transition: none; } .ring { animation-duration: 2s; }
    .save.done .check { animation: none; stroke-dashoffset: 0; }
}
"""

SAVE_BTN_JS = """
export default function (component) {
    const { data, parentElement, setTriggerValue } = component;
    const btn = parentElement.querySelector("#save"), text = parentElement.querySelector("#text");
    btn.data = data;   // タイマーからは最新の data を見る

    const show = (busy) => {
        const d = btn.data, done = !busy && btn.classList.contains("done");
        btn.classList.toggle("busy", busy);
        btn.disabled = busy || done || d.disabled;
        btn.setAttribute("aria-busy", String(busy));
        text.textContent = busy ? "保存中…" : done ? "保存しました" : d.label;
    };
    // 保存できた直後は、1.2秒だけ ✓「保存しました」を出す (data.done = 保存できた時刻。1回だけ)
    if (data.done && btn.doneFor !== data.done) {
        btn.doneFor = data.done;
        btn.classList.add("done");
        clearTimeout(btn.doneTimer);
        btn.doneTimer = setTimeout(() => { btn.classList.remove("done"); show(btn.data.busy); }, 1200);
    }
    btn.classList.toggle("light", data.light);
    btn.title = data.help;
    // btn.sent = 押したときの受付番号。サーバーが受け付けると data.seq が変わるので、
    // それまではブラウザ側で、そのあとは data.busy でリングを出す
    if (btn.sent !== undefined && btn.sent !== data.seq) {
        btn.sent = undefined;
        clearTimeout(btn.timer);
    }
    // 2つの保存ボタンで共有する。片方を押した直後 (サーバーが受け付ける前) に、もう片方を押せないように
    if (window.pineSaveSent !== data.seq) window.pineSaveSent = undefined;
    show(data.busy || btn.sent !== undefined);

    btn.ontouchstart = () => {};   // iPhone で :active (沈む動き) を効かせるため
    btn.onclick = () => {
        if (btn.disabled || window.pineSaveSent === data.seq) return;
        btn.sent = window.pineSaveSent = data.seq;
        show(true);
        // 通信が切れていて受け付けられなかったとき、回り続けないように戻す
        btn.timer = setTimeout(() => {
            btn.sent = window.pineSaveSent = undefined;
            show(data.busy);
        }, 30000);
        setTriggerValue("pressed", true);
    };
}
"""

_save_button = st.components.v2.component("pine_save_button", html=SAVE_BTN_HTML, css=SAVE_BTN_CSS, js=SAVE_BTN_JS)


def save_button(kind, label, help_text, saving, can_save, light=False):
    """
    保存ボタン。kind = "next" (保存して次へ) / "reset" (保存して空席に)。saving = この実行で保存する kind (なければ None)
    押されると save_request に kind を入れるだけで、保存は page_input で行う
    """
    ss = st.session_state
    key = f"btn_save_{kind}"

    def _on_press():
        if ss[key].pressed:
            ss["save_request"] = kind
            ss["save_seq"] = ss.get("save_seq", 0) + 1

    done = ss.get("save_done")   # 保存できた直後なら (kind, 時刻)。押したほうのボタンに ✓ を出す
    done_at = done[1] if done and done[0] == kind and time.time() - done[1] < 3 else None
    _save_button(key=key, on_pressed_change=_on_press,
                 data={"label": label, "help": help_text, "light": light, "busy": saving == kind,
                       "disabled": bool(saving) or not can_save, "seq": ss.get("save_seq", 0),
                       "done": done_at})


def _recent_names(df_games):
    """df_games の対局に出た人を、最後に打ったのが新しい順に返す"""
    if df_games is None or df_games.empty:
        return []
    df = df_games.sort_values([k for k in ["日時Obj", "GameNo"] if k in df_games.columns], ascending=False)
    found = (str(r.get(f"{s}さん", "")).strip() for r in df.to_dict("records") for s in SEATS)
    return list(dict.fromkeys(n for n in found if n))


def _month_names(df_all, today):
    """直近1ヶ月 (1ヶ月前の同じ日〜今日の営業日) に打った人を、最後に打ったのが新しい順に返す"""
    if df_all is None or df_all.empty:
        return []
    since = (pd.Timestamp(today) - pd.DateOffset(months=1)).date()
    return _recent_names(df_all[df_all["論理日付"].between(since, today)])


def _seat_key(table_no, seat):
    """名前欄の値のキー。卓ごとに別にして、卓を切り替えても各卓のメンバーを覚えておく"""
    return f"sel_name_{int(table_no)}_{seat}"


def _table_mem(table_no):
    """
    卓ごとの入力内容 (名前・手で変えたタイプ) の控え。
    Streamlit は画面に出ていない入力欄の値を捨てるので、別の卓に切り替えて戻ってきたときに、ここから戻す。
    """
    mem = st.session_state.setdefault("table_mem", {})
    return mem.setdefault(int(table_no), {"names": {}, "types": {}})


def _clear_seats(table_no):
    """
    その卓を全員空席にする (ボタンの on_click、またはウィジェットを描く前に呼ぶ)。
    名前欄 (name_picker) は session_state の値をそのまま表示するので、None にすれば空に戻る。
    """
    for seat in SEATS:
        st.session_state[_seat_key(table_no, seat)] = None
    _table_mem(table_no)["names"] = {}
    st.session_state["input_round"] = st.session_state.get("input_round", 0) + 1


def _rank_key(mkey, seat):
    return f"rank_{mkey}_{seat}"


def _on_rank_change(mkey, seat):
    """
    ある席の着順を選んだとき (on_change):
    - 同じ着順がほかの席に付いていたら、その席と入れ替える (重複でエラーにしない)
    - 2人の着順が決まったら、残りの1人に残りの着順を自動で入れる
    """
    ss = st.session_state
    prev = ss.setdefault("rank_prev", {}).get(mkey, {})
    new = ss.get(_rank_key(mkey, seat))
    if new is not None:
        for t in SEATS:
            if t != seat and ss.get(_rank_key(mkey, t)) == new:
                ss[_rank_key(mkey, t)] = prev.get(seat)   # この席の元の着順と入れ替え
    vals = {x: ss.get(_rank_key(mkey, x)) for x in SEATS}
    filled = [x for x in SEATS if vals[x] is not None]
    if len(filled) == 2 and len({vals[x] for x in filled}) == 2:
        empty = next(x for x in SEATS if vals[x] is None)
        ss[_rank_key(mkey, empty)] = ({1, 2, 3} - {vals[x] for x in filled}).pop()
    ss["rank_prev"][mkey] = {x: ss.get(_rank_key(mkey, x)) for x in SEATS}


def _step_label(left, right=""):
    """小さな見出し (左に何をするか、右に補足)"""
    st.markdown(_html(f'<div class="step-label"><b>{left}</b><span>{right}</span></div>'),
                unsafe_allow_html=True)


def _chips_html(seat_info, ranks):
    """
    上に並べる選手チップ。
    - 着順が決まったら「1着」などを表示し、トップの人を緑で強調 (トップがゲーム代を払うので)
    - まだ着順が無いうちは、次に名前を入れる席を緑で強調
    """
    top = next((s for s, r in ranks.items() if r == 1), None)
    first_empty = next((s for s in SEATS if not seat_info[s]["name"]), None)
    active = top or first_empty
    html = '<div class="chips">'
    for s in SEATS:
        nm, tp = seat_info[s]["name"], seat_info[s]["type"]
        if nm:
            sub = (f'<span class="rk rk{ranks[s]}">{ranks[s]}</span>着' if s in ranks else "---")
            sub += f"・{TYPE_SHORT.get(tp, '')}" if tp else ""
            cls = "active" if s == active else "done"
            check = '<span class="chip-check">✓</span>'
            name_html = html_escape(display_name(nm))
        else:
            sub, cls, check, name_html = "---", ("active" if s == active else "empty"), "", "未選択"
        html += (f'<div class="chip {cls}">{check}<div class="chip-seat">{SEAT_LABELS[s]}</div>'
                 f'<div class="chip-name">{name_html}</div><div class="chip-sub">{sub}</div></div>')
    return html + "</div>"


def get_table_status(df_today, fees, today):
    """
    今日の卓ごとの状況。{卓番: {"games": 局数, "last_set": 最後のセット, "open_fee": 未集金枚数,
    "last_members": 最後の局の3人, "last_time": 最後の局の時刻}}
    """
    status = {}
    if df_today is None or df_today.empty:
        return status
    for t, g in df_today.groupby("TableNo"):
        g = g.sort_values(["日時Obj", "GameNo"])
        last = g.iloc[-1]
        df_open = get_open_section_games(df_today, fees, int(t), today)
        status[int(t)] = {
            "games": len(g),
            "last_set": int(last["SetNo"]) if str(last["SetNo"]).strip() else 1,
            "open_fee": calc_game_fee(df_open)["total"] if not df_open.empty else 0,
            "last_members": {str(last[f"{s}さん"]).strip() for s in SEATS} - {""},
            "last_time": last["日時Obj"],
        }
    return status


# ---------- 取り消し付きスナックバー (保存した直後に「取り消す」を出す) ----------
UNDO_SECONDS = 10   # スナックバーを出しておく秒数


def _undo_save(offer):
    """
    スナックバーの「取り消す」(on_click)。保存したばかりの1回をシートから消し、入力欄をその回の内容に戻す。
    消すのは保存したときの GameNo の行だけ (毎回最新を読んで探す)。logs には「削除」と書く。
    """
    ss = st.session_state
    ss.pop("undo_offer", None)
    t = int(offer["table"])
    ok, err = delete_score_row(offer["gno"], f"入力アプリ {t}卓 {offer['no']}回目 保存の取り消し: {offer['detail']}",
                               keep=False)
    if not ok:
        ss["save_notice"] = ("error", f"取り消せませんでした（「まちがいを直す」から消してください）: {err}")
        return
    ss.pop("input_last_saved", None)   # 同じ内容をすぐ保存し直せるように
    # 入力欄を戻す: 卓・名前・着順・備考
    ss["cur_table"] = t
    ss["table_pick"] = t
    for seat in SEATS:
        ss[_seat_key(t, seat)] = offer["names"][seat]
    _table_mem(t)["names"] = dict(offer["names"])
    ss["input_round"] = ss.get("input_round", 0) + 1
    names = [offer["names"][x] for x in SEATS]
    mkey = f"{t}_{ss['input_round']}_{'|'.join(names)}"
    for seat in SEATS:
        ss[_rank_key(mkey, seat)] = offer["ranks"][seat]
    ss.setdefault("rank_prev", {})[mkey] = dict(offer["ranks"])
    ss[f"memo_{t}_{ss['input_round']}"] = list(offer["memo"])
    ss["input_flash"] = f"{t}卓の{offer['no']}回目の保存を取り消しました（入力を元に戻しました）"


def _render_undo_bar(slot, offer):
    """
    スナックバーを出す (場所はお知らせの枠だが、CSS で画面の下の操作ボタンの上に固定して浮かせる)。
    UNDO_SECONDS たつと CSS で消え、次に画面が動いたときに session_state からも消える
    """
    left = max(0.5, UNDO_SECONDS - (time.time() - offer["t"]))
    with slot.container():
        with st.container(key="undo_bar"):
            st.markdown(_html(
                f'<style>.st-key-undo_bar {{ --snack-left: {left:.1f}s; }}</style>'
                f'<div class="snack-text">✅ {table_mark(offer["table"])} {int(offer["table"])}卓 '
                f'{offer["no"]}回目を保存しました<small>{html_escape(offer["result"])}</small></div>'),
                unsafe_allow_html=True)
            st.button("取り消す", key="undo_btn", on_click=_undo_save, args=(offer,),
                      help="保存したこの回を消して、入力欄を元に戻します")


# ---------- 今日の記録の一覧 (行を左にスワイプ、またはタップすると「直す」「消す」が出る) ----------
SWIPE_HTML = """
<div class="hint">行を左にスワイプ（またはタップ）すると「直す」「消す」が出ます</div>
<ul class="list" id="list"></ul>
"""

SWIPE_CSS = """
:host { display: block; }
* { box-sizing: border-box; }
.hint { font-size: 12px; color: #525c56; margin: 0 0 6px;
        font-family: "Zen Kaku Gothic New", "Hiragino Sans", "Noto Sans JP", Meiryo, sans-serif; }
.list { list-style: none; margin: 0; padding: 0; max-height: 330px; overflow-y: auto; overscroll-behavior: contain;
        border: 1px solid #d3d9d3; border-radius: 12px; background: #fbfbf7;
        font-family: "Zen Kaku Gothic New", "Hiragino Sans", "Noto Sans JP", Meiryo, sans-serif; }
.row { position: relative; overflow: hidden; border-bottom: 1px solid #dde2dd; }
.row:last-child { border-bottom: none; }
/* 閉じているときは裏のボタンを隠す (端数のずれで色が細い線になって見えるため) */
.acts { position: absolute; inset: 0 0 0 auto; display: flex; visibility: hidden; }
.row.open .acts, .row.moving .acts { visibility: visible; }
.acts button { width: 72px; border: none; color: #ffffff; font-size: 14px; font-weight: 800; cursor: pointer;
               font-family: inherit; }
.acts .fix { background: #1f4d3a; }
.acts .del { background: #9a2f2f; }
.acts button:focus-visible { outline: 3px solid #1d2320; outline-offset: -3px; }
.front { position: relative; z-index: 1; display: flex; align-items: center; gap: 10px; min-height: 52px;
         padding: 8px 12px; background: #fbfbf7; color: #1d2320; touch-action: pan-y; user-select: none;
         -webkit-user-select: none; cursor: grab; transition: transform 0.2s ease-out; }
.front.drag { transition: none; }
.row.sel .front { background: #e1ebe4; }
.no { flex: none; min-width: 44px; font-weight: 800; font-size: 14px; }
.no small { display: block; font-weight: 400; font-size: 11px; color: #525c56; }
.txt { flex: 1 1 auto; min-width: 0; font-size: 13px; line-height: 1.35; overflow-wrap: anywhere; }
.memo { display: inline-block; margin-left: 4px; font-size: 11px; color: #9a2f2f; font-weight: 700; }
.chev { flex: none; color: #7d8780; font-size: 16px; }
/* 一覧が変わったときは、行を上から少しずつずらして出す */
.row.rise { animation: rise 0.26s ease-out both; }
@keyframes rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .front { transition: none; } .row.rise { animation: none; } }
"""

SWIPE_JS = """
export default function (component) {
    const { data, parentElement, setTriggerValue } = component;
    const list = parentElement.querySelector("#list");
    const OPEN = 144;   // 開いたときにずらす幅 (ボタン2つ分)
    let openRow = null;

    const close = (row) => {
        if (!row) return;
        row.front.style.transform = "";
        row.el.classList.remove("open");
        // 閉じる動き (0.2秒) が終わってから裏のボタンを隠す
        row.el.classList.add("moving");
        clearTimeout(row.hideTimer);
        row.hideTimer = setTimeout(() => row.el.classList.remove("moving"), 240);
    };
    const open = (row) => {
        if (openRow && openRow !== row) close(openRow);
        clearTimeout(row.hideTimer);
        row.el.classList.remove("moving");
        row.front.style.transform = `translateX(-${OPEN}px)`;
        row.el.classList.add("open");
        openRow = row;
    };
    const send = (act, gno) => setTriggerValue("act", { act, gno, at: Date.now() });

    // 中身が前と同じとき (選んだ行が変わっただけなど) は、順に出す動きをしない
    const sig = data.rows.map((r) => r.gno + ":" + r.text + ":" + (r.memo || "")).join("|");
    const rise = list.dataset.sig !== sig;
    list.dataset.sig = sig;
    list.innerHTML = "";
    for (const [i, r] of data.rows.entries()) {
        const el = document.createElement("li");
        el.className = "row" + (r.gno === data.selected ? " sel" : "") + (rise ? " rise" : "");
        if (rise) el.style.animationDelay = `${Math.min(i, 10) * 35}ms`;
        el.innerHTML = `<div class="acts"><button type="button" class="fix">直す</button>`
            + `<button type="button" class="del">消す</button></div>`
            + `<div class="front" role="button" tabindex="0"><span class="no"></span>`
            + `<span class="txt"></span><span class="chev" aria-hidden="true">‹</span></div>`;
        const front = el.querySelector(".front");
        el.querySelector(".no").innerHTML = `${r.no}回目<small>${r.time}</small>`;
        const txt = el.querySelector(".txt");
        txt.textContent = r.text;
        if (r.memo) { const m = document.createElement("span"); m.className = "memo"; m.textContent = r.memo; txt.appendChild(m); }
        front.setAttribute("aria-label", `${r.no}回目 ${r.time} ${r.text}。押すと直す・消すが出ます`);
        const row = { el, front };
        el.querySelector(".fix").onclick = () => send("fix", r.gno);
        el.querySelector(".del").onclick = () => send("delete", r.gno);

        // 指 (またはマウス) で横にずらす。縦の動きはスクロールに任せる
        let x0 = null, y0 = null, dx = 0, base = 0, dragging = false;
        front.addEventListener("pointerdown", (e) => {
            x0 = e.clientX; y0 = e.clientY; dx = 0; dragging = false;
            base = el.classList.contains("open") ? -OPEN : 0;
        });
        front.addEventListener("pointermove", (e) => {
            if (x0 === null) return;
            const mx = e.clientX - x0, my = e.clientY - y0;
            if (!dragging) {
                if (Math.abs(mx) < 8 || Math.abs(mx) < Math.abs(my)) {
                    if (Math.abs(my) > 10) x0 = null;   // 縦のスクロール
                    return;
                }
                dragging = true;
                front.classList.add("drag");
                el.classList.add("moving");
                clearTimeout(row.hideTimer);
                front.setPointerCapture(e.pointerId);
            }
            dx = mx;
            const pos = Math.max(-OPEN - 24, Math.min(0, base + dx));
            front.style.transform = `translateX(${pos}px)`;
        });
        const end = () => {
            if (x0 === null) return;
            x0 = null;
            front.classList.remove("drag");
            if (!dragging) return;
            const pos = base + dx;
            if (pos < -OPEN / 2) open(row); else { close(row); if (openRow === row) openRow = null; }
            front.dataset.dragged = "1";
            setTimeout(() => { delete front.dataset.dragged; }, 50);
        };
        front.addEventListener("pointerup", end);
        front.addEventListener("pointercancel", end);
        const toggle = () => {
            if (front.dataset.dragged) return;
            if (el.classList.contains("open")) { close(row); openRow = null; } else open(row);
        };
        front.addEventListener("click", toggle);
        front.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } });
        list.appendChild(el);
    }
}
"""

_swipe_list = st.components.v2.component("pine_swipe_list", html=SWIPE_HTML, css=SWIPE_CSS, js=SWIPE_JS)


def page_input():
    with st.spinner("データ読込中..."):
        df_all = load_score_data()
        member_names, member_type = load_members()
    last_types = load_last_played_types()

    if not member_names:
        st.warning("メンバーが登録されていません。管理画面から先にメンバー登録をしてください。")
        return

    ss = st.session_state
    ss.setdefault("input_round", 0)   # 保存のたびに+1 → 着順ボタンをリセット
    ss.setdefault("cur_table", 1)
    save_request = ss.pop("save_request", None)   # この実行で保存するか ("next" / "reset")
    save_notice = ss.pop("save_notice", None)     # 直前の保存ができなかったときのお知らせ

    today = get_today_logical_date(df_all)
    fees = load_fee_collections()
    df_today = get_games_by_date(df_all, today)
    tstat = get_table_status(df_today, fees, today)

    # 保存後のリセット (ウィジェットを描く前でないと値を書き換えられないので、ここで行う)
    pending = ss.pop("input_pending_reset", None)
    if pending:
        if pending.get("seats"):
            _clear_seats(pending["table"])

    # 直前の保存結果 (rerun後に、画面の上からトーストで出す。CSS は [data-testid="stToastContainer"])
    # トーストは本文とは別の場所に描かれるので、下の部品の位置はずれない (保存ボタンのリングも途切れない)
    flash = ss.pop("input_flash", None)
    if flash:
        st.toast(flash, icon="✅")

    # 上のカードと選手チップは、下で名前・着順が決まってから中身を入れる
    sum_slot = st.empty()
    chips_slot = st.empty()

    # --- 卓を選ぶ (今日立っている卓 + 新しい卓) ---
    active_tables = sorted(set(tstat) | {int(ss["cur_table"])})
    new_table = max(active_tables) + 1
    options = active_tables + [new_table]

    def _table_label(t):
        if t == new_table:
            return f"＋ {t}卓"
        n = tstat.get(t, {}).get("games", 0)
        return f"{table_mark(t)} {t}卓 {n}回" if n else f"{table_mark(t)} {t}卓"

    running = len(tstat)
    _step_label("卓", f"今日 {running}卓 立っています" if running >= 2 else "2卓以上立ったら、ここで切り替えます")
    with st.container(key="table_pick_area"):
        picked_table = st.segmented_control(
            "入力する卓", options, default=int(ss["cur_table"]), format_func=_table_label,
            key="table_pick", label_visibility="collapsed", width="stretch",
        )
    table_no = int(picked_table) if picked_table is not None else int(ss["cur_table"])
    ss["cur_table"] = table_no
    color = table_color(table_no)

    tmem = _table_mem(table_no)

    # --- セット: 入力欄は 2026-12-05 にやめた。SetNo の列には、その卓の今日最後のセット (無ければ1) をそのまま入れる ---
    set_no = int(tstat.get(table_no, {}).get("last_set", 1) or 1)
    st.markdown(_html(f'<div class="table-now">{table_tag_html(table_no)}'
                      f'<span>に入力します</span></div>'), unsafe_allow_html=True)

    # --- メンバー (卓ごとに覚えておく) ---
    _step_label("メンバー", "席を押すと名前の一覧が出ます")
    seat_info = {}
    recent = _recent_names(df_today)
    month = _month_names(df_all, today)
    # 名前の一覧をタイプで絞り込むときも、選んだときに自動で入るタイプと同じ決め方にする
    name_types = {n: resolve_player_type(n, member_type, last_types)[0] for n in member_names}
    for seat in SEATS:
        if ss.get(_seat_key(table_no, seat)) not in member_names:
            ss[_seat_key(table_no, seat)] = None      # 未選択、またはシートから消えた名前
    for seat in SEATS:
        sel_name = name_picker(
            SEAT_LABELS[seat], member_names, _seat_key(table_no, seat), name_types, recent=recent, month=month,
            taken={ss[_seat_key(table_no, x)]: SEAT_LABELS[x] for x in SEATS
                   if x != seat and ss[_seat_key(table_no, x)]},
        )
        tmem["names"][seat] = sel_name
        sel_type = None
        if sel_name:
            auto_type, source = resolve_player_type(sel_name, member_type, last_types)
            # 名前ごとに別キーにすることで、名前を変えたらタイプも自動で切り替わる
            tkey = f"sel_type_{table_no}_{seat}_{sel_name}"
            if tkey not in ss and (seat, sel_name) in tmem["types"]:
                ss[tkey] = tmem["types"][(seat, sel_name)]   # 手で変えたタイプも戻す
            # 控えから値を戻したときに default も渡すと、Streamlit が画面に警告を出すので渡さない
            picked = st.segmented_control(
                f"{seat}席のタイプ", TYPE_BUTTON_ORDER,
                default=None if tkey in ss else auto_type,
                format_func=lambda t: TYPE_LABELS[t],
                key=tkey, label_visibility="collapsed", width="stretch",
            )
            sel_type = picked or auto_type
            if sel_type != auto_type:
                tmem["types"][(seat, sel_name)] = sel_type
            else:
                tmem["types"].pop((seat, sel_name), None)
            note = source if sel_type == auto_type else "手動で変更"
            st.caption(f"タイプ: {TYPE_LABELS[sel_type]}（{note}）")
        seat_info[seat] = {"name": sel_name, "type": sel_type}

    names_sel = [seat_info[s]["name"] for s in SEATS]
    members_ready = all(names_sel) and len(set(names_sel)) == 3

    # --- 他の卓にも入っている人がいないか (卓の選び間違い防止) ---
    elsewhere = []
    for nm in [n for n in names_sel if n]:
        for t, info in tstat.items():
            if t != table_no and nm in info["last_members"]:
                elsewhere.append(f"{display_name(nm)}さんは {t}卓の最後の回（{info['last_time'].strftime('%H:%M')}）にも入っています")
        for t in active_tables:
            if t != table_no and nm in set(_table_mem(t)["names"].values()):
                elsewhere.append(f"{display_name(nm)}さんは {t}卓の入力欄にも入っています")
    if elsewhere:
        st.warning("入力する卓が合っているか確認してください。\n\n" + "\n\n".join(dict.fromkeys(elsewhere)))

    # --- 着順 (席ごとに何着かをタップ。2人決めると残りは自動) ---
    ranks = {}
    rank_area = st.container(key="rank_area")  # 着順のキーは大きくする (CSS は .st-key-rank_area)
    with rank_area:
        if not all(names_sel):
            _step_label("着順", "3人とも名前を選ぶと入力できます")
        elif not members_ready:
            _step_label("着順")
            st.error("同じ人が複数の席にいます")
        else:
            mkey = f"{table_no}_{ss['input_round']}_{'|'.join(names_sel)}"
            n_set = sum(ss.get(_rank_key(mkey, x)) is not None for x in SEATS)
            hint = ("各席の着順をタップ（2人決めると残りは自動）" if n_set < 2
                    else "変えるときは、その席の着順をタップ（入れ替わります）")
            _step_label("着順", hint)
            for seat in SEATS:
                val = st.segmented_control(
                    f"{SEAT_LABELS[seat]}　{display_name(seat_info[seat]['name'])}", [1, 2, 3],
                    format_func=lambda r: f"{r}着", key=_rank_key(mkey, seat),
                    on_change=_on_rank_change, args=(mkey, seat), width="stretch",
                )
                if val is not None:
                    ranks[seat] = int(val)
            if len(ranks) == 3 and sorted(ranks.values()) != [1, 2, 3]:
                st.error("着順が重複しています")
                ranks = {}

    can_save = members_ready and len(ranks) == 3 and sorted(ranks.values()) == [1, 2, 3]

    # --- 備考 (タップで選ぶ。複数選べる。保存すると空に戻る) ---
    memo_sel = st.pills(
        "ゲーム代バック", MEMO_OPTIONS, selection_mode="multi",
        format_func=lambda m: f"{m}  \n−{NOTE_DISCOUNTS[m]}枚",
        key=f"memo_{table_no}_{ss['input_round']}", width="stretch",
    ) or []
    memo = MEMO_SEP.join(m for m in MEMO_OPTIONS if m in memo_sel)
    if memo_sel:
        st.markdown(_html(
            f'<div class="memo-total">この回のゲーム代から <b>−{note_discount(memo)}枚</b> 値引き'
            f'（{"・".join(f"{m} −{NOTE_DISCOUNTS[m]}" for m in MEMO_OPTIONS if m in memo_sel)}）</div>'),
            unsafe_allow_html=True)

    # --- 操作ボタン (画面の下に固定。CSS は .st-key-action_bar) ---
    games_here = tstat.get(table_no, {}).get("games", 0)
    saving = save_request if can_save else None
    with st.container(key="action_bar"):
        notice_slot = st.empty()   # 場所を固定 (お知らせの有無で下のボタンが作り直されないように)
        undo_offer = ss.get("undo_offer")
        if undo_offer and time.time() - undo_offer["t"] > UNDO_SECONDS:
            ss.pop("undo_offer", None)
            undo_offer = None
        if save_notice:
            (notice_slot.error if save_notice[0] == "error" else notice_slot.warning)(save_notice[1])
        elif undo_offer and not saving:
            _render_undo_bar(notice_slot, undo_offer)
        st.markdown(_html(f'<div class="bar-target">入力先 {table_tag_html(table_no)}'
                          f'<span>{games_here + 1}回目</span></div>'),
                    unsafe_allow_html=True)
        c_clear, c_next, c_end = st.columns([1, 1.45, 1.45])
        with c_clear:
            st.button("クリア", use_container_width=True, on_click=_clear_seats, args=(table_no,),
                      disabled=bool(saving) or not any(names_sel), help="この卓を全員空席に戻します", key="btn_clear")
        with c_next:
            save_button("next", "保存して次へ", "同じメンバーのまま次の回へ", saving, can_save)
        with c_end:
            save_button("reset", "保存して空席に", "保存して、この卓を空席に戻します", saving, can_save, light=True)

    # 保存する。終わったら (できなかったときも) 必ず st.rerun() して、ボタンの「保存中」を元に戻す
    if saving:
        dt_str = now_jst().strftime("%Y-%m-%d %H:%M:%S")   # 日時は保存した時刻 (後から日時を付ける欄は 2026-12-03 にやめた)

        signature = (int(table_no), int(set_no), tuple(names_sel), tuple(ranks[s] for s in SEATS))
        last = ss.get("input_last_saved")
        if last and last[0] == signature and time.time() - last[1] < 15:
            # ボタンの二度押し対策
            ss["save_notice"] = ("warning", "同じ内容を保存したばかりなので、二重登録を防ぐため保存しませんでした。")
        else:
            row = {
                "TableNo": int(table_no), "SetNo": int(set_no),
                "日時": dt_str, "備考": memo,
            }
            for s in SEATS:
                row[f"{s}さん"] = seat_info[s]["name"]
                row[f"{s}タイプ"] = seat_info[s]["type"]
                row[f"{s}着順"] = int(ranks[s])
            ok, saved_no, err = append_score_row(row)
            if ok:
                ss["input_last_saved"] = (signature, time.time())
                ss["save_done"] = (saving, time.time())
                order = sorted(SEATS, key=lambda s: ranks[s])
                result = " → ".join(display_name(seat_info[s]["name"]) for s in order)
                # 保存できたお知らせは、操作ボタンのすぐ上のスナックバー (「取り消す」付き)
                ss["undo_offer"] = {
                    "gno": saved_no, "table": int(table_no), "no": games_here + 1, "t": time.time(),
                    "result": result, "names": {s: seat_info[s]["name"] for s in SEATS},
                    "ranks": {s: int(ranks[s]) for s in SEATS}, "memo": list(memo_sel),
                    "detail": " / ".join(f"{SEAT_LABELS[s]} {seat_info[s]['name']}({seat_info[s]['type']}) {ranks[s]}着"
                                         for s in SEATS) + (f" / 備考 {memo}" if memo else ""),
                }
                ss["input_round"] += 1
                ss["input_pending_reset"] = {"table": int(table_no), "seats": saving == "reset"}
            else:
                ss["save_notice"] = ("error", f"保存に失敗しました（もう一度押してください）: {err}")
        st.rerun()

    # --- ゲーム代 (集めると着順表に区切りが入る) ---
    open_fee = render_fee_collect_section(df_all, fees, int(table_no), today)

    # --- この卓の今日の記録 (入力の確認用) ---
    df_tbl = df_today[df_today["TableNo"] == int(table_no)] if not df_today.empty else df_today
    if not df_tbl.empty:
        _step_label(f"{table_mark(table_no)} {int(table_no)}卓の今日の記録", f"{len(df_tbl)}回")
        _render_table(df_tbl.reset_index(drop=True), get_fee_cuts(fees, table_no))
        render_fix_section(df_tbl, fees, closings_today=get_day_closings(load_closings(), today),
                           table_no=int(table_no), member_names=member_names, name_types=name_types,
                           month_names=month)
    render_restore_section(df_all, int(table_no), today)

    # --- 上のカード・選手チップの中身 (ここまでで分かった内容で描く) ---
    fee_txt = f"未集金 {open_fee}枚" if open_fee else "未集金なし"
    others = [t for t in sorted(tstat) if t != table_no]
    others_html = ""
    if others:
        others_html = '<div class="sum-others">ほかの卓: ' + " ".join(
            table_tag_html(t, f" {tstat[t]['games']}回") for t in others) + "</div>"
    sum_slot.markdown(_html(f"""
        <div class="sum-card" style="border-left: 6px solid {color};">
          <div>
            <span class="sum-label">{table_tag_html(table_no)}</span>
            {others_html}
          </div>
          <span class="sum-value">{len(df_tbl) + 1}回目 <small>/ {fee_txt}</small></span>
        </div>
    """), unsafe_allow_html=True)
    chips_slot.markdown(_html(_chips_html(seat_info, ranks)), unsafe_allow_html=True)


def _game_text(row, ranks=None, names=None, types=None, memo=None):
    """1回分を文字にする (ログ用)。例: 'A席 田中(A客) 1着 / B席 … / 備考 東１終了'"""
    parts = []
    for s in SEATS:
        nm = (names or {}).get(s, str(row.get(f"{s}さん", "")).strip())
        tp = (types or {}).get(s, _normalize_play_type(row.get(f"{s}タイプ", "")) or str(row.get(f"{s}タイプ", "")))
        rk = (ranks or {}).get(s, _int_rank(row.get(f"{s}着順")))
        parts.append(f"{SEAT_LABELS[s]} {nm}({tp}) {rk}着")
    m = memo if memo is not None else str(row.get("備考", "") or "")
    if m:
        parts.append(f"備考 {m}")
    return " / ".join(parts)


def _int_rank(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def render_fix_section(df_tbl, fees, closings_today, table_no, member_names, name_types, month_names):
    """
    「まちがいを直す」: この卓の今日の回を選んで、着順 (と名前・タイプ・備考) を直す、または消す。
    シートは、その回の行の変わったセルだけを書き換える (GameNo で行を探す)。
    """
    ss = st.session_state
    cuts = get_fee_cuts(fees, table_no)
    df_o = _sheet_order(df_tbl, cuts)
    rows = {int(r["GameNo"]): r for r in df_o.to_dict("records")}

    _step_label("まちがいを直す")
    pick_key = f"fix_pick_{table_no}"

    def _cleanup(g):
        """直す欄を閉じる。ウィジェットを描く前でないと値を変えられないので、次の実行の最初に呼ぶ"""
        for k in [k for k in ss.keys() if str(k).startswith(f"fix_{g}_") or str(k).startswith(f"rank_fix{g}_")]:
            del ss[k]
        ss.get("rank_prev", {}).pop(f"fix{g}", None)
        ss[pick_key] = None
        ss.pop("fix_del_confirm", None)

    done = ss.pop("fix_pending_close", None)
    if done is not None:
        _cleanup(done)
    if ss.get(pick_key) is not None and ss[pick_key] not in rows:
        ss[pick_key] = None   # 消した回など

    # 回の一覧 (古い順。1回目が上)。行を左にスワイプ (またはタップ) すると「直す」「消す」が出る。
    # pick_key はウィジェットのキーではない普通の値なので、いつ書き換えてもよい
    list_key = f"swipe_{table_no}"

    def _on_act():
        act = ss[list_key].act
        if not act or int(act.get("gno", -1)) not in rows:
            return
        g = int(act["gno"])
        prev = ss.get(pick_key)
        if prev is not None and prev != g:
            _cleanup(prev)
        ss[pick_key] = g
        if act.get("act") == "delete":
            ss["fix_del_confirm"] = g
        else:
            ss.pop("fix_del_confirm", None)

    items = []
    for g in sorted(rows, key=lambda g: rows[g]["_no"]):
        r = rows[g]
        order = sorted(SEATS, key=lambda s: _int_rank(r.get(f"{s}着順")) or 9)
        t = r.get("日時Obj")
        items.append({"gno": int(g), "no": int(r["_no"]), "time": t.strftime("%H:%M") if pd.notna(t) else "",
                      "text": " → ".join(display_name(str(r.get(f"{s}さん", "")).strip()) for s in order),
                      "memo": "・".join(note_tags(r.get("備考", "")))})
    _swipe_list(key=list_key, on_act_change=_on_act, data={"rows": items, "selected": ss.get(pick_key)})
    gno = ss.get(pick_key)
    if gno is None:
        return
    row = rows[gno]
    cur_rank = {s: _int_rank(row.get(f"{s}着順")) for s in SEATS}
    cur_name = {s: str(row.get(f"{s}さん", "")).strip() for s in SEATS}
    cur_type = {s: _normalize_play_type(row.get(f"{s}タイプ", "")) or "A客" for s in SEATS}
    cur_memo = [t for t in note_tags(row.get("備考", ""))]

    # ウィジェットの初めの値は session_state に入れておく (default と同時に使うと警告が出るため)
    mkey = f"fix{gno}"
    for s in SEATS:
        ss.setdefault(_rank_key(mkey, s), cur_rank[s] if cur_rank[s] in (1, 2, 3) else None)
        ss.setdefault(f"fix_{gno}_name_{s}", cur_name[s])
        ss.setdefault(f"fix_{gno}_type_{s}", cur_type[s])
    ss.setdefault(f"fix_{gno}_memo", cur_memo)
    ss.setdefault("rank_prev", {}).setdefault(mkey, {s: ss[_rank_key(mkey, s)] for s in SEATS})

    with st.container(key="fix_box"):
        st.markdown(_html(f'<div class="fix-head">{row["_no"]}回目を直す'
                          '</div>'), unsafe_allow_html=True)
        if row["_sec"] < len(cuts):
            st.caption("⚠️ この回はゲーム代を集金済みの区切りに入っています。直すと、その区切りの枚数も変わります。")
        if closings_today:
            st.caption("⚠️ 今日はもう締めをしています。直すと、締めのトップ回数の一覧も変わります。")

        new_name, new_type, new_rank = {}, {}, {}
        with st.expander("名前・タイプを直す"):
            for s in SEATS:
                opts = list(member_names)
                if cur_name[s] and cur_name[s] not in opts:
                    opts = [cur_name[s]] + opts
                new_name[s] = name_picker(
                    SEAT_LABELS[s], opts, f"fix_{gno}_name_{s}", name_types,
                    recent=_recent_names(df_tbl), month=month_names, can_clear=False,
                    taken={ss[f"fix_{gno}_name_{x}"]: SEAT_LABELS[x] for x in SEATS if x != s})
                new_type[s] = st.segmented_control(
                    f"{s}席のタイプ", TYPE_BUTTON_ORDER, format_func=lambda t: TYPE_LABELS[t],
                    key=f"fix_{gno}_type_{s}", label_visibility="collapsed", width="stretch") or cur_type[s]
        with st.container(key="fix_rank_area"):
            for s in SEATS:
                v = st.segmented_control(
                    f"{SEAT_LABELS[s]}　{display_name(new_name[s] or '')}", [1, 2, 3], format_func=lambda r: f"{r}着",
                    key=_rank_key(mkey, s), on_change=_on_rank_change, args=(mkey, s), width="stretch")
                new_rank[s] = int(v) if v is not None else None
        memo_sel = st.pills("備考", MEMO_OPTIONS, selection_mode="multi",
                            format_func=lambda m: f"{m}  \n−{NOTE_DISCOUNTS[m]}枚", key=f"fix_{gno}_memo",
                            width="stretch") or []
        # 備考は選べる項目だけを入れ直す (それ以外の書き込みがあれば残す)
        other = _normalize_note(row.get("備考", ""))
        for t in MEMO_OPTIONS:
            other = other.replace(t, "")
        other = other.strip(" 、,・")
        new_memo = MEMO_SEP.join([m for m in MEMO_OPTIONS if m in memo_sel] + ([other] if other else []))

        names_ok = all(new_name.values()) and len(set(new_name.values())) == 3
        ranks_ok = sorted(r for r in new_rank.values() if r) == [1, 2, 3]
        if not names_ok:
            st.error("同じ人が複数の席にいます")
        elif not ranks_ok:
            st.error("着順を3人ぶん選んでください")

        changes = {}
        for s in SEATS:
            if new_name[s] != cur_name[s]:
                changes[f"{s}さん"] = new_name[s]
            if new_type[s] != cur_type[s]:
                changes[f"{s}タイプ"] = new_type[s]
            if new_rank[s] != cur_rank[s]:
                changes[f"{s}着順"] = new_rank[s]
        if new_memo != str(row.get("備考", "") or ""):
            changes["備考"] = new_memo

        # 直す・消すときは理由が必須 (logs シートの「詳細」の最後に「理由: …」として残す)
        reason = st.text_input("直す・消す理由（必ず書いてください）", key=f"fix_{gno}_reason", max_chars=100,
                               placeholder="例: 着順を逆に押した、席の名前を取り違えた").strip()
        if changes and not reason:
            st.caption("理由を書くと「この内容で直す」が押せます")

        with st.container(key="fix_btns"):
            c1, c2 = st.columns([1, 1.6])
            with c1:
                st.button("やめる", use_container_width=True, key="fix_cancel", on_click=_cleanup, args=(gno,))
            with c2:
                do_fix = st.button("この内容で直す", type="primary", use_container_width=True, key="fix_do",
                                   disabled=not (names_ok and ranks_ok and changes and reason))
        if do_fix:
            detail = (f"入力アプリ {table_no}卓 {row['_no']}回目: {_game_text(row)} → "
                      f"{_game_text(row, new_rank, new_name, new_type, new_memo)} 理由: {reason}")
            with st.spinner("保存中..."):
                ok, err = update_score_row(gno, changes, detail)
            if ok:
                order = sorted(SEATS, key=lambda s: new_rank[s])
                ss["input_flash"] = (f"{table_no}卓の{row['_no']}回目を直しました："
                                     + " → ".join(new_name[s] for s in order))
                ss["fix_pending_close"] = gno
                st.rerun()
            else:
                st.error(f"直せませんでした: {err}")

        # 消す (確認つき)
        if ss.get("fix_del_confirm") == gno:
            st.warning(f"{row['_no']}回目（{_game_text(row)}）を消します。よろしいですか？（まちがえたときは、下の「消したデータ一覧」から戻せます）")
            if not reason:
                st.error("上の「直す・消す理由」に、消す理由を書いてください")
            with st.container(key="fix_del_btns"):
                d1, d2 = st.columns(2)
                with d1:
                    if st.button("やめる", use_container_width=True, key="fix_del_cancel"):
                        ss.pop("fix_del_confirm", None)
                        st.rerun()
                with d2:
                    do_del = st.button("消す", type="primary", use_container_width=True, key="fix_del_do",
                                       disabled=not reason)
            if do_del and reason:
                with st.spinner("保存中..."):
                    ok, err = delete_score_row(gno, f"入力アプリ {table_no}卓 {row['_no']}回目: {_game_text(row)} 理由: {reason}")
                if ok:
                    ss["input_flash"] = f"{table_no}卓の{row['_no']}回目を消しました"
                    ss["fix_pending_close"] = gno
                    st.rerun()
                else:
                    st.error(f"消せませんでした: {err}")
        else:
            if st.button("この回を消す", use_container_width=True, key="fix_del_start",
                         help="入力のしすぎなど、この回そのものが無かったとき"):
                ss["fix_del_confirm"] = gno
                st.rerun()


def _md_hm(t):
    """12/8 06:19 の形"""
    return f"{t.month}/{t.day} {t:%H:%M}"


def render_restore_section(df_all, table_no, today):
    """
    「消した回を元に戻す」: この卓で今日 (今の営業日) 消したまま戻していない回を出し、選んだ回を score に戻す。
    ボタンを押して開いたときだけシートを読む (いつもの画面の読み込みは増やさない)。
    """
    ss = st.session_state
    open_key = f"restore_open_{table_no}"
    if not ss.get(open_key):
        st.button("消したデータ一覧", key=f"restore_open_btn_{table_no}", use_container_width=True,
                  on_click=lambda: ss.update({open_key: True}),
                  help="まちがえて消した回を、消す前の内容で着順表に戻します")
        return
    _step_label("消したデータ一覧", f"{table_mark(table_no)} {table_no}卓・今日消した回")
    try:
        items = load_deleted_games(df_all, table_no, today)
    except Exception as e:
        st.error(f"消した回を読めませんでした: {type(e).__name__}: {e}")
        items = []
    if not items:
        st.caption("この卓で今日消した回はありません")
    confirm = ss.get("restore_confirm")
    for i, e in enumerate(items):
        r = e["row"]
        played = parse_datetime_mixed(pd.Series([r.get("日時", "")])).iloc[0]
        order = sorted(SEATS, key=lambda x: _int_rank(r.get(f"{x}着順")) or 9)
        names = " → ".join(display_name(str(r.get(f"{x}さん", "")).strip()) for x in order)
        memo = "・".join(note_tags(r.get("備考", "")))
        m = re.search(r"理由: (.*)$", e["detail"])
        notes = []
        if pd.notna(e["deleted_at"]):
            notes.append(f"{_md_hm(e['deleted_at'])} に消した")
        if m:
            notes.append(f"理由: {m.group(1)}")
        if e["estimated"]:
            notes.append("時刻は記録が無いので、1つ前の回の時刻で戻します")
        when = f"{_md_hm(played)} の回" if pd.notna(played) else "日時不明の回"
        st.markdown(_html(
            f'<div class="restore-item"><div class="restore-when">{when}</div>'
            f'<div class="restore-names">{html_escape(names)}'
            + (f' <span class="restore-note">（{html_escape(memo)}）</span>' if memo else "")
            + f'</div><div class="restore-note">{html_escape(" ／ ".join(notes))}</div></div>'),
            unsafe_allow_html=True)
        ident = f"{e['orig']}_{i}"
        if confirm != ident:
            st.button("元に戻す", key=f"restore_pick_{table_no}_{ident}", use_container_width=True,
                      on_click=lambda v=ident: ss.update({"restore_confirm": v}))
            continue
        st.warning(f"{when}（{names}）を着順表に戻します。よろしいですか？")
        c1, c2 = st.columns(2)
        with c1:
            st.button("やめる", key=f"restore_no_{table_no}_{ident}", use_container_width=True,
                      on_click=lambda: ss.pop("restore_confirm", None))
        with c2:
            do = st.button("戻す", key=f"restore_yes_{table_no}_{ident}", type="primary", use_container_width=True)
        if do:
            with st.spinner("保存中..."):
                ok, no, err, warn = restore_deleted_game(e, table_no)
            ss.pop("restore_confirm", None)
            if ok:
                ss["input_flash"] = f"{table_no}卓の {when}（{names}）を元に戻しました"
                if warn:
                    ss["save_notice"] = ("error", warn)
                st.rerun()
            else:
                st.error(f"戻せませんでした: {err}")
    st.button("閉じる", key=f"restore_close_{table_no}", use_container_width=True,
              on_click=lambda: (ss.pop(open_key, None), ss.pop("restore_confirm", None)))


def render_fee_collect_section(df_all, fees, table_no, today):
    """成績入力ページの「ゲーム代を集める」欄。まだ集めていない枚数を返す"""
    ss = st.session_state
    df_open = get_open_section_games(df_all, fees, table_no, today)
    open_total = 0

    if df_open.empty:
        _step_label(f"{table_no}卓のゲーム代", "前回の集金のあとの対局はまだありません")
    else:
        info = calc_game_fee(df_open)
        open_total = info["total"]
        _step_label(f"{table_no}卓のゲーム代", "集めると着順表に区切りが入ります")
        # 枚数は下のボタンに、内訳は下の着順表のゲーム代の行 (A・B の表) に出るので、ここに囲みは出さない

        if ss.get("fee_confirm_table") == table_no:
            st.warning(f"{table_no}卓の {info['games']}回分、ゲーム代 {info['total']}枚 を集めて、着順表に区切りを入れます。よろしいですか？")
            with st.container(key="fee_confirm"):
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("やめる", use_container_width=True, key="fee_cancel"):
                        ss.pop("fee_confirm_table", None)
                        st.rerun()
                with c2:
                    do_collect = st.button("集める", type="primary", use_container_width=True, key="fee_do")
            if do_collect:
                with st.spinner("保存中..."):
                    ok, err, done = collect_game_fee(table_no)
                ss.pop("fee_confirm_table", None)
                if ok:
                    ss["input_flash"] = (f"{table_no}卓のゲーム代 {done['total']}枚 を集めました"
                                         f"（{done['games']}回分：{fee_breakdown_text(done)}）")
                    st.rerun()
                else:
                    st.error(f"集金を記録できませんでした: {err}")
        else:
            if st.button(f"ゲーム代を集める（{info['total']}枚）", use_container_width=True, key="fee_start"):
                ss["fee_confirm_table"] = table_no
                st.rerun()

    # 今日この卓で集金していれば、直前の集金を取り消せる
    df_today = get_games_by_date(df_all, today)
    day_nos = set(df_today.loc[df_today["TableNo"] == table_no, "GameNo"]) if not df_today.empty else set()
    has_cut_today = any(int(c["LastGameNo"]) in day_nos for c in get_fee_cuts(fees, table_no))
    if has_cut_today:
        if st.button("直前の集金を取り消す（区切りを消す）", key="fee_undo", use_container_width=True,
                     help="押し間違えたときに。対局の記録は消えません。"):
            with st.spinner("保存中..."):
                ok, err = undo_last_fee_collection(table_no, today)
            if ok:
                ss["input_flash"] = f"{table_no}卓の直前の集金を取り消しました"
                st.rerun()
            else:
                st.error(f"取り消せませんでした: {err}")
    return open_total


def _hhmm(text):
    t = str(text or "")
    return t[11:16] if len(t) >= 16 else ""


def _close_card_html(title, status, parts, done):
    """
    締めの欄のカード。parts = [(見出し, その範囲の対局[, それより前の対局])]。それぞれを A・B の2段の表 (_ab_table_html) で出す。
    見出しが1つだけのときは表の上の見出しを省く
    """
    tables = "".join(
        (f'<div class="ab-part">{p[0]}<span>{len(p[1])}回</span></div>' if len(parts) > 1 else "")
        + _ab_table_html(p[1], p[2] if len(p) > 2 else None)
        for p in parts)
    return _html(f"""
        <div class="close-card {'done' if done else 'open'}">
          <div class="close-head"><span class="close-title">{title}</span><span class="close-status">{status}</span></div>
          {tables}
        </div>
    """)


def _close_scope(df_day, fees, hi, until=""):
    """
    締めの時点までの対局と集金。対局は GameNo が hi 以下、集金は締めた時刻 (until) までに集めたものだけ
    (締めたあとに集めた分を「集金済」と出さないように)。hi=None ならいまの時点まで全部
    """
    if hi is None:
        return df_day, fees
    df = df_day[pd.to_numeric(df_day["GameNo"], errors="coerce") <= hi]
    f = fees
    if f is not None and not f.empty:
        keep = f["LastGameNo"] <= hi
        u = pd.to_datetime(str(until or "").strip(), errors="coerce")
        if pd.notna(u):   # 時刻が読めない集金は残す
            keep &= ~(parse_datetime_mixed(f["日時"].astype(str).str.strip()) > u)
        f = f[keep]
    return df, f


def _ab_stats(df_games):
    """
    A・B に分けたトップ回数とゲーム代 (お店の締めの表と同じ形)。A = A客 + Aスタッフ、B = B客 + Bスタッフ。
    ゲーム代は値引き (備考) を引いたあとの枚数で、値引きはその回のトップの側から引く。
    Returns: {"A"/"B"/"?": {"guest": 客のトップ, "staff": スタッフのトップ, "tops": 合計, "fee": 枚数, "disc": 値引き}}
    """
    out = {k: {"guest": 0, "staff": 0, "tops": 0, "fee": 0, "disc": 0} for k in ("A", "B", "?")}
    for row in df_games.to_dict("records"):
        top_type = None
        for seat in SEATS:
            if _int_rank(row.get(f"{seat}着順")) == 1:
                top_type = _normalize_play_type(row.get(f"{seat}タイプ", ""))
                break
        if top_type is None:
            continue
        grp = {"A客": "A", "AS": "A", "B客": "B", "BS": "B"}.get(top_type, "?")
        g = out[grp]
        g["tops"] += 1
        if top_type in ("A客", "B客"):
            g["guest"] += 1
        elif top_type in ("AS", "BS"):
            g["staff"] += 1
        disc = note_discount(row.get("備考", ""))
        g["fee"] += GAME_FEE_TABLE.get(top_type, 0) - disc
        g["disc"] += disc
    return out


AS_BACK_EVERY = 6   # Aスタッフゲームバック: 同じ人が Aスタッフとして6回打つごとに1枚


def _as_counts(df_games):
    """Aスタッフ (AS) として打った回数を人ごとに数える"""
    counts = {}
    for row in df_games.to_dict("records"):
        for seat in SEATS:
            name = str(row.get(f"{seat}さん", "")).strip()
            if name and _normalize_play_type(row.get(f"{seat}タイプ", "")) == "AS":
                counts[name] = counts.get(name, 0) + 1
    return counts


def _as_back(df_games, df_before=None):
    """
    Aスタッフゲームバック。Aスタッフ (AS) として打った回数を人ごとに数え、6回ごとに1枚 (端数は切り捨て) を足す。
    例: 泉 14回 → 2枚、宇野 5回 → 0枚 → 合計 2枚。ゲーム代の枚数には影響しない。
    回数は1日通しで数える。df_before (その日のこの範囲より前の対局。「中間締めのあと」なら中間締めまで) を渡すと、
    1日通しの回数で数えて、この範囲で新しく6回に届いた分だけを出す
    (例: 中間締めまで4回・そのあと4回 → 中間締めまで0枚・そのあと1枚。足すと1日合計と同じ)。
    Returns: (合計枚数, [(名前, この範囲の回数, それより前の回数, 枚数)] 回数の多い順)
    """
    now = _as_counts(df_games)
    before = _as_counts(df_before) if df_before is not None else {}
    people = []
    for n, c in now.items():
        b = before.get(n, 0)
        people.append((n, c, b, (b + c) // AS_BACK_EVERY - b // AS_BACK_EVERY))
    people.sort(key=lambda x: -(x[1] + x[2]))
    return sum(p[3] for p in people), people


def _ab_table_html(df_games, df_before=None, as_back=True, compact=False):
    """
    A を上の段、B を下の段にした表 (客トップ・Sトップ・ゲーム代・ゲーム代バック)。左上の角に合計トップ数。
    ゲーム代バック = 値引き (２人飛ばし −2枚 など) の合計枚数。ゲーム代はバックを引いたあとの枚数。
    いちばん右に Aスタッフゲームバック (_as_back。A の段だけ。ゲーム代には影響しない)
    """
    ab = _ab_stats(df_games)
    show_as = as_back
    as_back, as_people = _as_back(df_games, df_before) if show_as else (0, [])
    rows = [("A", "A", ab["A"]), ("B", "B", ab["B"])]
    if ab["?"]["tops"]:
        rows.append(("?", "不明", ab["?"]))

    def _n(v, unit="", tag=""):
        # tag: マスの左上に薄く出す「A客」「AS」など (どのマスが何の数か分かるように)
        t = f'<span class="ab-tag">{tag}</span>' if tag else ""
        return t + (f'<b>{v}</b><small>{unit}</small>' if v else f'<span class="ab-zero">0</span>')

    def _tags(k):
        if k == "?":
            return ("不明", "不明", "不明", "不明")
        return (f"{k}客", f"{k}S", f"{k}代", f"{k}バック")

    body = "".join(
        f'<tr class="ab-{"q" if k == "?" else k.lower()}"><th>{lbl}</th>'
        f'<td>{_n(g["guest"], "回", _tags(k)[0])}</td><td>{_n(g["staff"], "回", _tags(k)[1])}</td>'
        f'<td class="ab-fee">{_n(g["fee"], "枚", _tags(k)[2])}</td><td class="ab-back">{_n(g["disc"], "枚", _tags(k)[3])}</td>'
        + ((f'<td class="ab-back">{_n(as_back, "枚", "AS代")}</td>' if k == "A" else '<td class="ab-na"></td>')
           if show_as else "") + '</tr>'
        for k, lbl, g in rows)
    tops = sum(g["tops"] for _, _, g in rows)   # 合計トップ数は左上の角に出す (計の段は無し)
    disc = sum(g["disc"] for _, _, g in rows)
    note = ""
    if disc:
        tags = {}
        for v in df_games.get("備考", pd.Series(dtype=str)):
            for t in note_tags(v):
                tags[t] = tags.get(t, 0) + 1
        note = ('<div class="ab-note">' + ("バック：" if compact else "バックの内訳：")
                + "・".join(f"{t} {n}回 {NOTE_DISCOUNTS[t] * n}枚" for t, n in tags.items())
                + ("" if compact else "（ゲーム代はバックを引いたあとの枚数）") + "</div>")
    if as_people:
        note += ('<div class="ab-note ab-note-as">Aスタッフゲームバック（6回ごとに1枚）：'
                 + "・".join(f"{html_escape(display_name(n))} {f'{b}+{c}={b + c}' if b else c}回→{k}枚" for n, c, b, k in as_people)
                 + "</div>")
    as_head = '<th class="ab-as-head">Aスタッフ<br>ゲーム<br>バック</th>' if show_as else ""
    return (f'<table class="ab-table"><thead><tr><th class="ab-corner">計<b>{tops}</b></th><th>客<br>トップ</th><th>S<br>トップ</th>'
            f'<th>ゲーム代</th><th>ゲーム代<br>バック</th>{as_head}</tr></thead><tbody>{body}</tbody></table>{note}')


def _close_fee_by_table_html(df_scope, fees_scope):
    """卓ごとの集金済 / 未集金 の枚数"""
    lines = ""
    for t in sorted(df_scope["TableNo"].unique()) if not df_scope.empty else []:
        df_t = df_scope[df_scope["TableNo"] == t]
        cuts = get_fee_cuts(fees_scope, t)
        last_cut = cuts[-1]["LastGameNo"] if cuts else None
        done_mask = df_t["GameNo"] <= last_cut if last_cut is not None else pd.Series(False, index=df_t.index)
        done_fee = calc_game_fee(df_t[done_mask])["total"]
        open_fee = calc_game_fee(df_t[~done_mask])["total"]
        state = f"集金済 {done_fee}枚" + (f"・<b class=\"cdlg-open\">未集金 {open_fee}枚</b>" if open_fee else "")
        lines += (f'<div class="fee-line"><span>{table_tag_html(t)} {len(df_t)}回</span>'
                  f'<span>{state}</span></div>')
    return f'<div class="cdlg-sub">卓ごとのゲーム代</div>{lines}' if lines else ""


def _close_dialog(df_day, target_date, kind, confirm, mid_no, day_no, closed_at, closed_dt=""):
    """
    締めの一覧 (画面の上に重ねて出す)。締めの時点までの、トップ回数・ゲーム代・全卓の着順表をまとめて見せる。
    confirm=True なら「締める」前の確認で、下に [やめる] [締める] を出す。
    """
    ss = st.session_state
    hi = None if confirm else (mid_no if kind == CLOSE_MID else day_no)
    fees = load_fee_collections()
    df_scope, fees_scope = _close_scope(df_day, fees, hi, closed_dt)
    game_nos = pd.to_numeric(df_scope["GameNo"], errors="coerce")

    if kind == CLOSE_DAY and mid_no is not None:
        parts = [("1日合計", df_scope, None), ("中間締めまで", df_scope[game_nos <= mid_no], None),
                 ("中間締めのあと", df_scope[game_nos > mid_no], df_scope[game_nos <= mid_no])]
    else:
        parts = [("いまの時点" if confirm else f"{kind}まで", df_scope, None)]
    weekday = "月火水木金土日"[target_date.weekday()]
    when = f"{target_date.strftime('%m月%d日')}（{weekday}）"
    if confirm:
        lead = f"{when} の、いまの時点までの <b>{len(df_scope)}回</b> で{kind}をします。"
    else:
        lead = f"{when} {closed_at} の{kind}までの <b>{len(df_scope)}回</b> です。"
    # お店の締めの表と同じく、A (A客・Aスタッフ) を上の段、B (B客・Bスタッフ) を下の段に
    cards = [
        f'<div class="close-card"><div class="close-head">'
        f'<span class="close-title">{lbl}</span><span class="close-status">全卓 {len(d)}回</span></div>'
        f'{_ab_table_html(d, before)}{_close_fee_by_table_html(df_scope, fees_scope) if i == 0 else ""}</div>'
        for i, (lbl, d, before) in enumerate(parts)]
    if len(cards) == 3:
        # 「1日合計」を上に横いっぱいで出し、その下に「中間締めまで」「中間締めのあと」を同じ高さで並べる
        # (.cdlg-pair。iPad・PC は横に2つ、スマホは縦に2つ。どちらも高さをそろえる)
        body = f'{cards[0]}<div class="cdlg-pair">{cards[1]}{cards[2]}</div>'
    else:
        body = f'<div class="cdlg-grid">{"".join(cards)}</div>'
    st.markdown(_html(f'<div class="cdlg-lead">{lead}</div>{body}'), unsafe_allow_html=True)
    _step_label("着順表", "回の番号の下は記録した時刻")
    if df_scope.empty:
        st.info("この時点までの対局はありません。")
    else:
        render_paper_sheet(df_scope, target_date, fees_scope, side_by_side=True)

    if not confirm:
        return
    with st.container(key="close_confirm"):
        c1, c2 = st.columns(2)
        with c1:
            if st.button("やめる", use_container_width=True, key="close_cancel"):
                ss.pop("close_dialog", None)
                st.rerun()
        with c2:
            do_it = st.button(f"{kind}をする", type="primary", use_container_width=True, key="close_do")
    if do_it:
        with st.spinner("保存中..."):
            ok, err, c = do_closing(kind)
        if ok:
            ss.pop("close_dialog", None)
            ss["close_flash"] = f"{kind}をしました（{c['games']}回分）"
            st.rerun()
        else:
            st.error(f"締めを記録できませんでした: {err}")


def _on_close_dialog_dismiss():
    st.session_state.pop("close_dialog", None)


def _render_mid_insert(df_day, target_date, day, tab):
    """
    「中間締めを後から入れる」: 押し忘れたときに、時刻を選んで中間締めを入れる (2026-12-10〜)。
    選んだ時刻までに記録した回が「中間締めまで」になる。入れる前に、その時刻で区切った回数とトップ回数を見せる。
    """
    ss = st.session_state
    key = f"mid_ins_{tab}_{target_date.isoformat()}"
    if not ss.get(key):
        st.button("中間締めを後から入れる（時刻を選ぶ）", key=f"{key}_open", use_container_width=True,
                  on_click=lambda: ss.update({key: True}),
                  help="中間締めを押し忘れたときに。選んだ時刻までに記録した回で中間締めにします")
        return
    with st.container(key=f"mid_ins_box_{tab}"):
        st.markdown(_html('<div class="fix-head">中間締めを後から入れる</div>'), unsafe_allow_html=True)
        tkey = f"{key}_t"
        ss.setdefault(tkey, dt_time(21, 0))
        t = st.time_input("中間締めの時刻（この時刻までに記録した回が「中間締めまで」になります）", key=tkey, step=60)
        when = _mid_when(target_date, t)
        last_no, scope = _mid_scope(df_day, when)
        err = None
        if day:
            day_t = parse_datetime_mixed(pd.Series([str(day["日時"])])).iloc[0]
            if pd.notna(day_t) and when >= day_t:
                err = f"1日締め（{day_t:%H:%M}）より前の時刻にしてください"
        if err is None and last_no is None:
            err = "この時刻までに記録した回がありません"
        if err:
            st.error(err)
        else:
            after = df_day[pd.to_numeric(df_day["GameNo"], errors="coerce") > last_no]
            if day:
                after = after[pd.to_numeric(after["GameNo"], errors="coerce") <= int(day["LastGameNo"])]
            fees = load_fee_collections()
            lines = ""
            for tno in sorted(df_day["TableNo"].unique()):
                df_t = df_day[df_day["TableNo"] == tno]
                o = _sheet_order(df_t, get_fee_cuts(fees, tno))
                inside = o[pd.to_numeric(o["GameNo"], errors="coerce") <= last_no]
                if inside.empty:
                    txt = "まだ0回"
                else:
                    r = inside.loc[inside["_no"].idxmax()]
                    tt = r.get("日時Obj")
                    txt = f"{int(r['_no'])}回目{f'（{tt:%H:%M}）' if pd.notna(tt) else ''}まで"
                lines += f'<div class="fee-line"><span>{table_tag_html(tno)}</span><span>{txt}</span></div>'
            st.markdown(_close_card_html(
                f"{when:%H:%M} で中間締めにすると", f"全卓 {len(scope)}回",
                [("中間締めまで", scope), ("中間締めのあと", after, scope)], False) + _html(lines),
                unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.button("やめる", key=f"{key}_no", use_container_width=True,
                      on_click=lambda: (ss.pop(key, None), ss.pop(tkey, None)))
        with c2:
            do = st.button("この時刻で中間締めを入れる", key=f"{key}_do", type="primary",
                           use_container_width=True, disabled=bool(err))
        if do and not err:
            with st.spinner("保存中..."):
                ok, msg, c = insert_mid_closing(target_date, when)
            if ok:
                ss.pop(key, None)
                ss.pop(tkey, None)
                ss["close_flash"] = f"{when:%H:%M} の中間締めを入れました（{c['games']}回分）"
                st.rerun()
            else:
                st.error(f"中間締めを入れられませんでした: {msg}")


def render_closing_section(df_day, closings, target_date, editable=True):
    """
    中間締め・1日締めの欄。締めた時点までの対局で、各タイプのトップ回数を一覧にする。
    締めの区切りは GameNo (全卓共通)。editable=False (過去の着順表) なら、締めの記録があるときだけ表示する。
    """
    ss = st.session_state
    done = get_day_closings(closings, target_date)
    mid, day = done.get(CLOSE_MID), done.get(CLOSE_DAY)
    if not editable and not done:
        return
    if df_day.empty and not done:
        return

    game_nos = pd.to_numeric(df_day["GameNo"], errors="coerce") if not df_day.empty else pd.Series(dtype=float)

    def part(lo=None, hi=None):
        m = pd.Series(True, index=df_day.index)
        if lo is not None:
            m &= game_nos > lo
        if hi is not None:
            m &= game_nos <= hi
        return df_day[m]

    mid_no = int(mid["LastGameNo"]) if mid else None
    day_no = int(day["LastGameNo"]) if day else None

    _step_label("締め（トップ回数とゲーム代）", "全卓の合計")
    msg = ss.pop("close_flash", None)
    if msg:
        st.toast(msg, icon="✅")

    if day:
        day_hm = _hhmm(day['日時']) + ("（自動）" if _is_auto_close(day) else "")
        status = f"✅ 1日締め {day_hm}"
        if mid:
            status = f"✅ 中間締め {_hhmm(mid['日時'])} ／ 1日締め {day_hm}"
            parts = [("1日合計", part(hi=day_no)), ("中間締めまで", part(hi=mid_no)),
                     ("中間締めのあと", part(lo=mid_no, hi=day_no), part(hi=mid_no))]
        else:
            parts = [("1日合計", part(hi=day_no))]
        st.markdown(_close_card_html("1日締め", status, parts, True), unsafe_allow_html=True)
        later = len(part(lo=day_no))
        if editable and later:
            st.warning(f"1日締めのあとに {later}回 記録されています（上の表には入っていません）。"
                       "入れて数え直すときは「1日締めを取り消す」を押してから、もう一度締めてください。")
        undo_kind = CLOSE_DAY
    elif mid:
        now_after = part(lo=mid_no)
        st.markdown(_close_card_html("中間締め", f"✅ 済 {_hhmm(mid['日時'])}",
                                     [("中間締めまで", part(hi=mid_no)), ("そのあと（いま）", now_after, part(hi=mid_no))], True),
                    unsafe_allow_html=True)
        undo_kind = CLOSE_MID
    else:
        st.markdown(_close_card_html("今日ここまで", "⏳ まだ締めていません", [("いまの時点", part())], False),
                    unsafe_allow_html=True)
        undo_kind = None

    # --- 締めの一覧 (締めたあとはいつでも見られる。押すと画面の上に重ねて出す) ---
    tab = "today" if editable else "past"

    def _open(kind, confirm):
        ss["close_dialog"] = {"kind": kind, "confirm": confirm, "date": target_date.isoformat(), "tab": tab}

    views = [k for k, rec in ((CLOSE_MID, mid), (CLOSE_DAY, day)) if rec]
    if views:
        with st.container(key=f"close_views_{tab}"):
            cs = st.columns(len(views))
            for col, kind in zip(cs, views):
                with col:
                    st.button(f"{kind}までの着順表を見る", use_container_width=True, key=f"close_view_{tab}_{kind}",
                              on_click=_open, args=(kind, False))

    # --- 締めるボタン (押すと、ここまでの着順表・トップ回数・ゲーム代を見てから締められる) ---
    choices = []
    if editable and not mid and not day:
        choices.append(CLOSE_MID)
    if editable and not day:
        choices.append(CLOSE_DAY)
    if choices:
        with st.container(key="close_btns"):
            cs = st.columns(len(choices))
            for col, kind in zip(cs, choices):
                with col:
                    label = "中間締めをする" if kind == CLOSE_MID else "1日を締める"
                    st.button(label, use_container_width=True, key=f"close_start_{kind}",
                              type="primary" if kind == CLOSE_DAY and mid else "secondary",
                              on_click=_open, args=(kind, True))

    # --- 中間締めを押し忘れたとき: 時刻を選んで後から入れる (今日の着順表、または1日締めが済んだ日の過去の着順表) ---
    if not mid and not df_day.empty and (editable or day):
        _render_mid_insert(df_day, target_date, day, tab)

    dlg = ss.get("close_dialog")
    if dlg and dlg["tab"] == tab and dlg["date"] == target_date.isoformat():
        kind, confirm = dlg["kind"], dlg["confirm"]
        if (confirm and kind not in choices) or (not confirm and kind not in views):
            ss.pop("close_dialog", None)   # ほかの端末で締められた・取り消されたなど
        else:
            rec = done.get(kind)
            title = f"{kind}の確認" if confirm else f"{kind}までの着順表"
            st.dialog(title, width="large", on_dismiss=_on_close_dialog_dismiss)(_close_dialog)(
                df_day, target_date, kind, confirm, mid_no, day_no,
                _hhmm(rec["日時"]) if rec else "", str(rec["日時"]) if rec else "")

    # 1日締めが済んだあとでも、中間締めだけ取り消せる (後から入れた時刻を間違えたときなど)
    if mid and day:
        if st.button("中間締めを取り消す", key=f"close_undo_mid_{tab}", use_container_width=True,
                     help="中間締めだけを消します。1日締めと対局の記録はそのままです。"):
            with st.spinner("保存中..."):
                ok, err = undo_closing(CLOSE_MID, target_date)
            if ok:
                ss["close_flash"] = "中間締めを取り消しました"
                st.rerun()
            else:
                st.error(f"取り消せませんでした: {err}")

    if not editable:
        return

    if undo_kind:
        if st.button(f"{undo_kind}を取り消す", key="close_undo", use_container_width=True,
                     help="押し間違えたときに。対局の記録は消えません。"):
            with st.spinner("保存中..."):
                ok, err = undo_closing(undo_kind, target_date)
            if ok:
                ss["close_flash"] = f"{undo_kind}を取り消しました"
                st.rerun()
            else:
                st.error(f"取り消せませんでした: {err}")


# ==========================================
# 7. 今日の着順表ページ
# ==========================================
def page_today():
    st.title("今日の着順表")
    today = get_today_logical_date()
    st.caption(f"論理日付: **{today.strftime('%Y年%m月%d日')}** (朝9時に切り替え。1日締めをするとすぐ次の日に。締める前なら正午までは前日のまま)")

    with st.spinner("データ読込中..."):
        df = load_score_data()
    df_day = get_games_by_date(df, today)

    if df_day.empty:
        st.info("今日の対局データはまだありません。")
        if st.button("再読み込み", use_container_width=True):
            clear_cache()
            st.rerun()
        return

    fees = load_fee_collections()
    _render_day_summary(df_day)
    with st.container(key="close_area_today"):
        render_closing_section(df_day, load_closings(), today, editable=True)
    tstat = get_table_status(df_day, fees, today)
    if len(tstat) >= 2:
        _step_label("卓ごとの状況", f"{len(tstat)}卓")
        cards = "".join(
            f'<div class="tbl-card" style="border-top: 4px solid {table_color(t)};">'
            f'<div class="tbl-card-name">{table_mark(t)} {t}卓</div>'
            f'<div class="tbl-card-num">{v["games"]}回</div>'
            f'<div class="tbl-card-sub">{"未集金 " + str(v["open_fee"]) + "枚" if v["open_fee"] else "未集金なし"}'
            f' ・最後 {v["last_time"].strftime("%H:%M")}</div></div>'
            for t, v in sorted(tstat.items()))
        st.markdown(_html(f'<div class="tbl-cards">{cards}</div>'), unsafe_allow_html=True)
    render_paper_sheet(df_day, today, fees)

    if st.button("データを再読み込み", use_container_width=True):
        clear_cache()
        st.rerun()


# ==========================================
# 8. 過去の着順表ページ
# ==========================================
def page_past():
    st.title("過去の着順表")
    st.caption("過去の日付を選ぶと、その日の着順表が見られます。")

    with st.spinner("データ読込中..."):
        df = load_score_data()

    # 今日 (1日締めの前の営業日) は「今日の着順表」で見るので、ここには昨日から (2026-12-05〜)
    today = get_today_logical_date(df)
    dates = [d for d in get_available_dates(df) if d < today]
    if not dates:
        st.info("過去の対局データがありません。")
        return

    # 日付選択 (選んだ日付を覚えておく。日付が切り替わって一覧から消えたら、一番新しい日に戻す)
    ss = st.session_state
    if ss.get("past_date_select") not in dates:
        ss["past_date_select"] = dates[0]
    wd = ["月", "火", "水", "木", "金", "土", "日"]
    selected_date = st.selectbox(
        "日付を選択",
        dates,
        format_func=lambda d: f"{d.strftime('%Y年%m月%d日')} ({wd[d.weekday()]})",
        key="past_date_select",
    )

    df_day = get_games_by_date(df, selected_date)

    _step_label(f"{selected_date.strftime('%Y年%m月%d日')} ({wd[selected_date.weekday()]}) の着順表")
    _render_day_summary(df_day)
    with st.container(key="close_area_past"):
        render_closing_section(df_day, load_closings(), selected_date, editable=False)
    render_paper_sheet(df_day, selected_date, load_fee_collections())


# --- その日の人ごとの打数と着順の内訳 (着順表の上に、たたみ式で出す。2026-12-06〜) ---
# ※ メインアプリ (main.py) と入力アプリ (ranking_view.py) に同じものがある。片方を直したらもう片方も直すこと。
DAY_PLAYERS_CSS = """
<style>
.dp-fold { background: #fbfbf7; border: 1px solid #c3cbc4; border-radius: 10px; margin: 0.3rem 0 0.8rem; max-width: 560px; }
.dp-fold > summary { list-style: none; cursor: pointer; padding: 0.55rem 0.8rem; font-weight: 800; font-size: 0.9rem;
    color: #1d2320; display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.dp-fold > summary::-webkit-details-marker { display: none; }
.dp-fold > summary .dp-more { font-size: 0.74rem; font-weight: 700; color: #1f4d3a; white-space: nowrap; }
.dp-fold > summary .dp-more::after { content: " ▸"; }
.dp-fold[open] > summary .dp-more::after { content: " ▾"; }
.dp-wrap { padding: 0 0.6rem 0.6rem; overflow-x: auto; }
.dp-table { width: 100%; border-collapse: collapse; font-size: 0.86rem; color: #1d2320; }
.dp-table th { font-size: 0.72rem; font-weight: 800; color: #3f4a43; padding: 4px 6px; border-bottom: 2px solid #1f4d3a;
    text-align: center; white-space: nowrap; }
.dp-table th.dp-name, .dp-table td.dp-name { text-align: left; }
.dp-table td { padding: 5px 6px; border-bottom: 1px solid #dde2dc; text-align: center;
    font-variant-numeric: tabular-nums; white-space: nowrap; }
.dp-table td.dp-name { font-weight: 700; white-space: normal; word-break: break-all; }
.dp-table .dp-type { font-size: 0.64rem; font-weight: 700; color: #4d5a52; margin-left: 4px; white-space: nowrap; }
.dp-table td.dp-games { font-weight: 900; }
.dp-table .dp-r1 { color: #b3261e; } .dp-table .dp-r2 { color: #23507a; } .dp-table .dp-r3 { color: #1d2320; }
.dp-table td.dp-zero { color: #9aa39c; }
.dp-table td.dp-avg { color: #3f4a43; font-size: 0.8rem; }
</style>
"""


def day_player_stats(df_day):
    """その日の人ごとの [名前, タイプ, 打数, 1着, 2着, 3着]。打数の多い順 (同じなら1着の多い順・名前順)"""
    stats = {}
    if df_day is None or len(df_day) == 0:
        return []
    for _, row in df_day.iterrows():
        for s in ["A", "B", "C"]:
            nm = str(row.get(f"{s}さん", "")).strip()
            if not nm or nm.lower() == "nan":
                continue
            v = stats.setdefault(nm, {"games": 0, "r": [0, 0, 0], "types": {}})
            v["games"] += 1
            try:
                rk = int(float(row.get(f"{s}着順", 0)))
            except (TypeError, ValueError):
                rk = 0
            if 1 <= rk <= 3:
                v["r"][rk - 1] += 1
            tp = _normalize_play_type(row.get(f"{s}タイプ", ""))
            if tp:
                v["types"][tp] = v["types"].get(tp, 0) + 1
    out = []
    for nm, v in stats.items():
        tp = max(v["types"], key=v["types"].get) if v["types"] else ""
        out.append([nm, tp, v["games"]] + v["r"])
    out.sort(key=lambda x: (-x[2], -x[3], x[0]))
    return out


def day_players_html(df_day):
    """その日だれが何回打ったか (着順の内訳つき) の、たたみ式の表"""
    rows = day_player_stats(df_day)
    if not rows:
        return ""
    body = []
    for nm, tp, games, r1, r2, r3 in rows:
        ranked = r1 + r2 + r3
        avg = f"{(r1 + 2 * r2 + 3 * r3) / ranked:.2f}" if ranked else "-"
        cells = "".join(
            f'<td class="dp-r{i + 1}{" dp-zero" if n == 0 else ""}">{n}</td>' for i, n in enumerate((r1, r2, r3)))
        tag = f'<span class="dp-type">{html_escape(tp)}</span>' if tp else ""
        body.append(f'<tr><td class="dp-name">{html_escape(display_name(nm))}{tag}</td><td class="dp-games">{games}</td>'
                    f'{cells}<td class="dp-avg">{avg}</td></tr>')
    return (DAY_PLAYERS_CSS
            + f'<details class="dp-fold"><summary><span>だれが何回打ったか（{len(rows)}人）</span>'
            f'<span class="dp-more">着順の内訳</span></summary><div class="dp-wrap"><table class="dp-table">'
            '<thead><tr><th class="dp-name">名前</th><th>打数</th><th class="dp-r1">1着</th><th class="dp-r2">2着</th>'
            '<th class="dp-r3">3着</th><th>平均着順</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div></details>')


def _render_day_summary(df_day):
    """その日のサマリバッジを表示"""
    total_games = len(df_day)
    total_tables = df_day["TableNo"].nunique() if "TableNo" in df_day.columns else 0
    all_players = set()
    for _, row in df_day.iterrows():
        for seat in ["A", "B", "C"]:
            nm = str(row.get(f"{seat}さん", "")).strip()
            if nm:
                all_players.add(nm)
    st.markdown(_html(f"""
    <div style="margin-bottom:0.5rem;">
        <span class="summary-badge">対局 <strong>{total_games}</strong></span>
        <span class="summary-badge">卓 <strong>{total_tables}</strong></span>
        <span class="summary-badge">参加 <strong>{len(all_players)}</strong>人</span>
    </div>
    """), unsafe_allow_html=True)
    st.markdown(_html(day_players_html(df_day)), unsafe_allow_html=True)


# ==========================================
# 8b. 新規登録ページ (members シートにメンバーを追加)
# ==========================================
def _name_key(name):
    """名前の比べ方: 全角/半角・大文字/小文字・空白の違いは同じとみなす (似た名前の二重登録を防ぐ)"""
    import unicodedata
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(name))).lower()


def register_member(name, ptype):
    """
    members シートの末尾に1人追加する。直前に名前の列を最新で読み直して、同じ名前が無いか確かめる。
    値は書いたとおりに保存する (RAW。名前が「=」「+」で始まっても式にならない・登録日が日付に変換されない)。
    Returns: (ok, err)
    """
    try:
        ws = _get_ws(SHEET_MEMBER)
        header = _header(SHEET_MEMBER, refresh=True)
        if "名前" not in header:
            raise RuntimeError(f"'{SHEET_MEMBER}' シートに「名前」の列が見つかりません")
        names = _with_retry(lambda: ws.col_values(header.index("名前") + 1))[1:]
        if any(str(n).strip() == name for n in names):
            return False, f"「{name}」さんはもう登録されています"
        row = {"名前": name, "タイプ": ptype, "最大飜数": 0, "役満回数": 0,
               "登録日": now_jst().strftime("%Y-%m-%d")}
        values = [row.get(h, "") for h in header]
        _with_retry(lambda: ws.append_row(values, value_input_option="RAW", table_range="A1"), write=True)
        clear_cache()
        return True, None
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def page_register():
    st.title("新規登録")
    st.caption("初めて来たお客さん・新しいスタッフを登録します。登録すると「成績を付ける」の名前の一覧に出ます。")
    ss = st.session_state

    # 登録したあとは入力欄を空に戻す (ウィジェットを描く前でないと値を変えられない)
    if ss.pop("reg_pending_reset", False):
        ss["reg_name"] = ""
        ss["reg_type"] = None
        ss["reg_similar_ok"] = False
    msg = ss.pop("reg_flash", None)
    if msg:
        st.toast(msg, icon="✅")

    df_mem = _get_all_or_stop()[SHEET_MEMBER]
    names, _ = load_members()

    _step_label("名前", "スタッフは名前の最後に S（例: 山田S）")
    name = st.text_input("名前", key="reg_name", placeholder="例: 田中", label_visibility="collapsed",
                         max_chars=30).strip()

    _step_label("タイプ")
    with st.container(key="reg_type_area"):
        ptype = st.segmented_control("タイプ", TYPE_BUTTON_ORDER, format_func=lambda t: TYPE_LABELS[t],
                                     key="reg_type", label_visibility="collapsed", width="stretch")
    if name and ptype is None:
        st.caption(f"名前から考えると「{TYPE_LABELS[_guess_type_from_name(name)]}」かもしれません")

    # 同じ名前・似た名前のチェック
    exact = name in names
    similar = [n for n in names if n != name and _name_key(n) == _name_key(name)] if name else []
    if exact:
        st.error(f"「{name}」さんはもう登録されています")
    elif similar:
        st.warning("似た名前の人がもう登録されています：" + "、".join(f"「{n}」" for n in similar)
                   + "　同じ人なら登録しないでください。")
        st.checkbox("別の人なので登録する", key="reg_similar_ok")

    can = bool(name) and ptype is not None and not exact and (not similar or ss.get("reg_similar_ok"))
    if st.button(f"「{name}」さんを {TYPE_LABELS[ptype]} で登録する" if name and ptype else "登録する",
                 type="primary", use_container_width=True, disabled=not can, key="reg_do"):
        with st.spinner("保存中..."):
            ok, err = register_member(name, ptype)
        if ok:
            ss["reg_flash"] = f"「{name}」さんを {TYPE_LABELS[ptype]} で登録しました"
            ss["reg_pending_reset"] = True
            st.rerun()
        else:
            st.error(f"登録できませんでした: {err}")

    # 最近登録した人 (シートの下の方 = 新しい順)
    if not df_mem.empty and "名前" in df_mem.columns:
        recent = df_mem[df_mem["名前"].astype(str).str.strip() != ""].tail(8).iloc[::-1]
        if not recent.empty:
            _step_label("最近登録した人", f"全 {len(names)}人")
            items = ""
            for _, r in recent.iterrows():
                tp = _normalize_play_type(r.get("タイプ", ""))
                d = str(r.get("登録日", "") or "").strip()
                items += (f'<div class="reg-item"><span class="reg-name">{html_escape(str(r["名前"]))}</span>'
                          f'<span class="reg-type">{TYPE_LABELS.get(tp, "タイプ未設定")}</span>'
                          f'<span class="reg-date">{html_escape(d)}</span></div>')
            st.markdown(_html(f'<div class="reg-list">{items}</div>'), unsafe_allow_html=True)


# ==========================================
# 9. メイン
# ==========================================
NAV_PAGES = ["成績を付ける", "今日の着順表", "過去の着順表", "新規登録"]
# 画面を切り替えて戻ってきても、入れかけの内容 (着順・タイプ・ゲーム代バック・直す欄・新規登録の名前など) を残す。
# Streamlit は画面に出ていない入力欄の値を捨てるので、毎回「自分の値を入れ直す」ことで残す。
# ボタンのキーは入れ直せない (エラーになる) ので、入力欄のキーだけ。
_KEEP_KEY = re.compile(r"^(rank_|memo_|sel_type_|fix_\d+_(memo|reason|type_)|reg_name$|reg_type$|reg_similar_ok$|past_date_select$)")


def _nav_keep():
    """選んでいる画面をもう一度押すと選択が外れるので、そのときは元の画面のままにする"""
    ss = st.session_state
    if ss.get("nav_page") not in NAV_PAGES:
        ss["nav_page"] = ss.get("nav_last", NAV_PAGES[0])


def _keep_inputs():
    ss = st.session_state
    for k in list(ss.keys()):
        if isinstance(k, str) and _KEEP_KEY.match(k):
            ss[k] = ss[k]


def main():
    st.markdown(
        f'<div class="brand-bar"><span>ぱいんりばー 成績入力</span>'
        f'<span>更新 {now_jst().strftime("%H:%M")}</span></div>',
        unsafe_allow_html=True
    )

    # 画面の切り替え (2026-12-05〜)。以前の st.tabs は、見ていない画面 (今日の着順表・過去の着順表・新規登録) も
    # 名前を選ぶたび・保存するたびに毎回すべて作り直していて遅かった。今は選んでいる画面だけを作る。
    ss = st.session_state
    _keep_inputs()
    closed = auto_close_previous_day()
    if closed:
        st.toast(f"{closed.month}/{closed.day} の1日締めがまだだったので、12時で自動で1日締めをしました", icon="✅")
    ss.setdefault("nav_last", NAV_PAGES[0])
    if ss.get("nav_page") not in NAV_PAGES:
        ss["nav_page"] = ss["nav_last"]
    with st.container(key="nav_area"):
        page = st.segmented_control("画面", NAV_PAGES, key="nav_page", on_change=_nav_keep,
                                    label_visibility="collapsed", width="stretch") or ss["nav_last"]
    ss["nav_last"] = page
    if page == "成績を付ける":
        with st.container(key="page_input"):
            page_input()
    elif page == "今日の着順表":
        with st.container(key="page_today"):
            page_today()
    elif page == "過去の着順表":
        with st.container(key="page_past"):
            page_past()
    else:
        with st.container(key="page_register"):
            page_register()


if __name__ == '__main__':
    main()
