import streamlit as st
import pandas as pd
import altair as alt
import streamlit.components.v1 as components
import copy
import functools
import hashlib
import re
import time
from datetime import datetime, date, timedelta, timezone
from html import escape as html_escape
from streamlit_gsheets import GSheetsConnection
from name_sheet import NAME_SHEET_HTML, NAME_SHEET_CSS, NAME_SHEET_JS

# ==========================================
# 1. ページ設定 & デザイン
# ==========================================
st.set_page_config(page_title="ぱいん成績管理", layout="wide", page_icon="🀄")

# --- 新しいアプリへの移転 (2026-12-17〜) ---
# 成績は新しいアプリ (MySQL + Next.js) に移った。こちらはお知らせだけを出し、読み込み・保存・修正はしない
# (スプレッドシートは控えとして残す)。
NEW_APP_URL = "https://pine-score.onrender.com"
st.markdown(f"""
<div style="max-width:560px;margin:3rem auto;padding:1.6rem 1.4rem;background:#fbfbf7;border:1px solid #c3cbc4;
  border-radius:12px;color:#1d2320;text-align:center;font-family:sans-serif;">
  <div style="font-size:1.3rem;font-weight:800;margin-bottom:0.6rem;">ぱいん成績管理は新しいアプリに移りました</div>
  <div style="font-size:0.95rem;line-height:1.7;margin-bottom:1.2rem;">これからは下のアドレスをご利用ください。<br>ブックマークの登録し直しをお願いします。</div>
  <a href="{NEW_APP_URL}" style="display:inline-block;background:#1f4d3a;color:#fff;font-weight:800;padding:0.75rem 1.4rem;
    border-radius:10px;text-decoration:none;">新しいアプリを開く</a>
  <div style="font-size:0.8rem;color:#525c56;margin-top:0.9rem;">{NEW_APP_URL}</div>
</div>
""", unsafe_allow_html=True)
st.stop()

# 店舗ロゴ (Base64埋め込み)
LOGO_DATA_URI = "data:image/jpeg;base64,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"

hide_style = """
    <style>
    /* ========== Google Fonts ========== */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700;900&family=Zen+Kaku+Gothic+New:wght@400;700;900&display=swap');

    /* ========== ベースリセット ========== */
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}

    /* ========== カラーパレット ========== */
    :root {
        --bg-base:       #eceee9;
        --bg-card:       #f4f5f1;
        --bg-card2:      #fbfbf7;
        --bg-input:      #fbfbf7;
        --accent:        #1f4d3a;
        --accent-bright: #2f6b52;
        --accent2:       #8f4718;
        --accent-soft:   rgba(31,77,58,0.12);
        --accent2-soft:  rgba(168,86,31,0.12);
        --green:         #24633f;
        --green-soft:    rgba(47,122,82,0.12);
        --red:           #9a2f2f;
        --red-soft:      rgba(178,59,59,0.12);
        --blue:          #274f85;
        --blue-soft:     rgba(47,95,158,0.12);
        --purple:        #653d80;
        --purple-soft:   rgba(122,74,154,0.12);
        --text-primary:  #1d2320;
        --text-muted:    #56605a;
        --text-dim:      #5f6862;
        --border:        rgba(20,40,30,0.13);
        --border-strong: rgba(20,40,30,0.22);
        --border-accent: rgba(31,77,58,0.3);
        --shadow:        0 4px 24px rgba(20,40,30,0.14);
        --shadow-lg:     0 8px 32px rgba(20,40,30,0.175);
        --radius:        12px;
        --radius-sm:     8px;
        --radius-lg:     16px;
    }

    /* ========== 全体背景 ========== */
    .stApp {
        background-color: var(--bg-base);
        font-family: 'Noto Sans JP', sans-serif;
        color: var(--text-primary);
    }
    .main .block-container {
        padding: 1rem 1.5rem 5rem;
        max-width: 1100px;
    }

    /* ========== サイドバー非表示 ========== */
    [data-testid="stSidebar"] { display: none; }

    /* ========== ヘッダー / タイトル ========== */
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Zen Kaku Gothic New', sans-serif;
        color: var(--text-primary) !important;
    }
    h1 { 
        font-size: 1.7rem !important;
        font-weight: 900 !important;
        letter-spacing: 0.02em;
        margin-bottom: 0.8rem !important;
        margin-top: 0.3rem !important;
    }
    h2 { font-size: 1.25rem !important; font-weight: 700 !important; }
    h3 { font-size: 1.05rem !important; font-weight: 700 !important; }

    /* ========== Streamlit ボタン ========== */
    .stButton > button {
        background: var(--bg-card2) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius-sm) !important;
        font-family: 'Noto Sans JP', sans-serif !important;
        font-weight: 500 !important;
        padding: 0.5rem 1rem !important;
        transition: all 0.15s ease !important;
    }
    .stButton > button:hover {
        border-color: var(--accent) !important;
        background: var(--accent-soft) !important;
        color: var(--accent) !important;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, var(--accent) 0%, var(--accent-bright) 100%) !important;
        color: #ffffff !important;
        border-color: var(--accent) !important;
        font-weight: 800 !important;
        box-shadow: 0 2px 12px rgba(31,77,58,0.3) !important;
    }
    .stButton > button[kind="primary"]:hover {
        box-shadow: 0 4px 20px rgba(31,77,58,0.5) !important;
        transform: translateY(-1px) !important;
    }

    /* ========== セレクトボックス / インプット ========== */
    /* 背景を明るめにして文字とのコントラストを確保 */
    .stSelectbox > div > div,
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stDateInput > div > div > input,
    .stTextArea > div > div > textarea {
        background-color: #fbfbf7 !important;
        color: var(--text-primary) !important;
        border: 1px solid rgba(20,40,30,0.22) !important;
        border-radius: var(--radius-sm) !important;
        font-family: 'Noto Sans JP', sans-serif !important;
        font-weight: 600 !important;
    }
    .stSelectbox > div > div:focus-within,
    .stTextInput > div > div:focus-within {
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 2px var(--accent-soft) !important;
    }

    /* --- baseweb セレクトの器を明るく --- */
    div[data-baseweb="select"] > div,
    div[data-baseweb="select"] [data-baseweb="input"],
    div[data-baseweb="input"] > div {
        background-color: #fbfbf7 !important;
        border-color: rgba(20,40,30,0.22) !important;
    }

    /* --- 選択済みの値・入力文字を白に (背景同化を完全に防ぐ) --- */
    div[data-baseweb="select"],
    div[data-baseweb="select"] *,
    div[data-baseweb="select"] > div > div,
    div[data-baseweb="select"] div[value],
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] input,
    .stSelectbox div[data-baseweb="select"] div,
    .stMultiSelect div[data-baseweb="select"] div {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
    }
    /* 選択済み値を太めにして視認性UP */
    div[data-baseweb="select"] > div > div:first-child {
        font-weight: 700 !important;
        font-size: 0.95rem !important;
    }
    /* selectbox 内で入力中(検索)の文字 */
    [data-baseweb="select"] input {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        caret-color: var(--accent) !important;
    }
    /* text/number/date/textarea の入力文字 */
    .stTextInput input,
    .stNumberInput input,
    .stDateInput input,
    .stTextArea textarea {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        caret-color: var(--accent) !important;
        font-weight: 600 !important;
    }
    /* プレースホルダーは少し薄く(でも読める程度に) */
    .stTextInput input::placeholder,
    .stNumberInput input::placeholder,
    .stTextArea textarea::placeholder,
    [data-baseweb="select"] input::placeholder {
        color: #5f6862 !important;
        -webkit-text-fill-color: #5f6862 !important;
        opacity: 1 !important;
        font-weight: 400 !important;
    }

    /* --- ドロップダウンのメニュー(候補リスト)も明色に --- */
    /* ポップオーバー全体の背景を明るく */
    div[data-baseweb="popover"],
    div[data-baseweb="popover"] > div,
    div[data-baseweb="menu"],
    ul[role="listbox"] {
        background-color: #fbfbf7 !important;
        border: 1px solid rgba(20,40,30,0.2) !important;
    }
    [data-baseweb="popover"] [role="option"],
    [data-baseweb="menu"] li,
    [data-baseweb="menu"] [role="option"],
    [data-baseweb="popover"] li,
    ul[role="listbox"] li,
    ul[role="listbox"] li * {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        background-color: transparent !important;
        font-weight: 600 !important;
    }
    [data-baseweb="popover"] [role="option"]:hover,
    [data-baseweb="menu"] li:hover,
    ul[role="listbox"] li:hover {
        background-color: rgba(31,77,58,0.25) !important;
    }
    [data-baseweb="popover"] [role="option"]:hover *,
    [data-baseweb="menu"] li:hover *,
    ul[role="listbox"] li:hover * {
        color: var(--accent-bright, #1f4d3a) !important;
        -webkit-text-fill-color: var(--accent-bright, #1f4d3a) !important;
    }
    /* 選択中の候補 */
    [data-baseweb="menu"] li[aria-selected="true"],
    ul[role="listbox"] li[aria-selected="true"] {
        background-color: rgba(31,77,58,0.3) !important;
    }
    [data-baseweb="menu"] li[aria-selected="true"] *,
    ul[role="listbox"] li[aria-selected="true"] * {
        color: #1f4d3a !important;
        -webkit-text-fill-color: #1f4d3a !important;
    }

    /* --- multiselect のタグ(選択済みチップ) --- */
    [data-baseweb="tag"] {
        background-color: rgba(31,77,58,0.2) !important;
    }
    [data-baseweb="tag"] span,
    [data-baseweb="tag"] div {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
    }

    /* --- ドロップダウンの▼アイコンも見やすく --- */
    [data-baseweb="select"] svg {
        fill: var(--text-muted) !important;
        color: var(--text-muted) !important;
    }

    /* 外側のウィジェットラベル (例: 「着順」「タイプ」等のフィールド名) - 直接子のみ指定 */
    .stSelectbox > label,
    .stTextInput > label,
    .stNumberInput > label,
    .stDateInput > label,
    .stTextArea > label,
    .stRadio > label,
    .stCheckbox > label,
    [data-testid="stWidgetLabel"] {
        color: #525c56 !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.03em !important;
        text-transform: none !important;
    }

    /* ========== ラジオボタン ========== */
    .stRadio > div {
        gap: 0.4rem !important;
        flex-wrap: wrap !important;
    }
    /* 各オプションのスタイル (data-baseweb属性で直接ターゲットして確実に適用) */
    label[data-baseweb="radio"] {
        background: var(--bg-card2) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius-sm) !important;
        padding: 0.45rem 0.9rem !important;
        color: var(--text-primary) !important;
        font-size: 0.92rem !important;
        font-weight: 500 !important;
        text-transform: none !important;
        letter-spacing: 0 !important;
        cursor: pointer !important;
        transition: all 0.15s ease !important;
        min-height: 40px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 0.3rem !important;
    }
    /* 内部のテキスト要素 (div/p/span) にも色を強制継承させる */
    label[data-baseweb="radio"],
    label[data-baseweb="radio"] *,
    label[data-baseweb="radio"] div,
    label[data-baseweb="radio"] p,
    label[data-baseweb="radio"] span {
        color: var(--text-primary) !important;
        opacity: 1 !important;
    }
    /* マークダウンコンテナの背景もクリア */
    label[data-baseweb="radio"] [data-testid="stMarkdownContainer"],
    label[data-baseweb="radio"] [data-testid="stMarkdownContainer"] * {
        background: transparent !important;
        color: var(--text-primary) !important;
    }
    label[data-baseweb="radio"]:hover {
        border-color: var(--accent) !important;
        background: var(--bg-card) !important;
    }
    /* チェック済みオプション */
    label[data-baseweb="radio"]:has(input:checked) {
        background: #2f6b52 !important;
        border: 2px solid #8fbfa6 !important;
        font-weight: 800 !important;
        box-shadow: none !important;
    }
    label[data-baseweb="radio"]:has(input:checked),
    label[data-baseweb="radio"]:has(input:checked) *,
    label[data-baseweb="radio"]:has(input:checked) div,
    label[data-baseweb="radio"]:has(input:checked) p,
    label[data-baseweb="radio"]:has(input:checked) span {
        color: #ffffff !important;
    }
    /* ネイティブのラジオUI(丸印)のみを非表示にし、テキスト部分は残す */
    [data-baseweb="radio"] input { display: none !important; }
    [data-baseweb="radio"] > div:first-child { display: none !important; }

    /* ========== チェックボックス ========== */
    .stCheckbox > label {
        color: var(--text-primary) !important;
        font-size: 0.9rem !important;
        text-transform: none !important;
        letter-spacing: 0 !important;
    }

    /* ========== スライダー (数値表示を見やすく) ========== */
    /* つまみの上に出る現在値・両端の最小/最大値 */
    .stSlider [data-testid="stThumbValue"],
    .stSlider [data-testid="stTickBarMin"],
    .stSlider [data-testid="stTickBarMax"] {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        font-weight: 700 !important;
    }
    .stSlider [data-testid="stTickBarMin"],
    .stSlider [data-testid="stTickBarMax"] {
        color: var(--text-muted) !important;
        -webkit-text-fill-color: var(--text-muted) !important;
        font-weight: 500 !important;
    }

    /* ========== タブ ========== */
    .stTabs [data-baseweb="tab-list"] {
        background: var(--bg-card) !important;
        border-radius: var(--radius) var(--radius) 0 0 !important;
        border: 1px solid var(--border) !important;
        border-bottom: none !important;
        padding: 0.3rem 0.5rem !important;
        gap: 0.2rem !important;
        overflow-x: auto !important;
        flex-wrap: nowrap !important;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar { height: 4px; }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar-thumb {
        background: var(--border-strong);
        border-radius: 2px;
    }

    /* ========== 非選択タブ: 明るいカード背景 ========== */
    .stTabs [data-baseweb="tab"],
    .stTabs [role="tab"],
    .stTabs button[role="tab"] {
        background: #fbfbf7 !important;
        border-radius: var(--radius-sm) !important;
        font-family: 'Noto Sans JP', sans-serif !important;
        font-size: 0.9rem !important;
        font-weight: 700 !important;
        padding: 0.55rem 1.1rem !important;
        border: 1.5px solid rgba(20,40,30,0.25) !important;
        transition: all 0.15s ease !important;
        white-space: nowrap !important;
        flex-shrink: 0 !important;
        min-height: 42px !important;
    }

    /* 【最強セレクタ】タブ内部のあらゆる要素に白色を強制 */
    .stTabs [data-baseweb="tab"] *,
    .stTabs [role="tab"] *,
    .stTabs button[role="tab"] *,
    .stTabs [data-baseweb="tab"] p,
    .stTabs [data-baseweb="tab"] div,
    .stTabs [data-baseweb="tab"] span,
    .stTabs [data-baseweb="tab"] label,
    .stTabs [role="tab"] p,
    .stTabs [role="tab"] div,
    .stTabs [role="tab"] span,
    .stTabs [role="tab"] label,
    .stTabs [data-baseweb="tab"] [data-testid="stMarkdownContainer"],
    .stTabs [data-baseweb="tab"] [data-testid="stMarkdownContainer"] *,
    .stTabs [role="tab"] [data-testid="stMarkdownContainer"],
    .stTabs [role="tab"] [data-testid="stMarkdownContainer"] * {
        color: var(--text-primary) !important;
        opacity: 1 !important;
        font-weight: 700 !important;
    }

    /* タブ本体そのものの文字色も指定 (直接テキストが入っているケース) */
    .stTabs [data-baseweb="tab"],
    .stTabs [role="tab"] {
        color: var(--text-primary) !important;
    }

    /* ========== ホバー時 ========== */
    .stTabs [data-baseweb="tab"]:hover,
    .stTabs [role="tab"]:hover {
        background: rgba(31,77,58,0.2) !important;
        border-color: var(--accent) !important;
    }
    .stTabs [data-baseweb="tab"]:hover *,
    .stTabs [role="tab"]:hover * {
        color: var(--accent-bright) !important;
    }

    /* ========== 選択中のタブ: 金背景+黒文字で最大強調 ========== */
    .stTabs [data-baseweb="tab"][aria-selected="true"],
    .stTabs [role="tab"][aria-selected="true"] {
        background: var(--accent) !important;
        border-color: var(--accent) !important;
        font-weight: 900 !important;
        box-shadow: 0 3px 12px rgba(31,77,58,0.5) !important;
        color: #ffffff !important;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] *,
    .stTabs [role="tab"][aria-selected="true"] *,
    .stTabs [data-baseweb="tab"][aria-selected="true"] p,
    .stTabs [data-baseweb="tab"][aria-selected="true"] div,
    .stTabs [data-baseweb="tab"][aria-selected="true"] span,
    .stTabs [role="tab"][aria-selected="true"] p,
    .stTabs [role="tab"][aria-selected="true"] div,
    .stTabs [role="tab"][aria-selected="true"] span {
        color: #ffffff !important;
        font-weight: 900 !important;
    }

    /* ========== タブパネル ========== */
    .stTabs [data-baseweb="tab-panel"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-top: none !important;
        border-radius: 0 0 var(--radius) var(--radius) !important;
        padding: 1.2rem !important;
    }

    /* 標準のハイライト下線は非表示 */
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] {
        display: none !important;
    }

    /* ========== メトリクス ========== */
    [data-testid="stMetric"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
        padding: 0.9rem 1.1rem !important;
        box-shadow: var(--shadow) !important;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-muted) !important;
        font-size: 0.75rem !important;
        font-weight: 600 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    [data-testid="stMetricValue"] {
        color: var(--accent) !important;
        font-size: 1.5rem !important;
        font-weight: 900 !important;
        font-family: 'Zen Kaku Gothic New', sans-serif !important;
    }
    [data-testid="stMetricDelta"] { font-size: 0.78rem !important; }

    /* ========== データフレーム ========== */
    .stDataFrame {
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
        overflow: hidden !important;
    }
    [data-testid="stDataFrame"] table {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
    }
    [data-testid="stDataFrame"] th {
        background: var(--bg-card2) !important;
        color: var(--text-muted) !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
        border-bottom: 1px solid var(--border) !important;
        padding: 0.6rem 0.8rem !important;
    }
    [data-testid="stDataFrame"] td {
        border-bottom: 1px solid var(--border) !important;
        padding: 0.55rem 0.8rem !important;
        font-size: 0.88rem !important;
        color: #1d2320 !important;
    }
    /* データフレーム内部(canvas/glide-grid)のテキストも明るく */
    [data-testid="stDataFrame"] [role="gridcell"],
    [data-testid="stDataFrame"] [role="columnheader"] {
        color: #1d2320 !important;
    }
    [data-testid="stDataFrame"] tr:hover td {
        background: var(--accent-soft) !important;
        cursor: pointer;
    }

    /* ========== アラート / インフォ ========== */
    .stSuccess, .stInfo, .stWarning, .stError {
        border-radius: var(--radius) !important;
        border: 1px solid !important;
        font-size: 0.9rem !important;
        padding: 0.8rem 1rem !important;
    }
    .stSuccess { 
        background: var(--green-soft) !important; 
        border-color: var(--green) !important;
        color: var(--green) !important;
    }
    .stInfo { 
        background: var(--blue-soft) !important; 
        border-color: var(--blue) !important;
        color: var(--blue) !important;
    }
    .stWarning { 
        background: var(--accent2-soft) !important; 
        border-color: var(--accent2) !important;
        color: var(--accent2) !important;
    }
    .stError { 
        background: var(--red-soft) !important; 
        border-color: var(--red) !important;
        color: var(--red) !important;
    }

    /* ========== フォーム ========== */
    [data-testid="stForm"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
        padding: 1.2rem !important;
    }

    /* ========== 区切り線 ========== */
    hr {
        border-color: var(--border) !important;
        margin: 1.2rem 0 !important;
    }

    /* ========== スピナー ========== */
    .stSpinner > div { border-top-color: var(--accent) !important; }

    /* ========== キャプション ========== */
    .stCaption, [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: #56605a !important;
        font-size: 0.82rem !important;
    }

    /* ========== スコアシート テーブル ========== */
    .score-sheet {
        border-collapse: collapse;
        width: 100%;
        margin-bottom: 1.5rem;
        font-family: 'Noto Sans JP', sans-serif;
        color: var(--text-primary);
        background: var(--bg-card);
        border-radius: var(--radius);
        overflow: hidden;
        box-shadow: var(--shadow);
    }
    .score-sheet th, .score-sheet td {
        border: 1px solid var(--border);
        padding: 7px 6px;
        text-align: center;
        font-size: 13px;
        vertical-align: middle;
    }
    .score-sheet th {
        background: var(--bg-card2);
        color: var(--text-muted);
        font-weight: 600;
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .score-sheet .set-header {
        background: linear-gradient(90deg, rgba(31,77,58,0.15) 0%, transparent 100%);
        text-align: left;
        padding-left: 14px;
        font-weight: 700;
        font-size: 14px;
        color: var(--accent);
        border-bottom: 1px solid var(--border-accent);
    }
    .rank-num {
        font-weight: 700;
        font-size: 15px;
        margin-left: 5px;
        display: inline-block;
        width: 22px;
        text-align: center;
    }
    .cell-top { background: rgba(31,77,58,0.07) !important; }
    .rank-special {
        background: var(--accent);
        color: #ffffff;
        border-radius: 50%;
        width: 22px;
        height: 22px;
        line-height: 22px;
        font-size: 12px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }
    .score-sheet .summary-row td {
        background: rgba(31,77,58,0.08);
        font-weight: 700;
        border-top: 2px solid var(--border-accent);
        color: var(--accent);
    }

    /* ========== 統計テーブル ========== */
    /* ========== 画面の切り替え (フェード) と 読み込み中のスケルトン ==========
       ページ (.st-key-pg_*) やタブを切り替えたとき、中身がふわっと出てくる。
       transform を使うと position:fixed の部品がずれるので、透明度だけを動かす */
    @keyframes pine-fade { from { opacity: 0; } to { opacity: 1; } }
    [class*="st-key-pg_"], [data-baseweb="tab-panel"] { animation: pine-fade 0.22s ease-out; }
    /* ランキングの表は、行を上から少しずつずらして出す (11行目以降は同時) */
    @keyframes pine-rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
    .st-key-pg_ranking .fit-table tbody tr { animation: pine-rise 0.26s ease-out both; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(2) { animation-delay: 0.035s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(3) { animation-delay: 0.070s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(4) { animation-delay: 0.105s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(5) { animation-delay: 0.140s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(6) { animation-delay: 0.175s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(7) { animation-delay: 0.210s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(8) { animation-delay: 0.245s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(9) { animation-delay: 0.280s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(10) { animation-delay: 0.315s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(11) { animation-delay: 0.350s; }
    .st-key-pg_ranking .fit-table tbody tr:nth-child(n+12) { animation-delay: 0.385s; }
    /* エラーが出たら、気づくように左右に小さく揺らす (出た瞬間の1回だけ) */
    @keyframes pine-shake {
        0%, 100% { transform: none; } 20% { transform: translateX(-6px); } 40% { transform: translateX(5px); }
        60% { transform: translateX(-3px); } 80% { transform: translateX(2px); }
    }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { animation: pine-shake 0.4s ease-in-out; }
    /* 読み込みがすぐ終わるときにチラつかないよう、0.3秒たってから出す */
    .skel { padding: 0.4rem 0 1rem; animation: pine-fade 0.2s ease-out 0.3s both; }
    .skel-bar {
        height: 14px; margin: 0 0 12px; border-radius: 8px;
        background: linear-gradient(90deg, #cdd4ce 0%, #e2e6e1 50%, #cdd4ce 100%);
        background-size: 200% 100%; animation: pine-shimmer 1.2s ease-in-out infinite;
    }
    .skel-bar.title { height: 30px; width: 55%; margin-bottom: 18px; }
    .skel-bar.card { height: 92px; border-radius: 14px; }
    .skel-bar.short { width: 70%; }
    .skel-note { font-size: 0.8rem; color: var(--text-muted); margin: 0.2rem 0 0.8rem; }
    @keyframes pine-shimmer { from { background-position: 100% 0; } to { background-position: -100% 0; } }
    @media (prefers-reduced-motion: reduce) {
        [class*="st-key-pg_"], [data-baseweb="tab-panel"] { animation: none; }
        .skel-bar { animation: none; }
        .st-key-pg_ranking .fit-table tbody tr, [data-testid="stAlertContainer"] { animation: none !important; }
    }

    /* ========== はみ出さない表 (show_table) ========== */
    .fit-wrap {
        width: 100%;
        margin: 0 0 0.6rem;
        border: 1px solid var(--border);
        border-radius: 10px;
        overflow-x: hidden;
        background: var(--bg-card);
    }
    .fit-table { width: 100%; border-collapse: collapse; font-size: 0.86rem; color: var(--text-primary); margin: 0 !important; }
    .fit-table th {
        background: var(--bg-card2);
        color: var(--text-muted);
        font-weight: 600;
        font-size: 0.74rem;
        padding: 6px 6px;
        border-bottom: 1px solid var(--border);
        text-align: center;
        line-height: 1.25;
        position: sticky;
        top: 0;
        z-index: 1;
    }
    .fit-table td { padding: 6px 6px; border-bottom: 1px solid var(--border); line-height: 1.3; }
    .fit-table tr:last-child td { border-bottom: none; }
    .fit-table td.num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
    .fit-table td.txt { text-align: left; overflow-wrap: anywhere; min-width: 4.5em; }
    .fit-table .fit-sub { display: block; font-size: 0.72rem; color: var(--text-muted); }
    .stats-table {
        border-collapse: collapse;
        width: 100%;
        margin-bottom: 1.2rem;
        font-family: 'Noto Sans JP', sans-serif;
        border-radius: var(--radius);
        overflow: hidden;
        box-shadow: var(--shadow);
    }
    .stats-table th {
        background: var(--bg-card2);
        color: var(--text-muted);
        padding: 10px;
        border: 1px solid var(--border);
        text-align: center;
        font-weight: 600;
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .stats-table td {
        background: var(--bg-card);
        color: var(--text-primary);
        padding: 14px;
        border: 1px solid var(--border);
        text-align: center;
        font-weight: 700;
        font-size: 17px;
    }
    .stats-sub {
        font-size: 11px;
        color: var(--text-muted);
        display: block;
        margin-top: 3px;
    }

    /* ========== 収支ランキングの表 ==========
       項目が多いので横スクロールにし、誰の成績か分かるように名前の列を左に固定する */
    .profit-rank { overflow-x: auto; -webkit-overflow-scrolling: touch; border: 1px solid var(--border); border-radius: 10px; margin-bottom: 0.6rem; }
    .profit-rank table { border-collapse: separate; border-spacing: 0; width: max-content; min-width: 100%; margin: 0; }
    .profit-rank th, .profit-rank td {
        padding: 10px 12px; border: none; border-bottom: 1px solid #d9dfda; background: #fbfbf7; color: #1d2320;
        font-size: 14px; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums;
    }
    .profit-rank thead th { background: #d9dfda; font-size: 12px; font-weight: 700; }
    .profit-rank tbody tr:last-child > * { border-bottom: none; }
    .profit-rank th:nth-child(2) {
        position: sticky; left: 0; z-index: 1; text-align: left; font-weight: 800; border-right: 1px solid #c3cbc4;
    }
    .profit-rank tr > :first-child { text-align: center; }
    /* 金色の文字。明るい金色は読めないので、濃い金色 + 薄い金色の背景にする (コントラスト比 約5.0) */
    .profit-rank td.best { color: #8a6100; background: #fff4cf; font-weight: 800; }

    /* ========== バッジ ========== */
    .badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.04em;
    }
    .badge-a { background: var(--blue-soft); color: var(--blue); border: 1px solid var(--blue); }
    .badge-b { background: var(--accent2-soft); color: var(--accent2); border: 1px solid var(--accent2); }
    .badge-as { background: var(--green-soft); color: var(--green); border: 1px solid var(--green); }
    .badge-bs { background: var(--red-soft); color: var(--red); border: 1px solid var(--red); }

    /* ========== 改善: トップナビバー ========== */
    .top-nav-bar {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 0.4rem;
        margin-bottom: 1.2rem;
        display: flex;
        gap: 0.3rem;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        box-shadow: var(--shadow);
    }
    .top-nav-bar::-webkit-scrollbar { display: none; }

    /* ========== 改善: クイック統計バー ========== */
    .quick-stat-bar {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
        gap: 10px;
        margin-bottom: 1.2rem;
    }
    .quick-stat-item {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 12px 16px;
        text-align: center;
        position: relative;
        overflow: hidden;
    }
    .quick-stat-item::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        background: var(--accent);
    }
    .quick-stat-item.green::before { background: var(--green); }
    .quick-stat-item.red::before { background: var(--red); }
    .quick-stat-item.blue::before { background: var(--blue); }
    .quick-stat-item .qs-label {
        font-size: 10px;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 4px;
        font-weight: 600;
    }
    .quick-stat-item .qs-value {
        font-size: 1.4rem;
        font-weight: 900;
        color: var(--accent);
        font-family: 'Zen Kaku Gothic New', sans-serif;
        line-height: 1.1;
    }
    .quick-stat-item.green .qs-value { color: var(--green); }
    .quick-stat-item.red .qs-value { color: var(--red); }
    .quick-stat-item.blue .qs-value { color: var(--blue); }

    /* ========== 新ホームヘッダー (ヒーロー) ========== */
    .hero-header {
        position: relative;
        overflow: hidden;
        border-radius: var(--radius-lg);
        padding: 1.6rem 1.5rem 1.4rem;
        margin-bottom: 1rem;
        background: linear-gradient(135deg,
            rgba(31,77,58,0.12) 0%,
            rgba(47,95,158,0.10) 50%,
            rgba(110,66,144,0.10) 100%);
        border: 1px solid rgba(31,77,58,0.25);
        box-shadow: 0 10px 40px rgba(20,40,30,0.105), inset 0 1px 0 rgba(20,40,30,0.05);
    }
    .hero-bg-decoration {
        position: absolute;
        inset: 0;
        pointer-events: none;
        overflow: hidden;
    }
    .hero-orb {
        position: absolute;
        border-radius: 50%;
        filter: blur(40px);
        opacity: 0.35;
    }
    .hero-orb-1 {
        width: 200px;
        height: 200px;
        background: radial-gradient(circle, var(--accent) 0%, transparent 70%);
        top: -80px;
        right: -60px;
        animation: heroFloat 8s ease-in-out infinite;
    }
    .hero-orb-2 {
        width: 180px;
        height: 180px;
        background: radial-gradient(circle, var(--accent2) 0%, transparent 70%);
        bottom: -60px;
        left: -40px;
        animation: heroFloat 10s ease-in-out infinite reverse;
    }
    @keyframes heroFloat {
        0%, 100% { transform: translate(0, 0) scale(1); }
        50% { transform: translate(20px, -15px) scale(1.05); }
    }
    .hero-content {
        position: relative;
        text-align: center;
    }
    .hero-logo-wrap {
        display: flex;
        justify-content: center;
        margin-bottom: 0.8rem;
    }
    .hero-logo {
        width: 96px;
        height: 96px;
        border-radius: 50%;
        object-fit: cover;
        background: #fff;
        padding: 4px;
        box-shadow: 0 0 0 3px rgba(31,77,58,0.5),
                    0 4px 24px rgba(31,77,58,0.35),
                    0 2px 12px rgba(20,40,30,0.14);
        animation: logoFloat 4s ease-in-out infinite;
    }
    @keyframes logoFloat {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-6px); }
    }
    .hero-badge {
        display: inline-block;
        padding: 0.3rem 0.9rem;
        background: rgba(31,77,58,0.15);
        border: 1px solid rgba(31,77,58,0.35);
        border-radius: 999px;
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 0.18em;
        color: var(--accent);
        margin-bottom: 0.6rem;
    }
    .hero-title {
        font-family: 'Zen Kaku Gothic New', sans-serif;
        font-size: 2.4rem;
        font-weight: 900;
        background: linear-gradient(135deg, var(--accent) 0%, #1f4d3a 50%, var(--accent2) 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        letter-spacing: 0.06em;
        line-height: 1.15;
        margin-bottom: 0;
        text-shadow: 0 2px 20px rgba(31,77,58,0.3);
    }

    /* ========== メニューボタン (カラー別グラデーション) ========== */
    /* メニューボタンは st.container(key="menu-<色>-<ページ>") で囲んである (Streamlit がクラス st-key-... を付ける) */
    /* 全メニューボタンの基本スタイル */
    [class*="st-key-menu-"] .stButton > button {
        position: relative !important;
        min-height: 62px !important;
        padding: 1rem 1.2rem 1rem 1.5rem !important;
        background: linear-gradient(135deg, rgba(251,251,247,0.95) 0%, rgba(244,245,241,0.85) 100%) !important;
        border: 1px solid rgba(20,40,30,0.08) !important;
        border-radius: 14px !important;
        color: var(--text-primary) !important;
        font-family: 'Zen Kaku Gothic New', sans-serif !important;
        font-weight: 700 !important;
        text-align: left !important;
        display: flex !important;
        align-items: center !important;
        line-height: 1.3 !important;
        overflow: hidden !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 2px 8px rgba(20,40,30,0.07), inset 0 1px 0 rgba(20,40,30,0.04) !important;
    }
    /* 左サイドの色付きアクセントバー */
    [class*="st-key-menu-"] .stButton > button::before {
        content: '';
        position: absolute;
        left: 0;
        top: 0;
        bottom: 0;
        width: 5px;
        border-radius: 14px 0 0 14px;
        transition: width 0.25s;
    }
    /* 右上のグロー効果 */
    [class*="st-key-menu-"] .stButton > button::after {
        content: '';
        position: absolute;
        top: -30px;
        right: -30px;
        width: 90px;
        height: 90px;
        border-radius: 50%;
        opacity: 0.15;
        filter: blur(20px);
        transition: opacity 0.25s;
    }
    [class*="st-key-menu-"] .stButton > button:hover {
        transform: translateY(-3px) !important;
        border-color: rgba(20,40,30,0.15) !important;
        box-shadow: 0 10px 30px rgba(20,40,30,0.14),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }
    [class*="st-key-menu-"] .stButton > button:hover::before {
        width: 7px;
    }
    [class*="st-key-menu-"] .stButton > button:hover::after {
        opacity: 0.3;
    }
    /* ボタン内テキスト (Streamlitがpタグでラップする) */
    [class*="st-key-menu-"] .stButton > button p {
        margin: 0 !important;
        color: var(--text-primary) !important;
        font-size: 1.0rem !important;
        font-weight: 800 !important;
        letter-spacing: 0.02em !important;
    }

    /* === カラーバリエーション === */
    /* 青系: 個人成績 */
    [class*="st-key-menu-blue-"] .stButton > button::before {
        background: linear-gradient(180deg, #3b6fb0 0%, #22477a 100%);
    }
    [class*="st-key-menu-blue-"] .stButton > button::after {
        background: radial-gradient(circle, #274f85 0%, transparent 70%);
    }
    [class*="st-key-menu-blue-"] .stButton > button:hover {
        border-color: rgba(47,95,158,0.4) !important;
        box-shadow: 0 10px 30px rgba(47,95,158,0.25),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }

    /* 緑系: データ参照 */
    [class*="st-key-menu-green-"] .stButton > button::before {
        background: linear-gradient(180deg, #3d8c62 0%, #1e5236 100%);
    }
    [class*="st-key-menu-green-"] .stButton > button::after {
        background: radial-gradient(circle, #24633f 0%, transparent 70%);
    }
    [class*="st-key-menu-green-"] .stButton > button:hover {
        border-color: rgba(47,122,82,0.4) !important;
        box-shadow: 0 10px 30px rgba(47,122,82,0.25),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }

    /* 金系: ランキング */
    [class*="st-key-menu-gold-"] .stButton > button::before {
        background: linear-gradient(180deg, #1f4d3a 0%, #173b2c 100%);
    }
    [class*="st-key-menu-gold-"] .stButton > button::after {
        background: radial-gradient(circle, #1f4d3a 0%, transparent 70%);
    }
    [class*="st-key-menu-gold-"] .stButton > button:hover {
        border-color: rgba(31,77,58,0.5) !important;
        box-shadow: 0 10px 30px rgba(31,77,58,0.3),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }

    /* 橙系: 月間成績 */
    [class*="st-key-menu-orange-"] .stButton > button::before {
        background: linear-gradient(180deg, #c06a2c 0%, #7a3c14 100%);
    }
    [class*="st-key-menu-orange-"] .stButton > button::after {
        background: radial-gradient(circle, #8f4718 0%, transparent 70%);
    }
    [class*="st-key-menu-orange-"] .stButton > button:hover {
        border-color: rgba(168,86,31,0.4) !important;
        box-shadow: 0 10px 30px rgba(168,86,31,0.25),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }

    /* 紫系: 2人対戦 */
    [class*="st-key-menu-purple-"] .stButton > button::before {
        background: linear-gradient(180deg, #8a5aaa 0%, #50316d 100%);
    }
    [class*="st-key-menu-purple-"] .stButton > button::after {
        background: radial-gradient(circle, #6e4290 0%, transparent 70%);
    }
    [class*="st-key-menu-purple-"] .stButton > button:hover {
        border-color: rgba(110,66,144,0.4) !important;
        box-shadow: 0 10px 30px rgba(110,66,144,0.25),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }

    /* ピンク系: 3人対戦 */
    [class*="st-key-menu-pink-"] .stButton > button::before {
        background: linear-gradient(180deg, #b03d6a 0%, #8a2c50 100%);
    }
    [class*="st-key-menu-pink-"] .stButton > button::after {
        background: radial-gradient(circle, #a3365f 0%, transparent 70%);
    }
    [class*="st-key-menu-pink-"] .stButton > button:hover {
        border-color: rgba(163,54,95,0.4) !important;
        box-shadow: 0 10px 30px rgba(163,54,95,0.25),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }

    /* ========== ランキングPT 情報パネル ========== */
    .rankpt-info-panel {
        background: linear-gradient(135deg, rgba(251,251,247,0.9) 0%, rgba(244,245,241,0.7) 100%);
        border: 1px solid rgba(31,77,58,0.2);
        border-radius: 14px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.8rem;
    }
    .rankpt-section-title {
        font-size: 0.78rem;
        font-weight: 800;
        color: var(--accent);
        letter-spacing: 0.05em;
        margin-bottom: 0.55rem;
    }
    .rankpt-items {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
    }
    .rankpt-item {
        display: inline-flex;
        align-items: center;
        background: rgba(20,40,30,0.05);
        border: 1px solid rgba(20,40,30,0.1);
        border-radius: 8px;
        padding: 0.32rem 0.6rem;
        font-size: 0.76rem;
        font-weight: 600;
        color: var(--text-primary);
        white-space: nowrap;
    }
    .rankpt-divider {
        height: 1px;
        background: linear-gradient(90deg,
            transparent 0%,
            rgba(31,77,58,0.25) 50%,
            transparent 100%);
        margin: 0.9rem 0;
    }
    .rankpt-pts {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
    }
    .rankpt-pt {
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        background: rgba(20,40,30,0.087);
        border: 1px solid rgba(20,40,30,0.08);
        border-radius: 999px;
        padding: 0.3rem 0.7rem;
        font-size: 0.75rem;
        color: var(--text-muted);
        white-space: nowrap;
    }
    .rankpt-pt strong {
        color: var(--text-primary);
        font-weight: 900;
        font-family: 'Zen Kaku Gothic New', sans-serif;
    }
    .rankpt-pt.pt-gold {
        border-color: rgba(31,77,58,0.4);
        background: rgba(31,77,58,0.08);
    }
    .rankpt-pt.pt-gold strong { color: var(--accent); }
    .rankpt-pt.pt-silver {
        border-color: rgba(110,110,120,0.3);
        background: rgba(110,110,120,0.06);
    }
    .rankpt-pt.pt-silver strong { color: #525c56; }
    .rankpt-pt.pt-bronze {
        border-color: rgba(168,86,31,0.3);
        background: rgba(168,86,31,0.06);
    }
    .rankpt-pt.pt-bronze strong { color: #8f4718; }

    /* ========== ランキングPT 内訳 (expander内) ========== */
    .rankpt-breakdown {
        display: flex;
        flex-direction: column;
        gap: 0.35rem;
        padding: 0.2rem 0;
    }
    .rankpt-bd-row {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding: 0.5rem 0.75rem;
        border-radius: 10px;
        border: 1px solid rgba(20,40,30,0.06);
        background: rgba(20,40,30,0.02);
        position: relative;
        overflow: hidden;
        transition: transform 0.15s;
    }
    .rankpt-bd-row::before {
        content: '';
        position: absolute;
        left: 0; top: 0; bottom: 0;
        width: 3px;
    }
    /* ランクバッジ (順位) */
    .rankpt-bd-rankbadge {
        font-size: 0.8rem;
        font-weight: 800;
        white-space: nowrap;
        min-width: 52px;
        text-align: center;
        padding: 0.15rem 0.3rem;
        border-radius: 6px;
    }
    .rankpt-bd-item {
        flex: 1;
        font-size: 0.85rem;
        font-weight: 700;
        color: var(--text-primary);
        min-width: 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    /* スコア値 (平均着順など) */
    .rankpt-bd-score {
        font-size: 0.8rem;
        font-weight: 700;
        font-family: 'Zen Kaku Gothic New', sans-serif;
        color: var(--text-muted);
        white-space: nowrap;
        min-width: 48px;
        text-align: right;
        letter-spacing: 0.01em;
    }
    /* 獲得pt */
    .rankpt-bd-pt {
        font-size: 0.92rem;
        font-weight: 900;
        font-family: 'Zen Kaku Gothic New', sans-serif;
        white-space: nowrap;
        min-width: 42px;
        text-align: right;
    }
    /* === Tier別カラー === */
    .rankpt-bd-row.tier-gold {
        background: linear-gradient(90deg, rgba(31,77,58,0.14) 0%, rgba(31,77,58,0.03) 100%);
        border-color: rgba(31,77,58,0.3);
    }
    .rankpt-bd-row.tier-gold::before { background: var(--accent); }
    .rankpt-bd-row.tier-gold .rankpt-bd-rankbadge {
        color: #ffffff; background: var(--accent);
    }
    .rankpt-bd-row.tier-gold .rankpt-bd-pt { color: var(--accent); }

    .rankpt-bd-row.tier-silver {
        background: linear-gradient(90deg, rgba(110,110,120,0.1) 0%, rgba(110,110,120,0.02) 100%);
        border-color: rgba(110,110,120,0.22);
    }
    .rankpt-bd-row.tier-silver::before { background: #525c56; }
    .rankpt-bd-row.tier-silver .rankpt-bd-rankbadge {
        color: #ffffff; background: #525c56;
    }
    .rankpt-bd-row.tier-silver .rankpt-bd-pt { color: #525c56; }

    .rankpt-bd-row.tier-bronze {
        background: linear-gradient(90deg, rgba(168,86,31,0.12) 0%, rgba(168,86,31,0.02) 100%);
        border-color: rgba(168,86,31,0.25);
    }
    .rankpt-bd-row.tier-bronze::before { background: #8f4718; }
    .rankpt-bd-row.tier-bronze .rankpt-bd-rankbadge {
        color: #fff; background: #8f4718;
    }
    .rankpt-bd-row.tier-bronze .rankpt-bd-pt { color: #8f4718; }

    .rankpt-bd-row.tier-plain::before { background: rgba(20,40,30,0.15); }
    .rankpt-bd-row.tier-plain .rankpt-bd-rankbadge {
        color: var(--text-muted); background: rgba(20,40,30,0.06);
    }
    .rankpt-bd-row.tier-plain .rankpt-bd-pt { color: var(--text-muted); }

    /* 合計行 */
    .rankpt-bd-total {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: 0.5rem;
        padding: 0.6rem 0.85rem;
        background: linear-gradient(135deg, rgba(31,77,58,0.14) 0%, rgba(31,77,58,0.05) 100%);
        border: 1px solid rgba(31,77,58,0.3);
        border-radius: 10px;
    }
    .rankpt-bd-total-label {
        font-size: 0.8rem;
        color: var(--text-muted);
        font-weight: 700;
    }
    .rankpt-bd-total-pt {
        font-size: 1.4rem;
        font-weight: 900;
        color: var(--accent);
        font-family: 'Zen Kaku Gothic New', sans-serif;
        line-height: 1;
    }
    .rankpt-bd-total-unit {
        font-size: 0.8rem;
        margin-left: 0.15rem;
        color: var(--accent);
    }

    /* ========== expander (ランキングPT用) の装飾 ========== */
    /* Streamlit の expander ヘッダーをカッコよく */
    div[data-testid="stExpander"] {
        border: none !important;
        margin-bottom: 0.5rem !important;
    }
    div[data-testid="stExpander"] details {
        background: linear-gradient(135deg, rgba(251,251,247,0.95) 0%, rgba(244,245,241,0.8) 100%) !important;
        border: 1px solid rgba(20,40,30,0.09) !important;
        border-radius: 12px !important;
        overflow: hidden !important;
        transition: all 0.2s !important;
    }
    div[data-testid="stExpander"] details:hover {
        border-color: rgba(31,77,58,0.35) !important;
        box-shadow: 0 4px 16px rgba(20,40,30,0.105) !important;
    }
    div[data-testid="stExpander"] details[open] {
        border-color: rgba(31,77,58,0.3) !important;
        box-shadow: 0 6px 24px rgba(20,40,30,0.122) !important;
    }
    div[data-testid="stExpander"] summary {
        padding: 0.75rem 1rem !important;
        font-family: 'Zen Kaku Gothic New', sans-serif !important;
        font-weight: 800 !important;
        font-size: 1.0rem !important;
        color: var(--text-primary) !important;
        transition: background 0.2s !important;
    }
    div[data-testid="stExpander"] summary:hover {
        background: rgba(31,77,58,0.06) !important;
        color: var(--accent) !important;
    }
    div[data-testid="stExpander"] details[open] summary {
        border-bottom: 1px solid rgba(20,40,30,0.08) !important;
        background: rgba(31,77,58,0.04) !important;
    }

    /* ティール系: 過去の着順表 */
    [class*="st-key-menu-teal-"] .stButton > button::before {
        background: linear-gradient(180deg, #1f7f78 0%, #1b6b65 100%);
    }
    [class*="st-key-menu-teal-"] .stButton > button::after {
        background: radial-gradient(circle, #237e77 0%, transparent 70%);
    }
    [class*="st-key-menu-teal-"] .stButton > button:hover {
        border-color: rgba(31,127,120,0.4) !important;
        box-shadow: 0 10px 30px rgba(31,127,120,0.25),
                    inset 0 1px 0 rgba(20,40,30,0.08) !important;
    }

    /* ========== ホームフッター ========== */
    .home-footer {
        margin-top: 2rem;
        padding: 1.2rem 0 0.5rem;
        text-align: center;
    }
    .home-footer-line {
        height: 1px;
        background: linear-gradient(90deg,
            transparent 0%,
            rgba(31,77,58,0.3) 50%,
            transparent 100%);
        margin-bottom: 0.8rem;
    }
    .home-footer-text {
        font-size: 0.7rem;
        color: var(--text-muted);
        letter-spacing: 0.18em;
        font-weight: 600;
    }

    /* ========== 席カード (入力画面) ========== */
    .seat-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.7rem;
        position: relative;
        overflow: hidden;
    }
    .seat-card.seat-a { border-left: 4px solid var(--blue); }
    .seat-card.seat-b { border-left: 4px solid var(--accent2); }
    .seat-card.seat-c { border-left: 4px solid var(--green); }

    .seat-header-row {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        margin-bottom: 0.6rem;
    }
    .seat-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 36px;
        height: 36px;
        background: var(--accent);
        color: #ffffff;
        font-weight: 900;
        font-size: 1.1rem;
        border-radius: 50%;
        box-shadow: 0 2px 6px rgba(20,40,30,0.105);
        flex-shrink: 0;
    }
    .seat-badge.a { background: var(--blue); color: white; }
    .seat-badge.b { background: var(--accent2); color: white; }
    .seat-badge.c { background: var(--green); color: white; }
    .seat-card-label {
        font-size: 0.85rem;
        color: var(--text-muted);
        font-weight: 600;
        letter-spacing: 0.05em;
    }

    /* ========== 改善: 入力ステータスバー ========== */
    .input-status-bar {
        background: linear-gradient(135deg, var(--bg-card) 0%, rgba(31,77,58,0.05) 100%);
        border: 1px solid var(--border-accent);
        border-radius: var(--radius);
        padding: 0.85rem 1.2rem;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 1rem;
        flex-wrap: wrap;
    }
    .input-status-bar .isb-main {
        color: var(--accent);
        font-weight: 800;
        font-size: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .input-status-bar .isb-sub {
        color: var(--text-muted);
        font-size: 0.82rem;
        margin-left: auto;
    }

    /* ========== 改善: 保存成功通知 (トースト風) ========== */
    .toast-success {
        background: linear-gradient(135deg, var(--green-soft) 0%, rgba(47,122,82,0.18) 100%);
        border: 1px solid var(--green);
        border-radius: var(--radius);
        padding: 1rem 1.3rem;
        margin-bottom: 1rem;
        color: var(--green);
        font-weight: 700;
        font-size: 0.95rem;
        display: flex;
        align-items: center;
        gap: 0.7rem;
        box-shadow: 0 4px 16px rgba(47,122,82,0.2);
        animation: slideDown 0.3s ease-out;
    }
    @keyframes slideDown {
        from { opacity: 0; transform: translateY(-12px); }
        to   { opacity: 1; transform: translateY(0); }
    }
    .toast-success .toast-icon {
        font-size: 1.3rem;
    }

    /* ========== 改善: 入力プレビュー ========== */
    .preview-card {
        background: linear-gradient(135deg, var(--bg-card) 0%, var(--bg-card2) 100%);
        border: 1px dashed var(--border-accent);
        border-radius: var(--radius);
        padding: 1rem 1.2rem;
        margin: 0.8rem 0;
    }
    .preview-card .preview-title {
        font-size: 0.75rem;
        color: var(--accent);
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        margin-bottom: 0.6rem;
    }
    .preview-row {
        display: flex;
        align-items: center;
        gap: 0.8rem;
        padding: 0.4rem 0;
        border-bottom: 1px dashed var(--border);
    }
    .preview-row:last-child { border-bottom: none; }
    .preview-rank {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-weight: 900;
        font-size: 1.1rem;
        flex-shrink: 0;
    }
    .preview-rank.r1 { background: linear-gradient(135deg, #ffd700 0%, #f0c040 100%); color: #0f1117; }
    .preview-rank.r2 { background: linear-gradient(135deg, #c0c0c0 0%, #a0a0a0 100%); color: #0f1117; }
    .preview-rank.r3 { background: linear-gradient(135deg, #cd7f32 0%, #a06228 100%); color: #fff; }
    .preview-name { font-weight: 700; color: var(--text-primary); }
    .preview-seat {
        font-size: 0.7rem;
        color: var(--text-muted);
        font-weight: 600;
        letter-spacing: 0.05em;
        background: rgba(20,40,30,0.04);
        padding: 1px 6px;
        border-radius: 3px;
    }

    /* ========== 改善: ホームメニューカード ========== */
    .menu-grid-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1rem 1.2rem;
        transition: all 0.18s ease;
        cursor: pointer;
        display: flex;
        align-items: center;
        gap: 0.8rem;
    }
    .menu-grid-card:hover {
        border-color: var(--accent);
        background: var(--accent-soft);
        transform: translateY(-2px);
    }

    /* ========== セクションタイトル ========== */
    .section-title {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 1.05rem;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 0.8rem;
        margin-top: 0.5rem;
        font-family: 'Zen Kaku Gothic New', sans-serif;
    }
    .section-title .section-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        background: var(--accent-soft);
        border-radius: 8px;
        color: var(--accent);
        font-size: 1rem;
    }

    /* ========== モバイル対応 ========== */
    @media (max-width: 640px) {
        .main .block-container { padding: 0.8rem 1rem 5rem; }
        .hero-header { padding: 1.6rem 1rem 1.4rem; }
        .hero-title { font-size: 1.8rem; }
        .hero-logo { width: 76px; height: 76px; }
        [class*="st-key-menu-"] .stButton > button {
            min-height: 54px !important;
            padding: 0.8rem 0.8rem 0.8rem 1.2rem !important;
        }
        [class*="st-key-menu-"] .stButton > button p {
            font-size: 0.88rem !important;
        }
        h1 { font-size: 1.4rem !important; }
        [data-testid="stMetricValue"] { font-size: 1.2rem !important; }
        .stats-table td { font-size: 14px; padding: 8px; }
        .stats-table th { font-size: 10px; padding: 6px; }
        .seat-badge { width: 32px; height: 32px; font-size: 1rem; }
        .quick-stat-item .qs-value { font-size: 1.2rem; }
    }

    /* ========== data_editor ========== */
    [data-testid="stDataEditor"] {
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
    }

    /* ========== ナンバー入力 ========== */
    .stNumberInput button {
        background: var(--bg-card2) !important;
        border: 1px solid var(--border) !important;
        color: var(--text-primary) !important;
    }

    /* ========== 紙の着順表 (過去の着順表ページ) ========== */
    .paper-wrap {
        background: #f8f6f0;
        border-radius: 8px;
        padding: 0.3rem;
        overflow-x: auto;
        margin: 0 0 0.9rem;
        box-shadow: 0 3px 12px rgba(20,40,30,0.105);
    }
    .paper-table {
        border-collapse: collapse;
        width: 100%;
        table-layout: fixed;   /* 列の幅を名前の長さに左右されずにそろえる (入力アプリと同じ) */
        max-width: 460px;
        font-family: 'Zen Kaku Gothic New', sans-serif;
        background: #fffdf7;
    }
    .paper-table th, .paper-table td {
        border: 1px solid #c2bba5;
        text-align: center;
        color: #1a1a1a !important;
        padding: 1px 4px;
        font-size: 0.85rem;
        line-height: 1.5;
    }
    .paper-table thead th {
        background: #e8e2d0;
        font-weight: 800;
        font-size: 0.74rem;
        color: #333 !important;
        padding: 2px 4px;
    }
    .paper-table .col-no {
        background: #ede8da; font-weight: 700; width: 40px;
        color: #4a4a4a !important; font-size: 0.7rem; line-height: 1.2; padding: 1px 2px;
    }
    /* 回の番号の下の時刻 (記録した時刻。入力アプリと同じ) */
    .paper-table .no-time {
        display: block; font-family: "SF Mono", "Menlo", "Roboto Mono", "Consolas", monospace;
        font-size: 0.6rem; font-weight: 500; color: #56605a !important; letter-spacing: -0.02em;
    }
    .paper-table .seat-head-A { background: #d4e4f7; width: auto; }
    .paper-table .seat-head-B { background: #f7e0cc; width: auto; }
    .paper-table .seat-head-C { background: #d4f0e0; width: auto; }
    .paper-table .name-row td {
        font-weight: 800; font-size: 0.82rem; background: #fbf8ee;
        border-top: 2px solid #8a8268; padding: 3px 4px; line-height: 1.2;
    }
    .paper-table .name-type {
        font-size: 0.62rem; color: #4f3f14 !important; margin-left: 3px; white-space: nowrap;
        background: #efe8d2; padding: 0 3px; border-radius: 3px;
    }
    .paper-table .rank1 { color: #c0392b !important; font-weight: 900; }
    .paper-table .rank-cell { font-weight: 700; font-size: 0.92rem; }
    .paper-table .gamecount-row td {
        background: #f0ebd8; font-weight: 700; font-size: 0.74rem;
        color: #555 !important; padding: 3px 4px;
    }
    .paper-table .empty-cell { color: #ccc !important; }
    /* 着順表の段組み: 20回ずつの列を、スマホでは縦1本 (2つ目からの見出しは隠す)、幅のある画面では横に並べる */
        @media (max-width: 699px) {
        .paper-block + .paper-block thead { display: none; }
    }
    .paper-wrap .paper-table { margin: 0 !important; }
    /* 名前は途中で折り返さない (「（」の前だけ折り返せる。入力アプリと同じ) */
    .paper-table .name-row td, .paper-table .name-txt { word-break: keep-all; overflow-wrap: anywhere; }
    @media (min-width: 700px) {
        /* 列の下をそろえる: 同じ段の列は同じ高さにし、短い列の下は紙の色で埋める (入力アプリと同じ) */
        .paper-cols { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); align-items: stretch; gap: 12px; margin-bottom: 10px; max-width: 1200px; }
        .paper-block { background: #fffdf7; border: 1px solid #c2bba5; }
        .paper-block > .paper-table { border-style: hidden; }
        .paper-cols .paper-table { max-width: none; }
        .paper-wrap .paper-foot { max-width: 560px; }
    }
    .paper-title {
        font-weight: 900; font-size: 0.92rem; color: #2a2a2a !important;
        padding: 0.25rem 0.6rem; background: #e8e2d0;
        border-radius: 6px 6px 0 0; border: 1px solid #c2bba5;
        border-bottom: none; display: inline-block; margin-top: 0.6rem;
    }

    /* ========== セクション区切り ========== */
    .section-divider {
        border: none;
        border-top: 1px dashed var(--border);
        margin: 0.8rem 0;
    }

    /* ==================================================
       最優先オーバーライド (Streamlit の後入れスタイルに勝つ)
       選択済みの値・入力文字が背景と同化する問題の最終対策
       ================================================== */
    html body div[data-testid="stSelectbox"] div,
    html body div[data-testid="stSelectbox"] span,
    html body div[data-testid="stSelectbox"] input,
    html body div[data-testid="stMultiSelect"] div,
    html body div[data-testid="stMultiSelect"] span,
    html body div[data-testid="stMultiSelect"] input,
    html body .stSelectbox div[data-baseweb="select"] div,
    html body .stSelectbox div[data-baseweb="select"] span,
    html body .stSelectbox div[data-baseweb="select"] input,
    html body div[data-baseweb="select"] div,
    html body div[data-baseweb="select"] span,
    html body div[data-baseweb="select"] input {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        opacity: 1 !important;
    }
    /* 選択済み値をさらに強調 */
    html body div[data-baseweb="select"] > div > div,
    html body div[data-testid="stSelectbox"] > div > div > div {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        font-weight: 700 !important;
        opacity: 1 !important;
    }
    /* テキスト/数値/日付入力 */
    html body div[data-testid="stTextInput"] input,
    html body div[data-testid="stNumberInput"] input,
    html body div[data-testid="stDateInput"] input,
    html body div[data-testid="stTextArea"] textarea,
    html body .stTextInput input,
    html body .stNumberInput input,
    html body .stDateInput input,
    html body .stTextArea textarea {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        opacity: 1 !important;
    }
    /* ドロップダウン候補 (body直下にポータル描画される) */
    html body div[data-baseweb="popover"] li,
    html body div[data-baseweb="popover"] li div,
    html body div[data-baseweb="popover"] li span,
    html body div[data-baseweb="popover"] [role="option"],
    html body div[data-baseweb="popover"] [role="option"] div,
    html body ul[role="listbox"] li,
    html body ul[role="listbox"] li div,
    html body ul[role="listbox"] li span {
        color: var(--text-primary) !important;
        -webkit-text-fill-color: var(--text-primary) !important;
        opacity: 1 !important;
    }
    /* disabled 状態でも読めるように */
    html body div[data-baseweb="select"] [aria-disabled="true"],
    html body input:disabled,
    html body textarea:disabled {
        color: #525c56 !important;
        -webkit-text-fill-color: #525c56 !important;
        opacity: 1 !important;
    }

    /* ========== UI改善 (2026-11): スマホでの見やすさ ========== */
    /* Streamlit 1.5x では .main .block-container が効かないので、こちらで余白を指定 */
    [data-testid="stMainBlockContainer"] {
        padding-top: 1.2rem !important;
        padding-bottom: 4rem !important;
    }

    /* --- 上部ナビ --- */
    .st-key-topnav { margin-bottom: 0.4rem; }
    .st-key-topnav [data-testid="stHorizontalBlock"] { gap: 0.35rem !important; }
    .st-key-topnav .stButton > button,
    .nav-current {
        min-height: 40px !important;
        padding: 0.35rem 0.5rem !important;
        white-space: nowrap !important;
        font-size: 0.82rem !important;
        border-radius: 10px !important;
    }
    .st-key-topnav .stButton > button p { font-size: 0.82rem !important; white-space: nowrap !important; }
    .nav-current {
        display: flex; align-items: center; justify-content: center;
        box-sizing: border-box;
        background: var(--accent-soft);
        border: 1px solid var(--accent);
        color: var(--accent);
        font-weight: 800;
    }

    /* --- ホームのメニュー --- */
    .st-key-home_menu [data-testid="stHorizontalBlock"] { gap: 0.6rem !important; }
    .st-key-home_menu { gap: 0.6rem !important; }

    /* --- 展開できる枠 (ランキングの一覧など) の間隔を詰める --- */
    div[data-testid="stExpander"] { margin-bottom: 0 !important; }

    /* --- タッチ操作の端末: 押した後もボタンが光ったままになる (hover が残る) のを防ぐ --- */
    @media (hover: none) {
        .stButton > button[kind="secondary"]:hover {
            border-color: var(--border) !important;
            background: var(--bg-card2) !important;
            color: var(--text-primary) !important;
        }
        [class*="st-key-menu-"] .stButton > button:hover {
            transform: none !important;
            background: linear-gradient(135deg, rgba(251,251,247,0.95) 0%, rgba(244,245,241,0.85) 100%) !important;
            box-shadow: 0 2px 8px rgba(20,40,30,0.07), inset 0 1px 0 rgba(20,40,30,0.04) !important;
        }
        div[data-testid="stExpander"] summary:hover {
            background: transparent !important;
            color: var(--text-primary) !important;
        }
    }

    @media (max-width: 640px) {
        [data-testid="stMainBlockContainer"] {
            padding-top: 0.8rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
        }
        /* 縦の間隔を少し詰める (標準 1rem) */
        [data-testid="stVerticalBlock"] { gap: 0.65rem !important; }

        /* 上部ナビ: 縦に積まず横1列。はみ出す分は指で横スクロール */
        .st-key-topnav [data-testid="stHorizontalBlock"] {
            flex-wrap: nowrap !important;
            overflow-x: auto !important;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
            padding-bottom: 2px;
        }
        .st-key-topnav [data-testid="stHorizontalBlock"]::-webkit-scrollbar { display: none; }
        .st-key-topnav [data-testid="stColumn"] {
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: 0 !important;
        }

        /* ホームのメニュー: スマホでも2列 */
        .st-key-home_menu [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
        .st-key-home_menu [data-testid="stColumn"] {
            flex: 1 1 0 !important;
            width: auto !important;
            min-width: 0 !important;
        }
        [class*="st-key-menu-"] .stButton > button {
            min-height: 58px !important;
            padding: 0.6rem 0.5rem 0.6rem 0.9rem !important;
        }
        [class*="st-key-menu-"] .stButton > button p {
            font-size: 0.84rem !important;
            line-height: 1.3 !important;
        }

        /* 表: 1文字ずつ改行されて読めなくなるのを防ぐ。入りきらない表は横スクロール */
        .stats-table {
            display: block;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
        }
        .stats-table th, .stats-table td {
            word-break: keep-all;
            overflow-wrap: normal;
        }
        .stats-table th { padding: 6px 8px; }
        .stats-table td { padding: 8px 8px; }
        /* はみ出さない表 (show_table): 文字と余白をさらに詰める */
        .fit-table { font-size: 0.76rem; }
        .fit-table th { font-size: 0.66rem; padding: 5px 3px; }
        .fit-table td { padding: 5px 4px; }
        .fit-table .fit-sub { font-size: 0.64rem; }

        div[data-testid="stExpander"] summary { padding: 0.6rem 0.85rem !important; }

        /* 数字のカード (st.metric) を横に並べた列: 1列ずつ縦に積まず2列にする */
        [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]) {
            flex-wrap: wrap !important;
            gap: 0.5rem !important;
        }
        [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] [data-testid="stMetric"]) > [data-testid="stColumn"] {
            flex: 1 1 calc(50% - 0.5rem) !important;
            width: calc(50% - 0.5rem) !important;
            min-width: calc(50% - 0.5rem) !important;
        }
    }

    /* ========== デザイン統一 (2026-11-20): 入力アプリと同じ「平らなキー」 ==========
       明るい灰緑の背景・牌の白のキー・卓の緑のアクセント (2026-12-03〜)。
       config.toml もライトにしたが、念のため部品の色はここで固定する。 */
    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: var(--bg-base) !important;
    }
    .stApp, .stApp p, .stApp li, [data-testid="stMarkdownContainer"] { color: var(--text-primary); }
    /* ボタン: 平らなキー (help 付きボタンにも当たるよう子孫セレクタで) */
    .stButton button {
        background: var(--bg-card2) !important;
        color: var(--text-primary) !important;
        border: 1px solid transparent !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 0 rgba(20,40,30,0.06) !important;
        transition: background 0.1s !important;
        transform: none !important;
    }
    .stButton button * { color: inherit !important; }
    .stButton button:hover { background: #ffffff !important; border-color: var(--border-strong) !important; color: var(--text-primary) !important; }
    .stButton button[kind="primary"] {
        background: #1f4d3a !important; color: #ffffff !important; border-color: #1f4d3a !important;
        box-shadow: none !important;
    }
    .stButton button[kind="primary"]:hover { background: #173b2c !important; color: #ffffff !important; }
    .stButton button:disabled {
        background: #d3d9d3 !important; color: #47514b !important; border: 1px dashed #9aa59d !important;
    }
    @media (hover: none) {
        .stButton button:hover { background: var(--bg-card2) !important; border-color: transparent !important; }
        .stButton button[kind="primary"]:hover { background: #1f4d3a !important; }
    }
    /* タブ: 平らなピル */
    .stTabs [data-baseweb="tab-list"] { gap: 6px !important; border-bottom: none !important; }
    .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }
    .stTabs [role="tab"] {
        background: var(--bg-card2) !important; border: 1px solid var(--border-strong) !important;
        border-radius: 999px !important; box-shadow: none !important; transition: none !important;
    }
    .stTabs [role="tab"], .stTabs [role="tab"] * { color: var(--text-primary) !important; }
    .stTabs [role="tab"][aria-selected="true"] { background: #1f4d3a !important; border-color: #1f4d3a !important; }
    .stTabs [role="tab"][aria-selected="true"], .stTabs [role="tab"][aria-selected="true"] * { color: #ffffff !important; }
    /* 入力欄・セレクト */
    div[data-baseweb="select"] > div, div[data-baseweb="input"], div[data-baseweb="base-input"],
    div[data-baseweb="input"] > div, div[data-baseweb="textarea"], textarea,
    .stSelectbox > div > div, .stTextInput > div > div > input, .stNumberInput > div > div > input,
    .stDateInput > div > div > input, .stTextArea > div > div > textarea {
        background-color: var(--bg-card2) !important;
        border-color: var(--border-strong) !important;
        color: var(--text-primary) !important;
    }
    html body div[data-baseweb="select"] *, html body .stTextInput input, html body .stNumberInput input,
    html body .stDateInput input, html body .stTextArea textarea, html body [data-baseweb="select"] input {
        color: var(--text-primary) !important; -webkit-text-fill-color: var(--text-primary) !important;
    }
    html body input::placeholder, html body textarea::placeholder {
        color: #5f6862 !important; -webkit-text-fill-color: #5f6862 !important; opacity: 1 !important;
    }
    html body input:disabled, html body textarea:disabled, html body div[data-baseweb="select"] [aria-disabled="true"] {
        color: #525c56 !important; -webkit-text-fill-color: #525c56 !important;
    }
    button[data-testid^="stNumberInputStep"] { background: var(--bg-card) !important; color: var(--text-primary) !important; }
    button[data-testid^="stNumberInputStep"] svg { color: inherit !important; fill: currentColor !important; }
    /* プルダウンの候補一覧・カレンダー */
    html body div[data-baseweb="popover"], html body div[data-baseweb="popover"] > div,
    html body div[data-baseweb="menu"], html body ul[role="listbox"] {
        background-color: #fdfdfa !important; border-color: var(--border-strong) !important;
    }
    html body div[data-baseweb="popover"] li, html body div[data-baseweb="popover"] li *,
    html body div[data-baseweb="popover"] [role="option"], html body div[data-baseweb="popover"] [role="option"] *,
    html body ul[role="listbox"] li, html body ul[role="listbox"] li * {
        color: var(--text-primary) !important; -webkit-text-fill-color: var(--text-primary) !important;
    }
    html body ul[role="listbox"] li:hover, html body ul[role="listbox"] li[aria-selected="true"],
    html body [data-baseweb="menu"] li:hover, html body [data-baseweb="menu"] li[aria-selected="true"] {
        background-color: #dfeae2 !important;
    }
    [data-baseweb="calendar"], [data-baseweb="calendar"] > div { background: #fdfdfa !important; }
    [data-baseweb="calendar"] * { color: var(--text-primary) !important; }
    /* ラベル・補足文字 */
    [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * { color: var(--text-muted) !important; opacity: 1 !important; }
    .stCaption, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: var(--text-muted) !important; opacity: 1 !important; }
    /* お知らせ枠: 淡い色の背景 × 濃い文字 */
    [data-testid="stAlertContainer"] { opacity: 1 !important; border: 1px solid var(--border) !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"])    { background: #e4ebf2 !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { background: #e3eee5 !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { background: #f5ead2 !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"])   { background: #f5e0dd !important; }
    [data-testid="stAlertContentInfo"], [data-testid="stAlertContentInfo"] * { color: #1f3a55 !important; }
    [data-testid="stAlertContentSuccess"], [data-testid="stAlertContentSuccess"] * { color: #1c4a31 !important; }
    [data-testid="stAlertContentWarning"], [data-testid="stAlertContentWarning"] * { color: #573f0c !important; }
    [data-testid="stAlertContentError"], [data-testid="stAlertContentError"] * { color: #74221c !important; }
    /* 折りたたみ */
    [data-testid="stExpander"] details { background: var(--bg-card) !important; border: 1px solid var(--border) !important; border-radius: 12px !important; }
    [data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color: var(--text-primary) !important; fill: var(--text-primary) !important; }
    /* 数値カード (st.metric) */
    [data-testid="stMetric"] { background: var(--bg-card2); border-radius: 12px; }
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] * { color: var(--text-primary) !important; }
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * { color: var(--text-muted) !important; }
    /* 備考の選択 (st.pills): 平らなキー。選んだものは卓の緑 */
    button[data-testid="stBaseButton-pills"] {
        background: var(--bg-card2) !important; color: var(--text-primary) !important;
        border: 1px solid var(--border-strong) !important; border-radius: 999px !important;
    }
    button[data-testid="stBaseButton-pills"] * { color: var(--text-primary) !important; }
    button[data-testid="stBaseButton-pillsActive"] {
        background: #2f6b52 !important; border: 2px solid #8fbfa6 !important; color: #ffffff !important;
        border-radius: 999px !important; font-weight: 800 !important;
    }
    button[data-testid="stBaseButton-pillsActive"] * { color: #ffffff !important; }
    /* 備考による値引きの印 (着順表のトップのマス) */
    .paper-table .memo-tag {
        display: block; font-size: 0.55rem; font-weight: 800; line-height: 1.2; color: #ffffff !important;
        background: #9a2f2f; border-radius: 3px; padding: 0 2px; margin: 1px auto 0; width: fit-content;
    }
    /* 上部ナビの「いまのページ」 */
    .nav-current { background: #1f4d3a !important; border-color: #1f4d3a !important; color: #ffffff !important; }
    .nav-current * { color: #ffffff !important; }

    /* ========== ホーム (2026-12-03〜): 卓の緑の帯 + 用途ごとのグループ ========== */
    .home-band {
        display: flex; align-items: center; gap: 14px; background: #1f4d3a; color: #ffffff;
        border-radius: 14px; padding: 16px 18px; margin: 0 0 0.4rem;
    }
    .home-band-logo { width: 52px; height: 52px; border-radius: 50%; object-fit: cover; background: #fff;
                      border: 2px solid #ffffff; flex: none; }
    .home-band b { display: block; font-family: 'Zen Kaku Gothic New', sans-serif; font-size: 1.35rem;
                   font-weight: 900; line-height: 1.25; color: #ffffff; }
    .home-band small { display: block; font-size: 0.8rem; color: #d3e3da; margin-top: 2px; }
    .home-group { font-size: 0.86rem; font-weight: 700; color: var(--text-muted); margin: 0.8rem 0 0; line-height: 1.4; }
    /* 個人成績: 牌のように下に緑の背が見える、大きなキー */
    .st-key-hm_main .stButton > button {
        min-height: 76px !important; justify-content: flex-start !important; text-align: left !important;
        background: #fbfbf7 !important; border: 1px solid #c3cbc4 !important; border-radius: 12px !important;
        box-shadow: 0 5px 0 #2f6b52 !important; padding: 0.7rem 1rem 0.7rem 6.4rem !important;
        position: relative !important; transform: none !important; margin-bottom: 5px;
    }
    .st-key-hm_main .stButton > button:active { box-shadow: 0 1px 0 #2f6b52 !important; transform: translateY(4px) !important; }
    .st-key-hm_main .stButton > button::before {   /* 1・3・2 の牌 */
        content: ""; position: absolute; left: 14px; top: 50%; transform: translateY(-50%);
        width: 78px; height: 40px;
        background:
            url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 78 40'%3E%3Cg font-family='sans-serif' font-weight='900' font-size='17' text-anchor='middle'%3E%3Crect x='0.5' y='0.5' width='23' height='33' rx='4' fill='%23fbfbf7' stroke='%23c3cbc4'/%3E%3Crect x='0.5' y='33' width='23' height='5' rx='2' fill='%232f6b52'/%3E%3Ctext x='12' y='23' fill='%23b3261e'%3E1%3C/text%3E%3Crect x='27.5' y='0.5' width='23' height='33' rx='4' fill='%23fbfbf7' stroke='%23c3cbc4'/%3E%3Crect x='27.5' y='33' width='23' height='5' rx='2' fill='%232f6b52'/%3E%3Ctext x='39' y='23' fill='%231d2320'%3E3%3C/text%3E%3Crect x='54.5' y='0.5' width='23' height='33' rx='4' fill='%23fbfbf7' stroke='%23c3cbc4'/%3E%3Crect x='54.5' y='33' width='23' height='5' rx='2' fill='%232f6b52'/%3E%3Ctext x='66' y='23' fill='%2323507a'%3E2%3C/text%3E%3C/g%3E%3C/svg%3E") no-repeat center / contain;
    }
    .st-key-hm_main .stButton > button p { font-size: 1.1rem !important; font-weight: 900 !important; text-align: left !important; }
    .st-key-hm_main .stButton > button p::after {
        content: "名前を選ぶと、着順・収支・レートが見られます"; display: block;
        font-size: 0.76rem; font-weight: 400; color: var(--text-muted); margin-top: 2px; line-height: 1.4;
    }
    /* ほかのページ: 1枚の白い一覧 (行の間は線) */
    [class*="st-key-hm_list_"] {
        gap: 0 !important; background: #fbfbf7; border: 1px solid #cfd5cf; border-radius: 12px; overflow: hidden;
    }
    [class*="st-key-hm_list_"] .stButton > button {
        min-height: 50px !important; justify-content: space-between !important; text-align: left !important;
        background: transparent !important; border: none !important; border-radius: 0 !important;
        border-bottom: 1px solid #dde2dd !important; box-shadow: none !important; transform: none !important;
        padding: 0 1rem !important;
    }
    [class*="st-key-hm_list_"] [data-testid="stElementContainer"]:last-child .stButton > button { border-bottom: none !important; }
    [class*="st-key-hm_list_"] .stButton > button:hover, [class*="st-key-hm_list_"] .stButton > button:active {
        background: #eef1ec !important; color: var(--text-primary) !important;
    }
    [class*="st-key-hm_list_"] .stButton > button > div { width: 100%; justify-content: flex-start !important; }
    [class*="st-key-hm_list_"] .stButton > button > div > span,
    [class*="st-key-hm_list_"] .stButton > button [data-testid="stMarkdownContainer"] { flex: 1 1 auto; width: 100%; }
    .st-key-hm_main .stButton > button > div { justify-content: flex-start !important; }
    [class*="st-key-hm_list_"] .stButton > button p {
        font-size: 0.98rem !important; font-weight: 700 !important; color: var(--text-primary) !important;
        display: flex; justify-content: space-between; width: 100%;
    }
    [class*="st-key-hm_list_"] .stButton > button p::after { content: "›"; color: #7d8780; font-size: 1.2rem; line-height: 1; }

    /* ========== 着順の牌 (rank_tile) ========== */
    .rk {
        display: inline-flex; align-items: center; justify-content: center; width: 1.6em; height: 2.1em;
        border-radius: 4px; background: #fbfbf7; border: 1px solid #c3cbc4; box-shadow: 0 3px 0 #2f6b52;
        font-weight: 900; line-height: 1; font-variant-numeric: tabular-nums; margin-bottom: 3px; vertical-align: middle;
    }
    .rk.sm { font-size: 0.76rem; box-shadow: 0 2px 0 #2f6b52; margin-bottom: 2px; }
    .rk1 { color: #b3261e !important; } .rk2 { color: #23507a !important; } .rk3 { color: #1d2320 !important; }
    .rk-caption { font-size: 0.8rem; color: var(--text-muted); margin: 0.4rem 0 0.25rem; }
    .rk-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 0.7rem; font-size: 1rem; }
    /* フォームの送信ボタン (st.form_submit_button) も同じ平らなキーに */
    [data-testid="stFormSubmitButton"] button, button[data-testid^="stBaseButton-secondaryFormSubmit"] {
        background: var(--bg-card2) !important; color: var(--text-primary) !important;
        border: 1px solid var(--border-strong) !important; border-radius: 12px !important;
    }
    [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"], button[data-testid^="stBaseButton-primary"] {
        background: #1f4d3a !important; color: #ffffff !important; border-color: #1f4d3a !important;
    }
    [data-testid="stFormSubmitButton"] button *, button[data-testid^="stBaseButton-primary"] * { color: inherit !important; }
    /* st.metric の増減 (Streamlit 既定の緑・赤は明るい背景で薄いので濃く) */
    [data-testid="stMetricDelta"], [data-testid="stMetricDelta"] * { color: #1b5e33 !important; }
    [data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]),
    [data-testid="stMetricDelta"]:has([data-testid="stMetricDeltaIcon-Down"]) * { color: #8a2626 !important; }
    </style>
"""
st.markdown(hide_style, unsafe_allow_html=True)

# ==========================================
# 2. データ管理関数 (元のまま)
# ==========================================
SHEET_SCORE = "score"
SHEET_MEMBER = "members"
SHEET_LOG = "logs"
# 消した回の控え。消す直前にその行を丸ごと写す (入力アプリの「消した回を元に戻す」で使う。2026-12-08〜)
SHEET_DELETED = "deleted_scores"
SHEET_PROFIT = "daily_profits"
SHEET_PENDING = "pending_buffer"  # 仮保存データ用の専用シート
SHEET_RATING = "ratings"  # レーティング/段位データ
SHEET_CLOSE = "day_closings"  # 1日締めの記録 (入力アプリが書く。メインアプリは論理日付を決めるのに読むだけ)
SHEET_PLAYER_PROFIT = "player_profits"  # 個人別・月別の収支pt

# 個人収支シートの列
PLAYER_PROFIT_COLS = ["名前", "年月", "収支pt", "備考"]

# pending_buffer シートに必要な列
PENDING_COLS = [
    "EntryId",         # 一意ID (ISO日時+ランダム)
    "Type",            # add / update / delete
    "TargetGameNo",    # update/delete時の対象GameNo (addは仮の負の数)
    "Timestamp",       # 追加日時
    "Detail",          # 編集/削除の差分テキスト
    "Info",            # 削除時の情報
    # 以下、addとupdateで使うペイロード列 (EXPECTED_COLSと同じ)
    "GameNo", "TableNo", "SetNo", "日時", "備考",
    "Aさん", "Aタイプ", "A着順",
    "Bさん", "Bタイプ", "B着順",
    "Cさん", "Cタイプ", "C着順",
    "LogDetail",       # add時のログ用詳細
]

EXPECTED_COLS = [
    "GameNo", "TableNo", "SetNo", "日時", "備考",
    "Aさん", "Aタイプ", "A着順",
    "Bさん", "Bタイプ", "B着順",
    "Cさん", "Cタイプ", "C着順"
]
DELETED_COLS = ["削除日時", "削除の詳細"] + EXPECTED_COLS   # deleted_scores の列 (入力アプリと同じ)

def get_conn():
    return st.connection("gsheets", type=GSheetsConnection)

# --- 表示用の読み込み (高速版) ---
# st.connection の read は 1シートごとに「スプレッドシートを開く → シートを探す → 読む」で3回通信する。
# 表示用によく使うシートは gspread で1回の通信 (values_batch_get) にまとめて読み、60秒間アプリ全体で使い回す。
# 値の変換は st.connection (gspread_dataframe.get_as_dataframe) と同じにしてあるので、型は今までどおり。
# サービスアカウント以外の設定や通信エラーのときは、今までの conn.read に自動で戻る。
# 書き込みと保存直前の読み込み (fetch_data_fresh) は今までどおり st.connection を使う。
_BATCH_SHEETS = [SHEET_SCORE, SHEET_MEMBER, SHEET_PENDING, SHEET_PLAYER_PROFIT, SHEET_PROFIT, SHEET_CLOSE]
_READ_TTL = 60


class SheetMissing(Exception):
    """シートが存在しない"""


@st.cache_resource(show_spinner=False)
def _read_store():
    """読み込み結果の置き場 (全セッション共通)"""
    import threading
    return {"lock": threading.Lock(), "ver": 0, "time": 0.0, "data": None,
            "titles": None, "score": None, "disabled": False}


@st.cache_resource(show_spinner=False)
def _get_spreadsheet():
    """gspread でスプレッドシートを開く (アプリ全体で使い回す)。設定は [connections.gsheets]"""
    import gspread
    info = dict(st.secrets["connections"]["gsheets"])
    target = info.pop("spreadsheet", None)
    folder_id = info.pop("worksheet", None)
    if info.get("type") != "service_account":
        raise RuntimeError("not service_account")
    client = gspread.service_account_from_dict(info)
    if str(target).startswith("http"):
        return client.open_by_url(target)
    return client.open(target, folder_id=folder_id) if folder_id else client.open(target)


def _values_to_df(values, n_rows, n_cols):
    """
    シートの値 (2次元リスト) を DataFrame に。gspread_dataframe.get_as_dataframe と同じ変換。
    シートの行数・列数 (グリッドの大きさ) まで空欄で埋めるのも同じにしてある (空行があると数値列が float になる等、型が変わるため)。
    """
    from gspread.utils import fill_gaps
    from pandas.io.parsers import TextParser
    rect = fill_gaps(values, rows=n_rows, cols=n_cols)
    if not rect:
        return pd.DataFrame()
    width = max(len(r) for r in rect)
    rect = [list(r) + [""] * (width - len(r)) for r in rect]
    try:
        df = TextParser(rect).read()
    except pd.errors.EmptyDataError:
        return pd.DataFrame()  # 完全に空のシート
    df = df.dropna(how="all", axis=0)
    unnamed = [c for c in df.columns
               if re.match(r"^Unnamed:\s\d+(?:_level_\d+)?$", str(c)) and df[c].isna().all()]
    if unnamed:
        df = df.drop(columns=unnamed)
    return df


def _df_sig(df):
    """DataFrame の中身の指紋 (同じ中身なら同じ値)"""
    if df is None:
        return "none"
    if df.empty:
        return "empty:" + "|".join(map(str, df.columns))
    h = pd.util.hash_pandas_object(df.astype(str), index=False).values
    return hashlib.md5("|".join(map(str, df.columns)).encode() + h.tobytes()).hexdigest()


def _data_sig(data):
    """読み込んだ全シートの指紋"""
    return hashlib.md5("".join(f"{n}={_df_sig(data[n])};" for n in sorted(data)).encode()).hexdigest()


def _batch_fetch(store):
    """_BATCH_SHEETS を1回の通信で読む。無いシートは None"""
    ss = _get_spreadsheet()
    # シート一覧と各シートの行数・列数 (1回の通信)。入力アプリの追記で行数が変わるので毎回取る
    dims = {w.title: (w.row_count, w.col_count) for w in ss.worksheets()}
    store["titles"] = list(dims)
    exist = [n for n in _BATCH_SHEETS if n in dims]
    out = {n: None for n in _BATCH_SHEETS}
    if exist:
        res = ss.values_batch_get(
            ["'" + n.replace("'", "''") + "'" for n in exist],
            params={"valueRenderOption": "UNFORMATTED_VALUE",
                    "dateTimeRenderOption": "FORMATTED_STRING"},
        )
        for n, vr in zip(exist, res.get("valueRanges", [])):
            out[n] = _values_to_df(vr.get("values", []), *dims[n])
    return out


def _get_batch():
    """(版番号, {シート名: DataFrame or None}) を返す。使えないときは None"""
    store = _read_store()
    if store["disabled"]:
        return None
    with store["lock"]:
        if store["data"] is None or time.time() - store["time"] > _READ_TTL:
            try:
                data = _batch_fetch(store)
            except Exception as e:
                if isinstance(e, (RuntimeError, KeyError, ImportError)):
                    store["disabled"] = True  # 設定が対応していない → 以後は従来の読み込み
                return None
            sig = _data_sig(data)
            if sig != store.get("sig"):
                store["ver"] += 1       # 中身が変わったときだけ版を上げる
                store["score"] = None
            store["data"], store["time"], store["sig"] = data, time.time(), sig
        return store["ver"], store["data"], store["sig"]


@st.cache_data(ttl=60, show_spinner=False)
def _fetch_single_cached(_conn, sheet_name):
    """従来の読み込み (1シートずつ)"""
    return _conn.read(worksheet=sheet_name, ttl=0)


def fetch_data_cached(_conn, sheet_name):
    if sheet_name in _BATCH_SHEETS:
        got = _get_batch()
        if got is not None:
            df = got[1][sheet_name]
            if df is None:
                raise SheetMissing(sheet_name)
            return df.copy()
    return _fetch_single_cached(_conn, sheet_name)


def _clear_read_cache():
    """読み込みキャッシュを捨てる (書き込み後に呼ぶ)"""
    store = _read_store()
    with store["lock"]:
        store["data"], store["score"] = None, None
    _fetch_single_cached.clear()


fetch_data_cached.clear = _clear_read_cache


def _rows(df):
    """
    df.iterrows() の速い版。1行ずつ dict を返す (row["列名"] / row.get(...) で読む)。
    iterrows は1行ごとに Series を作るので数千行で遅い。
    数値の列しかない表は、iterrows だと int が float に揃えられる (表示が "30.0" になる等) ので、
    結果を変えないよう、そのときだけ iterrows のままにする。
    """
    if df is None or len(df) == 0:
        return []
    if all(pd.api.types.is_numeric_dtype(t) or pd.api.types.is_bool_dtype(t) for t in df.dtypes):
        return (r for _, r in df.iterrows())
    return df.to_dict("records")


def _build_score_records(df, dt_first=False):
    """
    成績データ (1行=1対局) を「1行=1人の1対局」の表にする。各ランキング集計の共通処理。
    以前の「1行ずつ回して records に append → pd.DataFrame(records)」と全く同じ表 (行の順番・列の順番・型) を、まとめて計算して作る。
      列: name, rank, date, dt, game_no, player_type, seat  (dt_first=True なら dt と date の順番が逆)
      名前が空の席、着順が 1 以上の整数にならない席は含めない。
    """
    import numpy as np
    n = len(df)
    if df is None or n == 0:
        return pd.DataFrame()

    def _col(c, default):
        if c in df.columns:
            return df[c].to_numpy(dtype=object)
        return np.array([default] * n, dtype=object)

    def _rank_int(v):
        try:
            return int(float(v))
        except Exception:
            return 0

    seats = ["A", "B", "C"]
    # 対局ごとに A, B, C の順に並べる (以前のループと同じ順番)
    names = np.column_stack([_col(f"{s}さん", "") for s in seats]).ravel()
    ranks_raw = np.column_stack([_col(f"{s}着順", 0) for s in seats]).ravel()
    types = np.column_stack([_col(f"{s}タイプ", "") for s in seats]).ravel()
    ranks = np.fromiter((_rank_int(v) for v in ranks_raw), dtype=np.int64, count=len(ranks_raw))
    keep = np.fromiter((bool(x) for x in names), dtype=bool, count=len(names)) & (ranks > 0)
    if not keep.any():
        return pd.DataFrame()

    def _rep(c, default):
        if c in df.columns:
            arr = df[c].to_numpy()
        else:
            arr = np.array([default] * n, dtype=object)
        return np.repeat(arr, 3)[keep]

    date = _rep("論理日付", pd.Timestamp("1900-01-01"))
    dt = _rep("日時Obj", pd.Timestamp("1900-01-01"))
    out = {"name": names[keep], "rank": ranks[keep]}
    if dt_first:
        out["dt"], out["date"] = dt, date
    else:
        out["date"], out["dt"] = date, dt
    out["game_no"] = _rep("GameNo", 0)
    out["player_type"] = np.array([str(t) if t else "" for t in types[keep]], dtype=object)
    out["seat"] = np.tile(np.array(seats, dtype=object), n)[keep]
    # 型の決まり方も以前 (dict のリストから作る) と同じにするため、行ごとの dict 経由ではなく
    # 列ごとに作ったあと、オブジェクト列は pandas に型を推定させる
    res = pd.DataFrame(out)
    return res.infer_objects()


# --- 重い集計の結果の使い回し ---
# ランキング・レーティングなどの集計は、引数と「元データ (成績 + メンバー + 仮保存) の指紋」が同じなら
# 前回の結果をそのまま返す (全セッション共通)。データが1件でも変われば指紋が変わり、計算し直しになる。
# 対象にできるのは「成績・メンバー・仮保存だけから決まり、画面に何も描かない」関数だけ。
# (今日の日付や session_state を見る関数に付けると、古い結果が出るので付けないこと)
_MEMO_MAX = 300


@st.cache_resource(show_spinner=False)
def _memo_store():
    import threading
    from collections import OrderedDict
    return {"lock": threading.Lock(), "items": OrderedDict()}


def _data_key():
    """今の元データの指紋。成績・メンバー・仮保存 (バッファ) のどれかが変われば変わる"""
    got = _get_batch()
    if got is not None:
        base = got[2]
    else:
        base = _df_sig(load_score_data()) + _df_sig(load_member_data())
    pending = hashlib.md5(repr(load_pending_changes()).encode()).hexdigest()
    return base, pending


def _memo_by_data(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            key = (fn.__name__, args, tuple(sorted(kwargs.items())), _data_key())
            hash(key)
        except Exception:
            return fn(*args, **kwargs)
        ms = _memo_store()
        with ms["lock"]:
            hit = key in ms["items"]
            if hit:
                ms["items"].move_to_end(key)
                val = ms["items"][key]
        if not hit:
            val = fn(*args, **kwargs)
            with ms["lock"]:
                ms["items"][key] = val
                while len(ms["items"]) > _MEMO_MAX:
                    ms["items"].popitem(last=False)
        # 呼び出し側が結果を書き換えても、保存してある結果が壊れないよう複製して返す
        return copy.deepcopy(val)

    def _clear():
        ms = _memo_store()
        with ms["lock"]:
            ms["items"].clear()

    wrapper.clear = _clear
    return wrapper

def fetch_data_fresh(conn, sheet_name):
    max_retries = 3
    for i in range(max_retries):
        try:
            return conn.read(worksheet=sheet_name, ttl=0)
        except Exception:
            if i < max_retries - 1:
                time.sleep(2)
                continue
            else:
                raise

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


def load_close_times(fresh=False):
    """1日締めの日時 {論理日付: 日時}。day_closings シートがまだ無い・読めないときは空 (= 9時で切り替え)"""
    try:
        if fresh:
            df = fetch_data_fresh(get_conn(), SHEET_CLOSE)
        else:
            got = _get_batch()
            if got is not None:
                df = got[1].get(SHEET_CLOSE)
            else:
                df = fetch_data_cached(get_conn(), SHEET_CLOSE)
        return close_times_by_date(df)
    except Exception:
        return {}


def get_today_logical_date(df=None):
    """今の論理日付。9時を過ぎても、前の日の1日締めがまだなら12時までは前の日"""
    now = datetime.now(timezone(timedelta(hours=9))).replace(tzinfo=None)
    if df is None:
        df = load_score_data()
    dts = df["日時Obj"] if df is not None and "日時Obj" in df.columns else None
    return logical_date_at(now, dts, load_close_times())


def process_score_df(df, close_times=None):
    """close_times: close_times_by_date() の結果。省略すると表示用の読み込みから取る"""
    if close_times is None:
        close_times = load_close_times()
    if df.empty:
        return pd.DataFrame(columns=EXPECTED_COLS)
    df.columns = df.columns.astype(str).str.strip()
    missing_cols = [c for c in EXPECTED_COLS if c not in df.columns]
    if missing_cols:
        return None
    numeric_cols = ["GameNo", "TableNo", "SetNo", "A着順", "B着順", "C着順"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    df = df.fillna("")
    if "日時" in df.columns:
        df["日時Obj"] = parse_datetime_mixed(df["日時"])
        df["日時Obj"] = df["日時Obj"].fillna(pd.Timestamp("1900-01-01"))
        df["論理日付"] = compute_logical_dates(df["日時Obj"], close_times, df["GameNo"])
        # 同じ日時の局 (セットごとにまとめて同じ時刻で入れた分など) は GameNo (入力順) で並べる
        _keys = ["論理日付", "TableNo", "日時Obj"] + (["GameNo"] if "GameNo" in df.columns else [])
        df = df.sort_values(_keys, kind="stable")
        if not df.empty:
            df["DailyNo"] = df.groupby(["論理日付", "TableNo"]).cumcount() + 1
        else:
            df["DailyNo"] = []
    else:
        df["DailyNo"] = []
    return df

def _load_score_processed_fast():
    """高速読み込みが使えるとき、同じ読み込み結果に対する process_score_df の結果を使い回す"""
    got = _get_batch()
    if got is None:
        return None
    ver, data, _sig = got
    store = _read_store()
    memo = store["score"]
    if memo is not None and memo[0] == ver:
        return memo[1].copy()
    raw = data[SHEET_SCORE]
    if raw is None:
        return None
    processed = process_score_df(raw.copy())
    if processed is None:
        return None
    store["score"] = (ver, processed)
    return processed.copy()

def load_score_data():
    conn = get_conn()
    try:
        fast = _load_score_processed_fast()
        if fast is not None:
            return fast
        df = fetch_data_cached(conn, SHEET_SCORE)
        processed_df = process_score_df(df)
        if processed_df is None:
            fetch_data_cached.clear()
            df = fetch_data_cached(conn, SHEET_SCORE)
            processed_df = process_score_df(df)
        if processed_df is None:
            st.error("⚠️ データの読み込みエラー: スプレッドシートの列名が正しく認識できませんでした。")
            st.stop()
        return processed_df
    except Exception:
        return pd.DataFrame(columns=EXPECTED_COLS)

def load_score_data_fresh():
    conn = get_conn()
    try:
        df = fetch_data_fresh(conn, SHEET_SCORE)
    except Exception as e:
        st.error(f"データの読み込みに失敗しました: {e}")
        st.stop()
    processed_df = process_score_df(df, load_close_times(fresh=True))
    if processed_df is None:
        st.error("⚠️ 保存エラー: 最新のスプレッドシート形式が不正です。保存を中止しました。")
        st.stop()
    return processed_df

def save_score_data(df):
    conn = get_conn()
    missing_cols = [c for c in EXPECTED_COLS if c not in df.columns]
    if missing_cols:
        st.error("保存データに不備があります。処理を中止しました。")
        st.stop()
    df_to_save = df[EXPECTED_COLS]
    if "GameNo" in df_to_save.columns:
        df_to_save["GameNo"] = pd.to_numeric(df_to_save["GameNo"], errors='coerce').fillna(0)
        df_to_save = df_to_save.sort_values("GameNo")
    conn.update(worksheet=SHEET_SCORE, data=df_to_save)
    time.sleep(1)
    fetch_data_cached.clear()

def save_action_log(action, game_no, detail=""):
    conn = get_conn()
    try:
        df_log = fetch_data_fresh(conn, SHEET_LOG)
    except:
        df_log = pd.DataFrame(columns=["日時", "操作", "GameNo", "詳細"])
    jst_now = datetime.now(timezone(timedelta(hours=9), 'JST')).strftime("%Y-%m-%d %H:%M:%S")
    new_log = pd.DataFrame([{"日時": jst_now, "操作": action, "GameNo": game_no, "詳細": detail}])
    df_log = pd.concat([df_log, new_log], ignore_index=True)
    conn.update(worksheet=SHEET_LOG, data=df_log)
    fetch_data_cached.clear()

def load_log_data():
    conn = get_conn()
    try:
        df = fetch_data_cached(conn, SHEET_LOG)
    except:
        return pd.DataFrame()
    if df.empty: return pd.DataFrame(columns=["日時", "操作", "GameNo", "詳細"])
    if "日時" in df.columns:
        df = df.sort_values("日時", ascending=False)
    return df

def load_member_data():
    conn = get_conn()
    try:
        df = fetch_data_cached(conn, SHEET_MEMBER).fillna("")
        if "名前" not in df.columns: df["名前"] = []
        if "登録日" not in df.columns: df["登録日"] = []
        if "最大飜数" not in df.columns: df["最大飜数"] = 0
        if "役満回数" not in df.columns: df["役満回数"] = 0
        if "タイプ" not in df.columns: df["タイプ"] = "A客"
        if "最大飜数詳細" not in df.columns: df["最大飜数詳細"] = ""
        if "最大飜数記録日" not in df.columns: df["最大飜数記録日"] = ""
        df["最大飜数"] = pd.to_numeric(df["最大飜数"], errors='coerce').fillna(0).astype(int)
        df["役満回数"] = pd.to_numeric(df["役満回数"], errors='coerce').fillna(0).astype(int)
        return df
    except:
        return pd.DataFrame({"名前": [], "登録日": [], "最大飜数": [], "役満回数": [], "タイプ": [], "最大飜数詳細": [], "最大飜数記録日": []})

def save_member_data(df):
    conn = get_conn()
    conn.update(worksheet=SHEET_MEMBER, data=df)
    fetch_data_cached.clear()

@_memo_by_data
def get_all_member_names():
    df_mem = load_member_data()
    all_members = df_mem["名前"].tolist() if not df_mem.empty else []
    df_score = load_score_data()
    if df_score.empty:
        return sorted(list(set(all_members)))
    last_played = {}
    for row in _rows(df_score):
        dt = row["日時Obj"]
        for seat in ["A", "B", "C"]:
            name = row[f"{seat}さん"]
            if name:
                if name not in last_played or dt > last_played[name]:
                    last_played[name] = dt
    formatted_list = []
    for m in all_members:
        last_dt = last_played.get(m, pd.Timestamp("1900-01-01"))
        formatted_list.append({"name": m, "last_dt": last_dt})
    for m in last_played.keys():
        if m not in all_members:
            formatted_list.append({"name": m, "last_dt": last_played[m]})
    sorted_data = sorted(formatted_list, key=lambda x: x["last_dt"], reverse=True)
    return [x["name"] for x in sorted_data]

def load_profit_data():
    conn = get_conn()
    try:
        df = fetch_data_cached(conn, SHEET_PROFIT)
        if "Date" not in df.columns: df = pd.DataFrame(columns=["Date", "TimeSlot", "MixDiff", "RealProfit"])
    except:
        df = pd.DataFrame(columns=["Date", "TimeSlot", "MixDiff", "RealProfit"])
    return df

def save_profit_data(df):
    conn = get_conn()
    try:
        conn.update(worksheet=SHEET_PROFIT, data=df)
        time.sleep(1)
        fetch_data_cached.clear()
    except Exception as e:
        if "WorksheetNotFound" in str(e):
            st.error(f"エラー: '{SHEET_PROFIT}' シートが見つかりません。")
        else:
            st.error(f"保存エラー: {e}")
        st.stop()

# ==========================================
# 2.4.5 個人収支データ (月別 pt)
# ==========================================
def _fetch_player_profit(_conn):
    """player_profits シートを読む (60秒キャッシュ)"""
    try:
        return fetch_data_cached(_conn, SHEET_PLAYER_PROFIT)
    except Exception:
        return pd.DataFrame(columns=PLAYER_PROFIT_COLS)


_fetch_player_profit.clear = _clear_read_cache


def load_player_profits():
    """
    個人収支データを読み込む。
    Returns: DataFrame [名前, 年月, 収支pt, 備考]
      年月は "2026-01" 形式の文字列、収支pt は数値 (int)
    """
    conn = get_conn()
    df = _fetch_player_profit(conn)
    if df is None or df.empty:
        return pd.DataFrame(columns=PLAYER_PROFIT_COLS)
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()
    for c in PLAYER_PROFIT_COLS:
        if c not in df.columns:
            df[c] = "" if c != "収支pt" else 0
    df = df[PLAYER_PROFIT_COLS].fillna("")
    df["名前"] = df["名前"].astype(str).str.strip()
    df["年月"] = df["年月"].astype(str).str.strip().apply(_normalize_ym)
    df["収支pt"] = pd.to_numeric(df["収支pt"], errors="coerce").fillna(0).astype(int)
    df["備考"] = df["備考"].astype(str)
    # 名前・年月が空の行は除外
    df = df[(df["名前"] != "") & (df["年月"] != "")]
    return df.reset_index(drop=True)


def _normalize_ym(s):
    """
    年月表記のゆれを "YYYY-MM" に正規化する。
    "2026/1", "2026年1月", "202601", "2026-01" などに対応。
    解釈できなければ空文字。
    """
    if s is None:
        return ""
    t = str(s).strip()
    if not t:
        return ""
    t = t.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    import re as _re
    m = _re.match(r"^(\d{4})\D*(\d{1,2})", t)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12:
            return f"{y:04d}-{mo:02d}"
    m2 = _re.match(r"^(\d{4})(\d{2})$", t)
    if m2:
        y, mo = int(m2.group(1)), int(m2.group(2))
        if 1 <= mo <= 12:
            return f"{y:04d}-{mo:02d}"
    return ""


def get_player_profit_summary(name):
    """
    指定プレイヤーの収支サマリを返す。
    Returns: dict or None
      {"total": 通算pt, "months": 月数, "avg": 月平均, "best": (年月,pt),
       "worst": (年月,pt), "plus_months": プラス月数, "rows": DataFrame}
    """
    df = load_player_profits()
    if df.empty:
        return None
    d = df[df["名前"] == str(name).strip()].copy()
    if d.empty:
        return None
    d = d.sort_values("年月").reset_index(drop=True)
    total = int(d["収支pt"].sum())
    months = len(d)
    best_i = d["収支pt"].idxmax()
    worst_i = d["収支pt"].idxmin()
    return {
        "total": total,
        "months": months,
        "avg": total / months if months else 0,
        "best": (d.loc[best_i, "年月"], int(d.loc[best_i, "収支pt"])),
        "worst": (d.loc[worst_i, "年月"], int(d.loc[worst_i, "収支pt"])),
        "plus_months": int((d["収支pt"] > 0).sum()),
        "minus_months": int((d["収支pt"] < 0).sum()),
        "rows": d,
    }


# ==========================================
# 2.5 永続バッファ機構 (一括保存)
# ==========================================
# 仮保存データを専用シート `pending_buffer` に書き込み、ページ遷移・ブラウザ閉じても消えないようにする。
# session_state はキャッシュとして使い、シートとの同期はライフサイクル要所で行う。
#
# 各エントリ (PENDING_COLS) は以下:
#   EntryId, Type (add/update/delete), TargetGameNo, Timestamp, Detail, Info,
#   GameNo, TableNo, SetNo, 日時, 備考, Aさん,Aタイプ,A着順, Bさん,Bタイプ,B着順, Cさん,Cタイプ,C着順,
#   LogDetail

import uuid as _uuid

def _fetch_pending_cached(_conn):
    """
    pending_buffer シートを長めのキャッシュで読む (60秒)。
    書き込み時に明示的にキャッシュクリアされる。
    タイムアウト時は空DataFrameを返してアプリを止めない。
    """
    try:
        return fetch_data_cached(_conn, SHEET_PENDING)
    except Exception as e:
        # シートが無い / タイムアウト / API制限 → 空DataFrame
        return pd.DataFrame(columns=PENDING_COLS)


_fetch_pending_cached.clear = _clear_read_cache

def _save_pending_df(df):
    """pending_buffer シートを上書き保存 (シートが無ければ自動作成)"""
    conn = get_conn()
    # 列を統一
    for c in PENDING_COLS:
        if c not in df.columns:
            df[c] = ""
    df = df[PENDING_COLS]
    try:
        conn.update(worksheet=SHEET_PENDING, data=df)
        _fetch_pending_cached.clear()
    except Exception as e:
        err_msg = str(e)
        # シートが存在しない場合は自動作成を試みる
        if "WorksheetNotFound" in err_msg or "worksheet" in err_msg.lower() or "not found" in err_msg.lower():
            try:
                # ヘッダ行だけ含む空のDataFrameでシートを作成
                empty_df = pd.DataFrame(columns=PENDING_COLS)
                # create メソッドでシートを新規作成
                try:
                    conn.create(worksheet=SHEET_PENDING, data=empty_df)
                except Exception:
                    # create が使えない場合は update が新規シートを作るかもしれない (gsheets版による)
                    pass
                # 作成後、再度書き込み
                time.sleep(1)
                conn.update(worksheet=SHEET_PENDING, data=df)
                _fetch_pending_cached.clear()
                st.success(f"✅ 仮保存用シート `{SHEET_PENDING}` を自動作成しました")
                return
            except Exception as e2:
                st.error(f"仮保存シートの自動作成に失敗しました: {e2}")
                st.info(
                    f"💡 手動でスプレッドシートに `{SHEET_PENDING}` という名前のシートを追加してください。\n"
                    f"1行目(A1セル)に次のヘッダーをタブ区切りで貼り付けてください:\n\n"
                    f"`{chr(9).join(PENDING_COLS)}`"
                )
                st.stop()
        else:
            st.error(f"仮保存シートの更新に失敗しました: {e}")
            st.stop()

def _load_pending_df():
    """pending_buffer シートから読み込み、DataFrameを返す。失敗時は空DataFrame"""
    conn = get_conn()
    df = _fetch_pending_cached(conn)
    if df is None:
        # シートが無い場合は空DataFrameを返す (作成は保存時に試行)
        return pd.DataFrame(columns=PENDING_COLS)
    if df.empty:
        return pd.DataFrame(columns=PENDING_COLS)
    # 必要な列を補完
    for c in PENDING_COLS:
        if c not in df.columns:
            df[c] = ""
    df = df.fillna("")
    # 型変換
    for nc in ["TargetGameNo", "GameNo", "TableNo", "SetNo", "A着順", "B着順", "C着順"]:
        df[nc] = pd.to_numeric(df[nc], errors='coerce').fillna(0).astype(int)
    return df

def _df_row_to_entry(row):
    """pending_buffer の1行を内部entry辞書に変換"""
    return {
        "EntryId": str(row["EntryId"]),
        "type": str(row["Type"]),
        "target_game_no": int(row["TargetGameNo"]) if str(row["TargetGameNo"]).strip() else 0,
        "timestamp": str(row["Timestamp"]),
        "detail": str(row["Detail"]),
        "info": str(row["Info"]),
        "data": {
            "GameNo": int(row["GameNo"]),
            "TableNo": int(row["TableNo"]),
            "SetNo": int(row["SetNo"]),
            "日時": str(row["日時"]),
            "備考": str(row["備考"]),
            "Aさん": str(row["Aさん"]), "Aタイプ": str(row["Aタイプ"]), "A着順": int(row["A着順"]),
            "Bさん": str(row["Bさん"]), "Bタイプ": str(row["Bタイプ"]), "B着順": int(row["B着順"]),
            "Cさん": str(row["Cさん"]), "Cタイプ": str(row["Cタイプ"]), "C着順": int(row["C着順"]),
            "_log_detail": str(row["LogDetail"]),
        },
    }

def _entry_to_df_row(entry):
    """内部entry辞書を pending_buffer の1行に変換"""
    data = entry.get("data", {})
    return {
        "EntryId": entry.get("EntryId", str(_uuid.uuid4())),
        "Type": entry["type"],
        "TargetGameNo": entry.get("target_game_no", 0),
        "Timestamp": entry.get("timestamp", datetime.now().isoformat()),
        "Detail": entry.get("detail", ""),
        "Info": entry.get("info", ""),
        "GameNo": data.get("GameNo", 0),
        "TableNo": data.get("TableNo", 0),
        "SetNo": data.get("SetNo", 0),
        "日時": data.get("日時", ""),
        "備考": data.get("備考", ""),
        "Aさん": data.get("Aさん", ""), "Aタイプ": data.get("Aタイプ", ""), "A着順": data.get("A着順", 0),
        "Bさん": data.get("Bさん", ""), "Bタイプ": data.get("Bタイプ", ""), "B着順": data.get("B着順", 0),
        "Cさん": data.get("Cさん", ""), "Cタイプ": data.get("Cタイプ", ""), "C着順": data.get("C着順", 0),
        "LogDetail": data.get("_log_detail", ""),
    }

def load_pending_changes(force_refresh=False):
    """
    pending_buffer から全エントリを読み込みリストで返す。
    session_state にキャッシュを持ち、同一リクエスト内で複数回呼ばれても1度しか読まない。

    Args:
        force_refresh: Trueにすると強制的に再読込
    """
    # セッション内キャッシュを使用
    cache_key = "_pending_changes_cache"
    if not force_refresh and cache_key in st.session_state:
        return st.session_state[cache_key]

    df = _load_pending_df()
    if df.empty:
        entries = []
    else:
        entries = [_df_row_to_entry(row) for _, row in df.iterrows()]
        entries.sort(key=lambda e: e.get("timestamp", ""))

    st.session_state[cache_key] = entries
    return entries

def _invalidate_pending_cache():
    """pending_changes キャッシュを無効化 (書き込み後に呼ぶ)"""
    if "_pending_changes_cache" in st.session_state:
        del st.session_state["_pending_changes_cache"]

def save_pending_changes(entries):
    """エントリのリストを pending_buffer シートに保存"""
    if not entries:
        # 空の場合はヘッダだけのDataFrameを書く
        df = pd.DataFrame(columns=PENDING_COLS)
    else:
        rows = [_entry_to_df_row(e) for e in entries]
        df = pd.DataFrame(rows)
    _save_pending_df(df)
    # 書いた直後は session_state のキャッシュも更新
    st.session_state["_pending_changes_cache"] = list(entries)

def has_pending_changes():
    return pending_count() > 0

def pending_count():
    return len(load_pending_changes())

def _next_temp_game_no(entries):
    """既存entriesの中で最小の(最も負の)target_game_noの次を発番"""
    existing = [e.get("target_game_no", 0) for e in entries if e.get("target_game_no", 0) < 0]
    if not existing:
        return -1
    return min(existing) - 1

def buffer_add(new_row):
    """新規行をバッファに追加 (シートに書き込み)"""
    entries = load_pending_changes()
    temp_no = _next_temp_game_no(entries)
    new_row = dict(new_row)
    new_row["GameNo"] = temp_no
    entry = {
        "EntryId": str(_uuid.uuid4()),
        "type": "add",
        "target_game_no": temp_no,
        "data": new_row,
        "timestamp": datetime.now().isoformat(),
        "detail": "",
        "info": "",
    }
    entries.append(entry)
    save_pending_changes(entries)

def buffer_update(target_game_no, new_data, detail=""):
    """既存または未保存行の更新をバッファに記録"""
    entries = load_pending_changes()
    # 同じ target_game_no に対する既存のadd/update/deleteを統合
    for i, e in enumerate(entries):
        if e.get("target_game_no") == target_game_no:
            if e["type"] == "add":
                # 未保存add: dataを書き換えて add のまま残す
                merged = dict(e["data"])
                merged.update(new_data)
                merged["GameNo"] = target_game_no
                entries[i]["data"] = merged
                entries[i]["timestamp"] = datetime.now().isoformat()
                save_pending_changes(entries)
                return
            elif e["type"] == "update":
                entries[i]["data"] = new_data
                entries[i]["detail"] = detail
                entries[i]["timestamp"] = datetime.now().isoformat()
                save_pending_changes(entries)
                return
            elif e["type"] == "delete":
                # 削除予定→更新に切替
                entries[i] = {
                    "EntryId": str(_uuid.uuid4()),
                    "type": "update",
                    "target_game_no": target_game_no,
                    "data": new_data,
                    "detail": detail,
                    "info": "",
                    "timestamp": datetime.now().isoformat(),
                }
                save_pending_changes(entries)
                return
    # 新規update
    entries.append({
        "EntryId": str(_uuid.uuid4()),
        "type": "update",
        "target_game_no": target_game_no,
        "data": new_data,
        "detail": detail,
        "info": "",
        "timestamp": datetime.now().isoformat(),
    })
    save_pending_changes(entries)

def buffer_delete(target_game_no, info=""):
    """既存または未保存行の削除をバッファに記録"""
    entries = load_pending_changes()
    for i, e in enumerate(entries):
        if e.get("target_game_no") == target_game_no:
            if e["type"] == "add":
                # 未保存add → エントリ消去
                entries.pop(i)
                save_pending_changes(entries)
                return
            elif e["type"] == "update":
                # update予定→deleteに切替
                entries[i] = {
                    "EntryId": str(_uuid.uuid4()),
                    "type": "delete",
                    "target_game_no": target_game_no,
                    "data": {},
                    "detail": "",
                    "info": info,
                    "timestamp": datetime.now().isoformat(),
                }
                save_pending_changes(entries)
                return
            elif e["type"] == "delete":
                return
    entries.append({
        "EntryId": str(_uuid.uuid4()),
        "type": "delete",
        "target_game_no": target_game_no,
        "data": {},
        "detail": "",
        "info": info,
        "timestamp": datetime.now().isoformat(),
    })
    save_pending_changes(entries)

def buffer_clear():
    """全バッファをクリア (シートも空に)"""
    save_pending_changes([])

def apply_buffer_to_df(df):
    """
    DataFrameにバッファの変更を適用し、表示用の実効DataFrameを返す。
    df: load_score_data() の結果 (派生カラム含む)
    """
    changes = load_pending_changes()
    if not changes:
        return df

    df = df.copy() if not df.empty else pd.DataFrame(columns=EXPECTED_COLS)

    # 削除を先に適用
    delete_ids = [e["target_game_no"] for e in changes if e["type"] == "delete"]
    if delete_ids and not df.empty:
        df = df[~df["GameNo"].isin(delete_ids)]

    # 更新を適用
    for e in changes:
        if e["type"] == "update":
            target = e["target_game_no"]
            if not df.empty and target in df["GameNo"].values:
                idx_pos = df[df["GameNo"] == target].index
                for col, val in e["data"].items():
                    if col in df.columns:
                        df.loc[idx_pos, col] = val

    # 新規追加を適用 (EXPECTED_COLSのみ取り出して追加)
    add_rows = []
    for e in changes:
        if e["type"] == "add":
            row = {c: e["data"].get(c, "") for c in EXPECTED_COLS}
            add_rows.append(row)
    if add_rows:
        df_add = pd.DataFrame(add_rows)
        if df.empty:
            df = df_add
        else:
            df = pd.concat([df, df_add], ignore_index=True)

    # 派生カラムを再計算
    df = process_score_df(df[EXPECTED_COLS]) if not df.empty else df
    if df is None:
        return pd.DataFrame(columns=EXPECTED_COLS)
    return df

def load_score_data_effective():
    """実効スコアデータ (スプレッドシート + バッファ) を返す"""
    base_df = load_score_data()
    return apply_buffer_to_df(base_df)

# ==========================================
# 2.6 レーティング & 段位システム
# ==========================================
# 天鳳ライクの計算式を3人麻雀向けに調整。
# 着順ポイントは 1着:+15 / 2着:-4.5 / 3着:-9.5 (合計+1.0)
# 補正: 卓平均レートとの差を40で割ったものを加算 → 強い人に勝つと大幅アップ
# 対局数に応じた調整係数で徐々に安定させる
#
# 段位は独立のポイント制。段位ptは着順ごとに増減し、閾値で昇段/降段。
# 段位が高いほど1着で得られるptが少なく、3着で失うptが多くなる (難易度上昇)

# --- 定数 ---
RATING_INIT = 1500          # 初期レート
RANK_POINTS_1 = 30.0        # 1着の基本ポイント
RANK_POINTS_2 = -10.0       # 2着
RANK_POINTS_3 = -17.0       # 3着 (合計+3で少しインフレ気味の設計)

# レート差による補正の上限 (±このpt数を超えて補正しない)
RATING_CORRECTION_CAP = 5.0

# 段位定義 (累積ptベース方式):
#  (段位名, 段位到達に必要な累積pt閾値, 表示色)
#
# 【仕様】
#  - 段位ptは常に累積される (リセットなし)
#  - 累積ptが段位閾値を超えたらその段位、下回れば下段へ
#  - 着順ptは全段位共通: 1着 +30 / 2着 -3 / 3着 -15
#  - 平均獲得pt/戦 = 0.36*30 - 0.34*3 - 0.30*15 = +5.28 (平均着順1.95のプレイヤー)
#  - 2000戦で +10560pt → 八段 (要件達成)
#
# 【平均着順と段位の相関】
#  平均1.94 (トップ率36%) → 2000戦で八段
#  平均2.00 (完全平均)   → 2000戦で六段
#  平均2.10             → 2000戦で二段
#  平均2.15             → 2000戦で4級
#  平均2.25             → 2000戦で新人
#
# 【降段】累積ptが下がれば自然に降段。閾値による段位判定なので、
#         一時的にptが下がっても、戻れば同じ段位に戻る (安定した昇降段)

# 段位判定用の閾値: (段位Index, 段位名, 累積pt閾値, 表示色)
# 「その閾値以上の累積ptがあればその段位」
DAN_TABLE = [
    # (段位名,   累積pt閾値, 表示色)
    ("新人",     -99999,  "#56605a"),  # 最下位 (負の累積ptでも新人)
    ("9級",       -100,  "#56605a"),
    ("8級",          0,  "#56605a"),  # 累積0pt以上で8級
    ("7級",        100,  "#525c56"),
    ("6級",        250,  "#525c56"),
    ("5級",        450,  "#525c56"),
    ("4級",        700,  "#525c56"),
    ("3級",       1000,  "#525c56"),
    ("2級",       1400,  "#525c56"),
    ("1級",       1800,  "#1d2320"),
    ("初段",      2300,  "#274f85"),   # 有段者
    ("二段",      3000,  "#274f85"),
    ("三段",      3800,  "#24633f"),
    ("四段",      4700,  "#24633f"),
    ("五段",      5700,  "#1f4d3a"),
    ("六段",      6800,  "#1f4d3a"),
    ("七段",      8100,  "#8f4718"),
    ("八段",      9500,  "#8f4718"),   # 平均1.95のプレイヤー2000戦で10560pt → 八段
    ("九段",     11500,  "#9a2f2f"),
    ("十段",     14000,  "#653d80"),   # 最上位
]

# 着順ptは全段位共通 (段位別ではなくシンプルに)
DAN_POINTS_1 = 30    # 1着ポイント
DAN_POINTS_2 = -3    # 2着ポイント
DAN_POINTS_3 = -15   # 3着ポイント

# レーティング/段位を保存するシートの列
RATING_COLS = ["名前", "レート", "対局数", "段位Index", "段位pt"]

def _get_rank_points(rank):
    """着順から基本ポイントを返す"""
    if rank == 1: return RANK_POINTS_1
    if rank == 2: return RANK_POINTS_2
    if rank == 3: return RANK_POINTS_3
    return 0.0

def _get_dan_rank_points(rank):
    """着順から段位ポイントを返す (全段位共通)"""
    if rank == 1: return DAN_POINTS_1
    if rank == 2: return DAN_POINTS_2
    if rank == 3: return DAN_POINTS_3
    return 0

def _get_dan_index_from_pts(cumulative_pts):
    """累積ptから段位Indexを判定"""
    dan_idx = 0
    for i, dan in enumerate(DAN_TABLE):
        if cumulative_pts >= dan[1]:
            dan_idx = i
    return dan_idx

def _rating_adjust_factor(games):
    """
    対局数に応じた調整係数。
    序盤は変動大きめ、350戦で完全安定期(0.3固定)。
    """
    if games >= 350:
        return 0.3
    return max(0.3, 1.0 - games * 0.002)

def compute_ratings_from_scratch(df_score, until_dt=None, from_dt=None):
    """
    scoreデータから全プレイヤーのレーティング/段位を1試合ずつ順に計算して返す。
    Returns: dict {name: {"レート": float, "対局数": int, "段位Index": int, "段位pt": float}}

    プレイヤーが登録メンバーでなくても集計対象になる。

    Args:
        df_score: 対局データDataFrame
        until_dt: 指定した場合、この日時 (pd.Timestamp) 以前の対局のみを集計対象とする
        from_dt: 指定した場合、この日時以降の対局のみを集計対象とする
    """
    ratings = {}  # name -> dict

    def ensure_player(name):
        if name and name not in ratings:
            ratings[name] = {
                "レート": float(RATING_INIT),
                "対局数": 0,
                "段位Index": 0,
                "段位pt": 0.0,
            }

    if df_score is None or df_score.empty:
        return ratings

    # 時系列で並べる (GameNoを最終キーにして順序を確定)
    df = df_score.copy()
    if "日時Obj" in df.columns:
        # NaTを含む行を除外 (比較でエラーになるため)
        df = df[df["日時Obj"].notna()]
        # 期間指定 (from/until)
        if from_dt is not None:
            df = df[df["日時Obj"] >= from_dt]
        if until_dt is not None:
            df = df[df["日時Obj"] <= until_dt]
        # GameNoを最終ソートキーにして順序を確定 (同時刻の対局でも一貫した順序)
        sort_keys = ["日時Obj", "TableNo", "SetNo"]
        if "GameNo" in df.columns:
            sort_keys.append("GameNo")
        df = df.sort_values(sort_keys)
    elif "GameNo" in df.columns:
        df = df.sort_values(["GameNo"])

    if df.empty:
        return ratings

    for row in _rows(df):
        # 3人の名前と着順を取り出す
        players = []
        valid = True
        for seat in ["A", "B", "C"]:
            n = row.get(f"{seat}さん", "")
            n = str(n).strip() if n else ""
            try:
                r = int(float(row.get(f"{seat}着順", 0)))
            except:
                r = 0
            if not n or r not in [1, 2, 3]:
                valid = False
                break
            players.append((n, r))

        if not valid:
            continue

        # 3人の着順が [1,2,3] を成すか
        if sorted([p[1] for p in players]) != [1, 2, 3]:
            continue

        # 同一プレイヤーが同じ卓に複数人いる異常データはスキップ
        if len({p[0] for p in players}) != 3:
            continue

        for name, _ in players:
            ensure_player(name)

        # 【重要】試合開始時点のレートをスナップショット。全員のレートをこの時点で確定し、
        # 一斉に更新する (順序依存を排除)。
        snapshot = {name: ratings[name]["レート"] for name, _ in players}
        snapshot_games = {name: ratings[name]["対局数"] for name, _ in players}

        # 【重要】各プレイヤーの卓平均補正は「自分以外の平均レート」を使う
        # これによりゼロサム性が保たれ、卓平均補正が意味を持つ
        # (自レートを含めると、自分-自分の項が入って補正効果が減衰する)
        for name, rank in players:
            others = [snapshot[n] for n, _ in players if n != name]
            opp_avg = sum(others) / len(others)  # 自分以外の平均

            cur = snapshot[name]
            games = snapshot_games[name]
            base = _get_rank_points(rank)
            correction = (opp_avg - cur) / 40.0
            # レート差による補正は上限±RATING_CORRECTION_CAP ptに制限
            correction = max(-RATING_CORRECTION_CAP, min(RATING_CORRECTION_CAP, correction))
            delta = (base + correction) * _rating_adjust_factor(games)
            ratings[name]["レート"] = cur + delta
            ratings[name]["対局数"] = games + 1

            # ---- 段位ポイント計算 (累積pt方式) ----
            # 【仕様】
            #  - 段位ptは常に累積 (リセットなし)
            #  - 累積ptが段位閾値を超えたらその段位に自動判定
            #  - 平均着順との相関が強く出る設計
            dan_pts = _get_dan_rank_points(rank)
            new_cum_pts = ratings[name]["段位pt"] + dan_pts
            new_dan_idx = _get_dan_index_from_pts(new_cum_pts)

            ratings[name]["段位Index"] = new_dan_idx
            ratings[name]["段位pt"] = new_cum_pts

    return ratings

def ratings_dict_to_df(ratings):
    """辞書形式のレーティングデータをDataFrameに変換"""
    if not ratings:
        return pd.DataFrame(columns=RATING_COLS + ["段位名"])
    rows = []
    for name, d in ratings.items():
        dan_idx = d["段位Index"]
        # 次の段位の閾値 (最上位なら-)
        next_threshold = DAN_TABLE[dan_idx + 1][1] if dan_idx + 1 < len(DAN_TABLE) else None
        rows.append({
            "名前": name,
            "レート": round(d["レート"], 2),
            "対局数": d["対局数"],
            "段位Index": dan_idx,
            "段位pt": round(d["段位pt"], 2),
            "段位名": DAN_TABLE[dan_idx][0],
            "段位色": DAN_TABLE[dan_idx][2],  # 新構造: [0]名前, [1]閾値, [2]色
            "昇段まで": next_threshold if next_threshold is not None else 0,  # 次段位の閾値
        })
    df = pd.DataFrame(rows)
    df = df.sort_values("レート", ascending=False).reset_index(drop=True)
    return df

def _load_rating_df():
    """ratings シートから読み込み"""
    conn = get_conn()
    try:
        df = fetch_data_cached(conn, SHEET_RATING)
        if df is None or df.empty:
            return pd.DataFrame(columns=RATING_COLS)
        for c in RATING_COLS:
            if c not in df.columns:
                df[c] = "" if c == "名前" else 0
        df["レート"] = pd.to_numeric(df["レート"], errors='coerce').fillna(RATING_INIT).astype(float)
        df["対局数"] = pd.to_numeric(df["対局数"], errors='coerce').fillna(0).astype(int)
        df["段位Index"] = pd.to_numeric(df["段位Index"], errors='coerce').fillna(0).astype(int)
        df["段位pt"] = pd.to_numeric(df["段位pt"], errors='coerce').fillna(0).astype(float)
        return df[RATING_COLS]
    except Exception:
        return pd.DataFrame(columns=RATING_COLS)

def _save_rating_df(df):
    """ratings シートを上書き保存 (シートが無ければ自動作成)"""
    conn = get_conn()
    df = df[RATING_COLS].copy()
    try:
        conn.update(worksheet=SHEET_RATING, data=df)
        fetch_data_cached.clear()
    except Exception as e:
        err_msg = str(e)
        if "WorksheetNotFound" in err_msg or "not found" in err_msg.lower():
            try:
                empty_df = pd.DataFrame(columns=RATING_COLS)
                try:
                    conn.create(worksheet=SHEET_RATING, data=empty_df)
                except Exception:
                    pass
                time.sleep(1)
                conn.update(worksheet=SHEET_RATING, data=df)
                fetch_data_cached.clear()
                st.success(f"✅ レーティング用シート `{SHEET_RATING}` を自動作成しました")
                return
            except Exception as e2:
                st.warning(f"レーティングシート自動作成失敗: {e2}")
                return
        else:
            st.warning(f"レーティング保存エラー: {e}")

def recompute_and_save_ratings():
    """スプレッドシート上の全対局データからレーティングを再計算して保存"""
    df_score = load_score_data()  # バッファ含めない (確定データのみ)
    ratings = compute_ratings_from_scratch(df_score)
    if not ratings:
        return
    rows = []
    for name, d in ratings.items():
        rows.append({
            "名前": name,
            "レート": round(d["レート"], 2),
            "対局数": d["対局数"],
            "段位Index": d["段位Index"],
            "段位pt": round(d["段位pt"], 2),
        })
    df = pd.DataFrame(rows)
    _save_rating_df(df)

@_memo_by_data
def load_ratings_effective(until_dt_iso=None, from_dt_iso=None):
    """
    レーティングデータをDataFrameで取得。実効スコア(バッファ含む)を用いた計算を返す。
    重い処理なので結果を使い回す (@_memo_by_data。元データが変われば計算し直し)。

    Args:
        until_dt_iso: ISO形式の日時文字列。この時点までのレートを再現。
        from_dt_iso: ISO形式の日時文字列。この時点以降のデータのみで計算。
                     両方指定すれば区間指定になる。
    """
    df_score = load_score_data_effective()
    until_dt = None
    from_dt = None
    if until_dt_iso:
        try:
            until_dt = pd.Timestamp(until_dt_iso)
        except:
            until_dt = None
    if from_dt_iso:
        try:
            from_dt = pd.Timestamp(from_dt_iso)
        except:
            from_dt = None
    ratings = compute_ratings_from_scratch(df_score, until_dt=until_dt, from_dt=from_dt)
    return ratings_dict_to_df(ratings)

def get_player_rating(name):
    """指定プレイヤーの現在レートと段位情報を返す"""
    df = load_ratings_effective()
    if df.empty:
        return None
    row = df[df["名前"] == name]
    if row.empty:
        return None
    r = row.iloc[0]
    return {
        "レート": float(r["レート"]),
        "対局数": int(r["対局数"]),
        "段位Index": int(r["段位Index"]),
        "段位pt": float(r["段位pt"]),
        "段位名": r["段位名"],
        "段位色": r["段位色"],
        "昇段まで": int(r["昇段まで"]),
    }

@_memo_by_data
def get_player_rating_history(target_name, last_n=10):
    """
    指定プレイヤーの直近N戦のレーティング変動履歴を返す。
    Returns: list of dict {
        "GameNo", "日時", "TableNo", "SetNo",
        "自着順", "対戦相手": [{"名前", "着順", "レート"}, ...],
        "開始レート", "終了レート", "変動pt",
        "段位名(開始)", "段位名(終了)", "段位色(終了)",
    }
    または None (該当データなし)
    """
    df_score = load_score_data_effective()
    if df_score is None or df_score.empty:
        return None

    # 時系列で並べる
    df = df_score.copy()
    if "日時Obj" in df.columns:
        df = df[df["日時Obj"].notna()]
        sort_keys = ["日時Obj", "TableNo", "SetNo"]
        if "GameNo" in df.columns:
            sort_keys.append("GameNo")
        df = df.sort_values(sort_keys).reset_index(drop=True)
    elif "GameNo" in df.columns:
        df = df.sort_values(["GameNo"]).reset_index(drop=True)

    if df.empty:
        return None

    # 全対局を1試合ずつ処理し、レーティングを再計算しつつ
    # 対象プレイヤーが参加した対局だけを履歴として記録
    ratings = {}  # name -> {"レート", "対局数", "段位Index", "段位pt"}

    def ensure_player(nm):
        if nm and nm not in ratings:
            ratings[nm] = {
                "レート": float(RATING_INIT),
                "対局数": 0,
                "段位Index": 0,
                "段位pt": 0.0,
            }

    target_history = []  # 対象プレイヤーの参加履歴 (時系列全部)

    for row in _rows(df):
        # 3人の名前と着順を取り出す
        players = []
        valid = True
        for seat in ["A", "B", "C"]:
            n = row.get(f"{seat}さん", "")
            n = str(n).strip() if n else ""
            try:
                r = int(float(row.get(f"{seat}着順", 0)))
            except:
                r = 0
            if not n or r not in [1, 2, 3]:
                valid = False
                break
            players.append((n, r, seat))

        if not valid:
            continue
        if sorted([p[1] for p in players]) != [1, 2, 3]:
            continue
        if len({p[0] for p in players}) != 3:
            continue

        for name, _, _ in players:
            ensure_player(name)

        # 試合開始時のスナップショット
        snapshot = {name: ratings[name]["レート"] for name, _, _ in players}
        snapshot_games = {name: ratings[name]["対局数"] for name, _, _ in players}
        snapshot_dan = {name: (ratings[name]["段位Index"], ratings[name]["段位pt"]) for name, _, _ in players}

        # 対象プレイヤーがこの試合に参加しているか
        target_in_game = any(p[0] == target_name for p in players)

        # レーティング更新
        for name, rank, seat in players:
            others = [snapshot[n] for n, _, _ in players if n != name]
            opp_avg = sum(others) / len(others)

            cur = snapshot[name]
            games = snapshot_games[name]
            base = _get_rank_points(rank)
            correction = (opp_avg - cur) / 40.0
            # レート差による補正は上限±RATING_CORRECTION_CAP ptに制限
            correction = max(-RATING_CORRECTION_CAP, min(RATING_CORRECTION_CAP, correction))
            delta = (base + correction) * _rating_adjust_factor(games)
            ratings[name]["レート"] = cur + delta
            ratings[name]["対局数"] = games + 1

            # 段位更新
            dan_pts = _get_dan_rank_points(rank)
            new_cum_pts = ratings[name]["段位pt"] + dan_pts
            new_dan_idx = _get_dan_index_from_pts(new_cum_pts)
            ratings[name]["段位Index"] = new_dan_idx
            ratings[name]["段位pt"] = new_cum_pts

        # 対象プレイヤーが参加した試合は履歴に追加
        if target_in_game:
            # 対象プレイヤーの情報
            target_info = next(p for p in players if p[0] == target_name)
            target_rank = target_info[1]
            target_seat = target_info[2]
            start_rate = snapshot[target_name]
            end_rate = ratings[target_name]["レート"]
            start_dan_idx, start_dan_pts = snapshot_dan[target_name]
            end_dan_idx = ratings[target_name]["段位Index"]

            # 対戦相手の情報 (2人)
            opponents = []
            for n, rk, _ in players:
                if n != target_name:
                    opponents.append({
                        "名前": n,
                        "着順": rk,
                        "レート": snapshot[n],  # 試合開始時のレート
                    })
            opponents.sort(key=lambda x: x["着順"])  # 着順順

            target_history.append({
                "GameNo": row.get("GameNo", 0),
                "日時": row.get("日時", ""),
                "日時Obj": row.get("日時Obj", None),
                "TableNo": row.get("TableNo", 0),
                "SetNo": row.get("SetNo", 0),
                "自席": target_seat,
                "自着順": target_rank,
                "対戦相手": opponents,
                "開始レート": start_rate,
                "終了レート": end_rate,
                "変動pt": end_rate - start_rate,
                "開始段位Index": start_dan_idx,
                "開始段位名": DAN_TABLE[start_dan_idx][0],
                "終了段位Index": end_dan_idx,
                "終了段位名": DAN_TABLE[end_dan_idx][0],
                "終了段位色": DAN_TABLE[end_dan_idx][2],
                "段位変化": end_dan_idx - start_dan_idx,  # 正なら昇段、負なら降段
            })

    if not target_history:
        return None

    # 直近N戦を返す (最新順)
    return target_history[-last_n:][::-1]


@_memo_by_data
def _top5_all_stats():
    """
    get_player_top5_rankings 用の「全プレイヤーの成績の表」。プレイヤーによらないので1回だけ計算して使い回す
    (以前は名前を選ぶたびに全員分を計算し直していた。2026-12-05〜)。データが無ければ None。
    """
    df = load_score_data_effective()
    if df is None or df.empty:
        return None

    # 全プレイヤーの records を作成 (page_ranking と同じロジック)
    df_raw = _build_score_records(df)
    if df_raw.empty:
        return None

    # --- 全プレイヤーのストリーク統計を計算 ---
    def _compute_streaks(group):
        g = group.sort_values(["dt", "game_no"])
        ranks = g["rank"].tolist()
        day_keys = g["date"].tolist() if "date" in g.columns else [None] * len(ranks)
        max_win = max_last = max_second = 0
        max_last_avoid = max_no_top = 0
        three_win = four_win = five_win = 0
        second_total = ranks.count(2)
        top_after_top_d = top_after_top_n = 0
        sec_after_sec_d = sec_after_sec_n = 0
        last_after_last_d = last_after_last_n = 0
        for i in range(len(ranks) - 1):
            if day_keys[i] != day_keys[i + 1]:
                continue
            cur_r = ranks[i]
            next_r = ranks[i + 1]
            if cur_r == 1:
                top_after_top_d += 1
                if next_r == 1: top_after_top_n += 1
            elif cur_r == 2:
                sec_after_sec_d += 1
                if next_r == 2: sec_after_sec_n += 1
            elif cur_r == 3:
                last_after_last_d += 1
                if next_r == 3: last_after_last_n += 1

        cur_win = cur_last = cur_second = 0
        cur_last_avoid = cur_no_top = 0
        prev_day = None
        for idx, r in enumerate(ranks):
            # 日が変わったら連続カウンタをリセット (単日記録のみ採用)
            cur_day = day_keys[idx] if idx < len(day_keys) else None
            if prev_day is not None and cur_day != prev_day:
                cur_win = cur_last = cur_second = 0
                cur_last_avoid = cur_no_top = 0
            prev_day = cur_day

            if r == 1:
                cur_win += 1
                cur_last = cur_second = 0
                if cur_win == 3: three_win += 1
                if cur_win == 4: four_win += 1
                if cur_win == 5: five_win += 1
            elif r == 2:
                cur_second += 1
                cur_win = cur_last = 0
            elif r == 3:
                cur_last += 1
                cur_win = cur_second = 0
            else:
                cur_win = cur_last = cur_second = 0
            max_win = max(max_win, cur_win)
            max_last = max(max_last, cur_last)
            max_second = max(max_second, cur_second)
            if r in (1, 2):
                cur_last_avoid += 1
                max_last_avoid = max(max_last_avoid, cur_last_avoid)
            else:
                cur_last_avoid = 0
            if r in (2, 3):
                cur_no_top += 1
                max_no_top = max(max_no_top, cur_no_top)
            else:
                cur_no_top = 0
        return pd.Series({
            "max_win_streak": max_win, "max_last_streak": max_last,
            "max_second_streak": max_second, "max_last_avoid_streak": max_last_avoid,
            "max_no_top_streak": max_no_top,
            "three_win_count": three_win,
            "four_win_count": four_win, "five_win_count": five_win,
            "five_win_rate": (five_win / len(ranks) * 100) if len(ranks) > 0 else None,
            "five_win_samples": len(ranks),
            "second_count": second_total,
            "top_after_top_rate": (top_after_top_n / top_after_top_d * 100) if top_after_top_d > 0 else None,
            "top_after_top_samples": top_after_top_d,
            "second_after_second_rate": (sec_after_sec_n / sec_after_sec_d * 100) if sec_after_sec_d > 0 else None,
            "second_after_second_samples": sec_after_sec_d,
            "last_after_last_rate": (last_after_last_n / last_after_last_d * 100) if last_after_last_d > 0 else None,
            "last_after_last_samples": last_after_last_d,
        })

    streaks = df_raw.groupby("name", group_keys=False).apply(_compute_streaks).reset_index()

    # --- ベスト100半荘計算 ---
    WINDOW_SIZE_ = 100
    def _compute_best_window(group):
        g = group.sort_values(["dt", "game_no"]).reset_index(drop=True)
        n = len(g)
        if n < WINDOW_SIZE_:
            return pd.Series({"best100_avg": None, "best100_first": 0, "best100_top_rate": None})
        ranks = g["rank"].tolist()
        window_sum = sum(ranks[:WINDOW_SIZE_])
        best_avg = window_sum / WINDOW_SIZE_
        best_start = 0
        for i in range(1, n - WINDOW_SIZE_ + 1):
            window_sum += ranks[i + WINDOW_SIZE_ - 1] - ranks[i - 1]
            avg = window_sum / WINDOW_SIZE_
            if avg < best_avg:
                best_avg = avg
                best_start = i
        best_end = best_start + WINDOW_SIZE_ - 1
        window_ranks = ranks[best_start:best_end + 1]
        return pd.Series({
            "best100_avg": best_avg,
            "best100_first": window_ranks.count(1),
            "best100_top_rate": window_ranks.count(1) / WINDOW_SIZE_ * 100,
        })

    best_windows = df_raw.groupby("name", group_keys=False).apply(_compute_best_window).reset_index()

    # --- 基本stats ---
    stats = df_raw.groupby("name").agg(
        games=("rank", "count"),
        avg_rank=("rank", "mean"),
        first_count=("rank", lambda x: (x == 1).sum()),
        third_count=("rank", lambda x: (x == 3).sum()),
    ).reset_index()
    stats = stats.merge(streaks, on="name", how="left")
    stats = stats.merge(best_windows, on="name", how="left")
    stats["top_rate"] = (stats["first_count"] / stats["games"]) * 100
    stats["second_rate"] = (stats["second_count"] / stats["games"]) * 100
    stats["last_avoid_rate"] = ((stats["games"] - stats["third_count"]) / stats["games"]) * 100

    # タイプ別・席別集計
    for tt in ["A客", "AS", "B客", "BS"]:
        df_type = df_raw[df_raw["player_type"] == tt]
        if not df_type.empty:
            ts = df_type.groupby("name").agg(
                **{f"avg_rank_{tt}": ("rank", "mean"), f"games_{tt}": ("rank", "count")}
            ).reset_index()
            stats = stats.merge(ts, on="name", how="left")
    for sk in ["A", "B", "C"]:
        df_seat = df_raw[df_raw["seat"] == sk]
        if not df_seat.empty:
            ss = df_seat.groupby("name").agg(
                **{f"avg_rank_seat_{sk}": ("rank", "mean"), f"games_seat_{sk}": ("rank", "count")}
            ).reset_index()
            stats = stats.merge(ss, on="name", how="left")

    # プレイヤータイプ判定 (末尾s → staff)
    stats["cat"] = stats["name"].apply(lambda x: "staff" if str(x).lower().endswith("s") else "guest")

    # --- レーティング取得 ---
    df_rating = load_ratings_effective()
    if df_rating is not None and not df_rating.empty:
        df_r_slim = df_rating[["名前", "レート", "対局数", "段位Index", "段位pt"]].rename(columns={"名前": "name"})
        stats = stats.merge(df_r_slim, on="name", how="left")

    return stats


@_memo_by_data
def get_player_top5_rankings(target_name, top_n=5, min_games=30):
    """
    指定プレイヤーがTOP N (デフォルト5位以内) にランクインしている全ランキング項目を返す。
    Returns: list of dict {
        "ランキング項目名",
        "順位",
        "値" (整形済み文字列),
        "総エントリ数",
        "カテゴリ": "guest" or "staff",
    }
    """
    stats = _top5_all_stats()
    if stats is None:
        return None

    # --- 対象プレイヤーがどのランキングに入っているかを判定 ---
    # 対象プレイヤーの正規化名 (末尾のsを保持したまま)
    target_row = stats[stats["name"] == target_name]
    if target_row.empty:
        return None
    target_cat = target_row.iloc[0]["cat"]

    # このカテゴリのみでランキング判定
    stats_cat = stats[stats["cat"] == target_cat].copy()

    # ランキング項目定義: (列名, 表示名, ascending, フォーマット関数, 追加フィルタ関数)
    ranking_defs = [
        ("games", "📊 打数", False, lambda v: f"{int(v)} 戦", lambda df: df[df["games"].fillna(0) >= 1]),
        ("avg_rank", "🥇 平均着順", True, lambda v: f"{v:.3f}", lambda df: df[df["games"].fillna(0) >= min_games]),
        ("top_rate", "👑 トップ率", False, lambda v: f"{v:.2f}%", lambda df: df[df["games"].fillna(0) >= min_games]),
        ("second_rate", "🥈 2着率", False, lambda v: f"{v:.2f}%", lambda df: df[df["games"].fillna(0) >= min_games]),
        ("last_avoid_rate", "🛡 ラス回避率", False, lambda v: f"{v:.2f}%", lambda df: df[df["games"].fillna(0) >= min_games]),
        ("max_win_streak", "🔥 最長連勝", False, lambda v: f"{int(v)} 連勝", None),
        ("max_last_streak", "💀 最長連続ラス", False, lambda v: f"{int(v)} 連続", None),
        ("max_second_streak", "😐 最長連続2着", False, lambda v: f"{int(v)} 連続", None),
        ("max_last_avoid_streak", "🛡️ 最長連続ラス回避", False, lambda v: f"{int(v)} 連続", None),
        ("max_no_top_streak", "😑 最長連続トップ無し", False, lambda v: f"{int(v)} 連続", None),
        ("four_win_count", "✨ 4連勝以上回数", False, lambda v: f"{int(v)} 回", None),
        ("five_win_count", "⭐ 5連勝以上回数", False, lambda v: f"{int(v)} 回", None),
        ("best100_avg", "🌟 ベスト100半荘 平均着順", True, lambda v: f"{v:.3f}",
         lambda df: df[df["best100_avg"].notna()]),
        ("top_after_top_rate", "🔁 連勝確率", False, lambda v: f"{v:.2f}%",
         lambda df: df[(df["top_after_top_rate"].notna()) & (df["top_after_top_samples"].fillna(0) >= 10)]),
        ("second_after_second_rate", "🔄 連続2着率", False, lambda v: f"{v:.2f}%",
         lambda df: df[(df["second_after_second_rate"].notna()) & (df["second_after_second_samples"].fillna(0) >= 10)]),
        ("last_after_last_rate", "☠️ 連続ラス率", False, lambda v: f"{v:.2f}%",
         lambda df: df[(df["last_after_last_rate"].notna()) & (df["last_after_last_samples"].fillna(0) >= 10)]),
        # タイプ別平均着順
        ("avg_rank_A客", "🎯 平均着順 (A客)", True, lambda v: f"{v:.3f}",
         lambda df: df[df.get("games_A客", pd.Series([0]*len(df))).fillna(0) >= 10]) if "avg_rank_A客" in stats_cat.columns else None,
        ("avg_rank_AS", "🎯 平均着順 (AS)", True, lambda v: f"{v:.3f}",
         lambda df: df[df.get("games_AS", pd.Series([0]*len(df))).fillna(0) >= 10]) if "avg_rank_AS" in stats_cat.columns else None,
        ("avg_rank_B客", "🎯 平均着順 (B客)", True, lambda v: f"{v:.3f}",
         lambda df: df[df.get("games_B客", pd.Series([0]*len(df))).fillna(0) >= 10]) if "avg_rank_B客" in stats_cat.columns else None,
        ("avg_rank_BS", "🎯 平均着順 (BS)", True, lambda v: f"{v:.3f}",
         lambda df: df[df.get("games_BS", pd.Series([0]*len(df))).fillna(0) >= 10]) if "avg_rank_BS" in stats_cat.columns else None,
        # 席別平均着順
        ("avg_rank_seat_A", "💺 平均着順 (A席)", True, lambda v: f"{v:.3f}",
         lambda df: df[df.get("games_seat_A", pd.Series([0]*len(df))).fillna(0) >= 10]) if "avg_rank_seat_A" in stats_cat.columns else None,
        ("avg_rank_seat_B", "💺 平均着順 (B席)", True, lambda v: f"{v:.3f}",
         lambda df: df[df.get("games_seat_B", pd.Series([0]*len(df))).fillna(0) >= 10]) if "avg_rank_seat_B" in stats_cat.columns else None,
        ("avg_rank_seat_C", "💺 平均着順 (C席)", True, lambda v: f"{v:.3f}",
         lambda df: df[df.get("games_seat_C", pd.Series([0]*len(df))).fillna(0) >= 10]) if "avg_rank_seat_C" in stats_cat.columns else None,
        # レーティング・段位
        ("レート", "🏅 レーティング", False, lambda v: f"R{v:.1f}",
         lambda df: df[df.get("レート", pd.Series([None]*len(df))).notna()]) if "レート" in stats_cat.columns else None,
        ("段位pt", "🎖️ 段位(累積pt)", False, lambda v: f"{v:.0f} pt",
         lambda df: df[df.get("段位pt", pd.Series([None]*len(df))).notna()]) if "段位pt" in stats_cat.columns else None,
    ]

    results = []
    for defn in ranking_defs:
        if defn is None:
            continue
        col, label, ascending, formatter, filter_fn = defn
        if col not in stats_cat.columns:
            continue
        df_r = stats_cat.copy()
        if filter_fn is not None:
            try:
                df_r = filter_fn(df_r)
            except Exception:
                continue
        df_r = df_r[df_r[col].notna()]
        if df_r.empty:
            continue
        # ランキング作成
        df_r = df_r.sort_values(col, ascending=ascending).reset_index(drop=True)
        target_idx = df_r[df_r["name"] == target_name].index
        if len(target_idx) == 0:
            continue
        rank_pos = int(target_idx[0]) + 1  # 1-indexed
        if rank_pos <= top_n:
            val = df_r.iloc[target_idx[0]][col]
            results.append({
                "項目": label,
                "順位": rank_pos,
                "値": formatter(val),
                "総エントリ数": len(df_r),
                "カテゴリ": target_cat,
            })

    return results


# ランキングPT配分 (順位 → pt)
RANKING_PT_TABLE = {
    1: 10, 2: 7, 3: 5, 4: 3, 5: 2,
    6: 1, 7: 1, 8: 1, 9: 1, 10: 1,
}


def _rank_to_pt(rank_pos):
    """順位からランキングPTを算出"""
    return RANKING_PT_TABLE.get(rank_pos, 0)


def rank_tile(rank, small=False):
    """着順を小さな牌の形で返す (1着=赤、2着=青、3着=黒。下に緑の牌の背が見える)。CSS は .rk"""
    try:
        r = int(rank)
    except (TypeError, ValueError):
        return ""
    if r not in (1, 2, 3):
        return ""
    return f'<span class="rk rk{r}{" sm" if small else ""}" title="{r}着">{r}</span>'


def _html(s):
    """
    st.markdown に渡す HTML を安全化する。
    Markdown は行頭4スペース以上をコードブロックとみなすため、
    改行と行頭インデントを除去して1行にまとめる。
    """
    if not s:
        return ""
    return "".join(line.strip() for line in str(s).split("\n"))


# ---------- スマホでもはみ出さない表 (st.dataframe の代わり) ----------
_NUMLIKE_RE = re.compile(r'^[+\-−]?[\d,]+(\.\d+)?\s*(%|pt|回|戦|日|打|半荘|連勝|連続)?(\s*\(.*\))?$')
_SUBPAREN_RE = re.compile(r'^(\S+)\s+\((.+)\)$')


def _table_cell(v):
    """表のマス1つ分の文字 (HTML)。'123 (45.6%)' は2行に分けて幅を詰める"""
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NaT:
        return "−"
    if isinstance(v, bool):
        return "○" if v else ""
    if isinstance(v, float):
        if v.is_integer():
            return str(int(v))
        return f"{v:.3f}".rstrip("0").rstrip(".")
    if isinstance(v, pd.Timestamp):
        return v.strftime("%Y-%m-%d %H:%M") if (v.hour or v.minute) else v.strftime("%Y-%m-%d")
    t = str(v)
    m = _SUBPAREN_RE.match(t)
    if m and _NUMLIKE_RE.match(m.group(1)):
        return f'{html_escape(m.group(1))}<span class="fit-sub">({html_escape(m.group(2))})</span>'
    return html_escape(t)


def _is_num_col(series):
    if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
        return True
    vals = [str(x).strip() for x in series.dropna().tolist() if str(x).strip() not in ("", "−", "-", "—")]
    return bool(vals) and all(_NUMLIKE_RE.match(x) for x in vals)


def _is_name_col(c):
    """名前の列か (ランキングの「名前」、対戦データの「対戦相手」、成績の「Aさん」など)。かっこの中を出さない列"""
    c = str(c)
    return ("名前" in c or "プレイヤー" in c or "相手" in c or bool(re.fullmatch(r"[ABC]さん", c)))


def _table_html(df):
    num = {c: _is_num_col(df[c]) for c in df.columns}
    name_col = {c: (not num[c]) and _is_name_col(c) for c in df.columns}
    head = "".join(f'<th>{html_escape(str(c))}</th>' for c in df.columns)
    body = []
    for row in df.itertuples(index=False, name=None):
        tds = "".join(
            f'<td class="{"num" if num[c] else "txt"}">'
            f'{html_escape(display_name(v)) if name_col[c] and isinstance(v, str) else _table_cell(v)}</td>'
            for c, v in zip(df.columns, row))
        body.append(f"<tr>{tds}</tr>")
    return f'<table class="fit-table"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def show_table(df, height=None, split=None, key_cols=1, **_ignored):
    """
    st.dataframe の代わりに使う表。文字を小さめ・余白を詰めにして、スマホの幅に収まるようにする。
    split: 列が多い表を分けて出すとき、[["打数", "平均着順"], ["1着", "2着", "3着"]] のように列のグループを渡す。
           それぞれの表の先頭には、元の表の先頭 key_cols 列 (席・年月、順位と名前など) を毎回付ける。
    height: 指定すると、その高さ(px)を超える分は表の中で縦にスクロールする (見出しは固定)。
    hide_index / use_container_width などの st.dataframe 用の引数は受け取って無視する。
    """
    if df is None or len(df) == 0:
        st.caption("データがありません")
        return
    df = df.reset_index(drop=True)
    parts = [df]
    if split:
        keys = list(df.columns[:key_cols])
        parts = [df[keys + [c for c in grp if c in df.columns and c not in keys]] for grp in split]
    style = f' style="max-height:{int(height)}px;overflow-y:auto;"' if height else ""
    html = "".join(f'<div class="fit-wrap"{style}>{_table_html(p)}</div>' for p in parts)
    st.markdown(html, unsafe_allow_html=True)


def assign_competition_rank(df, sort_col, ascending=False):
    """
    標準競争順位方式 (1224方式) で順位を付ける。
    同率スコアは同順位、次は人数分飛ばす。
    例: スコア [100, 90, 90, 80] → 順位 [1, 2, 2, 4]

    Args:
        df: 対象のDataFrame
        sort_col: ソート/順位判定に使う列
        ascending: True=小さいほど良い(平均着順など), False=大きいほど良い

    Returns:
        ソート済み + "順位" 列を追加した DataFrame (コピー)
    """
    if df.empty:
        result = df.copy()
        result["順位"] = []
        return result
    result = df.sort_values(sort_col, ascending=ascending).reset_index(drop=True)
    # 同率順位を計算 (min method = 標準競争順位)
    # rank() は昇順基準なので、ascendingに合わせて方向を指定
    result["順位"] = result[sort_col].rank(
        method="min",
        ascending=ascending
    ).astype(int)
    return result


def render_rankpt_breakdown(breakdown):
    """
    ランキングPTの内訳 (各項目で何位・スコア・pt) をHTMLで描画する。
    breakdown: [{"項目", "順位", "pt", "値"}, ...]
    """
    if not breakdown:
        st.markdown('<div style="color:var(--text-muted);font-size:0.85rem;padding:0.5rem;">ランクイン項目なし</div>',
                    unsafe_allow_html=True)
        return

    # 順位が良い順にソート済 (compute側で対応済みだが念のため)
    items = sorted(breakdown, key=lambda x: (x["順位"], x["項目"]))

    rank_medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    total_pt = sum(b["pt"] for b in items)

    html = '<div class="rankpt-breakdown">'
    for b in items:
        pos = b["順位"]
        medal = rank_medals.get(pos, "")
        val_str = b.get("値", "")
        # 順位に応じた色クラス
        if pos == 1:
            tier = "tier-gold"
        elif pos == 2:
            tier = "tier-silver"
        elif pos == 3:
            tier = "tier-bronze"
        else:
            tier = "tier-plain"

        pos_disp = f"{medal} {pos}位" if medal else f"{pos}位"
        html += f'''<div class="rankpt-bd-row {tier}">
            <span class="rankpt-bd-rankbadge">{pos_disp}</span>
            <span class="rankpt-bd-item">{b["項目"]}</span>
            <span class="rankpt-bd-score">{val_str}</span>
            <span class="rankpt-bd-pt">+{b["pt"]}</span>
        </div>'''
    html += f'''<div class="rankpt-bd-total">
        <span class="rankpt-bd-total-label">{len(items)} 項目でランクイン</span>
        <span class="rankpt-bd-total-pt">{total_pt}<span class="rankpt-bd-total-unit">pt</span></span>
    </div>'''
    html += '</div>'
    st.markdown(_html(html), unsafe_allow_html=True)


@_memo_by_data
def compute_ranking_points_all(min_games=30, from_dt=None, until_dt=None):
    """
    全プレイヤーの「ランキングPT総合」を計算する。
    各ランキング項目について順位を判定し、1位10pt / 2位7pt / 3位5pt /
    4位3pt / 5位2pt / 6〜10位1pt を付与して合計。

    Args:
        min_games: 平均着順系ランキングの規定打数 (デフォルト30戦)
        from_dt: 期間開始日時 (Timestamp) or None
        until_dt: 期間終了日時 (Timestamp) or None
        両方指定すれば区間フィルタになる

    Returns: dict {
        "guest": [{"name", "total_pt", "breakdown": [{"項目", "順位", "pt"}, ...]}, ...],
        "staff": [同上]
    }
    """
    df = load_score_data_effective()
    if df is None or df.empty:
        return {"guest": [], "staff": []}

    # 期間フィルタ
    if from_dt is not None or until_dt is not None:
        df = df.copy()
        if "日時Obj" in df.columns:
            if from_dt is not None:
                df = df[df["日時Obj"] >= pd.Timestamp(from_dt)]
            if until_dt is not None:
                df = df[df["日時Obj"] <= pd.Timestamp(until_dt)]
        if df.empty:
            return {"guest": [], "staff": []}

    # records生成 (get_player_top5_rankings と同じロジック)
    df_raw = _build_score_records(df)
    if df_raw.empty:
        return {"guest": [], "staff": []}

    # --- ストリーク統計 ---
    def _compute_streaks(group):
        g = group.sort_values(["dt", "game_no"])
        ranks = g["rank"].tolist()
        day_keys = g["date"].tolist() if "date" in g.columns else [None] * len(ranks)
        max_win = max_last = max_second = 0
        max_last_avoid = max_no_top = 0
        three_win = four_win = five_win = 0
        second_total = ranks.count(2)
        top_after_top_d = top_after_top_n = 0
        sec_after_sec_d = sec_after_sec_n = 0
        last_after_last_d = last_after_last_n = 0
        for i in range(len(ranks) - 1):
            if day_keys[i] != day_keys[i + 1]:
                continue
            cur_r = ranks[i]
            next_r = ranks[i + 1]
            if cur_r == 1:
                top_after_top_d += 1
                if next_r == 1: top_after_top_n += 1
            elif cur_r == 2:
                sec_after_sec_d += 1
                if next_r == 2: sec_after_sec_n += 1
            elif cur_r == 3:
                last_after_last_d += 1
                if next_r == 3: last_after_last_n += 1
        cur_win = cur_last = cur_second = 0
        cur_last_avoid = cur_no_top = 0
        prev_day = None
        for idx, r in enumerate(ranks):
            # 日が変わったら連続カウンタをリセット (単日記録のみ採用)
            cur_day = day_keys[idx] if idx < len(day_keys) else None
            if prev_day is not None and cur_day != prev_day:
                cur_win = cur_last = cur_second = 0
                cur_last_avoid = cur_no_top = 0
            prev_day = cur_day

            if r == 1:
                cur_win += 1
                cur_last = cur_second = 0
                if cur_win == 3: three_win += 1
                if cur_win == 4: four_win += 1
                if cur_win == 5: five_win += 1
            elif r == 2:
                cur_second += 1
                cur_win = cur_last = 0
            elif r == 3:
                cur_last += 1
                cur_win = cur_second = 0
            else:
                cur_win = cur_last = cur_second = 0
            max_win = max(max_win, cur_win)
            max_last = max(max_last, cur_last)
            max_second = max(max_second, cur_second)
            if r in (1, 2):
                cur_last_avoid += 1
                max_last_avoid = max(max_last_avoid, cur_last_avoid)
            else:
                cur_last_avoid = 0
            if r in (2, 3):
                cur_no_top += 1
                max_no_top = max(max_no_top, cur_no_top)
            else:
                cur_no_top = 0
        return pd.Series({
            "max_win_streak": max_win, "max_last_streak": max_last,
            "max_second_streak": max_second, "max_last_avoid_streak": max_last_avoid,
            "max_no_top_streak": max_no_top,
            "three_win_count": three_win,
            "four_win_count": four_win, "five_win_count": five_win,
            "five_win_rate": (five_win / len(ranks) * 100) if len(ranks) > 0 else None,
            "five_win_samples": len(ranks),
            "second_count": second_total,
            "top_after_top_rate": (top_after_top_n / top_after_top_d * 100) if top_after_top_d > 0 else None,
            "top_after_top_samples": top_after_top_d,
            "second_after_second_rate": (sec_after_sec_n / sec_after_sec_d * 100) if sec_after_sec_d > 0 else None,
            "second_after_second_samples": sec_after_sec_d,
            "last_after_last_rate": (last_after_last_n / last_after_last_d * 100) if last_after_last_d > 0 else None,
            "last_after_last_samples": last_after_last_d,
        })
    streaks = df_raw.groupby("name", group_keys=False).apply(_compute_streaks).reset_index()

    # --- ベスト100半荘 ---
    W_ = 100
    def _compute_best_window(group):
        g = group.sort_values(["dt", "game_no"]).reset_index(drop=True)
        n = len(g)
        if n < W_:
            return pd.Series({"best100_avg": None})
        ranks = g["rank"].tolist()
        window_sum = sum(ranks[:W_])
        best_avg = window_sum / W_
        for i in range(1, n - W_ + 1):
            window_sum += ranks[i + W_ - 1] - ranks[i - 1]
            avg = window_sum / W_
            if avg < best_avg:
                best_avg = avg
        return pd.Series({"best100_avg": best_avg})
    best_windows = df_raw.groupby("name", group_keys=False).apply(_compute_best_window).reset_index()

    # --- 基本 stats ---
    stats = df_raw.groupby("name").agg(
        games=("rank", "count"),
        avg_rank=("rank", "mean"),
        first_count=("rank", lambda x: (x == 1).sum()),
        third_count=("rank", lambda x: (x == 3).sum()),
    ).reset_index()
    stats = stats.merge(streaks, on="name", how="left")
    stats = stats.merge(best_windows, on="name", how="left")
    stats["top_rate"] = (stats["first_count"] / stats["games"]) * 100
    stats["second_rate"] = (stats["second_count"] / stats["games"]) * 100
    stats["last_avoid_rate"] = ((stats["games"] - stats["third_count"]) / stats["games"]) * 100

    for tt in ["A客", "AS", "B客", "BS"]:
        df_type = df_raw[df_raw["player_type"] == tt]
        if not df_type.empty:
            ts = df_type.groupby("name").agg(
                **{f"avg_rank_{tt}": ("rank", "mean"), f"games_{tt}": ("rank", "count")}
            ).reset_index()
            stats = stats.merge(ts, on="name", how="left")
    for sk in ["A", "B", "C"]:
        df_seat = df_raw[df_raw["seat"] == sk]
        if not df_seat.empty:
            ss = df_seat.groupby("name").agg(
                **{f"avg_rank_seat_{sk}": ("rank", "mean"), f"games_seat_{sk}": ("rank", "count")}
            ).reset_index()
            stats = stats.merge(ss, on="name", how="left")

    stats["cat"] = stats["name"].apply(lambda x: "staff" if str(x).lower().endswith("s") else "guest")

    # レーティング
    df_rating = load_ratings_effective()
    if df_rating is not None and not df_rating.empty:
        df_r_slim = df_rating[["名前", "レート", "対局数", "段位Index", "段位pt"]].rename(columns={"名前": "name"})
        stats = stats.merge(df_r_slim, on="name", how="left")

    # ランキング項目定義 (8項目)
    # 【対象】※レーティング・段位は除外(それぞれ専用タブがあるため)
    #  1. 📊 打数
    #  2. 🥇 平均着順 (総合)
    #  3. 👑 トップ率
    #  4. 🛡 ラス回避率
    #  5. 🔥 最長連勝
    #  6. 🛡️ 最長連続ラス回避
    #  7. ⭐ 5連勝以上回数
    #  8. 🌟 ベスト100半荘
    def build_ranking_defs(stats_cat):
        # (col, label, ascending, filter_fn, value_formatter)
        return [d for d in [
            # 基本統計
            ("games", "📊 打数", False,
             lambda df: df[df["games"].fillna(0) >= 1],
             lambda v: f"{int(v)}戦"),
            ("avg_rank", "🥇 平均着順", True,
             lambda df: df[df["games"].fillna(0) >= min_games],
             lambda v: f"{v:.3f}"),
            ("top_rate", "👑 トップ率", False,
             lambda df: df[df["games"].fillna(0) >= min_games],
             lambda v: f"{v:.1f}%"),
            ("last_avoid_rate", "🛡 ラス回避率", False,
             lambda df: df[df["games"].fillna(0) >= min_games],
             lambda v: f"{v:.1f}%"),
            # 連続系 (スコア0は対象外)
            ("max_win_streak", "🔥 最長連勝", False,
             lambda df: df[df["max_win_streak"].fillna(0) > 0],
             lambda v: f"{int(v)}連勝"),
            ("max_last_avoid_streak", "🛡️ 最長連続ラス回避", False,
             lambda df: df[df["max_last_avoid_streak"].fillna(0) > 0],
             lambda v: f"{int(v)}連続"),
            ("five_win_count", "⭐ 5連勝以上回数", False,
             lambda df: df[df["five_win_count"].fillna(0) > 0],
             lambda v: f"{int(v)}回"),
            # ベスト100半荘
            ("best100_avg", "🌟 ベスト100半荘", True,
             lambda df: df[df["best100_avg"].notna()],
             lambda v: f"{v:.3f}"),
        ] if d is not None]

    result = {"guest": [], "staff": []}
    for cat_key in ["guest", "staff"]:
        stats_cat = stats[stats["cat"] == cat_key].copy()
        if stats_cat.empty:
            continue

        # 各プレイヤーの合計ptとbreakdown
        pt_totals = {}  # name -> total pt
        breakdowns = {}  # name -> [{"項目", "順位", "pt", "値"}, ...]

        ranking_defs = build_ranking_defs(stats_cat)
        for col, label, ascending, filter_fn, value_formatter in ranking_defs:
            if col not in stats_cat.columns:
                continue
            df_r = stats_cat.copy()
            if filter_fn is not None:
                try:
                    df_r = filter_fn(df_r)
                except Exception:
                    continue
            df_r = df_r[df_r[col].notna()]
            if df_r.empty:
                continue
            # 同率順位で順位付け (標準競争順位: 1,2,2,4方式)
            df_r = df_r.sort_values(col, ascending=ascending).reset_index(drop=True)
            df_r["_順位"] = df_r[col].rank(method="min", ascending=ascending).astype(int)
            # 順位が10以下のプレイヤーにpt付与 (同率は同じ順位・同じpt)
            for row_r in _rows(df_r):
                rank_pos = int(row_r["_順位"])
                if rank_pos > 10:
                    continue
                pt = _rank_to_pt(rank_pos)
                if pt <= 0:
                    continue
                name = row_r["name"]
                # 実際のスコア値をフォーマット
                raw_val = row_r[col]
                try:
                    val_str = value_formatter(raw_val)
                except Exception:
                    val_str = str(raw_val)
                pt_totals[name] = pt_totals.get(name, 0) + pt
                if name not in breakdowns:
                    breakdowns[name] = []
                breakdowns[name].append({
                    "項目": label, "順位": rank_pos, "pt": pt, "値": val_str,
                })

        # 合計ptでソート
        cat_result = []
        for name, total_pt in pt_totals.items():
            cat_result.append({
                "name": name,
                "total_pt": total_pt,
                "breakdown": sorted(breakdowns.get(name, []),
                                    key=lambda x: (x["順位"], x["項目"])),
            })
        cat_result.sort(key=lambda x: -x["total_pt"])
        result[cat_key] = cat_result

    return result


@_memo_by_data
def compute_period_basic_stats(from_dt=None, until_dt=None, min_games=1):
    """
    指定期間の全成績statsを計算する (月間成績ランキング用・ランキングタブと同項目)。

    Args:
        from_dt, until_dt: 期間フィルタ (Timestamp or None)
        min_games: この打数未満のプレイヤーは除外

    Returns: dict {"guest": DataFrame, "staff": DataFrame}
        各DataFrameはランキングタブと同じ全項目の列を持つ
    """
    df = load_score_data_effective()
    if df is None or df.empty:
        return {"guest": pd.DataFrame(), "staff": pd.DataFrame()}

    # 期間フィルタ
    if from_dt is not None or until_dt is not None:
        df = df.copy()
        if "日時Obj" in df.columns:
            if from_dt is not None:
                df = df[df["日時Obj"] >= pd.Timestamp(from_dt)]
            if until_dt is not None:
                df = df[df["日時Obj"] <= pd.Timestamp(until_dt)]
        if df.empty:
            return {"guest": pd.DataFrame(), "staff": pd.DataFrame()}

    # records生成
    df_raw = _build_score_records(df, dt_first=True)
    if df_raw.empty:
        return {"guest": pd.DataFrame(), "staff": pd.DataFrame()}

    # --- ストリーク統計 ---
    def _compute_streaks(group):
        g = group.sort_values(["dt", "game_no"])
        ranks = g["rank"].tolist()
        dts = g["dt"].tolist()
        day_keys = g["date"].tolist() if "date" in g.columns else [None] * len(ranks)
        max_win = max_last = max_second = 0
        max_last_avoid = max_no_top = 0
        three_win = four_win = five_win = 0
        second_total = ranks.count(2)
        top_after_top_d = top_after_top_n = 0
        sec_after_sec_d = sec_after_sec_n = 0
        last_after_last_d = last_after_last_n = 0
        spans = {"win": (None, None), "last": (None, None), "second": (None, None),
                 "last_avoid": (None, None), "no_top": (None, None)}
        for i in range(len(ranks) - 1):
            if day_keys[i] != day_keys[i + 1]:
                continue
            cur_r = ranks[i]
            next_r = ranks[i + 1]
            if cur_r == 1:
                top_after_top_d += 1
                if next_r == 1: top_after_top_n += 1
            elif cur_r == 2:
                sec_after_sec_d += 1
                if next_r == 2: sec_after_sec_n += 1
            elif cur_r == 3:
                last_after_last_d += 1
                if next_r == 3: last_after_last_n += 1
        cur_win = cur_last = cur_second = 0
        cur_last_avoid = cur_no_top = 0
        prev_day = None
        for idx, r in enumerate(ranks):
            # 日が変わったら連続カウンタをリセット (単日記録のみ採用)
            cur_day = day_keys[idx] if idx < len(day_keys) else None
            if prev_day is not None and cur_day != prev_day:
                cur_win = cur_last = cur_second = 0
                cur_last_avoid = cur_no_top = 0
            prev_day = cur_day

            if r == 1:
                cur_win += 1
                cur_last = cur_second = 0
                if cur_win == 3: three_win += 1
                if cur_win == 4: four_win += 1
                if cur_win == 5: five_win += 1
            elif r == 2:
                cur_second += 1
                cur_win = cur_last = 0
            elif r == 3:
                cur_last += 1
                cur_win = cur_second = 0
            else:
                cur_win = cur_last = cur_second = 0
            if cur_win > max_win:
                max_win = cur_win
                spans["win"] = (idx - cur_win + 1, idx)
            if cur_last > max_last:
                max_last = cur_last
                spans["last"] = (idx - cur_last + 1, idx)
            if cur_second > max_second:
                max_second = cur_second
                spans["second"] = (idx - cur_second + 1, idx)
            if r in (1, 2):
                cur_last_avoid += 1
                if cur_last_avoid > max_last_avoid:
                    max_last_avoid = cur_last_avoid
                    spans["last_avoid"] = (idx - cur_last_avoid + 1, idx)
            else:
                cur_last_avoid = 0
            if r in (2, 3):
                cur_no_top += 1
                if cur_no_top > max_no_top:
                    max_no_top = cur_no_top
                    spans["no_top"] = (idx - cur_no_top + 1, idx)
            else:
                cur_no_top = 0

        def _span_label(key):
            s, e = spans[key]
            if s is None or e is None or s >= len(dts) or e >= len(dts):
                return ""
            try:
                d1 = pd.to_datetime(dts[s])
                d2 = pd.to_datetime(dts[e])
                if d1.date() == d2.date():
                    return d1.strftime("%m/%d")
                return f"{d1.strftime('%m/%d')}〜{d2.strftime('%m/%d')}"
            except Exception:
                return ""

        return pd.Series({
            "max_win_streak": max_win, "max_last_streak": max_last,
            "max_second_streak": max_second, "max_last_avoid_streak": max_last_avoid,
            "max_no_top_streak": max_no_top,
            "three_win_count": three_win,
            "four_win_count": four_win, "five_win_count": five_win,
            "five_win_rate": (five_win / len(ranks) * 100) if len(ranks) > 0 else None,
            "five_win_samples": len(ranks),
            "second_count": second_total,
            "top_after_top_rate": (top_after_top_n / top_after_top_d * 100) if top_after_top_d > 0 else None,
            "top_after_top_samples": top_after_top_d,
            "second_after_second_rate": (sec_after_sec_n / sec_after_sec_d * 100) if sec_after_sec_d > 0 else None,
            "second_after_second_samples": sec_after_sec_d,
            "last_after_last_rate": (last_after_last_n / last_after_last_d * 100) if last_after_last_d > 0 else None,
            "last_after_last_samples": last_after_last_d,
            "max_win_streak_date": _span_label("win"),
            "max_last_streak_date": _span_label("last"),
            "max_second_streak_date": _span_label("second"),
            "max_last_avoid_streak_date": _span_label("last_avoid"),
            "max_no_top_streak_date": _span_label("no_top"),
        })
    streaks = df_raw.groupby("name", group_keys=False).apply(_compute_streaks).reset_index()

    # --- ベスト100半荘 ---
    W_ = 100
    def _compute_best_window(group):
        g = group.sort_values(["dt", "game_no"]).reset_index(drop=True)
        n = len(g)
        if n < W_:
            return pd.Series({"best100_avg": None})
        ranks = g["rank"].tolist()
        window_sum = sum(ranks[:W_])
        best_avg = window_sum / W_
        for i in range(1, n - W_ + 1):
            window_sum += ranks[i + W_ - 1] - ranks[i - 1]
            avg = window_sum / W_
            if avg < best_avg:
                best_avg = avg
        return pd.Series({"best100_avg": best_avg})
    best_windows = df_raw.groupby("name", group_keys=False).apply(_compute_best_window).reset_index()

    # --- 基本 stats ---
    stats = df_raw.groupby("name").agg(
        games=("rank", "count"),
        avg_rank=("rank", "mean"),
        first_count=("rank", lambda x: (x == 1).sum()),
        third_count=("rank", lambda x: (x == 3).sum()),
    ).reset_index()
    stats = stats.merge(streaks, on="name", how="left")
    stats = stats.merge(best_windows, on="name", how="left")
    stats["top_rate"] = (stats["first_count"] / stats["games"]) * 100
    stats["second_rate"] = (stats["second_count"] / stats["games"]) * 100
    stats["last_avoid_rate"] = ((stats["games"] - stats["third_count"]) / stats["games"]) * 100

    # タイプ別・席別
    for tt in ["A客", "AS", "B客", "BS"]:
        df_type = df_raw[df_raw["player_type"] == tt]
        if not df_type.empty:
            ts = df_type.groupby("name").agg(
                **{f"avg_rank_{tt}": ("rank", "mean"), f"games_{tt}": ("rank", "count")}
            ).reset_index()
            stats = stats.merge(ts, on="name", how="left")
    for sk in ["A", "B", "C"]:
        df_seat = df_raw[df_raw["seat"] == sk]
        if not df_seat.empty:
            ss_ = df_seat.groupby("name").agg(
                **{f"avg_rank_seat_{sk}": ("rank", "mean"), f"games_seat_{sk}": ("rank", "count")}
            ).reset_index()
            stats = stats.merge(ss_, on="name", how="left")

    stats["cat"] = stats["name"].apply(lambda x: "staff" if str(x).lower().endswith("s") else "guest")
    # 名前の括弧内を除去
    stats["name"] = stats["name"].astype(str).str.replace(r'[（\(].*?[）\)]', '', regex=True)

    # 規定打数フィルタ
    stats = stats[stats["games"] >= min_games]

    return {
        "guest": stats[stats["cat"] == "guest"].copy(),
        "staff": stats[stats["cat"] == "staff"].copy(),
    }


def get_available_months():
    """
    対局データが存在する月のリストを返す (新しい順)。
    Returns: [("2026-03", "2026年03月"), ...] (str, 表示名) のタプルリスト
    """
    df = load_score_data_effective()
    if df is None or df.empty or "日時Obj" not in df.columns:
        return []
    df_valid = df[df["日時Obj"].notna()].copy()
    if df_valid.empty:
        return []
    df_valid["年月"] = df_valid["日時Obj"].dt.to_period("M")
    all_months = sorted(df_valid["年月"].unique(), reverse=True)
    result = []
    for ym in all_months:
        ym_str = str(ym)
        try:
            disp = ym.strftime("%Y年%m月")
        except:
            disp = ym_str
        result.append((ym_str, disp))
    return result


def compute_monthly_ranking_points(min_games=20, top_n=3):
    """
    全月について、その月のランキングPT総合を計算し、各月のTOP N を返す。

    Args:
        min_games: 各月内での規定打数 (デフォルト10戦)
        top_n: 各月のTOP何位まで返すか (デフォルト3)

    Returns: dict {
        "months": ["2026-01", "2026-02", ...],  # 新しい順
        "data": {
            "2026-01": {
                "guest": [{"name", "total_pt", "breakdown": [...]}, ...],
                "staff": [同上],
            },
            ...
        }
    }
    """
    df = load_score_data_effective()
    if df is None or df.empty or "日時Obj" not in df.columns:
        return {"months": [], "data": {}}

    # 対局が存在する月を全て抽出
    df_valid = df[df["日時Obj"].notna()].copy()
    if df_valid.empty:
        return {"months": [], "data": {}}
    df_valid["年月"] = df_valid["日時Obj"].dt.to_period("M")
    all_months = sorted(df_valid["年月"].unique(), reverse=True)  # 新しい順

    result = {"months": [], "data": {}}
    for ym in all_months:
        # その月の開始・終了日時
        from_dt = pd.Timestamp(ym.start_time)
        until_dt = pd.Timestamp(ym.end_time)
        ym_str = str(ym)  # "2026-01" 形式

        # その月のランキングPT総合を計算
        month_result = compute_ranking_points_all(
            min_games=min_games,
            from_dt=from_dt,
            until_dt=until_dt,
        )

        # TOP Nだけ抽出
        top_data = {
            "guest": month_result["guest"][:top_n],
            "staff": month_result["staff"][:top_n],
        }
        # 空の月はスキップ (両カテゴリともエントリなし)
        if not top_data["guest"] and not top_data["staff"]:
            continue

        result["months"].append(ym_str)
        result["data"][ym_str] = top_data

    return result

def _sheet_cell(v):
    """シートに書く値 (23069.0 → 23069、空 → "")"""
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return ""
    if isinstance(v, (pd.Timestamp, datetime)):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if hasattr(v, "item"):
        return _sheet_cell(v.item())
    return v


def save_deleted_copies(df_rows, infos):
    """
    消す回を deleted_scores に1行ずつ追記する (入力アプリの「消した回を元に戻す」で戻せるように。2026-12-08〜)。
    シートが無ければ作る。列は 削除日時・削除の詳細 + EXPECTED_COLS (入力アプリの DELETED_COLS と同じ)。
    """
    if df_rows is None or df_rows.empty:
        return
    import gspread
    sh = _get_spreadsheet()
    try:
        ws = sh.worksheet(SHEET_DELETED)
        header = [str(h).strip() for h in ws.row_values(1)]
    except gspread.exceptions.WorksheetNotFound:
        ws = sh.add_worksheet(title=SHEET_DELETED, rows=200, cols=len(DELETED_COLS))
        ws.update([DELETED_COLS], "A1")
        header = list(DELETED_COLS)
    missing = [c for c in DELETED_COLS if c not in header]
    if missing:
        raise RuntimeError(f"'{SHEET_DELETED}' シートに列が見つかりません: {missing}")
    now = datetime.now(timezone(timedelta(hours=9), 'JST')).strftime("%Y-%m-%d %H:%M:%S")
    for r in df_rows.to_dict("records"):
        r = {**{c: r.get(c, "") for c in EXPECTED_COLS},
             "削除日時": now, "削除の詳細": f"メインアプリ {infos.get(r.get('GameNo'), '')}"}
        ws.append_row([_sheet_cell(r.get(h, "")) for h in header],
                      value_input_option="USER_ENTERED", table_range="A1")


def commit_buffer_to_sheet():
    """
    バッファに溜まった全変更をスプレッドシートに一括反映する。
    成功時: バッファクリアして True
    失敗時: バッファ保持して False
    """
    changes = load_pending_changes()
    if not changes:
        return True

    # 最新データを取得
    try:
        df_latest = load_score_data_fresh()
    except Exception as e:
        st.error(f"最新データの取得に失敗しました: {e}")
        return False

    # 削除適用 (消す前に、消す行を丸ごと deleted_scores に写す。写せなければ保存しない)
    delete_ids = [e["target_game_no"] for e in changes if e["type"] == "delete"]
    if delete_ids and not df_latest.empty:
        infos = {e["target_game_no"]: e.get("info", "") for e in changes if e["type"] == "delete"}
        try:
            save_deleted_copies(df_latest[df_latest["GameNo"].isin(delete_ids)], infos)
        except Exception as e:
            st.error(f"消す回の控えを保存できなかったので、保存を中止しました（未保存のまま残っています）: {e}")
            return False
        df_latest = df_latest[~df_latest["GameNo"].isin(delete_ids)]

    # 更新適用
    for e in changes:
        if e["type"] == "update":
            target = e["target_game_no"]
            if not df_latest.empty and target in df_latest["GameNo"].values:
                idx_pos = df_latest[df_latest["GameNo"] == target].index[0]
                for col, val in e["data"].items():
                    if col in df_latest.columns:
                        df_latest.loc[idx_pos, col] = val

    # 新規追加適用 (GameNoを正の値で発番し直す)
    if not df_latest.empty and "GameNo" in df_latest.columns:
        max_no_series = pd.to_numeric(df_latest["GameNo"], errors='coerce').fillna(0)
        max_no = int(max_no_series[max_no_series > 0].max()) if (max_no_series > 0).any() else 0
    else:
        max_no = 0

    add_rows = []
    add_log_entries = []
    for e in changes:
        if e["type"] == "add":
            max_no += 1
            row = {c: e["data"].get(c, "") for c in EXPECTED_COLS}
            row["GameNo"] = max_no
            add_rows.append(row)
            add_log_entries.append({
                "real_game_no": max_no,
                "detail": e["data"].get("_log_detail", f"新規: {row.get('TableNo','?')}卓"),
            })
    if add_rows:
        df_add = pd.DataFrame(add_rows)
        if df_latest.empty:
            df_latest = df_add
        else:
            df_latest = pd.concat([df_latest[EXPECTED_COLS], df_add], ignore_index=True)

    # 保存
    try:
        save_score_data(df_latest)
    except Exception as e:
        st.error(f"保存に失敗しました: {e}")
        return False

    # ログを一括書き込み
    try:
        conn = get_conn()
        try:
            df_log = fetch_data_fresh(conn, SHEET_LOG)
        except:
            df_log = pd.DataFrame(columns=["日時", "操作", "GameNo", "詳細"])
        jst_now = datetime.now(timezone(timedelta(hours=9), 'JST')).strftime("%Y-%m-%d %H:%M:%S")
        new_log_rows = []
        for e in changes:
            if e["type"] == "update":
                new_log_rows.append({
                    "日時": jst_now,
                    "操作": "修正",
                    "GameNo": e["target_game_no"],
                    "詳細": e.get("detail", ""),
                })
            elif e["type"] == "delete":
                new_log_rows.append({
                    "日時": jst_now,
                    "操作": "削除",
                    "GameNo": e["target_game_no"],
                    "詳細": e.get("info", ""),
                })
        for entry in add_log_entries:
            new_log_rows.append({
                "日時": jst_now,
                "操作": "新規登録",
                "GameNo": entry["real_game_no"],
                "詳細": entry["detail"],
            })
        if new_log_rows:
            df_log = pd.concat([df_log, pd.DataFrame(new_log_rows)], ignore_index=True)
            conn.update(worksheet=SHEET_LOG, data=df_log)
            fetch_data_cached.clear()
    except Exception as e:
        st.warning(f"ログの保存に一部失敗しました: {e}")

    # バッファクリア
    buffer_clear()

    # レーティングを再計算して保存 (時間がかかる可能性あり)
    try:
        recompute_and_save_ratings()
        # レーティングキャッシュもクリア
        load_ratings_effective.clear()
    except Exception as e:
        st.warning(f"レーティング再計算に失敗しました: {e}")

    return True

# ==========================================
# 3. 集計関数 (元のまま)
# ==========================================

def calculate_set_summary(subset_df):
    target_types = ["A客", "B客", "AS", "BS"]
    type_stats = {t: 0 for t in target_types}
    FEE_MAP = GAME_FEE_TABLE   # ゲーム代の枚数は GAME_FEE_TABLE に1本化 (以前はここだけ B客 5枚になっていた)
    total_fee = 0
    for row in _rows(subset_df):
        w_type = None
        try:
            r_a = int(float(row["A着順"]))
            r_b = int(float(row["B着順"]))
            r_c = int(float(row["C着順"]))
        except:
            r_a, r_b, r_c = 0, 0, 0
        if r_a == 1: w_type = row["Aタイプ"]
        elif r_b == 1: w_type = row["Bタイプ"]
        elif r_c == 1: w_type = row["Cタイプ"]
        if w_type in target_types:
            type_stats[w_type] += 1
            if w_type in FEE_MAP: total_fee += FEE_MAP[w_type]
        total_fee -= note_discount(row["備考"])
    return total_fee, type_stats

def render_paper_sheet(df):
    if df.empty:
        st.info("データがありません")
        return

    # 卓ごとに1つの表 (セットの表示は 2026-12-05 にやめた。SetNo の列は残っている)
    groups = df.groupby("TableNo")
    sorted_keys = sorted(groups.groups.keys())

    for key in sorted_keys:
        table_no = key
        subset = groups.get_group(key).sort_values(["論理日付", "DailyNo"] if "論理日付" in df.columns else "DailyNo")
        if subset.empty: continue

        fee, stats = calculate_set_summary(subset)

        html = f'''
        <table class="score-sheet">
            <thead>
                <tr class="set-header">
                    <td colspan="6">📄 {int(table_no)}卓</td>
                </tr>
                <tr>
                    <th style="width:5%">No</th>
                    <th style="width:9%">時刻</th>
                    <th style="width:24%">A席</th>
                    <th style="width:24%">B席</th>
                    <th style="width:24%">C席</th>
                    <th style="width:14%">備考</th>
                </tr>
            </thead>
            <tbody>'''

        last_names = {"A": None, "B": None, "C": None}

        for row in _rows(subset):
            ranks_html_list = []
            try:
                dt_obj = pd.to_datetime(row["日時"])
                time_str = dt_obj.strftime("%H:%M")
            except: time_str = ""

            for p_char in ["A", "B", "C"]:
                try:
                    r_float = float(row[f"{p_char}着順"])
                    rank_val = str(int(r_float))
                except: rank_val = "0"

                is_1st = (rank_val == "1")
                is_special = bool(note_tags(row["備考"])) and is_1st
                td_class = ' class="cell-top"' if is_1st else ""

                if is_special:
                    rank_span = f'<span class="rank-num"><span class="rank-special">❶</span></span>'
                else:
                    char_map = {"1": "①", "2": "②", "3": "③"}
                    d_char = char_map.get(rank_val, rank_val)
                    color = "#1f4d3a" if is_1st else ("#56605a" if rank_val == "3" else "#1d2320")
                    rank_span = f'<span class="rank-num" style="color:{color};">{d_char}</span>'

                p_name = row[f"{p_char}さん"]
                p_type = row[f"{p_char}タイプ"]
                type_colors = {"A客": "#274f85", "B客": "#8f4718", "AS": "#24633f", "BS": "#9a2f2f"}
                type_color = type_colors.get(p_type, "#56605a")

                if p_name == last_names[p_char]:
                    display_text = ""
                else:
                    display_text = f"{p_name}<span style='font-size:10px;color:{type_color};margin-left:4px;background:rgba(20,40,30,0.07);padding:1px 5px;border-radius:3px;'>{p_type}</span>"
                    last_names[p_char] = p_name

                cell_content = f'<div style="display:flex;justify-content:space-between;align-items:center;padding:0 4px;"><span>{display_text}</span>{rank_span}</div>'
                ranks_html_list.append(f'<td{td_class}>{cell_content}</td>')

            note_txt = row["備考"] if row["備考"] else ""
            note_color = "#9a2f2f" if note_txt else "transparent"
            html += f'<tr><td style="color:#56605a;font-size:12px;">{row["DailyNo"]}</td><td style="color:#56605a;font-size:12px;">{time_str}</td>{ranks_html_list[0]}{ranks_html_list[1]}{ranks_html_list[2]}<td style="color:{note_color};font-size:11px;font-weight:700;">{note_txt}</td></tr>'

        fee_color = "#24633f" if fee >= 0 else "#9a2f2f"
        html += f'''<tr class="summary-row">
            <td colspan="2" style="text-align:right;color:#56605a;font-size:12px;">合計</td>
            <td>ゲーム代: <span style="font-size:18px;color:{fee_color};">{fee}</span> 枚</td>
            <td colspan="3" style="font-size:11px;text-align:left;color:#56605a;">
                A客:{stats["A客"]} / B客:{stats["B客"]} / AS:{stats["AS"]} / BS:{stats["BS"]}
            </td>
        </tr></tbody></table>'''

        st.markdown(_html(html), unsafe_allow_html=True)

# ==========================================
# 4. UI ユーティリティ (改善版)
# ==========================================

# 改善: 永続的なトップナビゲーション
NAV_ITEMS = [
    ("🏠", "ホーム", "home"),
    ("👤", "個人", "personal"),
    ("📊", "データ", "history"),
    ("🏆", "順位", "ranking"),
    ("📅", "月間PT", "monthly"),
    ("📆", "着順表", "sheets"),
    ("💴", "収支", "profitpt"),
]

def render_top_nav(current_page):
    """全ページ共通の上部ナビゲーション (ホーム以外で表示)"""
    # versus2/versus3 はデータ系ページなので、トップナビ上では「データ」をアクティブ表示にする
    display_active = current_page
    if current_page in ("versus2", "versus3"):
        display_active = "history"

    # スマホでは横1列 (はみ出す分は横スクロール)。CSS は .st-key-topnav
    with st.container(key="topnav"):
        cols = st.columns(len(NAV_ITEMS), gap="small")
        for i, (icon, label, page) in enumerate(NAV_ITEMS):
            with cols[i]:
                is_current = (page == display_active)
                if is_current:
                    # 今いるページ: 押せない札 (ボタンと同じ高さ)
                    st.markdown(f'<div class="nav-current">{icon} {label}</div>', unsafe_allow_html=True)
                else:
                    if st.button(f"{icon} {label}", key=f"nav_{page}", use_container_width=True):
                        st.session_state["page"] = page
                        st.rerun()

def section_title(icon, text):
    """セクションタイトル"""
    st.markdown(
        f'<div class="section-title"><span class="section-icon">{icon}</span>{text}</div>',
        unsafe_allow_html=True
    )

def render_dan_badge(dan_name, dan_color, size="normal"):
    """段位バッジHTML"""
    if size == "large":
        fs = "1.15rem"; padding = "5px 14px"; radius = "8px"
    elif size == "small":
        fs = "0.75rem"; padding = "2px 8px"; radius = "4px"
    else:
        fs = "0.9rem"; padding = "3px 10px"; radius = "6px"
    return f'''<span style="background:{dan_color}22;color:{dan_color};
              border:1px solid {dan_color};padding:{padding};border-radius:{radius};
              font-weight:800;font-size:{fs};letter-spacing:0.03em;
              display:inline-block;">{dan_name}</span>'''

def render_rating_card(name, rating_info):
    """レーティング情報カード (累積pt方式対応)"""
    if rating_info is None:
        return
    dan_name = rating_info["段位名"]
    dan_color = rating_info["段位色"]
    rate = rating_info["レート"]
    games = rating_info["対局数"]
    cumulative_pts = rating_info["段位pt"]  # 累積pt
    next_threshold = rating_info["昇段まで"]  # 次段位の閾値 (累積pt基準)
    dan_idx = rating_info.get("段位Index", 0)

    # 現段位の閾値
    current_threshold = DAN_TABLE[dan_idx][1] if dan_idx < len(DAN_TABLE) else -99999

    # 進捗計算: (累積pt - 現段位閾値) / (次段位閾値 - 現段位閾値) * 100
    if next_threshold > 0 and next_threshold > current_threshold:
        span = next_threshold - current_threshold
        progress_pts = cumulative_pts - current_threshold
        progress = max(0, min(100, progress_pts / span * 100))
        remaining = max(0, next_threshold - cumulative_pts)
        show_progress = True
    else:
        progress = 100
        remaining = 0
        show_progress = False

    st.markdown(f"""
    <div style="background:linear-gradient(135deg, var(--bg-card) 0%, {dan_color}15 100%);
                border:1px solid {dan_color};border-radius:var(--radius);
                padding:1rem 1.3rem;margin-bottom:1rem;">
        <div style="display:flex;align-items:center;gap:1rem;flex-wrap:wrap;margin-bottom:0.7rem;">
            <div>{render_dan_badge(dan_name, dan_color, size="large")}</div>
            <div style="flex:1;">
                <div style="font-size:0.7rem;color:var(--text-muted);letter-spacing:0.08em;
                            font-weight:600;">レート</div>
                <div style="font-family:'Zen Kaku Gothic New';font-size:1.8rem;font-weight:900;
                            color:{dan_color};line-height:1;">R{rate:.1f}</div>
            </div>
            <div style="text-align:right;color:var(--text-muted);font-size:0.85rem;">
                対局数<br>
                <span style="font-size:1.1rem;color:var(--text-primary);font-weight:700;">{games}</span> 戦
            </div>
        </div>
        <div style="background:rgba(20,40,30,0.04);border-radius:6px;height:8px;overflow:hidden;">
            <div style="width:{progress}%;height:100%;background:linear-gradient(90deg, {dan_color} 0%, {dan_color}aa 100%);"></div>
        </div>
        <div style="display:flex;justify-content:space-between;margin-top:5px;font-size:0.75rem;color:var(--text-muted);">
            <span>累積pt: {cumulative_pts:.0f}{f' / {next_threshold}' if show_progress else ''}</span>
            <span>{'昇段まで ' + str(int(remaining)) + ' pt' if show_progress else '最上位段位'}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_recent_rating_history(player_name, last_n=10):
    """指定プレイヤーの直近N戦のレーティング変動履歴を表示"""
    history = get_player_rating_history(player_name, last_n=last_n)
    if not history:
        st.info(f"「{display_name(player_name)}」の対局履歴がありません")
        return

    n = len(history)

    # --- サマリ ---
    total_delta = sum(h["変動pt"] for h in history)
    avg_delta = total_delta / n
    plus_count = sum(1 for h in history if h["変動pt"] > 0)
    minus_count = sum(1 for h in history if h["変動pt"] < 0)
    avg_rank = sum(h["自着順"] for h in history) / n
    top_count = sum(1 for h in history if h["自着順"] == 1)

    # 合計変動の色
    total_color = "var(--green)" if total_delta > 0 else "var(--red)" if total_delta < 0 else "var(--text-primary)"
    total_sign = "+" if total_delta > 0 else ""

    st.markdown(f"""
    <div style="background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);
                padding:0.9rem 1.2rem;margin-bottom:0.8rem;
                display:flex;gap:1.5rem;flex-wrap:wrap;align-items:center;">
        <div>
            <div style="font-size:0.7rem;color:var(--text-muted);letter-spacing:0.05em;">直近{n}戦の変動</div>
            <div style="font-size:1.6rem;font-weight:900;font-family:'Zen Kaku Gothic New';
                        color:{total_color};line-height:1.1;">{total_sign}{total_delta:.1f}</div>
        </div>
        <div style="border-left:1px solid var(--border);padding-left:1.2rem;">
            <div style="font-size:0.7rem;color:var(--text-muted);">平均変動</div>
            <div style="font-size:1.1rem;font-weight:700;color:var(--text-primary);">
                {'+' if avg_delta > 0 else ''}{avg_delta:.2f}pt/戦
            </div>
        </div>
        <div style="border-left:1px solid var(--border);padding-left:1.2rem;">
            <div style="font-size:0.7rem;color:var(--text-muted);">平均着順</div>
            <div style="font-size:1.1rem;font-weight:700;color:var(--text-primary);">{avg_rank:.2f}</div>
        </div>
        <div style="border-left:1px solid var(--border);padding-left:1.2rem;">
            <div style="font-size:0.7rem;color:var(--text-muted);">プラス / マイナス</div>
            <div style="font-size:1.0rem;font-weight:700;">
                <span style="color:var(--green);">{plus_count}戦</span>
                <span style="color:var(--text-muted);"> / </span>
                <span style="color:var(--red);">{minus_count}戦</span>
            </div>
        </div>
        <div style="border-left:1px solid var(--border);padding-left:1.2rem;">
            <div style="font-size:0.7rem;color:var(--text-muted);">トップ数</div>
            <div style="font-size:1.1rem;font-weight:700;color:var(--accent);">{top_count}回</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 直近の着順を牌の形で並べる (左が古く、右が新しい)
    tiles = "".join(rank_tile(h["自着順"]) for h in reversed(history))
    st.markdown(f'<div class="rk-caption">直近{n}回の着順（右が新しい）</div><div class="rk-row">{tiles}</div>',
                unsafe_allow_html=True)

    # --- 詳細テーブル ---
    # スマホで横にはみ出さないよう4列にまとめる (回・日時・着順 / 対戦相手 / レート変動 / 段位)
    html = '<table class="stats-table" style="width:100%;font-size:0.85rem;">'
    html += """<thead><tr>
        <th>回・着順</th>
        <th style="text-align:left;">対戦相手 (レート)</th>
        <th>変動</th>
        <th>段位</th>
    </tr></thead><tbody>"""

    for i, h in enumerate(history):
        # 日時表示
        try:
            dt_str = pd.to_datetime(h["日時"]).strftime("%m/%d<br>%H:%M")
        except:
            dt_str = str(h["日時"])[:16]

        # 変動色
        delta = h["変動pt"]
        if delta > 0:
            delta_color = "var(--green)"
            delta_sign = "+"
        elif delta < 0:
            delta_color = "var(--red)"
            delta_sign = ""
        else:
            delta_color = "var(--text-primary)"
            delta_sign = ""

        # 着順表示 (牌の形)
        my_rank_emoji = rank_tile(h["自着順"])
        my_rank_color = ("var(--accent)" if h["自着順"] == 1
                        else "var(--text-primary)" if h["自着順"] == 2
                        else "var(--red)")

        # 対戦相手表示 (レート順ソート済)
        opp_parts = []
        for opp in h["対戦相手"]:
            opp_rank_emoji = rank_tile(opp["着順"], small=True)
            opp_rank_color = ("var(--accent)" if opp["着順"] == 1
                             else "var(--text-primary)" if opp["着順"] == 2
                             else "var(--red)")
            opp_parts.append(
                f'<span style="display:block;">'
                f'<span style="color:{opp_rank_color};">{opp_rank_emoji}</span> '
                f'<span style="font-weight:600;">{html_escape(display_name(opp["名前"]))}</span> '
                f'<span style="color:var(--text-muted);font-size:0.8rem;">(R{opp["レート"]:.0f})</span>'
                f'</span>'
            )
        opp_html = "".join(opp_parts)

        # 段位変化表示
        dan_html = f'<span style="color:{h["終了段位色"]};font-weight:700;font-size:0.85rem;">{h["終了段位名"]}</span>'
        if h["段位変化"] > 0:
            dan_html = f'⬆{dan_html}'
        elif h["段位変化"] < 0:
            dan_html = f'⬇{dan_html}'

        row_bg = "rgba(47,122,82,0.05)" if delta > 0 else "rgba(178,59,59,0.05)" if delta < 0 else "transparent"

        html += f'''<tr style="background:{row_bg};">
            <td style="text-align:center;padding:6px 4px;">
                <div style="color:var(--text-muted);font-size:0.72rem;line-height:1.3;">#{i+1}<br>{dt_str}</div>
                <span style="font-size:1.0rem;">{my_rank_emoji}</span>
            </td>
            <td style="text-align:left;padding:6px;">{opp_html}</td>
            <td style="text-align:center;padding:6px 4px;font-family:'Zen Kaku Gothic New';">
                <div style="font-weight:900;color:{delta_color};font-size:1.0rem;">{delta_sign}{delta:.1f}</div>
                <div style="color:var(--text-muted);font-size:0.72rem;white-space:nowrap;">R{h["開始レート"]:.0f}→<strong style="color:var(--text-primary);">R{h["終了レート"]:.0f}</strong></div>
            </td>
            <td style="text-align:center;padding:6px 4px;">{dan_html}</td>
        </tr>'''
    html += '</tbody></table>'
    st.markdown(_html(html), unsafe_allow_html=True)


def render_pending_bar(location_key=""):
    """
    未保存変更がある場合に表示する共通ステータスバー。
    全ページの上部 (top_navの直後) に配置する。
    """
    msg = st.session_state.pop("success_msg", None)
    if msg:
        st.success(msg)

    cnt = pending_count()
    if cnt == 0:
        return

    # 件数に応じて警告レベルを変える
    if cnt >= 20:
        bg_grad = "linear-gradient(135deg, rgba(178,59,59,0.18) 0%, rgba(168,86,31,0.15) 100%)"
        border_col = "var(--red)"
        text_col = "var(--red)"
        icon = "⚠️"
    elif cnt >= 10:
        bg_grad = "linear-gradient(135deg, rgba(168,86,31,0.18) 0%, rgba(31,77,58,0.12) 100%)"
        border_col = "var(--accent2)"
        text_col = "var(--accent2)"
        icon = "📌"
    else:
        bg_grad = "linear-gradient(135deg, rgba(47,95,158,0.15) 0%, rgba(31,77,58,0.1) 100%)"
        border_col = "var(--blue)"
        text_col = "var(--blue)"
        icon = "💾"

    st.markdown(f"""
    <div style="background:{bg_grad};border:1px solid {border_col};
                border-radius:var(--radius);padding:0.7rem 1.1rem;margin-bottom:1rem;
                display:flex;align-items:center;gap:0.7rem;">
        <span style="font-size:1.2rem;">{icon}</span>
        <span style="color:{text_col};font-weight:700;font-size:0.95rem;">
            未保存の変更: <span style="font-size:1.3rem;font-family:'Zen Kaku Gothic New';">{cnt}</span> 件
        </span>
    </div>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns([2, 1])
    with c1:
        if st.button(f"💾 まとめて保存する ({cnt} 件)", key=f"commit_btn_{location_key}",
                     type="primary", use_container_width=True):
            with st.spinner(f"{cnt} 件の変更を保存中..."):
                ok = commit_buffer_to_sheet()
            if ok:
                st.session_state["success_msg"] = f"✨ {cnt} 件の変更を保存しました!"
                st.rerun()
    with c2:
        if st.button("🗑 破棄", key=f"discard_btn_{location_key}", use_container_width=True):
            st.session_state[f"_confirm_discard_{location_key}"] = True
            st.rerun()

    # 破棄確認
    if st.session_state.get(f"_confirm_discard_{location_key}", False):
        st.warning(f"⚠️ {cnt} 件の未保存データをすべて破棄しますか?この操作は取り消せません。")
        cc1, cc2 = st.columns(2)
        with cc1:
            if st.button("✅ はい、破棄する", key=f"discard_yes_{location_key}", use_container_width=True):
                buffer_clear()
                st.session_state[f"_confirm_discard_{location_key}"] = False
                st.rerun()
        with cc2:
            if st.button("キャンセル", key=f"discard_no_{location_key}", use_container_width=True):
                st.session_state[f"_confirm_discard_{location_key}"] = False
                st.rerun()

    st.write("")

def update_type_by_name(key_name, key_type, type_map):
    name = st.session_state[key_name]
    if name in type_map:
        st.session_state[key_type] = type_map[name]

def player_input_row_dynamic(label, member_list, def_n, def_t, def_r, available_ranks, key_suffix="", type_map=None):
    """席入力行 (見た目改善版)"""
    TYPE_OPTS = ["A客", "B客", "AS", "BS"]
    seat_class_map = {"A席": "a", "B席": "b", "C席": "c"}
    seat_class = seat_class_map.get(label, "a")

    # 着順を絵文字に変換
    rank_emoji = {1: "🥇 1着", 2: "🥈 2着", 3: "🥉 3着"}
    rank_labels = [rank_emoji.get(r, f"{r}着") for r in available_ranks]

    # ※ st.markdown('<div ...>') では Streamlit の部品を囲めない (空の枠だけが出る) ので、見出しだけ描く
    st.markdown(
        f'''<div class="seat-header-row">
            <span class="seat-badge {seat_class}">{label[0]}</span>
            <span class="seat-card-label">{label}</span>
        </div>''',
        unsafe_allow_html=True
    )

    def get_idx_in_list(lst, val): return lst.index(val) if val in lst else None
    def get_idx_in_opts(opts, val): return opts.index(val) if val in opts else 0

    c1, c2 = st.columns([1, 1.4])
    with c1:
        idx_val = get_idx_in_list(member_list, def_n) if def_n else None
        k_name = f"n_{label}{key_suffix}"
        k_type = f"t_{label}{key_suffix}"
        _disp = display_names(member_list)   # かっこの中 (読みがな) は出さない
        name = st.selectbox(
            "プレイヤー", member_list, index=idx_val, key=k_name, format_func=lambda n: _disp.get(n, n),
            on_change=update_type_by_name if type_map else None,
            args=(k_name, k_type, type_map) if type_map else None,
            placeholder="名前を選択"
        )
        if k_type not in st.session_state:
            st.session_state[k_type] = def_t if def_t in TYPE_OPTS else TYPE_OPTS[0]
        type_ = st.radio("タイプ", TYPE_OPTS, horizontal=True, key=k_type)
    with c2:
        final_idx = 0
        if def_r in available_ranks:
            final_idx = available_ranks.index(def_r)
        rank_label_to_val = {rank_emoji.get(r, f"{r}着"): r for r in available_ranks}
        chosen_label = st.radio("着順", rank_labels, index=final_idx, horizontal=True, key=f"r_{label}{key_suffix}")
        rank = rank_label_to_val.get(chosen_label, available_ranks[0])

    return name, type_, rank

# ==========================================
# 4.5 名前を選ぶボトムシート
# ==========================================
# 画面の部品 (HTML / CSS / JS) は name_sheet.py にあり、入力アプリと共通。
_name_sheet = st.components.v2.component("pine_name_sheet", html=NAME_SHEET_HTML, css=NAME_SHEET_CSS, js=NAME_SHEET_JS)

NAME_SHEET_TABS = [("", "すべて"), ("A客", "A客"), ("B客", "B客"), ("AS", "Aスタッフ"), ("BS", "Bスタッフ")]


def _guess_type_from_name(name):
    """名前の末尾からタイプを推測する (最後の手段。入力アプリの同名関数と同じルール)"""
    n = str(name).strip().translate(str.maketrans("ＢＳｂｓ", "BSbs")).upper()
    if n.endswith("BS"):
        return "BS"
    if n.endswith("S"):
        return "AS"
    if n.endswith("B"):
        return "B客"
    return "A客"


@_memo_by_data
def _name_sheet_info(today):
    """
    ボトムシートに出す情報。today は今日の営業日 (引数にしておかないと、日付が変わっても古い結果が出る)。
    Returns: {"types": {名前: タイプ}, "recent": 今日打った人, "month": 直近1ヶ月で打った人}
      タイプの優先順 (メンバー登録 → 前回の対局) と並び (最後に打ったのが新しい順) は入力アプリと同じ。
    """
    types, recent, month = {}, [], []
    rec = _build_score_records(load_score_data_effective())
    if not rec.empty:
        rec = rec.sort_values(["dt", "game_no"], ascending=False, kind="stable")
        norm = {v: _normalize_play_type(v) for v in rec["player_type"].unique()}
        played = rec.assign(t=rec["player_type"].map(norm)).dropna(subset=["t"]).drop_duplicates("name")
        types = dict(zip(played["name"], played["t"]))
        since = (pd.Timestamp(today) - pd.DateOffset(months=1)).date()
        recent = rec.loc[rec["date"] == today, "name"].drop_duplicates().tolist()
        month = rec.loc[rec["date"].between(since, today), "name"].drop_duplicates().tolist()
    registered = {}
    for row in _rows(load_member_data()):
        t = _normalize_play_type(row.get("タイプ"))
        if t:
            registered.setdefault(str(row["名前"]).strip(), t)
    return {"types": {**types, **registered}, "recent": recent, "month": month}


def name_picker(label, names, state_key, placeholder="名前を選択", clear_label="選択を外す",
                can_clear=True, by_type=True):
    """
    名前の欄 (押すとボトムシートが開く)。選んだ名前は session_state[state_key] に入り、それを返す (未選択なら None)。
    state_key はウィジェットのキーではないので、いつ書き換えてもよく、ページを移っても消えない。
    names に無い名前が入っていたら未選択に戻す。by_type=False なら、タイプの絞り込みを出さない。
    """
    ss = st.session_state
    comp_key = f"sheet_{state_key}"

    def _on_pick():
        picked = ss[comp_key].picked
        if picked:
            ss[state_key] = picked["name"] or None

    names = list(names)
    known = set(names)
    if ss.get(state_key) not in known:
        ss[state_key] = None
    value = ss[state_key]
    today = get_today_logical_date()
    info = _name_sheet_info(today)
    _name_sheet(
        key=comp_key, on_picked_change=_on_pick,
        data={"label": label, "title": "名前を選ぶ", "value": value, "names": names, "disp": display_names(names),
              "types": {n: info["types"].get(n) or _guess_type_from_name(n) for n in names},
              "tabs": [{"type": t, "label": l} for t, l in (NAME_SHEET_TABS if by_type else NAME_SHEET_TABS[:1])],
              "recent": [n for n in info["recent"] if n in known],
              "month": [n for n in info["month"] if n in known],
              "taken": {}, "can_clear": can_clear, "placeholder": placeholder, "clear_label": clear_label,
              "none_text": "見つかりません。ほかの書き方でも探してみてください。"},
    )
    return value


def name_pickers(labels, names, key_prefix):
    """違う人を1人ずつ選ぶ欄を横に並べる。ほかの欄で選んだ人は一覧に出さない。Returns: 選んだ名前のリスト"""
    ss = st.session_state
    keys = [f"{key_prefix}_p{i}" for i in range(1, len(labels) + 1)]
    picked = []
    for col, label, key in zip(st.columns(len(labels)), labels, keys):
        others = {ss.get(k) for k in keys if k != key}
        with col:
            picked.append(name_picker(label, [n for n in names if n not in others], key))
    return picked


# ==========================================
# 5. 今日のクイック統計 (ホーム用 - 改善版)
# ==========================================
def render_today_quick_stats():
    df = load_score_data_effective()
    if df.empty:
        st.markdown(
            '<div style="text-align:center;padding:1.5rem;color:var(--text-muted);'
            'background:var(--bg-card);border:1px dashed var(--border);border-radius:var(--radius);">'
            '今日の対局データはまだありません<br>'
            '<span style="font-size:0.85rem;">📝 「成績をつける」から記録を始めましょう</span>'
            '</div>',
            unsafe_allow_html=True
        )
        return

    today_logical = get_today_logical_date(df)
    mask = df["論理日付"].apply(lambda x: x == today_logical if pd.notnull(x) else False)
    df_today = df[mask]

    if df_today.empty:
        st.markdown(
            '<div style="text-align:center;padding:1.5rem;color:var(--text-muted);'
            'background:var(--bg-card);border:1px dashed var(--border);border-radius:var(--radius);">'
            '今日の対局データはまだありません<br>'
            '<span style="font-size:0.85rem;">📝 「成績をつける」から記録を始めましょう</span>'
            '</div>',
            unsafe_allow_html=True
        )
        return

    total_games = len(df_today)
    total_fee = 0
    type_counts = {"A客": 0, "B客": 0, "AS": 0, "BS": 0}
    FEE_MAP = GAME_FEE_TABLE   # ゲーム代の枚数は GAME_FEE_TABLE に1本化 (以前はここだけ B客 5枚になっていた)

    for row in _rows(df_today):
        try:
            r_a, r_b, r_c = int(float(row["A着順"])), int(float(row["B着順"])), int(float(row["C着順"]))
        except:
            r_a, r_b, r_c = 0, 0, 0
        winner_type = None
        if r_a == 1: winner_type = row["Aタイプ"]
        elif r_b == 1: winner_type = row["Bタイプ"]
        elif r_c == 1: winner_type = row["Cタイプ"]
        if winner_type in type_counts:
            type_counts[winner_type] += 1
            total_fee += FEE_MAP.get(winner_type, 0)
        total_fee -= note_discount(row["備考"])

    fee_class = "green" if total_fee >= 0 else "red"

    st.markdown(f"""
    <div class="quick-stat-bar">
        <div class="quick-stat-item blue">
            <div class="qs-label">本日 ゲーム数</div>
            <div class="qs-value">{total_games}<span style="font-size:0.8rem;color:var(--text-muted);"> 回</span></div>
        </div>
        <div class="quick-stat-item {fee_class}">
            <div class="qs-label">ゲーム代</div>
            <div class="qs-value">{total_fee}<span style="font-size:0.8rem;color:var(--text-muted);"> 枚</span></div>
        </div>
        <div class="quick-stat-item">
            <div class="qs-label">A客 / B客</div>
            <div class="qs-value" style="font-size:1.1rem;">{type_counts['A客']} / {type_counts['B客']}</div>
        </div>
        <div class="quick-stat-item green">
            <div class="qs-label">AS / BS</div>
            <div class="qs-value" style="font-size:1.1rem;">{type_counts['AS']} / {type_counts['BS']}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# 6. 各ページ
# ==========================================

# --- ホーム (格好いい版) ---
def page_home():
    # 上の帯 (卓の緑): ロゴと名前
    st.markdown(_html(f"""
    <div class="home-band">
        <img src="{LOGO_DATA_URI}" class="home-band-logo" alt="" />
        <div><b>ぱいん成績管理</b><small>三人麻雀 ぱいんりばー</small></div>
    </div>
    """), unsafe_allow_html=True)

    # 未保存ステータスバー
    render_pending_bar(location_key="home")

    def _go(page_key):
        st.session_state["page"] = page_key

    # よく使う「個人成績」だけを大きく。ほかは用途ごとの一覧にする (CSS は .st-key-hm_main / .st-key-hm_list_*)
    st.markdown('<div class="home-group">自分の成績</div>', unsafe_allow_html=True)
    with st.container(key="hm_main"):
        st.button("個人成績", key="home_personal", use_container_width=True, on_click=_go, args=("personal",))

    groups = [
        ("みんなの順位", [("ランキング", "ranking"), ("月間ランキングPT", "monthly"),
                         ("2人の対戦データ", "versus2"), ("3人の対戦データ", "versus3")]),
        ("お店の記録", [("過去の着順表", "sheets"), ("データ参照", "history"), ("収支管理", "profitpt")]),
    ]
    for gi, (title, items) in enumerate(groups):
        st.markdown(f'<div class="home-group">{title}</div>', unsafe_allow_html=True)
        with st.container(key=f"hm_list_{gi}"):
            for label, page_key in items:
                st.button(label, key=f"home_{page_key}", use_container_width=True, on_click=_go, args=(page_key,))

# --- 個人成績 (改善版) ---
def page_personal():
    render_top_nav("personal")
    st.title("個人成績")
    render_pending_bar(location_key="personal")

    df = load_score_data_effective()
    if df.empty:
        st.info("データがありません")
        return

    all_players = get_all_member_names()
    if not all_players:
        st.info("メンバーが登録されていません")
        return

    # 初めて開いたときは、いちばん最近打った人を出す
    if st.session_state.get("personal_player") not in all_players:
        st.session_state["personal_player"] = all_players[0]
    selected_player = name_picker("👤 プレイヤーを選択", all_players, "personal_player", can_clear=False)

    if not selected_player:
        return

    # レーティング/段位カードを表示
    rating_info = get_player_rating(selected_player)
    if rating_info is not None:
        render_rating_card(selected_player, rating_info)

    # 直近10戦のレーティング変動履歴 (折りたたみで表示)
    with st.expander("📈 直近10戦のレーティング変動 (対戦相手・段位変化)", expanded=False):
        render_recent_rating_history(selected_player, last_n=10)

    # TOP5にランクインしている全項目を表示 (折りたたみで展開)
    with st.expander("🏆 TOP5にランクインしている項目", expanded=True):
        with st.spinner("ランキング項目を集計中..."):
            top5_items = get_player_top5_rankings(selected_player, top_n=5, min_games=30)

        if top5_items is None or len(top5_items) == 0:
            st.info(f"「{display_name(selected_player)}」さんがTOP5にランクインしている項目はありません(規定打数30戦以上)")
        else:
            cat_label = "スタッフ" if top5_items[0]["カテゴリ"] == "staff" else "お客さん"
            st.caption(f"「{display_name(selected_player)}」さんが**{cat_label}**部門で上位5位以内にランクインしている項目です (規定打数30戦以上)")

            # 順位でソート (1位が上)
            top5_items_sorted = sorted(top5_items, key=lambda x: (x["順位"], x["項目"]))

            # HTMLテーブルで表示
            html = '<table class="stats-table" style="width:100%;">'
            html += """<thead><tr>
                <th style="width:60px;text-align:center;">順位</th>
                <th style="text-align:left;">ランキング項目</th>
                <th style="text-align:center;">記録</th>
                <th style="width:110px;text-align:center;">エントリ数</th>
            </tr></thead><tbody>"""

            rank_medals = {1: "🥇", 2: "🥈", 3: "🥉"}
            for item in top5_items_sorted:
                pos = item["順位"]
                medal = rank_medals.get(pos, "")
                rank_color = ("var(--accent)" if pos == 1
                              else "var(--text-primary)" if pos == 2
                              else "var(--red)" if pos == 3
                              else "var(--text-muted)")
                row_bg = "rgba(31,77,58,0.08)" if pos == 1 else "transparent"
                html += f'''<tr style="background:{row_bg};">
                    <td style="text-align:center;font-weight:900;color:{rank_color};font-size:1.1rem;">
                        {medal} {pos}位
                    </td>
                    <td style="text-align:left;font-weight:600;">{item["項目"]}</td>
                    <td style="text-align:center;font-family:'Zen Kaku Gothic New';
                               font-weight:700;color:{rank_color};">{item["値"]}</td>
                    <td style="text-align:center;color:var(--text-muted);font-size:0.85rem;">
                        {item["順位"]} / {item["総エントリ数"]}
                    </td>
                </tr>'''
            html += '</tbody></table>'
            st.markdown(_html(html), unsafe_allow_html=True)

            # サマリバッジ
            counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
            for item in top5_items:
                counts[item["順位"]] = counts.get(item["順位"], 0) + 1
            summary_parts = []
            for r, cnt in [(1, counts[1]), (2, counts[2]), (3, counts[3])]:
                if cnt > 0:
                    medal = rank_medals[r]
                    summary_parts.append(f'<span style="margin-right:1.2rem;font-size:0.95rem;">{medal} <strong>{cnt}</strong>項目</span>')
            if summary_parts:
                st.markdown(
                    f'<div style="margin-top:0.6rem;color:var(--text-muted);font-size:0.85rem;">'
                    f'合計 {len(top5_items)} 項目でTOP5入り' +
                    (f' — 内訳: {"".join(summary_parts)}' if summary_parts else '') +
                    f'</div>',
                    unsafe_allow_html=True
                )

    df_player = df[
        (df["Aさん"] == selected_player) |
        (df["Bさん"] == selected_player) |
        (df["Cさん"] == selected_player)
    ]

    if df_player.empty:
        st.warning(f"「{display_name(selected_player)}」さんの対局データはありません")
        return

    df_player = df_player.copy()
    df_player["年月"] = df_player["日時Obj"].dt.to_period("M")
    available_months = sorted(df_player["年月"].dropna().unique(), reverse=True)

    if not len(available_months):
        st.warning("日時データがありません")
        return

    month_labels = ["全期間"] + [str(m) for m in available_months]

    c_filter1, c_filter2 = st.columns([1, 2])
    with c_filter1:
        selected_month_label = st.selectbox("📅 期間", month_labels, index=0, key="personal_month")
    with c_filter2:
        time_range = st.selectbox("⏰ 時間帯", ["全日", "9:00-21:00", "21:00-33:00(翌9:00)"], key="personal_time")

    df_filtered = df_player.copy()
    if selected_month_label != "全期間":
        df_filtered = df_filtered[df_filtered["年月"].astype(str) == selected_month_label]
    if time_range == "9:00-21:00":
        df_filtered = df_filtered[df_filtered["日時Obj"].dt.hour.between(9, 20)]
    elif time_range == "21:00-33:00(翌9:00)":
        df_filtered = df_filtered[~df_filtered["日時Obj"].dt.hour.between(9, 20)]

    if df_filtered.empty:
        st.warning("選択した条件のデータはありません")
        return

    period_label = selected_month_label if selected_month_label != "全期間" else "全期間"
    section_title("📊", f"{display_name(selected_player)} さん — {period_label}")

    ranks = []
    played_dates = set()
    compatibility = {}
    player_seat_ranks = {"A": [], "B": [], "C": []}
    player_type_ranks = {"A客": [], "AS": [], "B客": [], "BS": []}
    player_weekday_ranks = {i: [] for i in range(7)}  # 0=月
    player_weekday_dates = {i: set() for i in range(7)}  # 曜日別の稼働日
    monthly_data = {}

    for row in _rows(df_filtered):
        my_rank = None
        my_seat = None
        my_type = None
        for s in ["A", "B", "C"]:
            if row[f"{s}さん"] == selected_player:
                try:
                    my_rank = int(float(row[f"{s}着順"]))
                    my_seat = s
                    my_type = str(row.get(f"{s}タイプ", "")).strip()
                except:
                    pass
                break
        if my_rank:
            ranks.append(my_rank)
            played_dates.add(row["論理日付"])
            if my_seat in player_seat_ranks:
                player_seat_ranks[my_seat].append(my_rank)
            if my_type in player_type_ranks:
                player_type_ranks[my_type].append(my_rank)
            # 曜日 (論理日付ベース)
            try:
                wd = row["論理日付"].weekday()
                player_weekday_ranks[wd].append(my_rank)
                player_weekday_dates[wd].add(row["論理日付"])
            except:
                pass

            ym = str(row["年月"])
            if ym not in monthly_data:
                monthly_data[ym] = {"ranks": [], "dates": set()}
            monthly_data[ym]["ranks"].append(my_rank)
            monthly_data[ym]["dates"].add(row["論理日付"])

            for s in ["A", "B", "C"]:
                if s == my_seat:
                    continue
                opp_name = row[f"{s}さん"]
                if not opp_name:
                    continue
                try:
                    opp_rank = int(float(row[f"{s}着順"]))
                except:
                    opp_rank = 0
                if opp_rank == 0:
                    continue
                if opp_name not in compatibility:
                    compatibility[opp_name] = {"count": 0, "score": 0}
                compatibility[opp_name]["count"] += 1
                compatibility[opp_name]["score"] += opp_rank - my_rank

    if not ranks:
        st.warning("着順データが見つかりません")
        return

    games = len(ranks)
    avg = sum(ranks) / games
    c1_cnt = ranks.count(1)
    c2_cnt = ranks.count(2)
    c3_cnt = ranks.count(3)
    top_rate = c1_cnt / games * 100
    last_avoid = (games - c3_cnt) / games * 100
    unique_days = len(played_dates)

    # スマホで横にはみ出さないよう、3段に分ける
    stats_html = f"""
    <table class="stats-table" style="margin-bottom:0.5rem;">
        <thead><tr>
            <th>総回数</th><th>稼働日数</th><th>平均着順</th>
        </tr></thead>
        <tbody><tr>
            <td>{games} 回</td>
            <td>{unique_days} 日</td>
            <td style="color:var(--accent)">{avg:.3f}</td>
        </tr></tbody>
    </table>
    <table class="stats-table" style="margin-bottom:0.5rem;">
        <thead><tr>
            <th>トップ率</th><th>ラス回避率</th>
        </tr></thead>
        <tbody><tr>
            <td style="color:var(--green)">{top_rate:.3f}%</td>
            <td style="color:var(--blue)">{last_avoid:.3f}%</td>
        </tr></tbody>
    </table>
    <table class="stats-table">
        <thead><tr>
            <th>🥇 1着</th><th>🥈 2着</th><th>🥉 3着</th>
        </tr></thead>
        <tbody><tr>
            <td>{c1_cnt}<span class="stats-sub">{c1_cnt/games*100:.2f}%</span></td>
            <td>{c2_cnt}<span class="stats-sub">{c2_cnt/games*100:.2f}%</span></td>
            <td>{c3_cnt}<span class="stats-sub">{c3_cnt/games*100:.2f}%</span></td>
        </tr></tbody>
    </table>
    """
    st.markdown(_html(stats_html), unsafe_allow_html=True)

    # === 着順分布のビジュアル (バー) ===
    r1_pct = c1_cnt / games * 100
    r2_pct = c2_cnt / games * 100
    r3_pct = c3_cnt / games * 100
    dist_html = f"""
    <div style="margin:0.8rem 0 1rem;">
        <div style="font-size:0.8rem;color:var(--text-muted);margin-bottom:0.4rem;font-weight:600;">
            着順分布
        </div>
        <div style="display:flex;height:38px;border-radius:8px;overflow:hidden;
                    border:1px solid var(--border);font-weight:800;font-size:0.8rem;">
            <div style="width:{max(r1_pct,0.1)}%;background:linear-gradient(135deg,#1f4d3a,#173b2c);
                        display:flex;align-items:center;justify-content:center;color:#ffffff;
                        min-width:{'40px' if r1_pct > 0 else '0'};white-space:nowrap;overflow:hidden;">
                {f'🥇{r1_pct:.2f}%' if r1_pct >= 14 else (f'{r1_pct:.1f}%' if r1_pct >= 8 else '')}
            </div>
            <div style="width:{max(r2_pct,0.1)}%;background:linear-gradient(135deg,#274f85,#22477a);
                        display:flex;align-items:center;justify-content:center;color:#fff;
                        min-width:{'40px' if r2_pct > 0 else '0'};white-space:nowrap;overflow:hidden;">
                {f'🥈{r2_pct:.2f}%' if r2_pct >= 14 else (f'{r2_pct:.1f}%' if r2_pct >= 8 else '')}
            </div>
            <div style="width:{max(r3_pct,0.1)}%;background:linear-gradient(135deg,#9a2f2f,#842828);
                        display:flex;align-items:center;justify-content:center;color:#fff;
                        min-width:{'40px' if r3_pct > 0 else '0'};white-space:nowrap;overflow:hidden;">
                {f'🥉{r3_pct:.2f}%' if r3_pct >= 14 else (f'{r3_pct:.1f}%' if r3_pct >= 8 else '')}
            </div>
        </div>
        <div style="display:flex;gap:1rem;margin-top:0.4rem;font-size:0.78rem;
                    color:var(--text-muted);flex-wrap:wrap;">
            <span>🥇 1着 <strong style="color:var(--accent);">{r1_pct:.2f}%</strong>
                <span style="font-weight:400;">({c1_cnt}回)</span></span>
            <span>🥈 2着 <strong style="color:#274f85;">{r2_pct:.2f}%</strong>
                <span style="font-weight:400;">({c2_cnt}回)</span></span>
            <span>🥉 3着 <strong style="color:#9a2f2f;">{r3_pct:.2f}%</strong>
                <span style="font-weight:400;">({c3_cnt}回)</span></span>
        </div>
    </div>
    """
    st.markdown(_html(dist_html), unsafe_allow_html=True)

    # === 連続系・現在の調子を計算 ===
    # ranks は時系列順 (df_filtered が既にソート済でない可能性があるので、日時でソート済のものを使う)
    df_sorted = df_filtered.sort_values(["日時Obj", "GameNo"]) if "GameNo" in df_filtered.columns else df_filtered.sort_values("日時Obj")
    seq_ranks = []
    seq_days = []   # 各局の論理日付 (連続記録は単日のみなので、日が変わったら数え直す)
    for row in _rows(df_sorted):
        for s in ["A", "B", "C"]:
            if row[f"{s}さん"] == selected_player:
                try:
                    seq_ranks.append(int(float(row[f"{s}着順"])))
                    seq_days.append(row.get("論理日付"))
                except:
                    pass
                break

    # 各種連続記録 (ランキングと同じく単日のみ。論理日付が変わったらリセットする)
    def _max_streak(seq, cond):
        mx = cur = 0
        prev_day = None
        for r, day in zip(seq, seq_days):
            if prev_day is not None and day != prev_day:
                cur = 0
            prev_day = day
            if cond(r):
                cur += 1
                mx = max(mx, cur)
            else:
                cur = 0
        return mx

    def _current_streak(seq, cond):
        """最後に打った日の中での、いまの連続数"""
        cur = 0
        last_day = seq_days[-1] if seq_days else None
        for r, day in zip(reversed(seq), reversed(seq_days)):
            if day != last_day or not cond(r):
                break
            cur += 1
        return cur

    max_win = _max_streak(seq_ranks, lambda r: r == 1)
    max_lastavoid = _max_streak(seq_ranks, lambda r: r in (1, 2))
    max_last = _max_streak(seq_ranks, lambda r: r == 3)
    cur_win = _current_streak(seq_ranks, lambda r: r == 1)
    cur_lastavoid = _current_streak(seq_ranks, lambda r: r in (1, 2))
    cur_last = _current_streak(seq_ranks, lambda r: r == 3)

    # 連勝確率・連続ラス率 (直後の着順。ランキングと同じく、同じ日の次の局だけを見る)
    def _after_rate(seq, target):
        d = n = 0
        for i in range(len(seq) - 1):
            if seq_days[i] != seq_days[i + 1]:
                continue
            if seq[i] == target:
                d += 1
                if seq[i + 1] == target:
                    n += 1
        return (n / d * 100) if d > 0 else None, d
    top_after, top_samples = _after_rate(seq_ranks, 1)
    last_after, last_samples = _after_rate(seq_ranks, 3)

    # 現在の調子の表示
    if cur_win >= 2:
        mood = f'🔥 <strong style="color:var(--accent)">{cur_win}連勝中</strong>'
    elif cur_last >= 2:
        mood = f'💀 <strong style="color:var(--red)">{cur_last}連続ラス中</strong>'
    elif cur_lastavoid >= 3:
        mood = f'🛡️ <strong style="color:var(--green)">{cur_lastavoid}連続ラス回避中</strong>'
    elif seq_ranks:
        last_r = seq_ranks[-1]
        emoji = {1: "🥇", 2: "🥈", 3: "🥉"}.get(last_r, "")
        mood = f'直近は {emoji} {last_r}着'
    else:
        mood = "-"

    # スマホで横にはみ出さないよう、3項目ずつの2段に分ける
    streak_html = f"""
    <table class="stats-table" style="margin-top:0.5rem;margin-bottom:0.5rem;">
        <thead><tr>
            <th>現在の調子</th><th>🔥 最長連勝</th><th>🔁 連勝確率</th>
        </tr></thead>
        <tbody><tr>
            <td>{mood}</td>
            <td style="color:var(--accent);font-weight:800;">{max_win} 連勝</td>
            <td>{f'{top_after:.1f}%' if top_after is not None else '—'}
                <span class="stats-sub">{f'{top_samples}回中' if top_after is not None else 'データ不足'}</span></td>
        </tr></tbody>
    </table>
    <table class="stats-table">
        <thead><tr>
            <th>🛡️ 最長連続ラス回避</th><th>💀 最長連続ラス</th><th>☠️ 連続ラス率</th>
        </tr></thead>
        <tbody><tr>
            <td style="color:var(--green);font-weight:800;">{max_lastavoid} 連続</td>
            <td style="color:var(--red);font-weight:800;">{max_last} 連続</td>
            <td>{f'{last_after:.1f}%' if last_after is not None else '—'}
                <span class="stats-sub">{f'{last_samples}回中' if last_after is not None else 'データ不足'}</span></td>
        </tr></tbody>
    </table>
    """
    st.markdown(_html(streak_html), unsafe_allow_html=True)

    # 折りたたみで席別成績
    with st.expander("🪑 席別成績", expanded=False):
        # 全席の合計打数 (着席率の分母)
        seat_total = sum(len(player_seat_ranks[s]) for s in ["A", "B", "C"])

        # === 着席率のビジュアルバー ===
        if seat_total > 0:
            sa = len(player_seat_ranks["A"]) / seat_total * 100
            sb = len(player_seat_ranks["B"]) / seat_total * 100
            sc = len(player_seat_ranks["C"]) / seat_total * 100
            seat_bar = f"""
            <div style="margin-bottom:0.8rem;">
                <div style="font-size:0.8rem;color:var(--text-muted);margin-bottom:0.4rem;font-weight:600;">
                    どの席に座ったか (着席率)
                </div>
                <div style="display:flex;height:34px;border-radius:8px;overflow:hidden;
                            border:1px solid var(--border);font-weight:800;font-size:0.78rem;">
                    <div style="width:{max(sa,0.1)}%;background:linear-gradient(135deg,#274f85,#22477a);
                                display:flex;align-items:center;justify-content:center;color:#fff;
                                white-space:nowrap;overflow:hidden;">
                        {f'A席 {sa:.2f}%' if sa >= 14 else (f'{sa:.0f}%' if sa >= 7 else '')}
                    </div>
                    <div style="width:{max(sb,0.1)}%;background:linear-gradient(135deg,#8f4718,#7a3c14);
                                display:flex;align-items:center;justify-content:center;color:#fff;
                                white-space:nowrap;overflow:hidden;">
                        {f'B席 {sb:.2f}%' if sb >= 14 else (f'{sb:.0f}%' if sb >= 7 else '')}
                    </div>
                    <div style="width:{max(sc,0.1)}%;background:linear-gradient(135deg,#24633f,#1e5236);
                                display:flex;align-items:center;justify-content:center;color:#fff;
                                white-space:nowrap;overflow:hidden;">
                        {f'C席 {sc:.2f}%' if sc >= 14 else (f'{sc:.0f}%' if sc >= 7 else '')}
                    </div>
                </div>
                <div style="display:flex;gap:1rem;margin-top:0.4rem;font-size:0.78rem;
                            color:var(--text-muted);flex-wrap:wrap;">
                    <span>🟦 A席 <strong style="color:#274f85;">{sa:.2f}%</strong>
                        <span style="font-weight:400;">({len(player_seat_ranks['A'])}戦)</span></span>
                    <span>🟧 B席 <strong style="color:#8f4718;">{sb:.2f}%</strong>
                        <span style="font-weight:400;">({len(player_seat_ranks['B'])}戦)</span></span>
                    <span>🟩 C席 <strong style="color:#24633f;">{sc:.2f}%</strong>
                        <span style="font-weight:400;">({len(player_seat_ranks['C'])}戦)</span></span>
                </div>
            </div>
            """
            st.markdown(_html(seat_bar), unsafe_allow_html=True)

        p_seat_rows = []
        for s in ["A", "B", "C"]:
            rs = player_seat_ranks[s]
            c = len(rs)
            if c > 0:
                p_seat_rows.append({
                    "席": f"{s}席",
                    "打数": c,
                    "着席率": f"{c/seat_total*100:.2f}%",
                    "平均着順": f"{sum(rs)/c:.3f}",
                    "トップ率": f"{rs.count(1)/c*100:.2f}%",
                    "ラス回避率": f"{(c-rs.count(3))/c*100:.2f}%",
                    "1着": f"{rs.count(1)} ({rs.count(1)/c*100:.2f}%)",
                    "2着": f"{rs.count(2)} ({rs.count(2)/c*100:.2f}%)",
                    "3着": f"{rs.count(3)} ({rs.count(3)/c*100:.2f}%)"
                })
        if p_seat_rows:
            show_table(pd.DataFrame(p_seat_rows), split=[["打数", "着席率", "平均着順", "トップ率", "ラス回避率"], ["1着", "2着", "3着"]])

    # 折りたたみでタイプ別成績 (A客/AS/B客/BS)
    with st.expander("🎯 ルール(タイプ)別成績", expanded=False):
        p_type_rows = []
        for t in ["A客", "AS", "B客", "BS"]:
            rs = player_type_ranks[t]
            c = len(rs)
            if c > 0:
                p_type_rows.append({
                    "タイプ": t, "打数": c, "平均着順": f"{sum(rs)/c:.3f}",
                    "トップ率": f"{rs.count(1)/c*100:.1f}%",
                    "ラス回避率": f"{(c-rs.count(3))/c*100:.1f}%",
                    "1着": rs.count(1), "2着": rs.count(2), "3着": rs.count(3),
                })
        if p_type_rows:
            show_table(pd.DataFrame(p_type_rows), split=[["打数", "平均着順", "トップ率", "ラス回避率"], ["1着", "2着", "3着"]])
        else:
            st.info("タイプ別データがありません")

    # 折りたたみで曜日別成績 (月別成績と同じ項目)
    with st.expander("📆 曜日別成績", expanded=False):
        weekday_names = ["月", "火", "水", "木", "金", "土", "日"]
        p_wd_rows = []
        for wd in range(7):
            rs = player_weekday_ranks[wd]
            g = len(rs)
            if g == 0:
                continue
            r1 = rs.count(1)
            r2 = rs.count(2)
            r3 = rs.count(3)
            p_wd_rows.append({
                "曜日": weekday_names[wd],
                "打数": g,
                "稼働日数": len(player_weekday_dates[wd]),
                "平均着順": f"{sum(rs)/g:.3f}",
                "トップ率": f"{r1/g*100:.2f}%",
                "ラス回避率": f"{(g-r3)/g*100:.2f}%",
                "1着": f"{r1} ({r1/g*100:.1f}%)",
                "2着": f"{r2} ({r2/g*100:.1f}%)",
                "3着": f"{r3} ({r3/g*100:.1f}%)",
            })
        if p_wd_rows:
            show_table(pd.DataFrame(p_wd_rows), split=[["打数", "稼働日数", "平均着順", "トップ率", "ラス回避率"], ["1着", "2着", "3着"]])
            # 最も得意な曜日
            best_wd = min(
                [(wd, sum(player_weekday_ranks[wd])/len(player_weekday_ranks[wd]))
                 for wd in range(7) if player_weekday_ranks[wd]],
                key=lambda x: x[1], default=None
            )
            if best_wd:
                st.caption(f"💡 最も平均着順が良い曜日: **{weekday_names[best_wd[0]]}曜日** ({best_wd[1]:.3f})")
        else:
            st.info("曜日別データがありません")

    # 月別成績
    if len(monthly_data) > 1 or selected_month_label == "全期間":
        with st.expander("📅 月別成績", expanded=False):
            month_rows = []
            for ym in sorted(monthly_data.keys(), reverse=True):
                md = monthly_data[ym]
                rs = md["ranks"]
                g = len(rs)
                if g == 0:
                    continue
                r1 = rs.count(1)
                r2 = rs.count(2)
                r3 = rs.count(3)
                month_rows.append({
                    "年月": ym,
                    "打数": g,
                    "稼働日数": len(md["dates"]),
                    "平均着順": f"{sum(rs)/g:.3f}",
                    "トップ率": f"{r1/g*100:.2f}%",
                    "ラス回避率": f"{(g-r3)/g*100:.2f}%",
                    "1着": f"{r1} ({r1/g*100:.1f}%)",
                    "2着": f"{r2} ({r2/g*100:.1f}%)",
                    "3着": f"{r3} ({r3/g*100:.1f}%)",
                })
            if month_rows:
                show_table(pd.DataFrame(month_rows), split=[["打数", "稼働日数", "平均着順", "トップ率", "ラス回避率"], ["1着", "2着", "3着"]])

    # === 収支 (登録があれば表示) ===
    _pp = get_player_profit_summary(selected_player)
    if _pp:
        st.divider()
        section_title("💴", "収支")
        _tc = "var(--green)" if _pp["total"] > 0 else "var(--red)" if _pp["total"] < 0 else "var(--text-primary)"
        _ac = "var(--green)" if _pp["avg"] > 0 else "var(--red)" if _pp["avg"] < 0 else "var(--text-primary)"
        st.markdown(f"""
        <table class="stats-table">
            <thead><tr>
                <th>通算収支</th><th>登録月数</th><th>月平均</th>
            </tr></thead>
            <tbody><tr>
                <td style="color:{_tc};font-weight:900;font-size:1.15rem;">{_pp['total']:+,} pt</td>
                <td>{_pp['months']} ヶ月</td>
                <td style="color:{_ac};font-weight:800;">{_pp['avg']:+,.0f} pt</td>
            </tr></tbody>
        </table>
        <table class="stats-table">
            <thead><tr>
                <th>プラス月 / マイナス月</th><th>最高の月</th><th>最低の月</th>
            </tr></thead>
            <tbody><tr>
                <td><span style="color:var(--green);font-weight:800;">{_pp['plus_months']}</span>
                    <span style="color:var(--text-muted);"> / </span>
                    <span style="color:var(--red);font-weight:800;">{_pp['minus_months']}</span></td>
                <td>{_pp['best'][0]}<br>
                    <span style="color:var(--green);font-weight:800;">{_pp['best'][1]:+,}</span></td>
                <td>{_pp['worst'][0]}<br>
                    <span style="color:var(--red);font-weight:800;">{_pp['worst'][1]:+,}</span></td>
            </tr></tbody>
        </table>
        """, unsafe_allow_html=True)

        # --- 1半荘あたり・着順 (収支を登録した月の対局だけで計算) ---
        _all_pp = load_player_profits()
        _st_all = compute_profit_per_game_stats(_all_pp)
        _me = _st_all[_st_all["名前"] == str(selected_player).strip()]
        if not _me.empty:
            _me = _me.iloc[0]

            def _pc(v):
                if v is None or pd.isna(v):
                    return "var(--text-primary)"
                return "var(--green)" if v > 0 else "var(--red)" if v < 0 else "var(--text-primary)"

            def _fpt(v, digits=1):
                return "−" if v is None or pd.isna(v) else f"{v:+,.{digits}f}"

            def _fpct(v):
                return "−" if v is None or pd.isna(v) else f"{v * 100:.1f}%"

            # 店内順位 (規定打数に届いた人の中で、1半荘平均の高い順)
            _min_g = PROFIT_RANK_MIN_GAMES
            _elig = _st_all[(_st_all["打数"] >= _min_g) & _st_all["1半荘平均"].notna()]
            if int(_me["打数"]) >= _min_g and pd.notna(_me["1半荘平均"]) and not _elig.empty:
                _rank_no = int((_elig["1半荘平均"] > _me["1半荘平均"]).sum()) + 1
                _rank_txt = f"{len(_elig)}人中 {_rank_no}位"
            else:
                _rank_txt = f"順位なし（{_min_g}打未満）"

            _bv, _bym = _me["月あたり最高1半荘平均"], _me["最高1半荘平均の月"]
            _wv, _wym = _me["月あたり最低1半荘平均"], _me["最低1半荘平均の月"]
            _avg_rank = _me["平均着順"]
            st.markdown(f"""
            <table class="stats-table">
                <thead><tr>
                    <th>1半荘平均</th><th>打数</th>
                    <th>月あたり最高<br>1半荘平均</th><th>月あたり最低<br>1半荘平均</th>
                </tr></thead>
                <tbody><tr>
                    <td><span style="color:{_pc(_me['1半荘平均'])};font-weight:900;font-size:1.15rem;">{_fpt(_me['1半荘平均'])} pt</span><br>
                        <span style="color:var(--text-muted);font-size:0.8rem;">{_rank_txt}</span></td>
                    <td>{int(_me['打数']):,} 打</td>
                    <td>{_bym if _bym else "−"}<br>
                        <span style="color:{_pc(_bv)};font-weight:800;">{_fpt(_bv)}</span></td>
                    <td>{_wym if _wym else "−"}<br>
                        <span style="color:{_pc(_wv)};font-weight:800;">{_fpt(_wv)}</span></td>
                </tr></tbody>
            </table>
            <table class="stats-table">
                <thead><tr>
                    <th>平均着順</th><th>トップ率</th><th>ラス回避率</th>
                </tr></thead>
                <tbody><tr>
                    <td style="font-weight:800;">{"−" if pd.isna(_avg_rank) else f"{_avg_rank:.3f}"}</td>
                    <td style="font-weight:800;">{_fpct(_me['トップ率'])}</td>
                    <td style="font-weight:800;">{_fpct(_me['ラス回避率'])}</td>
                </tr></tbody>
            </table>
            """, unsafe_allow_html=True)
            st.caption(f"1半荘平均＝収支 ÷ 打数。打数と着順は、収支が登録されている月の対局だけで数えています。"
                       f"月あたり最高・最低は、その月の打数が10打以上の月だけで比べます。"
                       f"店内順位は収支が登録されている人のうち、{_min_g}打以上の人の中での順位です。")

        with st.expander("📈 月別収支の推移", expanded=False):
            _dg = _pp["rows"].copy()
            _mg = _profit_months_with_games(_dg)[["年月", "打数", "1着", "2着", "3着", "月1半荘"]]
            _dg["累計"] = _dg["収支pt"].cumsum()
            if len(_dg) >= 2:
                _base = alt.Chart(_dg).encode(x=alt.X("年月:N", title="年月", sort=None))
                _bars = _base.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                    y=alt.Y("収支pt:Q", title="月別収支 (pt)"),
                    color=alt.condition(alt.datum.収支pt >= 0,
                                        alt.value("#24633f"), alt.value("#9a2f2f")),
                    tooltip=["年月", "収支pt", "累計"])
                _line = _base.mark_line(color="#1f4d3a", strokeWidth=2.5, point=True).encode(
                    y=alt.Y("累計:Q", title="累計 (pt)"), tooltip=["年月", "累計"])
                _ch = alt.layer(_bars, _line).resolve_scale(y="independent").properties(
                    height=280).configure_view(strokeWidth=0, fill="#f4f5f1").configure_axis(
                    gridColor="#d9dfda", labelColor="#525c56", titleColor="#525c56")
                st.altair_chart(_ch, use_container_width=True)
                st.caption("🟩 プラスの月 / 🟥 マイナスの月 / 🟤 累計の推移")

                _g1 = _mg.dropna(subset=["月1半荘"]).rename(columns={"月1半荘": "1半荘平均"})
                if len(_g1) >= 2:
                    _g1 = _g1.assign(**{"1半荘平均": _g1["1半荘平均"].round(1)})
                    _ch2 = alt.Chart(_g1).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                        x=alt.X("年月:N", title="年月", sort=None),
                        y=alt.Y("1半荘平均:Q", title="月別 1半荘平均 (pt)"),
                        color=alt.condition(alt.datum["1半荘平均"] >= 0,
                                            alt.value("#24633f"), alt.value("#9a2f2f")),
                        tooltip=["年月", "1半荘平均", "打数"]).properties(
                        height=220).configure_view(strokeWidth=0, fill="#f4f5f1").configure_axis(
                        gridColor="#d9dfda", labelColor="#525c56", titleColor="#525c56")
                    st.altair_chart(_ch2, use_container_width=True)
                    st.caption("月ごとの1半荘平均（その月の収支 ÷ その月の打数）")
            _show = _dg.merge(_mg, on="年月", how="left")
            _n = _show["打数"].fillna(0).astype(int)
            _show["打数"] = _n
            _show["1半荘平均"] = _show["月1半荘"].map(lambda v: "−" if pd.isna(v) else f"{v:+,.1f}")
            _show["平均着順"] = [
                "−" if n == 0 else f"{(a + 2 * b + 3 * c) / n:.2f}"
                for n, a, b, c in zip(_n, _show["1着"].fillna(0), _show["2着"].fillna(0), _show["3着"].fillna(0))
            ]
            _show["収支pt"] = _show["収支pt"].map(lambda v: f"{int(v):+,}")
            _show["累計"] = _show["累計"].map(lambda v: f"{int(v):+,}")
            # 備考があるときだけ、備考は別の表に分けて出す (スマホで横にはみ出さないように)
            _has_note = _show["備考"].fillna("").astype(str).str.strip().ne("").any()
            show_table(_show[["年月", "収支pt", "打数", "1半荘平均", "平均着順", "累計"]
                             + (["備考"] if _has_note else [])].iloc[::-1],
                       split=[["収支pt", "打数", "1半荘平均", "平均着順", "累計"], ["備考"]] if _has_note else None)

    # === 追加分析: データから読み取れる情報 ===
    st.divider()
    section_title("🔍", "詳細分析")

    an1, an2, an3, an4 = st.tabs([
        "📈 調子の推移", "🎲 卓・同卓人数", "⏰ 時間帯別", "🏅 自己ベスト"
    ])

    # ---------- 調子の推移 (直近50戦の移動平均) ----------
    with an1:
        st.caption("直近の着順を時系列で見て、調子の波を確認します。")
        if len(seq_ranks) >= 10:
            window = min(20, max(5, len(seq_ranks) // 5))
            recent = seq_ranks[-100:] if len(seq_ranks) > 100 else seq_ranks
            ser = pd.Series(recent)
            ma = ser.rolling(window=window, min_periods=1).mean()
            df_tr = pd.DataFrame({
                "戦": range(1, len(recent) + 1),
                "着順": recent,
                f"移動平均({window}戦)": ma.round(3),
            })
            base = alt.Chart(df_tr).encode(x=alt.X("戦:Q", title="直近からの経過"))
            pts = base.mark_circle(size=45, color="#1f4d3a", opacity=0.55).encode(
                y=alt.Y("着順:Q", scale=alt.Scale(domain=[3.3, 0.7]), title="着順"),
                tooltip=["戦", "着順"])
            line = base.mark_line(color="#274f85", strokeWidth=2.5).encode(
                y=alt.Y(f"移動平均({window}戦):Q"),
                tooltip=["戦", f"移動平均({window}戦)"])
            ch = alt.layer(pts, line).properties(height=280).configure_view(
                strokeWidth=0, fill="#f4f5f1").configure_axis(
                gridColor="#d9dfda", labelColor="#525c56", titleColor="#525c56")
            st.altair_chart(ch, use_container_width=True)
            st.caption("🟤 各対局の着順  /  🔵 移動平均 (下にあるほど好調)")

            # 前半 vs 後半の比較
            half = len(seq_ranks) // 2
            if half >= 5:
                fh = sum(seq_ranks[:half]) / half
                sh = sum(seq_ranks[half:]) / len(seq_ranks[half:])
                diff = fh - sh
                trend = ("📈 上向き" if diff > 0.05 else
                         "📉 下向き" if diff < -0.05 else "➡️ 横ばい")
                st.markdown(f"""
                <div style="margin-top:0.5rem;">
                    <span class="rankpt-pt">前半 <strong>{fh:.3f}</strong></span>
                    <span class="rankpt-pt">後半 <strong>{sh:.3f}</strong></span>
                    <span class="rankpt-pt">傾向 <strong>{trend}</strong></span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("データが少ないため表示できません (10戦以上必要)")

    # ---------- 卓・同卓人数 ----------
    with an2:
        st.caption("どの卓でよく打っているか、同卓した相手の広さ。")
        tbl_ranks = {}
        for row in _rows(df_filtered):
            for s in ["A", "B", "C"]:
                if row[f"{s}さん"] == selected_player:
                    try:
                        rk = int(float(row[f"{s}着順"]))
                    except Exception:
                        rk = 0
                    if rk in (1, 2, 3):
                        tno = row.get("TableNo", 0)
                        tbl_ranks.setdefault(tno, []).append(rk)
                    break
        if tbl_ranks:
            rows = []
            tot = sum(len(v) for v in tbl_ranks.values())
            for tno, rs in sorted(tbl_ranks.items(), key=lambda x: -len(x[1])):
                c = len(rs)
                rows.append({
                    "卓": f"{int(tno)}卓" if tno else "不明",
                    "打数": c,
                    "使用率": f"{c/tot*100:.2f}%",
                    "平均着順": f"{sum(rs)/c:.3f}",
                    "トップ率": f"{rs.count(1)/c*100:.2f}%",
                })
            show_table(pd.DataFrame(rows), hide_index=True, use_container_width=True)

        st.markdown(f"""
        <div style="margin-top:0.6rem;">
            <span class="rankpt-pt">👥 対戦した人数 <strong>{len(compatibility)}</strong>人</span>
            <span class="rankpt-pt">🀄 のべ同卓 <strong>{sum(d['count'] for d in compatibility.values())}</strong>回</span>
        </div>
        """, unsafe_allow_html=True)

    # ---------- 時間帯別 (昼夜のみ) ----------
    with an3:
        st.caption("昼 (9:00-21:00) と 夜 (21:00-翌9:00) で成績に差があるかを比較します。")
        day_r, night_r = [], []
        for row in _rows(df_filtered):
            for s in ["A", "B", "C"]:
                if row[f"{s}さん"] == selected_player:
                    try:
                        rk = int(float(row[f"{s}着順"]))
                    except Exception:
                        rk = 0
                    dto = row.get("日時Obj")
                    if rk in (1, 2, 3) and pd.notna(dto):
                        if 9 <= int(dto.hour) <= 20:
                            day_r.append(rk)
                        else:
                            night_r.append(rk)
                    break

        if not day_r and not night_r:
            st.info("時間情報のあるデータがありません")
        else:
            total_n = len(day_r) + len(night_r)
            cols = st.columns(2)
            for col, label, rs, accent in [
                (cols[0], "☀️ 昼 (9:00-21:00)", day_r, "var(--accent)"),
                (cols[1], "🌙 夜 (21:00-翌9:00)", night_r, "var(--accent2)"),
            ]:
                with col:
                    if rs:
                        c = len(rs)
                        r1, r2, r3 = rs.count(1), rs.count(2), rs.count(3)
                        st.markdown(f"""
                        <div style="background:var(--bg-card);border:1px solid {accent};
                                    border-left:4px solid {accent};
                                    border-radius:10px;padding:0.8rem 1rem;">
                            <div style="font-size:0.82rem;color:var(--text-muted);font-weight:700;">
                                {label}</div>
                            <div style="font-size:1.8rem;font-weight:900;color:{accent};
                                        line-height:1.2;">{sum(rs)/c:.3f}</div>
                            <div style="font-size:0.72rem;color:var(--text-muted);
                                        margin-bottom:0.4rem;">平均着順</div>
                            <div style="font-size:0.8rem;color:var(--text-primary);">
                                {c}戦 <span style="color:var(--text-muted);">
                                ({c/total_n*100:.1f}%)</span>
                            </div>
                            <div style="font-size:0.78rem;color:var(--text-muted);margin-top:0.3rem;">
                                🥇{r1} 🥈{r2} 🥉{r3}<br>
                                トップ率 <strong style="color:{accent};">{r1/c*100:.2f}%</strong> /
                                ラス回避率 <strong style="color:{accent};">{(c-r3)/c*100:.2f}%</strong>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.info(f"{label} のデータなし")

            # 差の判定
            if day_r and night_r:
                da = sum(day_r) / len(day_r)
                na = sum(night_r) / len(night_r)
                diff = abs(da - na)
                better = "☀️ 昼" if da < na else "🌙 夜"
                if diff < 0.03:
                    msg = "💡 昼夜での成績差はほとんどありません"
                else:
                    msg = f"💡 **{better}** の方が平均着順が **{diff:.3f}** 良い"
                st.caption(msg)

    # ---------- 自己ベスト ----------
    with an4:
        st.caption("これまでの記録の中でのベスト・ワースト。")
        # 日別の成績
        day_ranks = {}
        for row in _rows(df_filtered):
            for s in ["A", "B", "C"]:
                if row[f"{s}さん"] == selected_player:
                    try:
                        rk = int(float(row[f"{s}着順"]))
                    except Exception:
                        rk = 0
                    if rk in (1, 2, 3):
                        day_ranks.setdefault(row["論理日付"], []).append(rk)
                    break
        # 5戦以上打った日だけを対象
        valid_days = {d: rs for d, rs in day_ranks.items() if len(rs) >= 5}
        if valid_days:
            best_day = min(valid_days.items(), key=lambda x: sum(x[1]) / len(x[1]))
            worst_day = max(valid_days.items(), key=lambda x: sum(x[1]) / len(x[1]))
            most_day = max(day_ranks.items(), key=lambda x: len(x[1]))
            wn = ["月", "火", "水", "木", "金", "土", "日"]

            def _day_card(label, d, rs, color):
                c = len(rs)
                try:
                    dl = f"{d.strftime('%Y/%m/%d')} ({wn[d.weekday()]})"
                except Exception:
                    dl = str(d)
                return f"""
                <div style="background:var(--bg-card);border:1px solid {color};
                            border-left:4px solid {color};border-radius:10px;
                            padding:0.7rem 1rem;margin-bottom:0.5rem;">
                    <div style="font-size:0.78rem;color:var(--text-muted);">{label}</div>
                    <div style="font-size:1.05rem;font-weight:800;color:var(--text-primary);">{dl}</div>
                    <div style="font-size:0.8rem;color:var(--text-muted);margin-top:0.2rem;">
                        {c}戦 / 平均着順 <strong style="color:{color};">{sum(rs)/c:.3f}</strong>
                        / 🥇{rs.count(1)} 🥈{rs.count(2)} 🥉{rs.count(3)}
                    </div>
                </div>"""

            st.markdown(
                _day_card("🌟 ベストな日 (5戦以上)", best_day[0], best_day[1], "var(--accent)") +
                _day_card("💀 ワーストな日 (5戦以上)", worst_day[0], worst_day[1], "var(--red)") +
                _day_card("🔥 最も打った日", most_day[0], most_day[1], "var(--accent2)"),
                unsafe_allow_html=True)

        # 通算の記録
        st.markdown(f"""
        <div style="margin-top:0.6rem;">
            <span class="rankpt-pt">🔥 最長連勝 <strong>{max_win}</strong></span>
            <span class="rankpt-pt">🛡️ 最長ラス回避 <strong>{max_lastavoid}</strong></span>
            <span class="rankpt-pt">💀 最長連続ラス <strong>{max_last}</strong></span>
            <span class="rankpt-pt">📅 1日最多 <strong>{max(len(v) for v in day_ranks.values()) if day_ranks else 0}</strong>戦</span>
        </div>
        """, unsafe_allow_html=True)

    st.divider()
    # 稼働日リスト
    section_title("📅", "稼働日")
    date_list = sorted(list(played_dates), reverse=True)
    show_table(pd.DataFrame(date_list, columns=["日付"]), hide_index=True, use_container_width=True, height=300)

    if compatibility:
        st.divider()
        section_title("🤝", "対戦相手データ (TOP5)")
        comp_data = [{"名前": n, "同卓回数": d["count"], "相性スコア": d["score"]} for n, d in compatibility.items()]
        df_comp = pd.DataFrame(comp_data)
        c_freq, c_good, c_bad = st.columns(3)
        with c_freq:
            st.markdown("**👬 同卓回数**")
            show_table(df_comp.sort_values("同卓回数", ascending=False).head(5).reset_index(drop=True)[["名前", "同卓回数"]], hide_index=True, use_container_width=True)
        with c_good:
            st.markdown("**💖 相性が良い**")
            show_table(df_comp.sort_values("相性スコア", ascending=False).head(5).reset_index(drop=True)[["名前", "相性スコア"]], hide_index=True, use_container_width=True)
        with c_bad:
            st.markdown("**💀 相性が悪い**")
            show_table(df_comp.sort_values("相性スコア", ascending=True).head(5).reset_index(drop=True)[["名前", "相性スコア"]], hide_index=True, use_container_width=True)

    st.divider()
    with st.expander("🀄 個人記録の更新", expanded=False):
        df_mem = load_member_data()
        current_max = 0
        current_yaku = 0
        current_detail = ""
        current_date_str = ""
        target_idx = df_mem.index[df_mem["名前"] == selected_player].tolist()

        if target_idx:
            idx = target_idx[0]
            current_max = int(df_mem.at[idx, "最大飜数"])
            current_yaku = int(df_mem.at[idx, "役満回数"])
            current_detail = df_mem.at[idx, "最大飜数詳細"] if "最大飜数詳細" in df_mem.columns else ""
            current_date_str = df_mem.at[idx, "最大飜数記録日"] if "最大飜数記録日" in df_mem.columns else ""

            c_d1, c_d2, c_d3 = st.columns(3)
            c_d1.metric("最大飜数", f"{current_max} 飜", current_detail if current_detail else None)
            c_d2.metric("役満回数", f"{current_yaku} 回")
            if current_date_str:
                c_d3.metric("記録日", current_date_str)

        with st.form("update_personal_stats_page"):
            c_in1, c_in2 = st.columns(2)
            with c_in1:
                new_max = st.number_input("最大飜数", min_value=0, value=current_max, key="ps_max")
                new_detail = st.text_input("最大飜数詳細 (役名など)", value=current_detail, key="ps_detail")
                new_date_val = st.text_input("記録日 (例: 2026/02/20)", value=current_date_str, key="ps_date")
            with c_in2:
                new_yaku = st.number_input("役満回数", min_value=0, value=current_yaku, key="ps_yaku")
            if st.form_submit_button("💾 更新する", type="primary"):
                if target_idx:
                    df_mem.at[idx, "最大飜数"] = new_max
                    df_mem.at[idx, "役満回数"] = new_yaku
                    if "最大飜数詳細" not in df_mem.columns:
                        df_mem["最大飜数詳細"] = ""
                    if "最大飜数記録日" not in df_mem.columns:
                        df_mem["最大飜数記録日"] = ""
                    df_mem.at[idx, "最大飜数詳細"] = new_detail
                    df_mem.at[idx, "最大飜数記録日"] = new_date_val
                    save_member_data(df_mem)
                    st.success(f"✅ {display_name(selected_player)}さんの記録を更新しました！")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("メンバー登録されていません。「メンバー管理」から登録してください。")

# --- 編集画面 (バッファ方式) ---
def page_edit():
    st.title("データ修正・削除")

    edit_id = st.session_state.get("editing_game_id")
    if not edit_id:
        st.error("編集対象が選択されていません")
        if st.button("🏠 ホームに戻る"):
            st.session_state["page"] = "home"
            st.rerun()
        return

    # 実効データ (バッファ反映後) から対象を探す
    df = load_score_data_effective()
    target_row = df[df["GameNo"] == edit_id]

    if target_row.empty:
        st.error("データが見つかりません（削除された可能性があります）")
        if st.button("🏠 ホームに戻る"):
            st.session_state["page"] = "home"
            st.rerun()
        return

    row = target_row.iloc[0]
    df_mem = load_member_data()
    member_list = get_all_member_names()
    type_map = dict(zip(df_mem["名前"], df_mem["タイプ"]))

    # 未保存データかどうかを判定 (GameNoが負なら未保存の新規追加)
    is_unsaved = edit_id < 0
    status_badge = "🆕 未保存(新規)" if is_unsaved else "💾 保存済み"

    st.markdown(f"""
    <div class="input-status-bar">
        <span class="isb-main">📝 編集中: No.{row['GameNo']}（{row['TableNo']}卓 この日の{row['DailyNo']}回目）</span>
        <span class="isb-sub">{status_badge} ／ 卓: {row['TableNo']} ／ 時刻: {pd.to_datetime(row['日時']).strftime('%H:%M') if row['日時'] else '-'}</span>
    </div>
    """, unsafe_allow_html=True)

    st.info("📌 編集内容は「未保存」状態になります。入力画面の「💾 まとめて保存」ボタンで一括反映してください。")

    with st.form("edit_form"):
        # st.form の中では、送信ボタン以外に on_change (名前を変えたらタイプも切り替える) を付けられない。
        # 付けると StreamlitInvalidFormCallbackError で画面が開かないので、ここでは type_map を渡さない。
        p1_n, p1_t, p1_r = player_input_row_dynamic("A席", member_list, row["Aさん"], row["Aタイプ"], int(float(row["A着順"])), [1, 2, 3], "_edit", None)
        p2_n, p2_t, p2_r = player_input_row_dynamic("B席", member_list, row["Bさん"], row["Bタイプ"], int(float(row["B着順"])), [1, 2, 3], "_edit", None)
        p3_n, p3_t, p3_r = player_input_row_dynamic("C席", member_list, row["Cさん"], row["Cタイプ"], int(float(row["C着順"])), [1, 2, 3], "_edit", None)

        st.markdown("**📋 備考**（複数選べます）")
        cur_note = str(row["備考"] or "")
        cur_tags = note_tags(cur_note)
        # 選択肢以外の文字 (昔の手入力など) は消さずに残す
        other_note = _normalize_note(cur_note)
        for t in cur_tags:
            other_note = other_note.replace(t, "")
        other_note = other_note.strip(" 、,・/　")
        sel_tags = st.pills("内容", list(NOTE_DISCOUNTS), selection_mode="multi",
                            format_func=lambda m: f"{m}（−{NOTE_DISCOUNTS[m]}枚）",
                            default=cur_tags, key=f"edit_note_tags_{edit_id}") or []
        if other_note:
            st.caption(f"そのほかの備考（そのまま残します）: {other_note}")
        note = "、".join([t for t in NOTE_DISCOUNTS if t in sel_tags] + ([other_note] if other_note else []))

        # 修正・削除には理由が必須 (logs シートの「詳細」の最後に「理由: …」として残す)
        edit_reason = st.text_input("修正・削除の理由（必ず書いてください）", key=f"edit_reason_{edit_id}",
                                    max_chars=100, placeholder="例: 着順を逆に入れた、名前を取り違えた").strip()

        st.divider()
        c_up, c_del, c_can = st.columns(3)
        with c_up:
            submit_update = st.form_submit_button("🔄 更新を一時保存", type="primary", use_container_width=True)
        with c_del:
            submit_delete = st.form_submit_button("🗑 削除を一時保存", use_container_width=True)
        with c_can:
            submit_cancel = st.form_submit_button("キャンセル", use_container_width=True)

        if submit_cancel:
            st.session_state["page"] = st.session_state.get("edit_return_page", "home")
            st.session_state["editing_game_id"] = None
            st.rerun()

        if (submit_update or submit_delete) and not edit_reason:
            st.error("修正・削除の理由を書いてください")
        elif submit_update:
            if not p1_n or not p2_n or not p3_n:
                st.error("名前を選択してください")
            elif sorted([p1_r, p2_r, p3_r]) != [1, 2, 3]:
                st.error("着順が重複しています")
            else:
                new_data = {
                    "GameNo": row["GameNo"], "TableNo": row["TableNo"], "SetNo": row["SetNo"],
                    "日時": row["日時"], "備考": note,
                    "Aさん": p1_n, "Aタイプ": p1_t, "A着順": p1_r,
                    "Bさん": p2_n, "Bタイプ": p2_t, "B着順": p2_r,
                    "Cさん": p3_n, "Cタイプ": p3_t, "C着順": p3_r
                }
                changes_list = []
                compare_keys = [
                    ("備考", "備考"), ("A名前", "Aさん"), ("A着順", "A着順"), ("Aタイプ", "Aタイプ"),
                    ("B名前", "Bさん"), ("B着順", "B着順"), ("Bタイプ", "Bタイプ"),
                    ("C名前", "Cさん"), ("C着順", "C着順"), ("Cタイプ", "Cタイプ"),
                ]
                for label_, key in compare_keys:
                    old_val = row[key]
                    new_val = new_data[key]
                    if str(old_val) != str(new_val):
                        changes_list.append(f"{label_}: {old_val}→{new_val}")
                diff_text = (", ".join(changes_list) if changes_list else "変更なし") + f" 理由: {edit_reason}"

                buffer_update(edit_id, new_data, detail=diff_text)
                st.session_state["success_msg"] = f"🔄 修正を一時保存しました — 未保存: {pending_count()}件"
                st.session_state["page"] = st.session_state.get("edit_return_page", "home")
                st.session_state["editing_game_id"] = None
                st.rerun()

        elif submit_delete:
            del_info = f"{row['日時']} {row['TableNo']}卓 理由: {edit_reason}"
            buffer_delete(edit_id, info=del_info)
            st.session_state["success_msg"] = f"🗑 削除を一時保存しました — 未保存: {pending_count()}件"
            st.session_state["page"] = st.session_state.get("edit_return_page", "home")
            st.session_state["editing_game_id"] = None
            st.rerun()

# --- 履歴画面 (改善版) ---
def page_history():
    render_top_nav("history")
    st.title("過去データ参照")
    render_pending_bar(location_key="history")

    df = load_score_data_effective()
    if df.empty:
        st.info("データがありません")
        return

    # タブで各種データを切り替え
    tab1, tab_shop, tab2, tab3 = st.tabs([
        "📈 期間統計・詳細検索", "🏪 店舗データ分析",
        "👥 2人対戦データ", "👥👤 3人対戦データ"
    ])

    with tab1:
        _page_history_overview(df)
    with tab_shop:
        _page_shop_analytics(df)
    with tab2:
        _page_history_versus_2(df)
    with tab3:
        _page_history_versus_3(df)


def _page_shop_analytics(df):
    """店舗全体の多角的なデータ分析"""
    st.caption("店舗全体の稼働状況を、月別・曜日別・時間帯別などさまざまな切り口で分析します。")

    if "論理日付" not in df.columns or df.empty:
        st.info("データがありません")
        return

    # === 期間フィルタ ===
    min_date = df["論理日付"].min()
    max_date = df["論理日付"].max()
    c1, c2 = st.columns([2, 1])
    with c1:
        rng = st.date_input("集計期間", value=(min_date, max_date), key="shop_range")
    with c2:
        tf = st.selectbox("時間帯", ["全日", "9:00-21:00 (昼)", "21:00-翌9:00 (夜)"], key="shop_time")

    d = df.copy()
    if isinstance(rng, tuple) and len(rng) == 2:
        d = d[(d["論理日付"] >= rng[0]) & (d["論理日付"] <= rng[1])]
    elif isinstance(rng, tuple) and len(rng) == 1:
        d = d[d["論理日付"] == rng[0]]
    if tf == "9:00-21:00 (昼)":
        d = d[d["日時Obj"].dt.hour.between(9, 20)]
    elif tf == "21:00-翌9:00 (夜)":
        d = d[~d["日時Obj"].dt.hour.between(9, 20)]

    if d.empty:
        st.warning("指定条件のデータはありません")
        return

    # === 対局レコードを展開 ===
    recs = []
    for row in _rows(d):
        dt_obj = row.get("日時Obj")
        ld = row.get("論理日付")
        hour = dt_obj.hour if pd.notna(dt_obj) else None
        for seat in ["A", "B", "C"]:
            nm = str(row.get(f"{seat}さん", "")).strip()
            if not nm:
                continue
            try:
                rk = int(float(row.get(f"{seat}着順", 0)))
            except:
                rk = 0
            if rk not in (1, 2, 3):
                continue
            recs.append({
                "name": nm, "rank": rk, "seat": seat,
                "type": str(row.get(f"{seat}タイプ", "")).strip(),
                "date": ld, "hour": hour,
                "table": row.get("TableNo", 0),
                "ym": str(pd.Period(ld, freq="M")) if pd.notna(ld) else "",
                "weekday": ld.weekday() if pd.notna(ld) else None,
            })
    if not recs:
        st.warning("集計できるデータがありません")
        return
    dr = pd.DataFrame(recs)

    # === サマリ ===
    total_games = len(d)
    total_days = d["論理日付"].nunique()
    total_players = dr["name"].nunique()
    total_tables = d["TableNo"].nunique() if "TableNo" in d.columns else 0
    avg_per_day = total_games / total_days if total_days else 0
    st.markdown(f"""
    <div style="margin:0.5rem 0 1rem;">
        <span class="rankpt-pt">🀄 総対局 <strong>{total_games:,}</strong></span>
        <span class="rankpt-pt">📅 稼働日数 <strong>{total_days}</strong>日</span>
        <span class="rankpt-pt">📈 1日平均 <strong>{avg_per_day:.1f}</strong>半荘</span>
        <span class="rankpt-pt">👥 のべ参加者 <strong>{total_players}</strong>人</span>
        <span class="rankpt-pt">🎲 使用卓数 <strong>{total_tables}</strong></span>
    </div>
    """, unsafe_allow_html=True)

    tabs = st.tabs([
        "📅 月別稼働", "🕐 時間帯別", "📆 曜日別",
        "🎯 ルール別", "💺 席別", "🎲 卓別",
        "👥 プレイヤー稼働", "🔥 繁忙日ランキング",
    ])

    def _bar_chart(df_plot, x_col, y_col, x_title, y_title, color="#1f4d3a"):
        ch = alt.Chart(df_plot).mark_bar(color=color, cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X(f"{x_col}:N", title=x_title, sort=None),
            y=alt.Y(f"{y_col}:Q", title=y_title),
            tooltip=list(df_plot.columns),
        ).properties(height=260).configure_view(strokeWidth=0, fill="#f4f5f1").configure_axis(
            gridColor="#d9dfda", labelColor="#525c56", titleColor="#525c56")
        st.altair_chart(ch, use_container_width=True)

    # ---------- 月別稼働 ----------
    with tabs[0]:
        st.caption("月ごとの対局数・稼働日数・参加人数の推移。")
        g = dr.groupby("ym").agg(
            のべ人数=("name", "count"),
            参加者数=("name", "nunique"),
            稼働日数=("date", "nunique"),
        ).reset_index()
        g["半荘数"] = (g["のべ人数"] / 3).astype(int)
        g["1日平均"] = (g["半荘数"] / g["稼働日数"]).round(1)
        g = g.rename(columns={"ym": "年月"})
        g = g[["年月", "半荘数", "稼働日数", "1日平均", "参加者数"]].sort_values("年月")
        _bar_chart(g, "年月", "半荘数", "年月", "半荘数")
        show_table(g.sort_values("年月", ascending=False), hide_index=True, use_container_width=True)

    # ---------- 時間帯別 ----------
    with tabs[1]:
        st.caption("何時台に何半荘打たれているか。深夜帯(0-8時)は翌日ではなく前営業日として集計。")
        gh = dr[dr["hour"].notna()].copy()
        if gh.empty:
            st.info("時間情報のあるデータがありません")
        else:
            gh["hour"] = gh["hour"].astype(int)
            # 9時始まりの並び (9,10,...,23,0,1,...,8)
            order = list(range(9, 24)) + list(range(0, 9))
            agg = gh.groupby("hour").agg(
                のべ人数=("name", "count"), 平均着順=("rank", "mean")
            ).reset_index()
            agg["半荘数"] = (agg["のべ人数"] / 3).round(1)
            agg["hour_order"] = agg["hour"].apply(lambda h: order.index(h) if h in order else 99)
            agg = agg.sort_values("hour_order")
            agg["時間帯"] = agg["hour"].apply(lambda h: f"{h:02d}時台")
            plot = agg[["時間帯", "半荘数"]]
            _bar_chart(plot, "時間帯", "半荘数", "時間帯", "半荘数", color="#274f85")

            # 昼夜の比較
            day_n = len(gh[gh["hour"].between(9, 20)]) / 3
            night_n = len(gh[~gh["hour"].between(9, 20)]) / 3
            tot = day_n + night_n
            if tot > 0:
                st.markdown(f"""
                <div style="margin:0.6rem 0;">
                    <span class="rankpt-pt">☀️ 昼 (9-21時) <strong>{day_n:.0f}</strong>半荘
                        ({day_n/tot*100:.1f}%)</span>
                    <span class="rankpt-pt">🌙 夜 (21-翌9時) <strong>{night_n:.0f}</strong>半荘
                        ({night_n/tot*100:.1f}%)</span>
                </div>
                """, unsafe_allow_html=True)
            show_table(
                agg[["時間帯", "半荘数", "平均着順"]].assign(
                    平均着順=lambda x: x["平均着順"].map('{:.3f}'.format)),
                hide_index=True, use_container_width=True)

    # ---------- 曜日別 ----------
    with tabs[2]:
        st.caption("曜日ごとの稼働状況。どの曜日が忙しいかが分かります。")
        wn = ["月", "火", "水", "木", "金", "土", "日"]
        gw = dr[dr["weekday"].notna()].copy()
        if gw.empty:
            st.info("データがありません")
        else:
            gw["weekday"] = gw["weekday"].astype(int)
            agg = gw.groupby("weekday").agg(
                のべ人数=("name", "count"), 稼働日数=("date", "nunique"),
                参加者数=("name", "nunique"),
            ).reset_index()
            agg["半荘数"] = (agg["のべ人数"] / 3).astype(int)
            agg["1日平均"] = (agg["半荘数"] / agg["稼働日数"]).round(1)
            agg["曜日"] = agg["weekday"].map(lambda i: wn[i])
            agg = agg.sort_values("weekday")
            _bar_chart(agg[["曜日", "半荘数"]], "曜日", "半荘数", "曜日", "半荘数", color="#24633f")
            show_table(agg[["曜日", "半荘数", "稼働日数", "1日平均", "参加者数"]],
                         hide_index=True, use_container_width=True)
            best = agg.loc[agg["1日平均"].idxmax()]
            st.caption(f"💡 1日あたりの半荘数が最も多い曜日: **{best['曜日']}曜日** ({best['1日平均']}半荘/日)")

    # ---------- ルール別 ----------
    with tabs[3]:
        st.caption("A客/AS/B客/BS それぞれの打数比率。ゲーム代の内訳把握にも使えます。")
        gt = dr[dr["type"] != ""].copy()
        if gt.empty:
            st.info("タイプ情報のあるデータがありません")
        else:
            agg = gt.groupby("type").agg(
                打数=("name", "count"), 平均着順=("rank", "mean"), 人数=("name", "nunique")
            ).reset_index().rename(columns={"type": "タイプ"})
            total = agg["打数"].sum()
            agg["比率"] = (agg["打数"] / total * 100).round(2)
            agg = agg.sort_values("打数", ascending=False)
            _bar_chart(agg[["タイプ", "打数"]], "タイプ", "打数", "タイプ", "打数", color="#8f4718")
            show_table(
                agg[["タイプ", "打数", "比率", "人数", "平均着順"]].assign(
                    比率=lambda x: x["比率"].map('{:.2f}%'.format),
                    平均着順=lambda x: x["平均着順"].map('{:.3f}'.format)),
                hide_index=True, use_container_width=True)

    # ---------- 席別 ----------
    with tabs[4]:
        st.caption("A席/B席/C席の有利不利を検証。理論上はすべて平均2.000になるはずです。")
        agg = dr.groupby("seat").agg(
            打数=("name", "count"), 平均着順=("rank", "mean"),
            トップ数=("rank", lambda x: (x == 1).sum()),
            ラス数=("rank", lambda x: (x == 3).sum()),
        ).reset_index().rename(columns={"seat": "席"})
        agg["トップ率"] = (agg["トップ数"] / agg["打数"] * 100).round(2)
        agg["ラス率"] = (agg["ラス数"] / agg["打数"] * 100).round(2)
        agg["席"] = agg["席"] + "席"
        show_table(
            agg[["席", "打数", "平均着順", "トップ率", "ラス率"]].assign(
                平均着順=lambda x: x["平均着順"].map('{:.4f}'.format),
                トップ率=lambda x: x["トップ率"].map('{:.2f}%'.format),
                ラス率=lambda x: x["ラス率"].map('{:.2f}%'.format)),
            hide_index=True, use_container_width=True)
        diff = agg["平均着順"].max() - agg["平均着順"].min()
        st.caption(f"💡 席による平均着順の最大差: **{diff:.4f}** "
                   f"(0に近いほど席の有利不利がない)")

    # ---------- 卓別 ----------
    with tabs[5]:
        st.caption("卓ごとの使用状況。")
        gtb = d.copy()
        if "TableNo" in gtb.columns:
            agg = gtb.groupby("TableNo").agg(
                半荘数=("GameNo", "count"), 稼働日数=("論理日付", "nunique")
            ).reset_index().rename(columns={"TableNo": "卓番"})
            agg["1日平均"] = (agg["半荘数"] / agg["稼働日数"]).round(1)
            agg = agg.sort_values("半荘数", ascending=False)
            agg["卓番"] = agg["卓番"].astype(int).astype(str) + "卓"
            _bar_chart(agg[["卓番", "半荘数"]], "卓番", "半荘数", "卓", "半荘数", color="#6e4290")
            show_table(agg, hide_index=True, use_container_width=True)
        else:
            st.info("卓情報がありません")

    # ---------- プレイヤー稼働 ----------
    with tabs[6]:
        st.caption("よく来ているプレイヤーの稼働状況 (打数上位30人)。")
        agg = dr.groupby("name").agg(
            打数=("name", "count"), 来店日数=("date", "nunique"),
            平均着順=("rank", "mean"),
        ).reset_index().rename(columns={"name": "名前"})
        agg["1日平均打数"] = (agg["打数"] / agg["来店日数"]).round(1)
        agg = agg.sort_values("打数", ascending=False).head(30).reset_index(drop=True)
        agg.insert(0, "順位", agg.index + 1)
        show_table(
            agg[["順位", "名前", "打数", "来店日数", "1日平均打数", "平均着順"]].assign(
                平均着順=lambda x: x["平均着順"].map('{:.3f}'.format)),
            hide_index=True, use_container_width=True)

    # ---------- 繁忙日ランキング ----------
    with tabs[7]:
        st.caption("1日の半荘数が多かった日のランキング (上位30日)。")
        agg = d.groupby("論理日付").agg(半荘数=("GameNo", "count")).reset_index()
        # 参加人数も
        pl = dr.groupby("date")["name"].nunique().reset_index().rename(
            columns={"date": "論理日付", "name": "参加者数"})
        agg = agg.merge(pl, on="論理日付", how="left")
        agg = agg.sort_values("半荘数", ascending=False).head(30).reset_index(drop=True)
        wn = ["月", "火", "水", "木", "金", "土", "日"]
        agg["曜日"] = agg["論理日付"].apply(lambda x: wn[x.weekday()] if pd.notna(x) else "")
        agg.insert(0, "順位", agg.index + 1)
        agg["日付"] = agg["論理日付"].astype(str)
        show_table(agg[["順位", "日付", "曜日", "半荘数", "参加者数"]],
                     hide_index=True, use_container_width=True)


def page_versus2():
    """2人対戦データ専用ページ (ホームから直接アクセス可能)"""
    render_top_nav("versus2")
    st.title("2人対戦データ")
    render_pending_bar(location_key="versus2")

    df = load_score_data_effective()
    if df.empty:
        st.info("データがありません")
        return
    _page_history_versus_2(df)

def page_versus3():
    """3人対戦データ専用ページ (ホームから直接アクセス可能)"""
    render_top_nav("versus3")
    st.title("3人対戦データ")
    render_pending_bar(location_key="versus3")

    df = load_score_data_effective()
    if df.empty:
        st.info("データがありません")
        return
    _page_history_versus_3(df)

def _versus_game_list(df_vs):
    """
    対戦データの「同卓した試合一覧」用の表。スマホに収まるよう、
    日時は2行、各席は「着順の印 + 名前」を1マスにまとめる。
    """
    d = df_vs.sort_values("日時Obj", ascending=False)
    medal = {1: "🥇", 2: "🥈", 3: "🥉"}

    def _seat(name, rank):
        r = pd.to_numeric(rank, errors="coerce")
        mark = medal.get(int(r), "") if pd.notna(r) else ""
        return f"{mark}{display_name(name)}"

    out = pd.DataFrame({
        "日時": d["日時Obj"].dt.strftime("%y/%m/%d %H:%M"),
        "卓": d["TableNo"].astype(str),
        "A席": [_seat(n, r) for n, r in zip(d["Aさん"], d["A着順"])],
        "B席": [_seat(n, r) for n, r in zip(d["Bさん"], d["B着順"])],
        "C席": [_seat(n, r) for n, r in zip(d["Cさん"], d["C着順"])],
    })
    notes = d["備考"].fillna("").astype(str).str.strip()
    if notes.ne("").any():
        out["備考"] = notes.values
    return out


def _page_history_versus_2(df):
    """2人を選択して、その2人が同卓した試合データを表示"""
    section_title("👥", "2人を選択")
    st.caption("選択した2人が同卓した試合のデータを表示します")

    all_players = get_all_member_names()
    if len(all_players) < 2:
        st.warning("メンバーが2人以上必要です")
        return

    p1, p2 = name_pickers(["👤 プレイヤー1", "👤 プレイヤー2"], all_players, "vs2")

    if not p1 or not p2:
        st.info("☝️ 2人を選択してください")
        return

    # 同卓試合を抽出
    def has_both(row, a, b):
        names = [row["Aさん"], row["Bさん"], row["Cさん"]]
        return a in names and b in names

    mask = df.apply(lambda r: has_both(r, p1, p2), axis=1)
    df_vs = df[mask].copy()

    if df_vs.empty:
        st.warning(f"「{display_name(p1)}」と「{display_name(p2)}」が同卓した試合はありません")
        return

    # 統計を計算
    p1_ranks = []
    p2_ranks = []
    p1_wins = 0  # p1がp2より上位だった回数
    p2_wins = 0
    draws = 0  # 同じ着順はあり得ないが念のため

    for row in _rows(df_vs):
        r1, r2 = None, None
        for s in ["A", "B", "C"]:
            if row[f"{s}さん"] == p1:
                try: r1 = int(float(row[f"{s}着順"]))
                except: pass
            if row[f"{s}さん"] == p2:
                try: r2 = int(float(row[f"{s}着順"]))
                except: pass
        if r1 and r2 and r1 > 0 and r2 > 0:
            p1_ranks.append(r1)
            p2_ranks.append(r2)
            if r1 < r2: p1_wins += 1
            elif r1 > r2: p2_wins += 1
            else: draws += 1

    total = len(p1_ranks)
    if total == 0:
        st.warning("有効なデータがありません")
        return

    # サマリーカード
    st.markdown(f"""
    <div class="quick-stat-bar">
        <div class="quick-stat-item blue">
            <div class="qs-label">同卓回数</div>
            <div class="qs-value">{total}<span style="font-size:0.8rem;color:var(--text-muted);"> 回</span></div>
        </div>
        <div class="quick-stat-item green">
            <div class="qs-label">{display_name(p1)} 直接対決 勝</div>
            <div class="qs-value">{p1_wins}<span style="font-size:0.8rem;color:var(--text-muted);"> 回</span></div>
        </div>
        <div class="quick-stat-item red">
            <div class="qs-label">{display_name(p2)} 直接対決 勝</div>
            <div class="qs-value">{p2_wins}<span style="font-size:0.8rem;color:var(--text-muted);"> 回</span></div>
        </div>
        <div class="quick-stat-item">
            <div class="qs-label">{display_name(p1)} 勝率</div>
            <div class="qs-value" style="font-size:1.2rem;">{p1_wins/total*100:.1f}%</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 着順分布テーブル
    section_title("📊", "着順の分布")

    def calc_stats(ranks, name):
        c = len(ranks)
        if c == 0: return None
        r1 = ranks.count(1); r2 = ranks.count(2); r3 = ranks.count(3)
        return {
            "プレイヤー": name,
            "打数": c,
            "平均着順": f"{sum(ranks)/c:.3f}",
            "1着": f"{r1} ({r1/c*100:.1f}%)",
            "2着": f"{r2} ({r2/c*100:.1f}%)",
            "3着": f"{r3} ({r3/c*100:.1f}%)",
            "トップ率": f"{r1/c*100:.2f}%",
            "ラス回避率": f"{(c-r3)/c*100:.2f}%",
        }

    rows = []
    s1 = calc_stats(p1_ranks, p1)
    s2 = calc_stats(p2_ranks, p2)
    if s1: rows.append(s1)
    if s2: rows.append(s2)
    show_table(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    # 直接対決マトリックス
    section_title("⚔️", "直接対決の内訳")
    st.caption(f"{display_name(p1)} の着順 × {display_name(p2)} の着順 (同卓した全試合)")

    matrix = [[0]*3 for _ in range(3)]
    for a, b in zip(p1_ranks, p2_ranks):
        if 1 <= a <= 3 and 1 <= b <= 3:
            matrix[a-1][b-1] += 1

    matrix_html = f"""
    <table class="stats-table" style="width:auto;margin:0 auto;">
        <thead>
            <tr>
                <th rowspan="2" style="background:var(--bg-card2);"></th>
                <th colspan="3" style="background:var(--accent-soft);color:var(--accent);">{display_name(p2)} 着順</th>
            </tr>
            <tr>
                <th>1着</th><th>2着</th><th>3着</th>
            </tr>
        </thead>
        <tbody>
    """
    rank_labels = ["1着", "2着", "3着"]
    for i in range(3):
        matrix_html += f'<tr><th style="background:var(--accent-soft);color:var(--accent);">{display_name(p1)}<br>{rank_labels[i]}</th>'
        for j in range(3):
            val = matrix[i][j]
            if i == j:
                cell_color = "var(--text-muted)"  # 同着はあり得ないが念のため
                bg = "rgba(20,40,30,0.02)"
            elif i < j:
                cell_color = "var(--green)"
                bg = "var(--green-soft)"
            else:
                cell_color = "var(--red)"
                bg = "var(--red-soft)"
            matrix_html += f'<td style="background:{bg};color:{cell_color};">{val}</td>'
        matrix_html += '</tr>'
    matrix_html += '</tbody></table>'
    st.markdown(matrix_html, unsafe_allow_html=True)
    st.caption(f"🟢 緑のセル: {display_name(p1)} が {display_name(p2)} より上位 ／ 🔴 赤のセル: {display_name(p2)} が {display_name(p1)} より上位")

    # 試合一覧
    st.divider()
    section_title("📋", "同卓した試合一覧")
    show_table(_versus_game_list(df_vs), height=400)

def _page_history_versus_3(df):
    """3人を選択して、その3人が同卓した試合データを表示"""
    section_title("👥", "3人を選択")
    st.caption("選択した3人が同卓(=この3人が席を埋めた)試合のデータを表示します")

    all_players = get_all_member_names()
    if len(all_players) < 3:
        st.warning("メンバーが3人以上必要です")
        return

    p1, p2, p3 = name_pickers(["👤 プレイヤー1", "👤 プレイヤー2", "👤 プレイヤー3"], all_players, "vs3")

    if not (p1 and p2 and p3):
        st.info("☝️ 3人を選択してください")
        return

    target_set = {p1, p2, p3}

    def is_same_three(row):
        names = {row["Aさん"], row["Bさん"], row["Cさん"]}
        return names == target_set

    mask = df.apply(is_same_three, axis=1)
    df_vs = df[mask].copy()

    if df_vs.empty:
        st.warning(f"「{display_name(p1)}」「{display_name(p2)}」「{display_name(p3)}」の3人だけで同卓した試合はありません")
        return

    # 各プレイヤーの着順履歴
    ranks_map = {p1: [], p2: [], p3: []}
    win_counts = {p1: 0, p2: 0, p3: 0}  # 1着回数
    last_counts = {p1: 0, p2: 0, p3: 0}  # 3着回数

    for row in _rows(df_vs):
        for s in ["A", "B", "C"]:
            name = row[f"{s}さん"]
            if name in ranks_map:
                try:
                    r = int(float(row[f"{s}着順"]))
                    if r in [1, 2, 3]:
                        ranks_map[name].append(r)
                        if r == 1: win_counts[name] += 1
                        if r == 3: last_counts[name] += 1
                except: pass

    total = len(df_vs)

    # サマリー
    st.markdown(f"""
    <div class="quick-stat-bar">
        <div class="quick-stat-item blue">
            <div class="qs-label">同卓回数</div>
            <div class="qs-value">{total}<span style="font-size:0.8rem;color:var(--text-muted);"> 回</span></div>
        </div>
        <div class="quick-stat-item green">
            <div class="qs-label">最多トップ</div>
            <div class="qs-value" style="font-size:1rem;">{display_name(max(win_counts, key=win_counts.get))}<br><span style="font-size:0.8rem;color:var(--text-muted);">{max(win_counts.values())}回</span></div>
        </div>
        <div class="quick-stat-item red">
            <div class="qs-label">最多ラス</div>
            <div class="qs-value" style="font-size:1rem;">{display_name(max(last_counts, key=last_counts.get))}<br><span style="font-size:0.8rem;color:var(--text-muted);">{max(last_counts.values())}回</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 統計テーブル
    section_title("📊", "3人の成績")
    rows = []
    for name in [p1, p2, p3]:
        rs = ranks_map[name]
        c = len(rs)
        if c == 0:
            continue
        r1 = rs.count(1); r2 = rs.count(2); r3_cnt = rs.count(3)
        rows.append({
            "プレイヤー": name,
            "打数": c,
            "平均着順": f"{sum(rs)/c:.3f}",
            "1着": f"{r1} ({r1/c*100:.1f}%)",
            "2着": f"{r2} ({r2/c*100:.1f}%)",
            "3着": f"{r3_cnt} ({r3_cnt/c*100:.1f}%)",
            "トップ率": f"{r1/c*100:.2f}%",
            "ラス回避率": f"{(c-r3_cnt)/c*100:.2f}%",
        })
    if rows:
        show_table(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    # 着順パターン分布
    section_title("🎯", "着順パターン")
    st.caption(f"3人のうち誰が何着だったかの集計 (全{total}試合)")

    # 6パターン (3!) の組合せ
    from itertools import permutations
    pattern_counts = {}
    for perm in permutations([p1, p2, p3]):
        pattern_counts[perm] = 0

    for row in _rows(df_vs):
        rank_to_name = {}
        for s in ["A", "B", "C"]:
            name = row[f"{s}さん"]
            try:
                r = int(float(row[f"{s}着順"]))
                if name in target_set and r in [1, 2, 3]:
                    rank_to_name[r] = name
            except: pass
        if len(rank_to_name) == 3:
            key = (rank_to_name[1], rank_to_name[2], rank_to_name[3])
            if key in pattern_counts:
                pattern_counts[key] += 1

    pattern_rows = []
    for (n1, n2, n3), cnt in sorted(pattern_counts.items(), key=lambda x: -x[1]):
        if total > 0:
            pattern_rows.append({
                "🥇 1着": display_name(n1), "🥈 2着": display_name(n2), "🥉 3着": display_name(n3),
                "回数": cnt,
                "割合": f"{cnt/total*100:.1f}%",
            })
    show_table(pd.DataFrame(pattern_rows), hide_index=True, use_container_width=True)

    # 試合一覧
    st.divider()
    section_title("📋", "同卓した試合一覧")
    show_table(_versus_game_list(df_vs), height=400)


def _page_history_overview(df):
    """期間統計と詳細検索 (元のpage_historyの処理)"""
    if "hist_sel_date" not in st.session_state:
        st.session_state.hist_sel_date = "(指定なし)"
    if "hist_sel_time" not in st.session_state:
        st.session_state.hist_sel_time = "全日"
    if "hist_sel_player" not in st.session_state:
        st.session_state.hist_sel_player = "(指定なし)"

    if "jump_to_player" in st.session_state:
        st.session_state.hist_sel_player = st.session_state["jump_to_player"]
        st.session_state["hist_pick_player"] = st.session_state["jump_to_player"]
        st.session_state.hist_sel_date = "(指定なし)"
        st.session_state.hist_sel_time = "全日"
        del st.session_state["jump_to_player"]

    section_title("📈", "期間別統計")

    if "論理日付" in df.columns:
        min_date = df["論理日付"].min()
        max_date = df["論理日付"].max()
    else:
        min_date = max_date = date.today()

    c1, c2 = st.columns([2, 1])
    with c1:
        stats_range = st.date_input("集計期間", value=(min_date, max_date))
    with c2:
        stats_time_range = st.selectbox("時間帯", ["全日", "9:00-21:00", "21:00-33:00(翌9:00)"], key="stats_time")

    df_target = df.copy()
    if isinstance(stats_range, tuple) and len(stats_range) == 2:
        start, end = stats_range
        df_target = df_target[(df_target["論理日付"] >= start) & (df_target["論理日付"] <= end)]
    elif isinstance(stats_range, tuple) and len(stats_range) == 1:
        start = end = stats_range[0]
        df_target = df_target[df_target["論理日付"] == start]
    else:
        start, end = min_date, max_date

    if stats_time_range == "9:00-21:00":
        df_target = df_target[df_target["日時Obj"].dt.hour.between(9, 20)]
    elif stats_time_range == "21:00-33:00(翌9:00)":
        df_target = df_target[~df_target["日時Obj"].dt.hour.between(9, 20)]

    if df_target.empty:
        st.warning("指定期間のデータはありません")
    else:
        total_games = len(df_target)
        unique_days = df_target["論理日付"].nunique()
        avg_games_day = total_games / unique_days if unique_days > 0 else 0

        total_back_a = 0
        total_back_b = 0
        pattern_counts = {"A3人": 0, "A2人B1人": 0, "A1人B2人": 0, "B3人": 0}
        pattern_wins_a = {"A3人": 0, "A2人B1人": 0, "A1人B2人": 0, "B3人": 0}
        seat_counts = {s: {"1": 0, "2": 0, "3": 0, "sum": 0, "count": 0} for s in ["A", "B", "C"]}
        type_data = []

        for row in _rows(df_target):
            discount = note_discount(row["備考"])

            winner_is_a = False
            winner_type = None
            try:
                r_a = int(float(row["A着順"]))
                r_b = int(float(row["B着順"]))
                r_c = int(float(row["C着順"]))
                if r_a == 1: winner_type = row["Aタイプ"]
                elif r_b == 1: winner_type = row["Bタイプ"]
                elif r_c == 1: winner_type = row["Cタイプ"]
                if winner_type in ["A客", "AS"]: winner_is_a = True
            except: pass

            if discount > 0 and winner_type:
                if winner_type == "A客": total_back_a += discount
                elif winner_type == "B客": total_back_b += discount

            p_types = [row["Aタイプ"], row["Bタイプ"], row["Cタイプ"]]
            a_side = sum(1 for t in p_types if t in ["A客", "AS"])
            key = None
            if a_side == 3: key = "A3人"
            elif a_side == 2: key = "A2人B1人"
            elif a_side == 1: key = "A1人B2人"
            elif a_side == 0: key = "B3人"
            if key:
                pattern_counts[key] += 1
                if winner_is_a: pattern_wins_a[key] += 1

            for seat in ["A", "B", "C"]:
                t = row[f"{seat}タイプ"]
                r_str = row[f"{seat}着順"]
                try:
                    r = int(float(r_str))
                    if r in [1, 2, 3]:
                        type_data.append({"Type": t, "Rank": r})
                        seat_counts[seat][str(r)] += 1
                        seat_counts[seat]["sum"] += r
                        seat_counts[seat]["count"] += 1
                except: pass

        avg_back_a = total_back_a / unique_days if unique_days > 0 else 0
        avg_back_b = total_back_b / unique_days if unique_days > 0 else 0

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("総ゲーム数", f"{total_games} 回")
        c2.metric("平均/日", f"{avg_games_day:.1f} 回")
        c3.metric("A客バック累計", f"{total_back_a} 枚", f"平均 {avg_back_a:.1f}/日")
        c4.metric("B客バック累計", f"{total_back_b} 枚", f"平均 {avg_back_b:.1f}/日")

        df_profit = load_profit_data()
        if not df_profit.empty:
            df_profit["MixDiff"] = pd.to_numeric(df_profit["MixDiff"], errors='coerce').fillna(0)
            df_profit["RealProfit"] = pd.to_numeric(df_profit["RealProfit"], errors='coerce').fillna(0)
            df_profit["DateObj"] = pd.to_datetime(df_profit["Date"]).dt.date
            df_p_target = df_profit.copy()
            if isinstance(stats_range, tuple) and len(stats_range) == 2:
                df_p_target = df_p_target[(df_p_target["DateObj"] >= start) & (df_p_target["DateObj"] <= end)]
            if stats_time_range == "9:00-21:00":
                df_p_target = df_p_target[df_p_target["TimeSlot"] == "Day"]
            elif stats_time_range == "21:00-33:00(翌9:00)":
                df_p_target = df_p_target[df_p_target["TimeSlot"] == "Night"]
            sum_mix = int(df_p_target["MixDiff"].sum())
            sum_real = int(df_p_target["RealProfit"].sum())
            with st.expander("💰 利益集計", expanded=False):
                cp1, cp2 = st.columns(2)
                cp1.metric("MIX差 合計", f"{sum_mix:,}")
                cp2.metric("実利益 合計", f"{sum_real:,}")

        with st.expander("📊 卓組構成・タイプ別・席別成績", expanded=False):
            st.caption(f"卓組構成の割合 ({start} 〜 {end})")
            df_pattern = pd.DataFrame({"構成": list(pattern_counts.keys()), "回数": list(pattern_counts.values())})
            total_p = df_pattern["回数"].sum()
            df_pattern["割合"] = (df_pattern["回数"] / total_p * 100).map('{:.1f}%'.format) if total_p > 0 else "0.0%"
            win_rates = []
            for k in df_pattern["構成"]:
                cnt = pattern_counts[k]
                wins_a = pattern_wins_a[k]
                if k in ["A2人B1人", "A1人B2人"] and cnt > 0:
                    win_rates.append(f"A: {wins_a/cnt*100:.1f}% / B: {(cnt-wins_a)/cnt*100:.1f}%")
                else:
                    win_rates.append("-")
            df_pattern["勝率"] = win_rates
            show_table(df_pattern, hide_index=True, use_container_width=True)

            if type_data:
                st.markdown("##### 📊 タイプ別成績")
                df_type_raw = pd.DataFrame(type_data)
                stats_by_type = df_type_raw.groupby("Type")["Rank"].agg(
                    games="count", avg="mean",
                    r1=lambda x: (x==1).sum(), r2=lambda x: (x==2).sum(), r3=lambda x: (x==3).sum()
                ).reset_index()
                stats_by_type["avg"] = stats_by_type["avg"].map('{:.3f}'.format)
                stats_by_type["1着"] = stats_by_type.apply(lambda x: f"{x['r1']} ({x['r1']/x['games']*100:.2f}%)", axis=1)
                stats_by_type["2着"] = stats_by_type.apply(lambda x: f"{x['r2']} ({x['r2']/x['games']*100:.2f}%)", axis=1)
                stats_by_type["3着"] = stats_by_type.apply(lambda x: f"{x['r3']} ({x['r3']/x['games']*100:.2f}%)", axis=1)
                type_order = {"A客": 0, "B客": 1, "AS": 2, "BS": 3}
                stats_by_type["order"] = stats_by_type["Type"].map(lambda x: type_order.get(x, 99))
                stats_by_type = stats_by_type.sort_values("order").drop("order", axis=1)
                show_table(
                    stats_by_type.rename(columns={"Type": "タイプ", "games": "打数", "avg": "平均着順"})[["タイプ", "打数", "平均着順", "1着", "2着", "3着"]],
                    hide_index=True, use_container_width=True
                )

            seat_rows = []
            for s in ["A", "B", "C"]:
                d = seat_counts[s]
                c = d["count"]
                if c > 0:
                    avg = d["sum"] / c
                    seat_rows.append({
                        "席": f"{s}席", "打数": c, "平均着順": f"{avg:.3f}",
                        "1着": f"{d['1']} ({d['1']/c*100:.2f}%)",
                        "2着": f"{d['2']} ({d['2']/c*100:.2f}%)",
                        "3着": f"{d['3']} ({d['3']/c*100:.2f}%)"
                    })
            if seat_rows:
                st.markdown("##### 🪑 席別成績")
                show_table(pd.DataFrame(seat_rows), hide_index=True, use_container_width=True)

    st.divider()

    if "論理日付" in df.columns:
        valid_dates = [d for d in df["論理日付"].unique() if pd.notnull(d) and d != pd.Timestamp("1900-01-01").date()]
        unique_dates = sorted(valid_dates, reverse=True)
    else:
        unique_dates = []

    all_players = get_all_member_names()
    date_options = ["(指定なし)"] + list(unique_dates)
    time_options = ["全日", "9:00-21:00", "21:00-33:00(翌9:00)"]

    def get_idx(lst, val): return lst.index(val) if val in lst else 0

    section_title("🔍", "詳細検索")
    # 名前の欄 (name_picker) は押すとすぐ反映される部品なので、st.form には入れない。検索は「絞り込み」を押したときだけ
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            sel_date = st.selectbox("📅 日付", date_options, index=get_idx(date_options, st.session_state.hist_sel_date))
        with c2:
            sel_time = st.selectbox("⏰ 時間帯", time_options, index=get_idx(time_options, st.session_state.hist_sel_time))
        with c3:
            sel_player = name_picker("👤 プレイヤー", all_players, "hist_pick_player",
                                     placeholder="(指定なし)", clear_label="指定なしにする") or "(指定なし)"
        submitted = st.button("🔍 絞り込み", type="primary", use_container_width=True, key="hist_search_btn")

    st.divider()

    if submitted:
        st.session_state.hist_sel_date = sel_date
        st.session_state.hist_sel_time = sel_time
        st.session_state.hist_sel_player = sel_player
        st.rerun()

    active_date = st.session_state.hist_sel_date
    active_time = st.session_state.hist_sel_time
    active_player = st.session_state.hist_sel_player

    if active_date == "(指定なし)" and active_player == "(指定なし)":
        st.info("☝️ 条件を選択して「絞り込み」を押してください")
        return

    df_filtered = df.copy()
    if active_date != "(指定なし)":
        df_filtered = df_filtered[df_filtered["論理日付"] == active_date]
    if active_player != "(指定なし)":
        df_filtered = df_filtered[
            (df_filtered["Aさん"] == active_player) |
            (df_filtered["Bさん"] == active_player) |
            (df_filtered["Cさん"] == active_player)
        ]
    if active_time == "9:00-21:00":
        df_filtered = df_filtered[df_filtered["日時Obj"].dt.hour.between(9, 20)]
    elif active_time == "21:00-33:00(翌9:00)":
        df_filtered = df_filtered[~df_filtered["日時Obj"].dt.hour.between(9, 20)]

    if df_filtered.empty:
        st.warning("条件に一致するデータが見つかりませんでした")
        return

    section_title("📅", "選択期間の集計")
    total_games_day = len(df_filtered)
    day_back_a = 0
    day_back_b = 0
    pattern_counts = {"A3人": 0, "A2人B1人": 0, "A1人B2人": 0, "B3人": 0}
    pattern_wins_a = {"A3人": 0, "A2人B1人": 0, "A1人B2人": 0, "B3人": 0}

    for row in _rows(df_filtered):
        discount = note_discount(row["備考"])
        winner_is_a = False
        winner_type = None
        try:
            r_a = int(float(row["A着順"]))
            r_b = int(float(row["B着順"]))
            r_c = int(float(row["C着順"]))
            if r_a == 1: winner_type = row["Aタイプ"]
            elif r_b == 1: winner_type = row["Bタイプ"]
            elif r_c == 1: winner_type = row["Cタイプ"]
            if winner_type in ["A客", "AS"]: winner_is_a = True
        except: pass
        if discount > 0 and winner_type:
            if winner_type == "A客": day_back_a += discount
            elif winner_type == "B客": day_back_b += discount
        p_types = [row["Aタイプ"], row["Bタイプ"], row["Cタイプ"]]
        a_side = sum(1 for t in p_types if t in ["A客", "AS"])
        key = None
        if a_side == 3: key = "A3人"
        elif a_side == 2: key = "A2人B1人"
        elif a_side == 1: key = "A1人B2人"
        elif a_side == 0: key = "B3人"
        if key:
            pattern_counts[key] += 1
            if winner_is_a: pattern_wins_a[key] += 1

    c_s1, c_s2, c_s3 = st.columns(3)
    c_s1.metric("ゲーム回数", f"{total_games_day} 回")
    c_s2.metric("A客バック", f"{day_back_a} 枚")
    c_s3.metric("B客バック", f"{day_back_b} 枚")

    with st.expander("📋 卓組構成", expanded=False):
        df_pattern = pd.DataFrame({"構成": list(pattern_counts.keys()), "回数": list(pattern_counts.values())})
        total = df_pattern["回数"].sum()
        df_pattern["割合"] = (df_pattern["回数"] / total * 100).map('{:.1f}%'.format) if total > 0 else "0.0%"
        win_rates = []
        for k in df_pattern["構成"]:
            cnt = pattern_counts[k]
            wins_a = pattern_wins_a[k]
            if k in ["A2人B1人", "A1人B2人"] and cnt > 0:
                win_rates.append(f"A: {wins_a/cnt*100:.1f}% / B: {(cnt-wins_a)/cnt*100:.1f}%")
            else:
                win_rates.append("-")
        df_pattern["勝率"] = win_rates
        show_table(df_pattern, hide_index=True, use_container_width=True)
    st.divider()

    if active_player != "(指定なし)":
        section_title("👤", f"{display_name(active_player)} さんの成績")
        ranks = []
        played_dates = set()
        compatibility = {}
        player_seat_ranks = {"A": [], "B": [], "C": []}

        for row in _rows(df_filtered):
            my_rank = None
            my_seat = None
            for s in ["A", "B", "C"]:
                if row[f"{s}さん"] == active_player:
                    try:
                        my_rank = int(float(row[f"{s}着順"]))
                        my_seat = s
                    except: pass
                    break
            if my_rank:
                ranks.append(my_rank)
                played_dates.add(row["論理日付"])
                if my_seat in player_seat_ranks:
                    player_seat_ranks[my_seat].append(my_rank)
                for s in ["A", "B", "C"]:
                    if s == my_seat: continue
                    opp_name = row[f"{s}さん"]
                    if not opp_name: continue
                    try:
                        opp_rank = int(float(row[f"{s}着順"]))
                    except: opp_rank = 0
                    if opp_rank == 0: continue
                    if opp_name not in compatibility:
                        compatibility[opp_name] = {"count": 0, "score": 0}
                    compatibility[opp_name]["count"] += 1
                    compatibility[opp_name]["score"] += opp_rank - my_rank

        if ranks:
            games = len(ranks)
            avg = sum(ranks) / games
            c1_cnt = ranks.count(1)
            c2_cnt = ranks.count(2)
            c3_cnt = ranks.count(3)
            top_rate = c1_cnt / games * 100
            last_avoid = (games - c3_cnt) / games * 100

            stats_html = f"""
            <table class="stats-table">
                <thead><tr>
                    <th>総回数</th><th>平均着順</th><th>トップ率</th><th>ラス回避率</th>
                    <th>🥇 1着</th><th>🥈 2着</th><th>🥉 3着</th>
                </tr></thead>
                <tbody><tr>
                    <td>{games} 回</td>
                    <td style="color:var(--accent)">{avg:.3f}</td>
                    <td style="color:var(--green)">{top_rate:.3f}%</td>
                    <td style="color:var(--blue)">{last_avoid:.3f}%</td>
                    <td>{c1_cnt}<span class="stats-sub">{c1_cnt/games*100:.2f}%</span></td>
                    <td>{c2_cnt}<span class="stats-sub">{c2_cnt/games*100:.2f}%</span></td>
                    <td>{c3_cnt}<span class="stats-sub">{c3_cnt/games*100:.2f}%</span></td>
                </tr></tbody>
            </table>
            """
            st.markdown(_html(stats_html), unsafe_allow_html=True)

            with st.expander("🪑 席別成績", expanded=False):
                p_seat_rows = []
                for s in ["A", "B", "C"]:
                    rs = player_seat_ranks[s]
                    c = len(rs)
                    if c > 0:
                        p_seat_rows.append({
                            "席": f"{s}席", "打数": c, "平均着順": f"{sum(rs)/c:.3f}",
                            "1着": f"{rs.count(1)} ({rs.count(1)/c*100:.2f}%)",
                            "2着": f"{rs.count(2)} ({rs.count(2)/c*100:.2f}%)",
                            "3着": f"{rs.count(3)} ({rs.count(3)/c*100:.2f}%)"
                        })
                if p_seat_rows:
                    show_table(pd.DataFrame(p_seat_rows), hide_index=True, use_container_width=True)

            st.divider()
            c_graph, c_dates = st.columns([2, 1])
            with c_graph:
                section_title("📈", "直近20戦の着順推移")
                recent_ranks = ranks[-20:]
                df_trend = pd.DataFrame({"戦数": range(1, len(recent_ranks) + 1), "着順": recent_ranks})
                if len(recent_ranks) >= 5:
                    df_trend["移動平均(5戦)"] = df_trend["着順"].rolling(window=5, min_periods=1).mean()

                base = alt.Chart(df_trend).encode(
                    x=alt.X("戦数", axis=alt.Axis(tickMinStep=1), title="直近ゲーム"),
                )
                line_main = base.mark_line(
                    point=alt.OverlayMarkDef(color="#1f4d3a", size=80),
                    color="#1f4d3a", strokeWidth=2
                ).encode(
                    y=alt.Y("着順", scale=alt.Scale(domain=[3.3, 0.7]), title="着順"),
                    tooltip=["戦数", "着順"]
                )
                chart = line_main
                if "移動平均(5戦)" in df_trend.columns:
                    line_avg = base.mark_line(
                        color="#274f85", strokeWidth=1.5, strokeDash=[5, 3]
                    ).encode(
                        y=alt.Y("移動平均(5戦)"),
                        tooltip=["戦数", alt.Tooltip("移動平均(5戦)", format=".3f")]
                    )
                    chart = alt.layer(line_main, line_avg)

                chart = chart.properties(height=280).configure_view(
                    strokeWidth=0, fill="#f4f5f1"
                ).configure_axis(
                    gridColor="#d9dfda", labelColor="#56605a", titleColor="#56605a"
                )
                st.altair_chart(chart, use_container_width=True)
                if "移動平均(5戦)" in df_trend.columns:
                    st.caption("🟤 着順  /  🔵 5戦移動平均")
            with c_dates:
                section_title("📅", "稼働日")
                date_list = sorted(list(played_dates), reverse=True)
                show_table(pd.DataFrame(date_list, columns=["日付"]), hide_index=True, use_container_width=True, height=300)

        if compatibility:
            st.divider()
            section_title("🤝", "対戦相手データ (TOP5)")
            comp_data = [{"名前": n, "同卓回数": d["count"], "相性スコア": d["score"]} for n, d in compatibility.items()]
            df_comp = pd.DataFrame(comp_data)
            c_freq, c_good, c_bad = st.columns(3)
            with c_freq:
                st.markdown("**👬 同卓回数**")
                show_table(df_comp.sort_values("同卓回数", ascending=False).head(5).reset_index(drop=True)[["名前", "同卓回数"]], hide_index=True, use_container_width=True)
            with c_good:
                st.markdown("**💖 相性が良い**")
                show_table(df_comp.sort_values("相性スコア", ascending=False).head(5).reset_index(drop=True)[["名前", "相性スコア"]], hide_index=True, use_container_width=True)
            with c_bad:
                st.markdown("**💀 相性が悪い**")
                show_table(df_comp.sort_values("相性スコア", ascending=True).head(5).reset_index(drop=True)[["名前", "相性スコア"]], hide_index=True, use_container_width=True)

        st.divider()
        with st.expander("🀄 個人記録の更新", expanded=False):
            df_mem = load_member_data()
            current_max = 0
            current_yaku = 0
            current_detail = ""
            current_date_str = ""
            target_idx = df_mem.index[df_mem["名前"] == active_player].tolist()

            if target_idx:
                idx = target_idx[0]
                current_max = int(df_mem.at[idx, "最大飜数"])
                current_yaku = int(df_mem.at[idx, "役満回数"])
                current_detail = df_mem.at[idx, "最大飜数詳細"] if "最大飜数詳細" in df_mem.columns else ""
                current_date_str = df_mem.at[idx, "最大飜数記録日"] if "最大飜数記録日" in df_mem.columns else ""

            with st.form("update_personal_stats"):
                c_in1, c_in2 = st.columns(2)
                with c_in1:
                    new_max = st.number_input("最大飜数", min_value=0, value=current_max)
                    new_detail = st.text_input("最大飜数詳細 (役名など)", value=current_detail)
                    new_date_val = st.text_input("記録日 (例: 2026/02/20)", value=current_date_str)
                with c_in2:
                    new_yaku = st.number_input("役満回数", min_value=0, value=current_yaku)
                if st.form_submit_button("💾 更新する", type="primary"):
                    if target_idx:
                        df_mem.at[idx, "最大飜数"] = new_max
                        df_mem.at[idx, "役満回数"] = new_yaku
                        if "最大飜数詳細" not in df_mem.columns: df_mem["最大飜数詳細"] = ""
                        if "最大飜数記録日" not in df_mem.columns: df_mem["最大飜数記録日"] = ""
                        df_mem.at[idx, "最大飜数詳細"] = new_detail
                        df_mem.at[idx, "最大飜数記録日"] = new_date_val
                        save_member_data(df_mem)
                        st.success(f"✅ {display_name(active_player)}さんの記録を更新しました！")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("メンバー登録されていません。「メンバー管理」から登録してください。")
    else:
        section_title("📝", "集計表")
        render_paper_sheet(df_filtered)

# --- 月間成績画面 ---
# ゲーム代枚数: トップを取った人が、自分のタイプに応じた枚数を払う
# 備考によるゲーム代の値引き (枚)。備考は複数入ることがある (入力アプリは「、」でつなぐ: "東１終了、５連勝〜")。複数なら足し算。
# ※ 入力アプリ (ranking_view.py) の NOTE_DISCOUNTS / _normalize_note / note_tags / note_discount と同じ。片方を直したらもう片方も直すこと。
NOTE_DISCOUNTS = {"東１終了": 1, "２人飛ばし": 2, "５連勝〜": 5}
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
    """備考による値引きの合計 (複数入っていれば足す)"""
    return sum(NOTE_DISCOUNTS[t] for t in note_tags(note))


GAME_FEE_TABLE = {
    "A客": 3,
    "B客": 4,
    "AS": 1,
    "BS": 1,
}


def _normalize_play_type(tp):
    """
    タイプ表記のゆれを吸収して A客 / AS / B客 / BS のいずれかに正規化する。
    該当しなければ None を返す。
    (全角/半角・空白・大小文字・「客」の有無などに対応)
    """
    if tp is None:
        return None
    s = str(tp).strip()
    if not s:
        return None
    # 全角英数を半角に、空白類を除去
    s = s.translate(str.maketrans(
        "ＡＢＣＳａｂｃｓ０１２３４５６７８９",
        "ABCSabcs0123456789"))
    s = s.replace(" ", "").replace("\u3000", "").upper()
    # 括弧内の補足を除去
    import re as _re
    s = _re.sub(r"[（(].*?[)）]", "", s)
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
    # 先頭文字 + S でスタッフ判定
    if s.startswith("A") and s.endswith("S"):
        return "AS"
    if s.startswith("B") and s.endswith("S"):
        return "BS"
    if s.startswith("A"):
        return "A客"
    if s.startswith("B"):
        return "B客"
    return None


def _is_staff_name(name):
    """名前の末尾が s/S ならスタッフ"""
    return str(name).strip().lower().endswith("s")


@_memo_by_data
def _monthly_ranks_by_name():
    """
    対局データから「名前 × 年月(営業日の月)」ごとの着順の回数を数える (データが同じ間は使い回す)。
    Returns: DataFrame [名前, 年月, 1着, 2着, 3着]
    """
    cols = ["名前", "年月", "1着", "2着", "3着"]
    rec = _build_score_records(load_score_data())
    if rec is None or rec.empty:
        return pd.DataFrame(columns=cols)
    rec = rec[rec["rank"].isin([1, 2, 3])]
    out = pd.DataFrame({
        "名前": rec["name"].astype(str).str.strip(),
        "年月": pd.to_datetime(rec["date"], errors="coerce").dt.strftime("%Y-%m"),
        **{f"{r}着": (rec["rank"] == r).astype(int) for r in (1, 2, 3)},
    })
    return out.dropna().groupby(["名前", "年月"], as_index=False).sum()


def _profit_months_with_games(d_profit):
    """
    収支データ (名前, 年月, 収支pt) に、同じ月の着順の回数と打数をくっつける。
    同じ 名前×年月 が複数行あれば合計する。
    Returns: DataFrame [名前, 年月, 収支pt, 1着, 2着, 3着, 打数, 月1半荘]
    """
    d = d_profit.groupby(["名前", "年月"], as_index=False)["収支pt"].sum()
    d = d.merge(_monthly_ranks_by_name(), on=["名前", "年月"], how="left")
    for c in ("1着", "2着", "3着"):
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0).astype(int)
    d["打数"] = d["1着"] + d["2着"] + d["3着"]
    d["月1半荘"] = d["収支pt"] / d["打数"].where(d["打数"] > 0)
    return d


def compute_profit_per_game_stats(d_profit, min_month_games=10):
    """
    収支データ (期間で絞ったもの) を名前ごとに集計し、対局データの打数と合わせて1半荘平均などを出す。
    列: 名前, 表示名, 通算収支, 登録月数, 最高月, 最低月, 月平均, プラス月率, 打数, 1半荘平均,
        平均着順, トップ率, ラス回避率 (どれも収支が登録されている月の対局だけで計算。打数と同じ範囲),
        月あたり最高1半荘平均, 最高1半荘平均の月, 月あたり最低1半荘平均, 最低1半荘平均の月
    月あたり最高・最低は、その月の打数が min_month_games 以上の月だけで比べる (無ければ欠損)。
    """
    d = _profit_months_with_games(d_profit)

    rows = []
    for name, g in d.groupby("名前"):
        total = int(g["収支pt"].sum())
        n_games = int(g["打数"].sum())
        n1, n2, n3 = (int(g[c].sum()) for c in ("1着", "2着", "3着"))
        months = int(len(g))
        q = g[(g["打数"] >= min_month_games) & g["月1半荘"].notna()]
        if q.empty:
            best_v = best_ym = worst_v = worst_ym = None
        else:
            bi = q["月1半荘"].idxmax()
            wi = q["月1半荘"].idxmin()
            best_v, best_ym = float(q.at[bi, "月1半荘"]), q.at[bi, "年月"]
            worst_v, worst_ym = float(q.at[wi, "月1半荘"]), q.at[wi, "年月"]
        rows.append({
            "名前": name,
            "通算収支": total,
            "登録月数": months,
            "最高月": int(g["収支pt"].max()),
            "最低月": int(g["収支pt"].min()),
            "月平均": int(round(total / months)) if months else 0,
            "プラス月率": float((g["収支pt"] > 0).mean()) if months else 0.0,
            "打数": n_games,
            "1半荘平均": (total / n_games) if n_games > 0 else None,
            "平均着順": ((n1 + 2 * n2 + 3 * n3) / n_games) if n_games > 0 else None,
            "トップ率": (n1 / n_games) if n_games > 0 else None,
            "ラス回避率": ((n1 + n2) / n_games) if n_games > 0 else None,
            "月あたり最高1半荘平均": best_v,
            "最高1半荘平均の月": best_ym,
            "月あたり最低1半荘平均": worst_v,
            "最低1半荘平均の月": worst_ym,
        })
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    for c in ("1半荘平均", "平均着順", "トップ率", "ラス回避率", "月あたり最高1半荘平均", "月あたり最低1半荘平均"):
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out["表示名"] = out["名前"].astype(str).str.replace(r'[（\(].*?[）\)]', '', regex=True)
    return out


# 収支ランキングの「規定打数 (期間)」の初期値。個人成績の店内順位もこれを使う
PROFIT_RANK_MIN_GAMES = 20

# 打数が少ないと極端な値が出やすい項目。規定打数 (期間) に届いた人の中から1位を選ぶ
PROFIT_MIN_GAMES_COLS = ("1半荘平均", "平均着順", "トップ率", "ラス回避率",
                         "月あたり最高1半荘平均", "月あたり最低1半荘平均")


def page_profit_pt():
    """個人収支 (月別pt) の閲覧ページ"""
    render_top_nav("profitpt")
    st.title("収支管理")
    render_pending_bar(location_key="profitpt")
    st.caption("プレイヤーごとの月別収支(pt)を閲覧します。プラスは獲得、マイナスは支払いです。"
               "登録・修正はスプレッドシートの `player_profits` シートに直接書き込んでください。")

    df_profit = load_player_profits()

    tab_view, tab_rank = st.tabs(["📋 一覧", "🏆 収支ランキング"])

    # ============ 一覧 ============
    with tab_view:
        if df_profit.empty:
            st.info(f"収支データがまだありません。スプレッドシートの `{SHEET_PLAYER_PROFIT}` シートに登録してください。")
        else:
            # フィルタ
            fc1, fc2 = st.columns(2)
            all_names = sorted(df_profit["名前"].unique())
            all_yms = sorted(df_profit["年月"].unique(), reverse=True)
            with fc1:
                f_name = name_picker("名前で絞る", all_names, "pp_f_name", placeholder="すべて",
                                     clear_label="すべて表示", by_type=False) or "すべて"
            with fc2:
                f_ym = st.selectbox("年月で絞る", ["すべて"] + all_yms, key="pp_f_ym")

            d = df_profit.copy()
            if f_name != "すべて":
                d = d[d["名前"] == f_name]
            if f_ym != "すべて":
                d = d[d["年月"] == f_ym]

            if d.empty:
                st.warning("条件に合うデータがありません")
            else:
                total = int(d["収支pt"].sum())
                plus_n = int((d["収支pt"] > 0).sum())
                minus_n = int((d["収支pt"] < 0).sum())
                tc = "var(--green)" if total > 0 else "var(--red)" if total < 0 else "var(--text-primary)"
                st.markdown(f"""
                <div style="margin:0.5rem 0 0.8rem;">
                    <span class="rankpt-pt">合計 <strong style="color:{tc};">{total:+,}</strong> pt</span>
                    <span class="rankpt-pt">件数 <strong>{len(d)}</strong></span>
                    <span class="rankpt-pt">プラス <strong style="color:var(--green);">{plus_n}</strong>
                        / マイナス <strong style="color:var(--red);">{minus_n}</strong></span>
                </div>
                """, unsafe_allow_html=True)

                show = d.sort_values(["年月", "名前"], ascending=[False, True]).reset_index(drop=True)
                show["収支pt"] = show["収支pt"].map(lambda v: f"{int(v):+,}")
                show_table(show, hide_index=True, use_container_width=True)

                # 個人を選んでいる場合は推移グラフ
                if f_name != "すべて" and len(d) >= 2:
                    st.markdown("#### 📈 月別収支の推移")
                    dg = d.sort_values("年月").copy()
                    dg["累計"] = dg["収支pt"].cumsum()
                    base = alt.Chart(dg).encode(x=alt.X("年月:N", title="年月", sort=None))
                    bars = base.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                        y=alt.Y("収支pt:Q", title="月別収支 (pt)"),
                        color=alt.condition(alt.datum.収支pt >= 0,
                                            alt.value("#24633f"), alt.value("#9a2f2f")),
                        tooltip=["年月", "収支pt", "累計"])
                    line = base.mark_line(color="#1f4d3a", strokeWidth=2.5, point=True).encode(
                        y=alt.Y("累計:Q", title="累計 (pt)"), tooltip=["年月", "累計"])
                    ch = alt.layer(bars, line).resolve_scale(y="independent").properties(
                        height=300).configure_view(strokeWidth=0, fill="#f4f5f1").configure_axis(
                        gridColor="#d9dfda", labelColor="#525c56", titleColor="#525c56")
                    st.altair_chart(ch, use_container_width=True)
                    st.caption("🟩 プラスの月 / 🟥 マイナスの月 / 🟤 累計の推移")

    # ============ 収支ランキング ============
    with tab_rank:
        if df_profit.empty:
            st.info("収支データがまだありません。")
        else:
            st.caption("登録済みの収支を集計したランキングです。「1半荘平均」は、同じ月の対局データから"
                       "打数を数えて「収支pt ÷ 打数」で出しています（月は朝9時切り替えの営業日で数えます）。")
            all_yms = sorted(df_profit["年月"].unique())
            rc1, rc2 = st.columns(2)
            with rc1:
                from_ym = st.selectbox("開始月", all_yms, index=0, key="pp_r_from")
            with rc2:
                to_ym = st.selectbox("終了月", all_yms, index=len(all_yms) - 1, key="pp_r_to")

            d = df_profit[(df_profit["年月"] >= from_ym) & (df_profit["年月"] <= to_ym)]
            if d.empty:
                st.warning("該当期間のデータがありません")
            else:
                sort_opts = {
                    "1半荘平均": "1半荘あたりの収支 (期間の収支合計 ÷ 期間の打数)",
                    "平均着順": "着順の平均 (小さいほど良い)",
                    "トップ率": "1着を取った割合",
                    "ラス回避率": "3着にならなかった割合",
                    "月あたり最高1半荘平均": "1か月の1半荘平均がいちばん良かった月の値",
                    "月あたり最低1半荘平均": "1か月の1半荘平均がいちばん悪かった月の値",
                    "通算収支": "期間の収支の合計",
                    "月平均": "1か月あたりの収支",
                    "最高月": "いちばん勝った月の収支",
                    "プラス月率": "収支がプラスだった月の割合",
                    "打数": "期間の対局数",
                }
                sc1, sc2, sc3 = st.columns([2, 1, 1])
                with sc1:
                    sort_key = st.selectbox("並び替え", list(sort_opts.keys()), key="pp_r_sort",
                                            format_func=lambda k: k)
                with sc2:
                    min_games = st.number_input("規定打数 (期間)", min_value=0, value=PROFIT_RANK_MIN_GAMES, step=10,
                                                key="pp_r_min_games",
                                                help="1半荘平均・平均着順・トップ率・ラス回避率で並べるとき、この打数未満の人は出しません。"
                                                     "この打数未満の人は、これらの項目で金色になりません")
                with sc3:
                    min_month_games = st.number_input("月の規定打数", min_value=1, value=10, step=5,
                                                      key="pp_r_min_month",
                                                      help="月あたり最高・最低の1半荘平均は、この打数以上打った月だけで比べます")
                st.caption(f"💡 {sort_key}: {sort_opts[sort_key]}")

                agg = compute_profit_per_game_stats(d, int(min_month_games))

                show = agg.copy()
                if sort_key in ("1半荘平均", "平均着順", "トップ率", "ラス回避率"):
                    show = show[show[sort_key].notna() & (show["打数"] >= min_games)]
                elif sort_key in ("月あたり最高1半荘平均", "月あたり最低1半荘平均"):
                    show = show[show[sort_key].notna()]
                    if min_games > 0:
                        show = show[show["打数"] >= min_games]

                if show.empty:
                    st.warning("条件に合う人がいません。規定打数を下げてみてください。")
                else:
                    asc = sort_key == "平均着順"   # 平均着順だけは小さいほど良い
                    ranked = assign_competition_rank(show, sort_key, ascending=asc).reset_index(drop=True)

                    def _f1(v):
                        return f"{v:+,.1f}" if pd.notna(v) else "—"

                    def _fi(v):
                        return f"{int(v):+,}" if pd.notna(v) else "—"

                    def _with_ym(v, ym):
                        return f"{v:+,.1f} ({ym})" if pd.notna(v) else "—"

                    def _pct(v):
                        return f"{v:.2%}" if pd.notna(v) else "—"

                    # 項目 → 表に出す文字
                    cells = {
                        "1半荘平均": ranked["1半荘平均"].map(_f1),
                        "平均着順": ranked["平均着順"].map(lambda v: f"{v:.3f}" if pd.notna(v) else "—"),
                        "トップ率": ranked["トップ率"].map(_pct),
                        "ラス回避率": ranked["ラス回避率"].map(_pct),
                        "月あたり最高1半荘平均": [
                            _with_ym(v, ym) for v, ym in
                            zip(ranked["月あたり最高1半荘平均"], ranked["最高1半荘平均の月"])],
                        "月あたり最低1半荘平均": [
                            _with_ym(v, ym) for v, ym in
                            zip(ranked["月あたり最低1半荘平均"], ranked["最低1半荘平均の月"])],
                        "通算収支": ranked["通算収支"].map(_fi),
                        "月平均": ranked["月平均"].map(_fi),
                        "最高月": ranked["最高月"].map(_fi),
                        "最低月": ranked["最低月"].map(_fi),
                        "プラス月率": ranked["プラス月率"].map(lambda v: f"{v:.0%}"),
                        "打数": ranked["打数"].astype(int).astype(str),
                        "月数": ranked["登録月数"].astype(int).astype(str),
                    }
                    # 並び替えに使った項目を名前のすぐ右に出す
                    cols = [sort_key] + [c for c in cells if c != sort_key]
                    # 各項目でいちばん良い人 (表に出ている人の中で。同じ値なら全員)。打数・月数は成績ではないので付けない
                    enough = ranked["打数"] >= min_games
                    best = {}
                    for c in cols:
                        if c in ("打数", "月数"):
                            continue
                        v = ranked[c]
                        if c in PROFIT_MIN_GAMES_COLS:
                            v = v.where(enough)   # 少ない打数でたまたま良かった人は選ばない
                        best[c] = v == (v.min() if c == "平均着順" else v.max())

                    head = "".join(f"<th>{c}</th>" for c in ["順位", "名前"] + cols)
                    body = ""
                    for i in range(len(ranked)):
                        tds = ""
                        for c in cols:
                            text = html_escape(str(list(cells[c])[i]))
                            if c in best and best[c].iloc[i]:
                                tds += f'<td class="best"><span aria-label="1位">👑</span> {text}</td>'
                            else:
                                tds += f"<td>{text}</td>"
                        body += (f'<tr><td>{int(ranked["順位"].iloc[i])}</td>'
                                 f'<th scope="row">{html_escape(str(ranked["表示名"].iloc[i]))}</th>{tds}</tr>')
                    st.markdown(_html(f"""
                    <div class="profit-rank" tabindex="0" role="region" aria-label="収支ランキングの表">
                        <table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>
                    </div>
                    """), unsafe_allow_html=True)
                    order_word = "小さい順" if asc else "大きい順"
                    st.caption(f"👑 **金色**は、表に出ている人の中で、その項目の成績がいちばん良い人です"
                               f"（1半荘あたり・着順の項目は {int(min_games)}打数以上の人から選びます）。"
                               "表は横にスクロールできます。")
                    st.caption(f"**{sort_key}** の{order_word}。収支の単位は pt。"
                               "平均着順・トップ率・ラス回避率は、収支が登録されている月の対局だけで計算しています。"
                               f"月あたり最高・最低は {int(min_month_games)}打数以上の月だけで比べ、"
                               "( ) はその月です。")

                no_games = agg[agg["打数"] == 0]
                if not no_games.empty:
                    st.caption(
                        f"⚠️ 収支は登録されているが、この期間の対局データが無い人が "
                        f"**{len(no_games)}人** います "
                        f"({'、'.join(no_games['表示名'].head(5).tolist())}"
                        f"{' ほか' if len(no_games) > 5 else ''})。1半荘平均は出せません。")

                st.divider()
                grand = int(d["収支pt"].sum())
                gc = "var(--green)" if grand > 0 else "var(--red)"
                st.markdown(_html(f"""
                <div style="margin:0.3rem 0;">
                    <span class="rankpt-pt">📅 期間 <strong>{from_ym} 〜 {to_ym}</strong></span>
                    <span class="rankpt-pt">👥 対象 <strong>{agg['名前'].nunique()}</strong>人</span>
                    <span class="rankpt-pt">合計 <strong style="color:{gc};">{grand:+,}</strong> pt</span>
                </div>
                """), unsafe_allow_html=True)

    # --- シート未作成時の案内 ---
    with st.expander("ℹ️ スプレッドシートの設定について", expanded=False):
        st.markdown(f"""
        収支データは **`{SHEET_PLAYER_PROFIT}`** シートに保存されます。

        **列構成**: `{' / '.join(PLAYER_PROFIT_COLS)}`

        | 名前 | 年月 | 収支pt | 備考 |
        |---|---|---|---|
        | 加藤 | 2026-01 | 10000 | |
        | 加藤 | 2026-02 | -2700 | |

        - **年月** は `2026-01` 形式で保存されます
          (`2026/1`、`2026年1月` などで入力しても自動変換されます)
        - **収支pt** はプラス/マイナスの整数
        - スプレッドシートに直接書き込んでも、アプリ側に反映されます
        """)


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


def page_sheets():
    """過去の着順表 (紙の着順表風に表示)"""
    render_top_nav("sheets")
    st.title("過去の着順表")
    render_pending_bar(location_key="sheets")
    st.caption("日付を選ぶと、その日の対局が紙の着順表と同じ形式で表示されます。")

    df = load_score_data_effective()
    if df is None or df.empty or "論理日付" not in df.columns:
        st.info("対局データがありません。")
        return

    # 対局のある日付を新しい順で取得 (今日は除き、昨日から。入力アプリと同じ)
    today = get_today_logical_date(df)
    dates = sorted(
        [d for d in df["論理日付"].unique() if d and str(d) != "1900-01-01" and d < today],
        reverse=True
    )
    if not dates:
        st.info("過去の対局データがありません。")
        return

    wn = ["月", "火", "水", "木", "金", "土", "日"]

    def _label(d):
        try:
            return f"{d.strftime('%Y年%m月%d日')} ({wn[d.weekday()]})"
        except Exception:
            return str(d)

    # 別のページ (編集ページなど) から戻ったときも、さっき見ていた日付を出す
    # (画面に出ていない部品の値は Streamlit が捨てるので、別のキーに控えておく)。
    # 1日締めで一覧が変わってその日が無くなったら、昨日を出す
    ss = st.session_state
    if ss.get("sheets_date_select") not in dates:
        saved = ss.get("sheets_date_value")
        ss["sheets_date_select"] = saved if saved in dates else dates[0]
    target_date = st.selectbox(
        "📅 日付を選択",
        dates,
        format_func=_label,
        key="sheets_date_select",
    )
    ss["sheets_date_value"] = target_date

    df_day = df[df["論理日付"] == target_date].copy()
    # 卓 → セット → 時刻 → 入力順 (後から日時を指定して入れた局も、正しい位置に並ぶように。入力アプリと同じ)
    sort_keys = [k for k in ["TableNo", "SetNo", "日時Obj", "GameNo"] if k in df_day.columns]
    if sort_keys:
        df_day = df_day.sort_values(sort_keys, kind="stable").reset_index(drop=True)

    if df_day.empty:
        st.info("この日の対局データはありません。")
        return

    # --- サマリ ---
    total_games = len(df_day)
    total_tables = df_day["TableNo"].nunique() if "TableNo" in df_day.columns else 0
    players = set()
    for row in _rows(df_day):
        for s in ["A", "B", "C"]:
            nm = str(row.get(f"{s}さん", "")).strip()
            if nm:
                players.add(nm)
    st.markdown(f"""
    <div style="margin:0.5rem 0 0.8rem;">
        <span class="rankpt-pt">🀄 対局数 <strong>{total_games}</strong></span>
        <span class="rankpt-pt">🎲 卓数 <strong>{total_tables}</strong></span>
        <span class="rankpt-pt">👥 参加者 <strong>{len(players)}</strong>人</span>
    </div>
    """, unsafe_allow_html=True)
    st.markdown(_html(day_players_html(df_day)), unsafe_allow_html=True)

    render_score_sheet(df_day)


def _open_edit_page(game_no, return_page):
    """「この局を修正」: 編集ページを開く (ボタンの on_click から呼ぶ)"""
    st.session_state["editing_game_id"] = int(game_no)
    st.session_state["edit_return_page"] = return_page
    st.session_state["page"] = "edit"


PAPER_CHUNK = 20   # 着順表の1列の回数 (入力アプリの同名の定数と同じ)。左の列を上から下まで埋めてから次の列へ


def _split_chunks(items, size=PAPER_CHUNK):
    """items を先頭から size 個ずつの列に分ける (最後の列だけ短くなる)"""
    return [items[i:i + size] for i in range(0, len(items), size)]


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


def _paper_html(blocks, foot=""):
    """着順表のブロックを並べる。スマホでは縦1本、幅のある画面では横に並べる (CSS の .paper-cols)"""
    inner = "".join(f'<div class="paper-block">{b}</div>' for b in blocks)
    return f'<div class="paper-wrap"><div class="paper-cols">{inner}</div>{foot}</div>'


def _time_html(t):
    """着順表の「回」の欄に出す時刻 (例: 14:05)。日時が読めない回は出さない (入力アプリと同じ)"""
    if t is None or pd.isna(t) or t.year <= 1900:
        return ""
    return f'<span class="no-time">{t.strftime("%H:%M")}</span>'


def render_score_sheet(df_day):
    """
    1日分の対局を紙の着順表風に描画する。
    卓ごとに、各局の実際の着席メンバーを表示し、
    メンバーが変わったタイミングで名前行を挿入する。
    卓ごとの表の下に「この局を修正」(編集ページを開く) を置く。
    """
    day_key = str(df_day["論理日付"].iloc[0]) if "論理日付" in df_day.columns and not df_day.empty else ""
    tables = sorted(df_day["TableNo"].unique()) if "TableNo" in df_day.columns else [1]

    for table_no in tables:
        df_tbl = df_day[df_day["TableNo"] == table_no].copy()
        if df_tbl.empty:
            continue
        sort_keys = [k for k in ["SetNo", "日時Obj", "GameNo"] if k in df_tbl.columns]
        if sort_keys:
            df_tbl = df_tbl.sort_values(sort_keys, kind="stable").reset_index(drop=True)

        try:
            tbl_label = f"{int(table_no)}卓"
        except Exception:
            tbl_label = f"{table_no}卓"
        st.markdown(f'<div class="paper-title">🎲 {tbl_label}</div>', unsafe_allow_html=True)

        type_counts = {"A客": 0, "AS": 0, "B客": 0, "BS": 0}
        type_unknown = 0          # タイプ未設定/不明の打数
        disc_counts = {t: 0 for t in NOTE_DISCOUNTS}   # 備考による値引きの回数
        player_counts = {}        # 名前 -> {タイプ: 打数}
        thead = ('<thead><tr><th class="col-no">回</th><th class="seat-head-A">A席</th>'
                 '<th class="seat-head-B">B席</th><th class="seat-head-C">C席</th></tr></thead>')
        entries = []   # 1回ごとの (メンバー, 名前行, 着順行)。あとで20回ずつの列に分ける
        sheet_no = {}  # GameNo → 表の「回」の番号 (その日・その卓の 1, 2, 3…。入力アプリと同じ数え方)
        for idx, row in enumerate(_rows(df_tbl), start=1):
            cur_names, cur_types, cur_ranks = {}, {}, {}
            for seat in ["A", "B", "C"]:
                nm = str(row.get(f"{seat}さん", "")).strip()
                tp = str(row.get(f"{seat}タイプ", "")).strip()
                try:
                    rk = int(float(row.get(f"{seat}着順", 0)))
                except Exception:
                    rk = 0
                cur_names[seat] = nm
                cur_types[seat] = tp
                cur_ranks[seat] = rk
                # ゲーム代枚数の集計: トップ(1着)を取った人が自分のタイプ分を払う
                #   A客 3枚 / B客 4枚 / AS 1枚 / BS 1枚
                if nm and rk == 1:
                    tp_norm = _normalize_play_type(tp)
                    if tp_norm:
                        fee = GAME_FEE_TABLE.get(tp_norm, 0)
                        type_counts[tp_norm] += fee
                        if nm not in player_counts:
                            player_counts[nm] = {}
                        player_counts[nm][tp_norm] = player_counts[nm].get(tp_norm, 0) + fee
                    else:
                        type_unknown += 1
                        if nm not in player_counts:
                            player_counts[nm] = {}
                        player_counts[nm]["不明"] = player_counts[nm].get("不明", 0) + 1

            # 名前かタイプが前の局と変わったら名前行を出し直す (同じ人でも途中でタイプを変えたら分かるように)
            members = tuple(cur_names[x] for x in "ABC") + tuple(cur_types[x] for x in "ABC")
            name_html = '<tr class="name-row"><td class="col-no"></td>'
            for seat in ["A", "B", "C"]:
                name_html += _name_cell_html(cur_names[seat] if cur_names[seat] else "-", cur_types[seat])
            name_html += '</tr>'

            try:
                sheet_no[int(float(row.get("GameNo", 0)))] = idx
            except Exception:
                pass
            row_tags = note_tags(row.get("備考", ""))
            for t in row_tags:
                disc_counts[t] += 1
            row_html = f'<tr><td class="col-no">{idx}{_time_html(row.get("日時Obj"))}</td>'
            for seat in ["A", "B", "C"]:
                rk = cur_ranks[seat]
                if rk == 1:
                    mark = "".join(f'<span class="memo-tag">{NOTE_SHORT[t]}−{NOTE_DISCOUNTS[t]}</span>' for t in row_tags)
                    row_html += f'<td class="rank-cell rank1">1{mark}</td>'
                elif rk in (2, 3):
                    row_html += f'<td class="rank-cell">{rk}</td>'
                else:
                    row_html += '<td class="empty-cell">·</td>'
            row_html += '</tr>'
            entries.append((members, name_html, row_html))

        # 20回ずつの列に分ける (紙と同じく1列目の上→下→2列目…。iPad・PC では横に並べる)。列の最初とメンバーが変わったところに名前行
        blocks = []
        for chunk in _split_chunks(entries):
            body, prev_members = "", None
            for members, name_html, row_html in chunk:
                if members != prev_members:
                    body += name_html
                    prev_members = members
                body += row_html
            blocks.append(f'<table class="paper-table">{thead}<tbody>{body}</tbody></table>')

        # ゲーム代枚数 (タイプ別打数)
        disc_total = sum(NOTE_DISCOUNTS[t] * n for t, n in disc_counts.items())
        total_pieces = sum(type_counts.values()) + type_unknown - disc_total
        html = '<table class="paper-table paper-foot"><tbody><tr class="gamecount-row"><td class="col-no">代</td>'
        html += '<td colspan="3" style="text-align:left;padding-left:8px;">'
        parts = [f'{t} <strong>{type_counts[t]}</strong>' for t in ["A客", "AS", "B客", "BS"] if type_counts[t] > 0]
        if type_unknown > 0:
            parts.append(f'<span style="color:#b04;">タイプ未設定のトップ <strong>{type_unknown}</strong>回</span>')
        if disc_total:
            parts.append('<span style="color:#9a2f2f;">値引き ' + "・".join(
                f'{t}×{n} <strong>−{NOTE_DISCOUNTS[t] * n}</strong>' for t, n in disc_counts.items() if n) + '</span>')
        html += ("　".join(parts) + f'　/　計 <strong>{total_pieces}</strong>枚') if parts else f'計 {len(df_tbl)} 戦'
        html += '</td></tr></tbody></table>'
        st.markdown(_html(_paper_html(blocks, html)), unsafe_allow_html=True)

        # --- この局を修正 (表の「局」の番号で選ぶ) ---
        game_rows = list(_rows(df_tbl))
        def _game_label(g, _rows_by_no={int(float(r["GameNo"])): r for r in game_rows}):
            r = _rows_by_no[g]
            parts = []
            for seat in ["A", "B", "C"]:
                try:
                    rk = int(float(r.get(f"{seat}着順", 0)))
                except Exception:
                    rk = 0
                parts.append(f"{display_name(str(r.get(f'{seat}さん', '')).strip()) or '-'} {rk}着")
            return f"{sheet_no.get(g, '?')}回目：" + " / ".join(parts)
        with st.container(key=f"sheet_edit_{day_key}_{tbl_label}"):
            c_pick, c_btn = st.columns([3, 1.3], vertical_alignment="bottom")
            with c_pick:
                pick = st.selectbox(
                    f"{tbl_label}の修正する回", [int(float(r["GameNo"])) for r in game_rows],
                    index=None, placeholder="修正する回を選ぶ", format_func=_game_label,
                    key=f"edit_pick_{day_key}_{tbl_label}",
                )
            with c_btn:
                st.button("✏️ この回を修正", key=f"edit_btn_{day_key}_{tbl_label}",
                          disabled=pick is None, use_container_width=True,
                          on_click=_open_edit_page, args=(pick, "sheets"))

        # プレイヤー別の内訳 (検算用)
        if player_counts:
            with st.expander(f"🧾 {tbl_label} のゲーム代内訳 (プレイヤー別)", expanded=False):
                rows = []
                for nm, d_ in sorted(player_counts.items(), key=lambda x: -sum(x[1].values())):
                    row_ = {"名前": nm}
                    for t in ["A客", "AS", "B客", "BS", "不明"]:
                        if d_.get(t):
                            row_[t] = d_[t]
                    row_["合計"] = sum(d_.values())
                    rows.append(row_)
                df_pc = pd.DataFrame(rows).fillna(0)
                for c in df_pc.columns:
                    if c != "名前":
                        df_pc[c] = df_pc[c].astype(int)
                show_table(df_pc, hide_index=True, use_container_width=True)
                st.caption(
                    f"この卓の総枚数: **{total_pieces}枚** (全{len(df_tbl)}半荘)　"
                    "／　料金: A客3枚・B客4枚・AS1枚・BS1枚 (トップを取った人が支払い)")


def page_monthly():
    render_top_nav("monthly")
    st.title("月間成績")
    render_pending_bar(location_key="monthly")

    tab_stats, tab_pt = st.tabs(["📊 月間成績ランキング", "🏆 月間ランキングPT"])

    with tab_stats:
        _render_monthly_stats()
    with tab_pt:
        _render_monthly_rankpt()


def _render_monthly_rankpt():
    """月間ランキングPT (旧page_monthlyの中身)"""
    # 集計内容を視覚的に明記するパネル
    st.markdown("""
    <div class="rankpt-info-panel">
        <div class="rankpt-section">
            <div class="rankpt-section-title">📋 集計対象の8項目 (その月だけのデータで計算)</div>
            <div class="rankpt-items">
                <span class="rankpt-item">📊 打数</span>
                <span class="rankpt-item">🥇 平均着順</span>
                <span class="rankpt-item">👑 トップ率</span>
                <span class="rankpt-item">🛡 ラス回避率</span>
                <span class="rankpt-item">🔥 最長連勝</span>
                <span class="rankpt-item">🛡️ 最長連続ラス回避</span>
                <span class="rankpt-item">⭐ 5連勝以上回数</span>
                <span class="rankpt-item">🌟 ベスト100半荘</span>
            </div>
        </div>
        <div class="rankpt-divider"></div>
        <div class="rankpt-section">
            <div class="rankpt-section-title">💎 順位別ポイント</div>
            <div class="rankpt-pts">
                <span class="rankpt-pt pt-gold">🥇 1位 <strong>10pt</strong></span>
                <span class="rankpt-pt pt-silver">🥈 2位 <strong>7pt</strong></span>
                <span class="rankpt-pt pt-bronze">🥉 3位 <strong>5pt</strong></span>
                <span class="rankpt-pt">4位 <strong>3pt</strong></span>
                <span class="rankpt-pt">5位 <strong>2pt</strong></span>
                <span class="rankpt-pt">6〜10位 <strong>1pt</strong></span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.caption("月内 **20戦以上** のプレイヤーが対象。お客さん/スタッフは別々に集計。")

    # 現在の月と過去の月を全て取得
    with st.spinner("月間ランキングPT総合を集計中..."):
        monthly_result = compute_monthly_ranking_points(min_games=20, top_n=3)

    all_months = monthly_result.get("months", [])
    monthly_data = monthly_result.get("data", {})

    if not all_months:
        st.info("集計できる対局データがありません")
        return

    # --- 今月の表示 (詳細版: TOP20) ---
    latest_month = all_months[0]
    st.markdown(f"## 🌟 今月({latest_month})のランキングPT")

    with st.spinner(f"{latest_month}の詳細ランキングを計算中..."):
        # 今月分だけTOP20まで表示
        ym_period = pd.Period(latest_month, freq="M")
        latest_full = compute_ranking_points_all(
            min_games=20,
            from_dt=pd.Timestamp(ym_period.start_time),
            until_dt=pd.Timestamp(ym_period.end_time),
        )

    c1, c2 = st.columns(2)
    for col_obj, cat_key, title, icon in [(c1, "guest", "お客さん", "🧑‍🤝‍🧑"),
                                            (c2, "staff", "スタッフ", "👔")]:
        with col_obj:
            st.markdown(f"### {icon} {title} 今月Top20")
            cat_data = latest_full.get(cat_key, [])
            if not cat_data:
                st.info("今月の対局データがありません")
                continue

            top20 = cat_data[:20]
            rank_medals = {1: "🥇", 2: "🥈", 3: "🥉"}
            for i, entry in enumerate(top20):
                pos = i + 1
                medal = rank_medals.get(pos, f"{pos}")
                label = f"{medal}　{display_name(entry['name'])}　—　{entry['total_pt']}pt"
                with st.expander(label, expanded=False):
                    render_rankpt_breakdown(entry["breakdown"])

    st.divider()

    # --- 過去の月間TOP3 ---
    past_months = all_months[1:]  # 今月以外
    if not past_months:
        st.info("過去のランキングPTはまだありません(今月が最初の月です)")
        return

    st.markdown(f"## 📜 過去のランキングPT TOP3 ({len(past_months)}ヶ月分)")
    st.caption("各月のTOP3。名前をクリックすると、その月に何の項目で何位だったかの内訳が見られます。")

    # 過去月を新しい順に表示 (現在は新しい順)
    for ym_str in past_months:
        top3 = monthly_data.get(ym_str, {})
        guest_top = top3.get("guest", [])
        staff_top = top3.get("staff", [])

        # 月の表示名
        try:
            ym_period = pd.Period(ym_str, freq="M")
            month_display = ym_period.strftime("%Y年%m月")
        except:
            month_display = ym_str

        with st.container():
            st.markdown(f"### 📆 {month_display}")

            mc1, mc2 = st.columns(2)
            rank_medals = {1: "🥇", 2: "🥈", 3: "🥉"}

            for col_obj, cat_data, title, icon in [(mc1, guest_top, "お客さん", "🧑‍🤝‍🧑"),
                                                     (mc2, staff_top, "スタッフ", "👔")]:
                with col_obj:
                    st.markdown(f"**{icon} {title}**")
                    if not cat_data:
                        st.markdown('<div style="color:var(--text-muted);font-size:0.85rem;padding:0.4rem 0;">— データなし —</div>', unsafe_allow_html=True)
                        continue
                    # 各プレイヤーをexpanderで表示 (クリックで内訳)
                    for i, entry in enumerate(cat_data):
                        pos = i + 1
                        medal = rank_medals.get(pos, f"{pos}")
                        label = f"{medal}　{display_name(entry['name'])}　—　{entry['total_pt']}pt"
                        with st.expander(label, expanded=False):
                            render_rankpt_breakdown(entry["breakdown"])

            st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)


def _render_monthly_stats():
    """月間成績ランキング (月を選んで各種成績ランキングを表示)"""
    months = get_available_months()
    if not months:
        st.info("対局データがありません。")
        return

    st.caption("月を選んで、その月の各種成績ランキングを表示します。")

    # 月選択 (今月/先月をショートカット + セレクトボックス)
    month_labels = [disp for _, disp in months]
    month_keys = [key for key, _ in months]

    # ショートカットラベルを付ける
    display_options = []
    for i, (key, disp) in enumerate(months):
        if i == 0:
            display_options.append(f"{disp} (今月)")
        elif i == 1:
            display_options.append(f"{disp} (先月)")
        else:
            display_options.append(disp)

    selected_idx = st.selectbox(
        "📅 対象の月",
        range(len(display_options)),
        format_func=lambda i: display_options[i],
        key="monthly_stats_month",
    )
    selected_key = month_keys[selected_idx]
    selected_disp = month_labels[selected_idx]

    # 規定打数
    min_g = st.slider("規定打数 (この打数未満は非表示)", 1, 50, 5, key="monthly_stats_mingames")

    # その月のstatsを計算
    ym_period = pd.Period(selected_key, freq="M")
    with st.spinner(f"{selected_disp}の成績を集計中..."):
        stats = compute_period_basic_stats(
            from_dt=pd.Timestamp(ym_period.start_time),
            until_dt=pd.Timestamp(ym_period.end_time),
            min_games=min_g,
        )

    stats_guest = stats["guest"]
    stats_staff = stats["staff"]

    if stats_guest.empty and stats_staff.empty:
        st.warning(f"{selected_disp}に規定打数({min_g}戦)以上のプレイヤーがいません。")
        return

    st.markdown(f"### 🗓️ {selected_disp} の成績ランキング")

    # 月間サマリ
    total_games_g = int(stats_guest["games"].sum()) if not stats_guest.empty else 0
    total_games_s = int(stats_staff["games"].sum()) if not stats_staff.empty else 0
    n_players = len(stats_guest) + len(stats_staff)
    st.markdown(f"""
    <div style="margin-bottom:0.8rem;">
        <span class="rankpt-pt">👥 参加者 <strong>{n_players}</strong>人</span>
        <span class="rankpt-pt">🀄 のべ対局 <strong>{total_games_g + total_games_s}</strong></span>
    </div>
    """, unsafe_allow_html=True)

    def show_month_rank(sort_col, asc, fmt, exclude_zero=False, min_samples_col=None, min_samples=0):
        c1, c2 = st.columns(2)
        for col_obj, df_r, title, icon in [(c1, stats_guest, "お客さん", "🧑‍🤝‍🧑"),
                                            (c2, stats_staff, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title}")
                if df_r.empty or sort_col not in df_r.columns:
                    st.info("データなし")
                    continue
                df_t = df_r.copy()
                # 有効値のみ
                df_t = df_t[df_t[sort_col].notna()]
                if exclude_zero:
                    df_t = df_t[df_t[sort_col].fillna(0) > 0]
                if min_samples_col and min_samples_col in df_t.columns:
                    df_t = df_t[df_t[min_samples_col].fillna(0) >= min_samples]
                if df_t.empty:
                    st.info("該当者なし")
                    continue
                ranked = assign_competition_rank(df_t, sort_col, ascending=asc)
                res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                display_dict = {
                    "順位": res["順位"],
                    "名前": res["name"],
                    "記録": res[sort_col].map(fmt),
                    "打数": res["games"].astype(int),
                }
                # 達成日付の列があれば追加 (連続系ランキング)
                date_col = f"{sort_col}_date"
                if date_col in res.columns:
                    display_dict["達成期間"] = res[date_col]
                display_df = pd.DataFrame(display_dict)
                show_table(display_df, hide_index=True, use_container_width=True)

    def show_month_type_rank(col_avg, col_games, fmt, min_type_games=5):
        """タイプ別・席別の平均着順ランキング"""
        c1, c2 = st.columns(2)
        for col_obj, df_r, title, icon in [(c1, stats_guest, "お客さん", "🧑‍🤝‍🧑"),
                                            (c2, stats_staff, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title}")
                if df_r.empty or col_avg not in df_r.columns:
                    st.info("データなし")
                    continue
                df_t = df_r[df_r.get(col_games, pd.Series([0]*len(df_r))).fillna(0) >= min_type_games].copy()
                df_t = df_t[df_t[col_avg].notna()]
                if df_t.empty:
                    st.info(f"{min_type_games}戦以上の該当者なし")
                    continue
                ranked = assign_competition_rank(df_t, col_avg, ascending=True)
                res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                display_df = pd.DataFrame({
                    "順位": res["順位"],
                    "名前": res["name"],
                    "平均着順": res[col_avg].map(fmt),
                    "打数": res[col_games].astype(int),
                })
                show_table(display_df, hide_index=True, use_container_width=True)

    # ランキングタブと同じ項目群 (レーティング・段位は通算指標なので月間では除外)
    tabs = st.tabs([
        "📊 打数", "🥇 平均着順", "🎯 平均着順(ルール別)", "💺 平均着順(席別)",
        "👑 トップ率", "🥈 2着率", "🛡 ラス回避率",
        "🔥 最長連勝", "💀 最長連続ラス", "😐 最長連続2着",
        "🛡️ 最長連続ラス回避", "😑 最長連続トップ無し",
        "🎊 3連勝以上回数", "✨ 4連勝以上回数", "⭐ 5連勝以上回数", "🌠 5連勝以上確率",
        "🔁 連勝確率", "🔄 連続2着率", "☠️ 連続ラス率",
        "🌟 ベスト100半荘",
    ])

    with tabs[0]:
        st.caption("その月の対局数が多い順。")
        show_month_rank("games", False, '{:.0f}'.format)
    with tabs[1]:
        st.caption("その月の平均着順が良い順。")
        show_month_rank("avg_rank", True, '{:.3f}'.format)
    with tabs[2]:
        st.caption("ルール(タイプ)別の平均着順。各タイプ5戦以上。")
        sub = st.tabs(["🟦 A客", "🟪 AS", "🟨 B客", "🟩 BS"])
        with sub[0]: show_month_type_rank("avg_rank_A客", "games_A客", '{:.3f}'.format)
        with sub[1]: show_month_type_rank("avg_rank_AS", "games_AS", '{:.3f}'.format)
        with sub[2]: show_month_type_rank("avg_rank_B客", "games_B客", '{:.3f}'.format)
        with sub[3]: show_month_type_rank("avg_rank_BS", "games_BS", '{:.3f}'.format)
    with tabs[3]:
        st.caption("席別の平均着順。各席5戦以上。")
        sub = st.tabs(["🅰️ A席", "🅱️ B席", "🇨 C席"])
        with sub[0]: show_month_type_rank("avg_rank_seat_A", "games_seat_A", '{:.3f}'.format)
        with sub[1]: show_month_type_rank("avg_rank_seat_B", "games_seat_B", '{:.3f}'.format)
        with sub[2]: show_month_type_rank("avg_rank_seat_C", "games_seat_C", '{:.3f}'.format)
    with tabs[4]:
        st.caption("その月のトップ率が高い順。")
        show_month_rank("top_rate", False, '{:.1f}%'.format)
    with tabs[5]:
        st.caption("その月の2着率が高い順。")
        show_month_rank("second_rate", False, '{:.1f}%'.format)
    with tabs[6]:
        st.caption("その月のラス回避率が高い順。")
        show_month_rank("last_avoid_rate", False, '{:.1f}%'.format)
    with tabs[7]:
        st.caption("その月の最長連勝。記録0は非表示。")
        show_month_rank("max_win_streak", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[8]:
        st.caption("その月の最長連続ラス。記録0は非表示。")
        show_month_rank("max_last_streak", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[9]:
        st.caption("その月の最長連続2着。記録0は非表示。")
        show_month_rank("max_second_streak", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[10]:
        st.caption("その月の最長連続ラス回避。記録0は非表示。")
        show_month_rank("max_last_avoid_streak", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[11]:
        st.caption("その月の最長連続トップ無し。記録0は非表示。")
        show_month_rank("max_no_top_streak", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[12]:
        st.caption("その月の3連勝以上回数。記録0は非表示。")
        show_month_rank("three_win_count", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[13]:
        st.caption("その月の4連勝以上回数。記録0は非表示。")
        show_month_rank("four_win_count", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[14]:
        st.caption("その月の5連勝以上回数。記録0は非表示。")
        show_month_rank("five_win_count", False, '{:.0f}'.format, exclude_zero=True)
    with tabs[15]:
        st.caption("5連勝以上を達成した回数 ÷ 打数。打数が多いほど達成しにくいので、打数あたりの爆発力の指標。20戦以上。")
        show_month_rank("five_win_rate", False, '{:.2f}%'.format,
                        min_samples_col="five_win_samples", min_samples=20)
    with tabs[16]:
        st.caption("トップの直後にトップを取った確率。サンプル5以上。")
        show_month_rank("top_after_top_rate", False, '{:.2f}%'.format,
                        min_samples_col="top_after_top_samples", min_samples=5)
    with tabs[17]:
        st.caption("2着の直後に2着を取った確率。サンプル5以上。")
        show_month_rank("second_after_second_rate", False, '{:.2f}%'.format,
                        min_samples_col="second_after_second_samples", min_samples=5)
    with tabs[18]:
        st.caption("ラスの直後にラスを取った確率。サンプル5以上。")
        show_month_rank("last_after_last_rate", False, '{:.2f}%'.format,
                        min_samples_col="last_after_last_samples", min_samples=5)
    with tabs[19]:
        st.caption("その月の連続100半荘での最良平均着順(100戦以上)。")
        show_month_rank("best100_avg", True, '{:.3f}'.format)


# --- ランキング画面 ---
def page_ranking():
    render_top_nav("ranking")
    st.title("ランキング")
    render_pending_bar(location_key="ranking")

    df = load_score_data_effective()
    if df.empty:
        st.info("データがありません")
        return

    valid_dates = pd.to_datetime(df["論理日付"]).dropna()
    if not valid_dates.empty:
        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()
    else:
        min_date = max_date = date.today()

    df_tmp = df.copy()
    df_tmp["年月"] = df_tmp["日時Obj"].dt.to_period("M")
    available_months = sorted(df_tmp["年月"].dropna().unique(), reverse=True)
    month_labels = ["全期間", "カスタム期間"] + [str(m) for m in available_months]

    c1, c2 = st.columns([2, 1])
    with c1:
        selected_period = st.selectbox("📅 集計期間", month_labels, index=0, key="ranking_period")
    with c2:
        min_games = st.number_input("規定打数", min_value=1, value=100, help="これ未満は非表示")

    if selected_period == "カスタム期間":
        date_range = st.date_input("📅 期間を指定", value=(min_date, max_date), min_value=min_date, max_value=max_date, key="ranking_custom_date")
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_d, end_d = date_range
            mask = (df["論理日付"] >= start_d) & (df["論理日付"] <= end_d)
            df_filtered = df[mask]
        else:
            df_filtered = df
    elif selected_period == "全期間":
        df_filtered = df
    else:
        df_filtered = df_tmp[df_tmp["年月"].astype(str) == selected_period]
        df_filtered = df_filtered.drop(columns=["年月"], errors="ignore")

    if df_filtered.empty:
        st.warning("指定された期間のデータはありません")
        return

    df_raw = _build_score_records(df_filtered)
    if df_raw.empty:
        st.warning("集計できるデータがありません")
        return

    # --- 連続系ストリークを計算 (時系列で並べて算出) ---
    def compute_streaks(group):
        """1プレイヤーの時系列着順から連続系指標を算出"""
        # 時系列で並べる
        g = group.sort_values(["dt", "game_no"])
        ranks = g["rank"].tolist()
        dts = g["dt"].tolist()  # 各対局の日時 (記録達成日の特定に使用)
        # 論理日付 (日をまたぐ連続は記録として採用しないための境界判定に使う)
        day_keys = g["date"].tolist() if "date" in g.columns else [None] * len(ranks)

        max_win_streak = 0        # 最長連勝(1着連続)
        max_last_streak = 0       # 最長連続ラス(3着連続)
        max_second_streak = 0     # 最長連続2着
        max_last_avoid_streak = 0 # 最長連続ラス回避(1着or2着が連続)
        max_no_top_streak = 0     # 最長連続トップ無し(2着or3着が連続、= 1着を取れなかった連続)
        three_win_count = 0       # 3連勝以上の達成回数
        four_win_count = 0        # 4連勝以上の達成回数
        five_win_count = 0        # 5連勝以上の達成回数
        second_total = ranks.count(2)

        # 各記録の達成期間 (開始index, 終了index) を保持
        streak_spans = {
            "win": (None, None), "last": (None, None), "second": (None, None),
            "last_avoid": (None, None), "no_top": (None, None),
        }

        # 連勝確率(トップを取った直後の半荘でトップを取った確率)
        # 分母: トップを取った試合 (ただし最終試合を除く=直後の試合がある)
        # 分子: 直後の試合でもトップを取った数
        top_after_top_denominator = 0
        top_after_top_numerator = 0
        # 連続2着率(2着の直後の半荘で2着を取った確率)
        second_after_second_denominator = 0
        second_after_second_numerator = 0
        # 連続ラス率(3着の直後の半荘で3着を取った確率)
        last_after_last_denominator = 0
        last_after_last_numerator = 0
        for i in range(len(ranks) - 1):  # 最終試合は「次」がないので除外
            # 日をまたぐペアは「直後」とみなさない
            if day_keys[i] != day_keys[i + 1]:
                continue
            cur_r = ranks[i]
            next_r = ranks[i + 1]
            if cur_r == 1:
                top_after_top_denominator += 1
                if next_r == 1:
                    top_after_top_numerator += 1
            elif cur_r == 2:
                second_after_second_denominator += 1
                if next_r == 2:
                    second_after_second_numerator += 1
            elif cur_r == 3:
                last_after_last_denominator += 1
                if next_r == 3:
                    last_after_last_numerator += 1
        top_after_top_rate = (
            (top_after_top_numerator / top_after_top_denominator * 100)
            if top_after_top_denominator > 0 else None
        )
        second_after_second_rate = (
            (second_after_second_numerator / second_after_second_denominator * 100)
            if second_after_second_denominator > 0 else None
        )
        last_after_last_rate = (
            (last_after_last_numerator / last_after_last_denominator * 100)
            if last_after_last_denominator > 0 else None
        )

        cur_win = cur_last = cur_second = 0
        cur_last_avoid = 0  # 現在の連続ラス回避 (1 or 2)
        cur_no_top = 0      # 現在の連続トップ無し (2 or 3)

        prev_day = None
        for idx, r in enumerate(ranks):
            # --- 日が変わったら全ての連続カウンタをリセット (単日記録のみ採用) ---
            cur_day = day_keys[idx] if idx < len(day_keys) else None
            if prev_day is not None and cur_day != prev_day:
                cur_win = cur_last = cur_second = 0
                cur_last_avoid = cur_no_top = 0
            prev_day = cur_day

            # --- 1着/2着/3着の連続系 ---
            if r == 1:
                cur_win += 1
                cur_last = cur_second = 0
                if cur_win == 3:  # 3連勝到達時点でカウント (1つの連勝ストリークで1回)
                    three_win_count += 1
                if cur_win == 4:  # 4連勝到達時点でカウント (1つの連勝ストリークで1回)
                    four_win_count += 1
                if cur_win == 5:  # 5連勝到達時点でカウント
                    five_win_count += 1
            elif r == 2:
                cur_second += 1
                cur_win = cur_last = 0
            elif r == 3:
                cur_last += 1
                cur_win = cur_second = 0
            else:
                cur_win = cur_last = cur_second = 0

            if cur_win > max_win_streak:
                max_win_streak = cur_win
                streak_spans["win"] = (idx - cur_win + 1, idx)
            if cur_last > max_last_streak:
                max_last_streak = cur_last
                streak_spans["last"] = (idx - cur_last + 1, idx)
            if cur_second > max_second_streak:
                max_second_streak = cur_second
                streak_spans["second"] = (idx - cur_second + 1, idx)

            # --- 連続ラス回避 (1 or 2 が続く) ---
            if r in (1, 2):
                cur_last_avoid += 1
                if cur_last_avoid > max_last_avoid_streak:
                    max_last_avoid_streak = cur_last_avoid
                    streak_spans["last_avoid"] = (idx - cur_last_avoid + 1, idx)
            else:
                cur_last_avoid = 0

            # --- 連続トップ無し (2 or 3 が続く = 1着を取れなかった連続) ---
            if r in (2, 3):
                cur_no_top += 1
                if cur_no_top > max_no_top_streak:
                    max_no_top_streak = cur_no_top
                    streak_spans["no_top"] = (idx - cur_no_top + 1, idx)
            else:
                cur_no_top = 0

        # 期間を「YYYY/MM/DD」or「YYYY/MM/DD〜MM/DD」形式の文字列に変換
        def _span_label(key):
            s, e = streak_spans[key]
            if s is None or e is None or s >= len(dts) or e >= len(dts):
                return ""
            try:
                d1 = pd.to_datetime(dts[s])
                d2 = pd.to_datetime(dts[e])
                if d1.date() == d2.date():
                    return d1.strftime("%Y/%m/%d")
                if d1.year == d2.year:
                    return f"{d1.strftime('%Y/%m/%d')}〜{d2.strftime('%m/%d')}"
                return f"{d1.strftime('%Y/%m/%d')}〜{d2.strftime('%Y/%m/%d')}"
            except Exception:
                return ""

        return pd.Series({
            "max_win_streak": max_win_streak,
            "max_last_streak": max_last_streak,
            "max_second_streak": max_second_streak,
            "max_last_avoid_streak": max_last_avoid_streak,
            "max_no_top_streak": max_no_top_streak,
            "three_win_count": three_win_count,
            "four_win_count": four_win_count,
            "five_win_count": five_win_count,
            "five_win_rate": (five_win_count / len(ranks) * 100) if len(ranks) > 0 else None,
            "five_win_samples": len(ranks),
            "second_count": second_total,
            "top_after_top_rate": top_after_top_rate,
            "top_after_top_samples": top_after_top_denominator,
            "second_after_second_rate": second_after_second_rate,
            "second_after_second_samples": second_after_second_denominator,
            "last_after_last_rate": last_after_last_rate,
            "last_after_last_samples": last_after_last_denominator,
            # 記録達成日
            "max_win_streak_date": _span_label("win"),
            "max_last_streak_date": _span_label("last"),
            "max_second_streak_date": _span_label("second"),
            "max_last_avoid_streak_date": _span_label("last_avoid"),
            "max_no_top_streak_date": _span_label("no_top"),
        })

    streaks = df_raw.groupby("name", group_keys=False).apply(compute_streaks).reset_index()

    # --- 連続100半荘の最高成績を計算 (スライディングウィンドウ) ---
    WINDOW_SIZE = 100
    def compute_best_window(group):
        """1プレイヤーの時系列着順から、連続100半荘の最良成績ウィンドウを算出"""
        g = group.sort_values(["dt", "game_no"]).reset_index(drop=True)
        n = len(g)
        if n < WINDOW_SIZE:
            return pd.Series({
                "best100_avg": None,
                "best100_first": 0,
                "best100_second": 0,
                "best100_third": 0,
                "best100_top_rate": None,
                "best100_start_dt": None,
                "best100_end_dt": None,
                "best100_start_idx": 0,  # プレイヤー内での通し番号 (何戦目〜何戦目か)
                "best100_end_idx": 0,
            })
        ranks = g["rank"].tolist()
        dts = g["dt"].tolist()

        # スライディングウィンドウで平均着順を計算
        # 累積和で高速化 (O(n))
        window_sum = sum(ranks[:WINDOW_SIZE])
        best_avg = window_sum / WINDOW_SIZE
        best_start = 0
        for i in range(1, n - WINDOW_SIZE + 1):
            window_sum += ranks[i + WINDOW_SIZE - 1] - ranks[i - 1]
            avg = window_sum / WINDOW_SIZE
            if avg < best_avg:  # 平均着順は小さいほど良い
                best_avg = avg
                best_start = i

        best_end = best_start + WINDOW_SIZE - 1
        window_ranks = ranks[best_start:best_end + 1]
        return pd.Series({
            "best100_avg": best_avg,
            "best100_first": window_ranks.count(1),
            "best100_second": window_ranks.count(2),
            "best100_third": window_ranks.count(3),
            "best100_top_rate": window_ranks.count(1) / WINDOW_SIZE * 100,
            "best100_start_dt": dts[best_start],
            "best100_end_dt": dts[best_end],
            "best100_start_idx": best_start + 1,  # 1-indexed
            "best100_end_idx": best_end + 1,
        })

    best_windows = df_raw.groupby("name", group_keys=False).apply(compute_best_window).reset_index()

    stats = df_raw.groupby("name").agg(
        games=("rank", "count"),
        avg_rank=("rank", "mean"),
        first_count=("rank", lambda x: (x==1).sum()),
        third_count=("rank", lambda x: (x==3).sum()),
        days=("date", "nunique")
    ).reset_index()
    # ストリーク統計をマージ
    stats = stats.merge(streaks, on="name", how="left")
    # 連続100半荘最高成績をマージ
    stats = stats.merge(best_windows, on="name", how="left")

    # --- タイプ別平均着順(A客/AS/B客/BS)を集計してマージ ---
    for target_type in ["A客", "AS", "B客", "BS"]:
        df_type = df_raw[df_raw["player_type"] == target_type]
        if not df_type.empty:
            type_stats = df_type.groupby("name").agg(
                **{
                    f"avg_rank_{target_type}": ("rank", "mean"),
                    f"games_{target_type}": ("rank", "count"),
                }
            ).reset_index()
            stats = stats.merge(type_stats, on="name", how="left")
        else:
            stats[f"avg_rank_{target_type}"] = None
            stats[f"games_{target_type}"] = 0

    # --- 席別平均着順(A/B/C席)を集計してマージ ---
    for seat_key in ["A", "B", "C"]:
        df_seat = df_raw[df_raw["seat"] == seat_key]
        if not df_seat.empty:
            seat_stats = df_seat.groupby("name").agg(
                **{
                    f"avg_rank_seat_{seat_key}": ("rank", "mean"),
                    f"games_seat_{seat_key}": ("rank", "count"),
                }
            ).reset_index()
            stats = stats.merge(seat_stats, on="name", how="left")
        else:
            stats[f"avg_rank_seat_{seat_key}"] = None
            stats[f"games_seat_{seat_key}"] = 0

    stats["games_per_day"] = stats["games"] / stats["days"]
    stats["top_rate"] = (stats["first_count"] / stats["games"]) * 100
    stats["second_rate"] = (stats["second_count"] / stats["games"]) * 100
    stats["last_avoid_rate"] = ((stats["games"] - stats["third_count"]) / stats["games"]) * 100
    stats["type"] = stats["name"].apply(lambda x: "staff" if str(x).lower().endswith("s") else "guest")
    stats["name"] = stats["name"].astype(str).str.replace(r'[（\(].*?[）\)]', '', regex=True)

    stats_guest = stats[(stats["type"] == "guest") & (stats["games"] >= min_games)]
    stats_staff = stats[(stats["type"] == "staff") & (stats["games"] >= min_games)]

    if stats_guest.empty and stats_staff.empty:
        st.warning(f"打数 {min_games} 回以上のプレイヤーがいません。")
        return

    def show_ranking_split(df_g, df_s, sort_col, asc=False, format_func=None, val_col=None, exclude_zero=False):
        c1, c2 = st.columns(2)
        for col_obj, df_r, title, icon in [(c1, df_g, "お客さん", "🧑‍🤝‍🧑"), (c2, df_s, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title} Top20")
                if not df_r.empty:
                    # スコア0を対象外にする (回数系ランキング)
                    df_target = df_r.copy()
                    if exclude_zero:
                        df_target = df_target[df_target[sort_col].fillna(0) > 0]
                    if df_target.empty:
                        st.info("記録のあるプレイヤーがいません")
                        continue
                    # 同率順位で順位付けしてから上位20を抽出
                    ranked = assign_competition_rank(df_target, sort_col, ascending=asc)
                    res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                    if format_func and val_col and val_col != "games":
                        res[val_col] = res[val_col].map(format_func)
                    cols = ["順位", "name"]
                    if val_col == "games":
                        cols.extend(["games", "games_per_day"])
                        res["games_per_day"] = res["games_per_day"].map('{:.1f}'.format)
                        rmap = {"name": "名前", "games": "打数", "games_per_day": "平均/日"}
                    else:
                        cols.extend([val_col, "games"])
                        rmap = {"name": "名前", "games": "打数",
                                "avg_rank": "平均着順", "top_rate": "トップ率",
                                "second_rate": "2着率", "last_avoid_rate": "ラス回避率",
                                "max_win_streak": "最長連勝",
                                "max_last_streak": "最長連続ラス",
                                "max_second_streak": "最長連続2着",
                                "max_last_avoid_streak": "最長連続ラス回避",
                                "max_no_top_streak": "最長連続トップ無し",
                                "three_win_count": "3連勝以上回数",
                                "four_win_count": "4連勝以上回数",
                                "five_win_count": "5連勝以上回数",
                                "top_after_top_rate": "連勝確率",
                                "avg_rank_A客": "平均着順(A客)",
                                "avg_rank_AS": "平均着順(AS)",
                                "avg_rank_B客": "平均着順(B客)",
                                "avg_rank_BS": "平均着順(BS)",
                                "avg_rank_seat_A": "平均着順(A席)",
                                "avg_rank_seat_B": "平均着順(B席)",
                                "avg_rank_seat_C": "平均着順(C席)"}
                        # 達成日付の列が存在すれば追加表示 (連続系ランキング)
                        date_col = f"{sort_col}_date"
                        if date_col in res.columns:
                            cols.append(date_col)
                            rmap[date_col] = "達成期間"
                    show_table(res[cols].rename(columns=rmap), hide_index=True, use_container_width=True)
                else:
                    st.info("データなし")

    t1, t2, t3, t4, t5, t6, t7, t8, t9, t10, t11, t12, t13, t14, t15, t16, t17, t18, t19, t20, t21, t22, t23, t24, t25, t26 = st.tabs([
        "🏆 ランキングPT総合",
        "💴 通算収支",
        "🏅 レーティング", "🎖️ 段位",
        "📊 打数", "🥇 平均着順", "🎯 平均着順(ルール別)", "💺 平均着順(席別)",
        "👑 トップ率", "🥈 2着率", "🛡 ラス回避率",
        "🔥 最長連勝", "💀 最長連続ラス", "😐 最長連続2着",
        "🛡️ 最長連続ラス回避", "😑 最長連続トップ無し",
        "🎊 3連勝以上回数", "✨ 4連勝以上回数", "⭐ 5連勝以上回数", "🌠 5連勝以上確率",
        "🔁 連勝確率", "🔄 連続2着率", "☠️ 連続ラス率",
        "🌟 ベスト100半荘",
        "💥 最大飜数", "🀅 役満回数"
    ])

    # ---- レーティング/段位用の統計データを準備 (全期間版・キャプション用) ----
    # 実際の表示は各タブ内で期間指定に応じて再計算する

    def build_rating_stats(until_dt_iso=None, from_dt_iso=None):
        """指定期間のレーティングデータを準備し、guest/staffに分けて返す"""
        df_r = load_ratings_effective(until_dt_iso=until_dt_iso, from_dt_iso=from_dt_iso)
        if df_r.empty:
            return pd.DataFrame(), pd.DataFrame()
        df_r_clean = df_r.copy()
        df_r_clean["name"] = df_r_clean["名前"].astype(str).str.replace(r'[（\(].*?[）\)]', '', regex=True)
        st_r = df_r_clean[["name", "レート", "対局数", "段位名", "段位色", "段位Index", "段位pt", "昇段まで"]].copy()
        st_r = st_r.rename(columns={"対局数": "games"})
        st_r["type"] = st_r["name"].apply(lambda x: "staff" if str(x).lower().endswith("s") else "guest")
        g = st_r[(st_r["type"] == "guest") & (st_r["games"] >= min_games)]
        s = st_r[(st_r["type"] == "staff") & (st_r["games"] >= min_games)]
        return g, s

    def rating_period_selector(key_suffix):
        """
        期間指定UI: 3モード
          1. 全期間 (現時点までの累積) - デフォルト
          2. ある月末時点までの累積レート
          3. 選択した月(複数選択可)の対局だけを集計 (その月/月々の成績)
        Returns: (until_dt_iso, from_dt_iso) のタプル
        """
        # スコアデータから利用可能な年月を取得
        df_all = load_score_data_effective()
        available_months_list = []
        if not df_all.empty and "日時Obj" in df_all.columns:
            df_tmp = df_all[df_all["日時Obj"].notna() & (df_all["日時Obj"] != pd.Timestamp("1900-01-01"))].copy()
            df_tmp["年月"] = df_tmp["日時Obj"].dt.to_period("M")
            available_months_list = sorted(df_tmp["年月"].dropna().unique(), reverse=True)

        c1_, c2_ = st.columns([1, 2])
        with c1_:
            mode = st.radio(
                "📅 集計モード",
                ["全期間 (累積)", "月末時点 (累積)", "月別 (選択月のみ)"],
                key=f"rating_mode_{key_suffix}",
                horizontal=False,
                label_visibility="collapsed",
            )
            st.caption(
                "**全期間**: 現時点までの累積レート\n\n"
                "**月末時点**: 選んだ月末までの累積レート\n\n"
                "**月別**: 選んだ月(複数選択可)の対局だけで再計算"
            )

        with c2_:
            if mode == "全期間 (累積)":
                st.markdown("_全期間の累積で計算します_")
                return (None, None)

            elif mode == "月末時点 (累積)":
                if not available_months_list:
                    st.info("対局データがありません")
                    return (None, None)
                month_labels = [f"{m}" for m in available_months_list]
                selected = st.selectbox(
                    "🕐 何月末時点までを集計するか",
                    month_labels,
                    key=f"rating_month_end_{key_suffix}",
                )
                try:
                    period = pd.Period(selected, freq="M")
                    until_iso = period.end_time.isoformat()
                    return (until_iso, None)
                except:
                    return (None, None)

            elif mode == "月別 (選択月のみ)":
                if not available_months_list:
                    st.info("対局データがありません")
                    return (None, None)
                month_labels = [f"{m}" for m in available_months_list]
                selected_months = st.multiselect(
                    "📆 集計する月を選択 (複数可)",
                    month_labels,
                    default=[month_labels[0]] if month_labels else [],
                    key=f"rating_months_multi_{key_suffix}",
                    help="複数選択した場合、それらの月に絞ったデータで再計算します。連続していない月でもOKです。",
                )
                if not selected_months:
                    st.warning("月を1つ以上選択してください")
                    return (None, None)

                # 選ばれた月をPeriodに変換
                selected_periods = []
                for lbl in selected_months:
                    try:
                        selected_periods.append(pd.Period(lbl, freq="M"))
                    except:
                        pass
                if not selected_periods:
                    return (None, None)

                # 選んだ月群の最も古い月の初日〜最新月の月末を「範囲」として指定
                # ただし途中の月を除外する場合、単純な from/until では絞りきれない
                # → 特別な戻り値 (list of periods) にして、compute側で判定する
                # ここでは代替として、範囲だけを返し、途中の月除外は compute 側で対応することにする
                sorted_periods = sorted(selected_periods)
                from_iso = sorted_periods[0].start_time.isoformat()
                until_iso = sorted_periods[-1].end_time.isoformat()

                # 選択月が「連続」しているかチェック。連続なら普通に区間指定でOK。
                # 不連続なら「選択月のみ」フィルタが必要になるので別処理
                all_between = pd.period_range(sorted_periods[0], sorted_periods[-1], freq="M")
                if len(all_between) == len(sorted_periods):
                    # 連続している - 単純な区間指定
                    st.markdown(f"📊 **{sorted_periods[0]} 〜 {sorted_periods[-1]}** の期間で計算")
                    return (until_iso, from_iso)
                else:
                    # 不連続 - 特別処理: 選択月をセッションに保存して build 側で使う
                    st.markdown(f"📊 選択された **{len(selected_periods)}ヶ月分** で計算 (不連続選択)")
                    st.session_state[f"_rating_selected_periods_{key_suffix}"] = [str(p) for p in sorted_periods]
                    return ("__MULTI__", key_suffix)

        return (None, None)

    def build_rating_stats_with_periods(period_result):
        """
        period_result: rating_period_selector の戻り値 (until_iso, from_iso)
                       until_iso="__MULTI__" の場合は from_iso が key_suffix となる
        """
        until_iso, from_iso = period_result
        if until_iso == "__MULTI__":
            # 不連続月選択: セッションから選択月リストを取得し、それらの月のデータだけで計算
            key_suffix = from_iso
            selected_period_strs = st.session_state.get(f"_rating_selected_periods_{key_suffix}", [])
            if not selected_period_strs:
                return pd.DataFrame(), pd.DataFrame()

            # 対局データを月フィルタしてから計算
            df_all = load_score_data_effective()
            if df_all.empty or "日時Obj" not in df_all.columns:
                return pd.DataFrame(), pd.DataFrame()

            df_all = df_all[df_all["日時Obj"].notna()]
            df_all = df_all.copy()
            df_all["_ym"] = df_all["日時Obj"].dt.to_period("M").astype(str)
            df_filtered = df_all[df_all["_ym"].isin(selected_period_strs)]

            if df_filtered.empty:
                return pd.DataFrame(), pd.DataFrame()

            ratings = compute_ratings_from_scratch(df_filtered)
            df_r = ratings_dict_to_df(ratings)
            if df_r.empty:
                return pd.DataFrame(), pd.DataFrame()

            df_r_clean = df_r.copy()
            df_r_clean["name"] = df_r_clean["名前"].astype(str).str.replace(r'[（\(].*?[）\)]', '', regex=True)
            st_r = df_r_clean[["name", "レート", "対局数", "段位名", "段位色", "段位Index", "段位pt", "昇段まで"]].copy()
            st_r = st_r.rename(columns={"対局数": "games"})
            st_r["type"] = st_r["name"].apply(lambda x: "staff" if str(x).lower().endswith("s") else "guest")
            g = st_r[(st_r["type"] == "guest") & (st_r["games"] >= min_games)]
            s = st_r[(st_r["type"] == "staff") & (st_r["games"] >= min_games)]
            return g, s
        else:
            return build_rating_stats(until_dt_iso=until_iso, from_dt_iso=from_iso)

    def show_rating_ranking(df_g, df_s):
        """レーティングランキング (段位バッジ + レートの見せ方)"""
        c1_, c2_ = st.columns(2)
        for col_obj, df_r, title, icon in [(c1_, df_g, "お客さん", "🧑‍🤝‍🧑"), (c2_, df_s, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title} Top20")
                if not df_r.empty:
                    # レートは表示精度(小数1桁)で同率判定
                    tmp = df_r.copy()
                    tmp["_レート丸め"] = tmp["レート"].round(1)
                    ranked = assign_competition_rank(tmp, "_レート丸め", ascending=False)
                    res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                    html = '<table class="stats-table" style="width:100%;">'
                    html += """<thead><tr>
                        <th style="width:50px;">順位</th>
                        <th style="text-align:left;">名前</th>
                        <th style="width:70px;">段位</th>
                        <th style="width:90px;">レート</th>
                        <th style="width:60px;">打数</th>
                    </tr></thead><tbody>"""
                    for r in _rows(res):
                        rank_num = int(r["順位"])
                        if rank_num == 1: rank_disp = "🥇 1"
                        elif rank_num == 2: rank_disp = "🥈 2"
                        elif rank_num == 3: rank_disp = "🥉 3"
                        else: rank_disp = str(rank_num)
                        dan_html = render_dan_badge(r["段位名"], r["段位色"], size="small")
                        rate_col = "var(--accent)" if rank_num <= 3 else "var(--text-primary)"
                        html += f'''<tr>
                            <td style="text-align:center;font-weight:800;">{rank_disp}</td>
                            <td style="text-align:left;font-weight:600;">{r["name"]}</td>
                            <td style="text-align:center;">{dan_html}</td>
                            <td style="text-align:center;font-family:'Zen Kaku Gothic New';font-weight:900;color:{rate_col};font-size:1.0rem;">R{r["レート"]:.1f}</td>
                            <td style="text-align:center;color:var(--text-muted);">{int(r["games"])}</td>
                        </tr>'''
                    html += '</tbody></table>'
                    st.markdown(_html(html), unsafe_allow_html=True)
                else:
                    st.info("データなし")

    def show_dan_ranking(df_g, df_s):
        """段位ランキング (段位Index高い順、同段位は段位pt多い順)"""
        c1_, c2_ = st.columns(2)
        for col_obj, df_r, title, icon in [(c1_, df_g, "お客さん", "🧑‍🤝‍🧑"), (c2_, df_s, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title} Top20")
                if not df_r.empty:
                    # 段位Index・段位pt の複合キーで同率判定
                    # (段位Index, 段位pt) が完全一致なら同順位
                    tmp = df_r.copy()
                    # 複合ソートキーを作る (段位Index * 大きな係数 + 段位pt)
                    # 段位ptが負でも比較できるよう十分大きなオフセット
                    tmp["_段位キー"] = tmp["段位Index"] * 1000000 + tmp["段位pt"]
                    ranked = assign_competition_rank(tmp, "_段位キー", ascending=False)
                    res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                    html = '<table class="stats-table" style="width:100%;">'
                    html += """<thead><tr>
                        <th style="width:50px;">順位</th>
                        <th style="text-align:left;">名前</th>
                        <th style="width:80px;">段位</th>
                        <th style="width:90px;">段位pt</th>
                        <th style="width:60px;">打数</th>
                    </tr></thead><tbody>"""
                    for r in _rows(res):
                        rank_num = int(r["順位"])
                        if rank_num == 1: rank_disp = "🥇 1"
                        elif rank_num == 2: rank_disp = "🥈 2"
                        elif rank_num == 3: rank_disp = "🥉 3"
                        else: rank_disp = str(rank_num)
                        dan_html = render_dan_badge(r["段位名"], r["段位色"], size="small")
                        up_needed = int(r["昇段まで"])
                        pt_disp = f'{r["段位pt"]:.1f} / {up_needed if up_needed < 999999 else "—"}'
                        html += f'''<tr>
                            <td style="text-align:center;font-weight:800;">{rank_disp}</td>
                            <td style="text-align:left;font-weight:600;">{r["name"]}</td>
                            <td style="text-align:center;">{dan_html}</td>
                            <td style="text-align:center;color:{r["段位色"]};font-weight:700;">{pt_disp}</td>
                            <td style="text-align:center;color:var(--text-muted);">{int(r["games"])}</td>
                        </tr>'''
                    html += '</tbody></table>'
                    st.markdown(_html(html), unsafe_allow_html=True)
                else:
                    st.info("データなし")

    # --- t1: ランキングPT総合 ---
    with t1:
        # 集計内容を視覚的に明記するパネル
        st.markdown("""
        <div class="rankpt-info-panel">
            <div class="rankpt-section">
                <div class="rankpt-section-title">📋 集計対象の8項目</div>
                <div class="rankpt-items">
                    <span class="rankpt-item">📊 打数</span>
                    <span class="rankpt-item">🥇 平均着順</span>
                    <span class="rankpt-item">👑 トップ率</span>
                    <span class="rankpt-item">🛡 ラス回避率</span>
                    <span class="rankpt-item">🔥 最長連勝</span>
                    <span class="rankpt-item">🛡️ 最長連続ラス回避</span>
                    <span class="rankpt-item">⭐ 5連勝以上回数</span>
                    <span class="rankpt-item">🌟 ベスト100半荘</span>
                </div>
            </div>
            <div class="rankpt-divider"></div>
            <div class="rankpt-section">
                <div class="rankpt-section-title">💎 順位別ポイント</div>
                <div class="rankpt-pts">
                    <span class="rankpt-pt pt-gold">🥇 1位 <strong>10pt</strong></span>
                    <span class="rankpt-pt pt-silver">🥈 2位 <strong>7pt</strong></span>
                    <span class="rankpt-pt pt-bronze">🥉 3位 <strong>5pt</strong></span>
                    <span class="rankpt-pt">4位 <strong>3pt</strong></span>
                    <span class="rankpt-pt">5位 <strong>2pt</strong></span>
                    <span class="rankpt-pt">6〜10位 <strong>1pt</strong></span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.caption("上の8項目それぞれで順位を判定し、獲得ポイントを合計します。お客さん/スタッフは別々に集計。")

        with st.spinner("全ランキング項目のポイントを集計中..."):
            pt_result = compute_ranking_points_all(min_games=min_games)

        c1_pt, c2_pt = st.columns(2)
        for col_obj, cat_key, title, icon in [(c1_pt, "guest", "お客さん", "🧑‍🤝‍🧑"),
                                                (c2_pt, "staff", "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title} Top20")
                cat_data = pt_result.get(cat_key, [])
                if not cat_data:
                    st.info("データなし")
                    continue

                # 上位20位を expander で表示 (クリックで内訳展開)
                top20 = cat_data[:20]
                rank_medals = {1: "🥇", 2: "🥈", 3: "🥉"}
                for i, entry in enumerate(top20):
                    pos = i + 1
                    medal = rank_medals.get(pos, f"{pos}")
                    # expander のラベル: 順位 名前 合計pt
                    label = f"{medal}　{display_name(entry['name'])}　—　{entry['total_pt']}pt"
                    # 上位3位はデフォルトで展開
                    with st.expander(label, expanded=False):
                        render_rankpt_breakdown(entry["breakdown"])

        # 集計条件の補足説明
        with st.expander("ℹ️ 集計条件の詳細", expanded=False):
            st.markdown(f"""
            **各項目の集計条件**:

            | 項目 | ソート | 集計条件 |
            |---|---|---|
            | 📊 打数 | 多い順 | 1戦以上 |
            | 🥇 平均着順 | 良い順(小さい順) | **{min_games}戦以上** |
            | 👑 トップ率 | 高い順 | **{min_games}戦以上** |
            | 🛡 ラス回避率 | 高い順 | **{min_games}戦以上** |
            | 🔥 最長連勝 | 多い順 | 制限なし |
            | 🛡️ 最長連続ラス回避 | 多い順 | 制限なし |
            | ⭐ 5連勝以上回数 | 多い順 | 制限なし |
            | 🌟 ベスト100半荘 | 良い順(小さい順) | **100戦以上** |

            ※ レーティング・段位は専用タブがあるため、ランキングPTの集計には含めません。

            **その他**:
            - 11位以下は 0pt (ポイントなし)
            - **お客さん / スタッフ** は別カテゴリで集計 (混ざりません)
            - 規定打数はページ上部のスライダーで変更できます (現在: **{min_games}戦**)
            - 1項目で獲得できる最大は 10pt、8項目すべて1位なら理論値 **80pt**
            """)

    # --- t2: 通算収支 ---
    with t2:
        st.caption("収支管理で登録した月別収支ptの集計。プラスは獲得、マイナスは支払いです。"
                   "「1半荘あたり」は同じ期間の対局データから打数を集計して算出しています。")
        df_pp = load_player_profits()
        if df_pp.empty:
            st.info(f"収支データが登録されていません。スプレッドシートの `{SHEET_PLAYER_PROFIT}` シートに登録してください。")
        else:
            all_yms = sorted(df_pp["年月"].unique())
            pc1, pc2, pc3 = st.columns([1, 1, 1])
            with pc1:
                pp_from = st.selectbox("開始月", all_yms, index=0, key="rank_pp_from")
            with pc2:
                pp_to = st.selectbox("終了月", all_yms, index=len(all_yms) - 1, key="rank_pp_to")
            with pc3:
                pp_sort = st.selectbox(
                    "並び替え",
                    ["通算収支", "月平均", "1半荘あたり"],
                    key="rank_pp_sort")

            d_pp = df_pp[(df_pp["年月"] >= pp_from) & (df_pp["年月"] <= pp_to)]
            if d_pp.empty:
                st.warning("該当期間のデータがありません")
            else:
                agg_pp = d_pp.groupby("名前").agg(
                    通算収支=("収支pt", "sum"),
                    登録月数=("年月", "nunique"),
                    最高月=("収支pt", "max"),
                    最低月=("収支pt", "min"),
                ).reset_index()
                agg_pp["月平均"] = (agg_pp["通算収支"] / agg_pp["登録月数"]).round(0).astype(int)

                # --- 同じ期間の打数を対局データから集計して紐付け ---
                try:
                    _p_from = pd.Timestamp(pd.Period(pp_from, freq="M").start_time)
                    _p_to = pd.Timestamp(pd.Period(pp_to, freq="M").end_time)
                except Exception:
                    _p_from = _p_to = None

                games_map = {}
                if _p_from is not None and "日時Obj" in df.columns:
                    _dg = df[(df["日時Obj"] >= _p_from) & (df["日時Obj"] <= _p_to)]
                    for _row in _rows(_dg):
                        for _s in ["A", "B", "C"]:
                            _nm = str(_row.get(f"{_s}さん", "")).strip()
                            if not _nm:
                                continue
                            try:
                                _rk = int(float(_row.get(f"{_s}着順", 0)))
                            except Exception:
                                _rk = 0
                            if _rk in (1, 2, 3):
                                games_map[_nm] = games_map.get(_nm, 0) + 1

                agg_pp["打数"] = agg_pp["名前"].map(lambda n: games_map.get(n, 0)).astype(int)
                agg_pp["1半荘あたり"] = agg_pp.apply(
                    lambda r: (r["通算収支"] / r["打数"]) if r["打数"] > 0 else None, axis=1)
                # 表示名は括弧内を除去
                agg_pp["表示名"] = agg_pp["名前"].astype(str).str.replace(
                    r'[（\(].*?[）\)]', '', regex=True)

                # 「1半荘あたり」で並べる場合は打数0を除外
                d_show = agg_pp.copy()
                if pp_sort == "1半荘あたり":
                    d_show = d_show[d_show["1半荘あたり"].notna()]
                    min_g_pp = st.slider("規定打数 (この打数未満は非表示)", 1, 200, 20,
                                         key="rank_pp_mingames")
                    d_show = d_show[d_show["打数"] >= min_g_pp]

                if d_show.empty:
                    st.warning("表示できるデータがありません")
                else:
                    ranked = assign_competition_rank(d_show, pp_sort, ascending=False)
                    res = ranked.reset_index(drop=True)

                    disp = pd.DataFrame({
                        "順位": res["順位"],
                        "名前": res["表示名"],
                        "通算収支": res["通算収支"].map(lambda v: f"{int(v):+,}"),
                        "月平均": res["月平均"].map(lambda v: f"{int(v):+,}"),
                        "1半荘あたり": res["1半荘あたり"].map(
                            lambda v: f"{v:+,.1f}" if pd.notna(v) else "—"),
                        "打数": res["打数"].astype(int),
                        "月数": res["登録月数"].astype(int),
                        "最高月": res["最高月"].map(lambda v: f"{int(v):+,}"),
                        "最低月": res["最低月"].map(lambda v: f"{int(v):+,}"),
                    })
                    show_table(disp, key_cols=2,
                               split=[["通算収支", "月平均", "1半荘あたり"], ["打数", "月数", "最高月", "最低月"]])
                    st.caption(f"💡 **{pp_sort}** の大きい順に並べています。単位はすべて pt。")

                # 打数が取れなかった人の注意喚起
                no_games = agg_pp[agg_pp["打数"] == 0]
                if not no_games.empty:
                    st.caption(
                        f"⚠️ 収支は登録されているが、この期間の対局データが無い人が "
                        f"**{len(no_games)}人** います "
                        f"({'、'.join(no_games['表示名'].head(5).tolist())}"
                        f"{' ほか' if len(no_games) > 5 else ''})。"
                        "「1半荘あたり」での並び替え時は除外されます。")

                # 期間サマリ
                grand_pp = int(d_pp["収支pt"].sum())
                gcol = "var(--green)" if grand_pp > 0 else "var(--red)" if grand_pp < 0 else "var(--text-primary)"
                st.markdown(f"""
                <div style="margin-top:0.6rem;">
                    <span class="rankpt-pt">📅 期間 <strong>{pp_from} 〜 {pp_to}</strong></span>
                    <span class="rankpt-pt">👥 対象 <strong>{agg_pp['名前'].nunique()}</strong>人</span>
                    <span class="rankpt-pt">合計 <strong style="color:{gcol};">{grand_pp:+,}</strong> pt</span>
                </div>
                """, unsafe_allow_html=True)

    with t3:
        st.caption("勝つほど、そして強い人に勝つほど大きく上がります。1着 +30 / 2着 −10 / 3着 −17 が基本pt。レート差による補正は上限±5pt。")
        period_result_t1 = rating_period_selector("t1")
        rating_guest_t1, rating_staff_t1 = build_rating_stats_with_periods(period_result_t1)
        show_rating_ranking(rating_guest_t1, rating_staff_t1)
    with t4:
        st.caption("段位が高い順で表示。同段位内は段位ptの多い順です。")
        period_result_t2 = rating_period_selector("t2")
        rating_guest_t2, rating_staff_t2 = build_rating_stats_with_periods(period_result_t2)
        show_dan_ranking(rating_guest_t2, rating_staff_t2)
    with t5: show_ranking_split(stats_guest, stats_staff, "games", False, None, "games")
    with t6: show_ranking_split(stats_guest, stats_staff, "avg_rank", True, '{:.3f}'.format, "avg_rank")

    # --- t5: 平均着順(ルール別) - サブタブで A客/AS/B客/BS を切り替え ---
    with t7:
        st.caption("プレイヤーが打った時のルール(タイプ)別の平均着順。各タイプで規定打数以上のプレイヤーのみ表示。")
        sub_t1, sub_t2, sub_t3, sub_t4 = st.tabs(["🟦 A客", "🟪 AS", "🟨 B客", "🟩 BS"])

        def show_type_ranking(sub_tab, type_key, min_type_games=10):
            """タイプ別平均着順ランキング (規定打数はタイプ内での打数)"""
            with sub_tab:
                st.markdown(f"**「{type_key}」として打った時の平均着順ランキング** (このタイプで{min_type_games}戦以上)")
                col_avg = f"avg_rank_{type_key}"
                col_games = f"games_{type_key}"

                # 各グループでフィルタして表示
                c1_, c2_ = st.columns(2)
                for col_obj, df_r, title, icon in [(c1_, stats_guest, "お客さん", "🧑‍🤝‍🧑"),
                                                    (c2_, stats_staff, "スタッフ", "👔")]:
                    with col_obj:
                        st.markdown(f"#### {icon} {title} Top20")
                        if not df_r.empty and col_avg in df_r.columns:
                            df_filtered = df_r[df_r[col_games].fillna(0) >= min_type_games].copy()
                            if not df_filtered.empty:
                                ranked = assign_competition_rank(df_filtered, col_avg, ascending=True)
                                res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                                display_df = pd.DataFrame({
                                    "順位": res["順位"],
                                    "名前": res["name"],
                                    f"平均着順({type_key})": res[col_avg].map('{:.3f}'.format),
                                    f"{type_key}打数": res[col_games].astype(int),
                                })
                                show_table(display_df, hide_index=True, use_container_width=True)
                            else:
                                st.info(f"「{type_key}」で{min_type_games}戦以上のプレイヤーがいません")
                        else:
                            st.info("データなし")

        show_type_ranking(sub_t1, "A客")
        show_type_ranking(sub_t2, "AS")
        show_type_ranking(sub_t3, "B客")
        show_type_ranking(sub_t4, "BS")

    # --- t6: 席別平均着順 (A/B/C席のサブタブ) ---
    with t8:
        st.caption("プレイヤーがどの席に座ったかで平均着順を集計。各席で10戦以上のプレイヤーのみ表示。")
        sub_s_a, sub_s_b, sub_s_c = st.tabs(["🅰️ A席", "🅱️ B席", "🇨 C席"])

        def show_seat_ranking(sub_tab, seat_key, min_seat_games=10):
            """席別平均着順ランキング"""
            with sub_tab:
                st.markdown(f"**「{seat_key}席」に座った時の平均着順ランキング** (この席で{min_seat_games}戦以上)")
                col_avg = f"avg_rank_seat_{seat_key}"
                col_games = f"games_seat_{seat_key}"

                c1_, c2_ = st.columns(2)
                for col_obj, df_r, title, icon in [(c1_, stats_guest, "お客さん", "🧑‍🤝‍🧑"),
                                                    (c2_, stats_staff, "スタッフ", "👔")]:
                    with col_obj:
                        st.markdown(f"#### {icon} {title} Top20")
                        if not df_r.empty and col_avg in df_r.columns:
                            df_filtered = df_r[df_r[col_games].fillna(0) >= min_seat_games].copy()
                            if not df_filtered.empty:
                                ranked = assign_competition_rank(df_filtered, col_avg, ascending=True)
                                res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                                display_df = pd.DataFrame({
                                    "順位": res["順位"],
                                    "名前": res["name"],
                                    f"平均着順({seat_key}席)": res[col_avg].map('{:.3f}'.format),
                                    f"{seat_key}席打数": res[col_games].astype(int),
                                })
                                show_table(display_df, hide_index=True, use_container_width=True)
                            else:
                                st.info(f"「{seat_key}席」で{min_seat_games}戦以上のプレイヤーがいません")
                        else:
                            st.info("データなし")

        show_seat_ranking(sub_s_a, "A")
        show_seat_ranking(sub_s_b, "B")
        show_seat_ranking(sub_s_c, "C")

    with t9: show_ranking_split(stats_guest, stats_staff, "top_rate", False, '{:.3f}%'.format, "top_rate")
    with t10: show_ranking_split(stats_guest, stats_staff, "second_rate", False, '{:.3f}%'.format, "second_rate")
    with t11: show_ranking_split(stats_guest, stats_staff, "last_avoid_rate", False, '{:.3f}%'.format, "last_avoid_rate")
    with t12:
        st.caption("時系列で1着を連続で取った歴代最長回数。")
        show_ranking_split(stats_guest, stats_staff, "max_win_streak", False, '{:.0f}'.format, "max_win_streak", exclude_zero=True)
    with t13:
        st.caption("時系列で3着(ラス)を連続で取った歴代最長回数。少ないほど良い指標ですが、多いと目立ちます。")
        show_ranking_split(stats_guest, stats_staff, "max_last_streak", False, '{:.0f}'.format, "max_last_streak", exclude_zero=True)
    with t14:
        st.caption("時系列で2着を連続で取った歴代最長回数。")
        show_ranking_split(stats_guest, stats_staff, "max_second_streak", False, '{:.0f}'.format, "max_second_streak", exclude_zero=True)
    with t15:
        st.caption("1着または2着を連続で取った歴代最長回数(=ラスを回避し続けた連続回数)。安定感の指標。")
        show_ranking_split(stats_guest, stats_staff, "max_last_avoid_streak", False, '{:.0f}'.format, "max_last_avoid_streak", exclude_zero=True)
    with t16:
        st.caption("2着または3着を連続で取った歴代最長回数(=1着を取れなかった連続回数)。多いほど「トップ運が無い期間」があったことを表す。")
        show_ranking_split(stats_guest, stats_staff, "max_no_top_streak", False, '{:.0f}'.format, "max_no_top_streak", exclude_zero=True)
    with t17:
        st.caption("3連勝以上を達成した回数(1つの連勝ストリークにつき1回カウント)。4連勝・5連勝も1回としてカウント。")
        show_ranking_split(stats_guest, stats_staff, "three_win_count", False, '{:.0f}'.format, "three_win_count", exclude_zero=True)
    with t18:
        st.caption("4連勝以上を達成した回数(1つの連勝ストリークにつき1回カウント)。5連勝も1回カウント。")
        show_ranking_split(stats_guest, stats_staff, "four_win_count", False, '{:.0f}'.format, "four_win_count", exclude_zero=True)
    with t19:
        st.caption("5連勝以上を達成した回数(1つの連勝ストリークにつき1回カウント)。")
        show_ranking_split(stats_guest, stats_staff, "five_win_count", False, '{:.0f}'.format, "five_win_count", exclude_zero=True)

    # --- 「Xの次にX」系ランキングの共通表示関数 ---
    def show_streak_prob_ranking(rate_col, samples_col, label, empty_label, min_samples=10):
        """
        「Xの次にX」の連続確率ランキング (連勝確率/連続2着率/連続ラス率で共通)
        rate_col: 確率列名 (例: top_after_top_rate)
        samples_col: サンプル数列名 (例: top_after_top_samples)
        label: 表示ラベル (例: "連勝確率")
        empty_label: 該当なし時のメッセージ (例: "トップ数")
        """
        c1_, c2_ = st.columns(2)
        for col_obj, df_r, title, icon in [(c1_, stats_guest, "お客さん", "🧑‍🤝‍🧑"),
                                            (c2_, stats_staff, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title} Top20")
                if not df_r.empty and rate_col in df_r.columns:
                    df_filtered = df_r[
                        df_r[rate_col].notna() &
                        (df_r[samples_col].fillna(0) >= min_samples)
                    ].copy()
                    if not df_filtered.empty:
                        ranked = assign_competition_rank(df_filtered, rate_col, ascending=False)
                        res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                        display_dict = {
                            "順位": res["順位"],
                            "名前": res["name"],
                            label: res[rate_col].map('{:.2f}%'.format),
                            "分子/分母": res.apply(
                                lambda r: f"{int(r[rate_col]/100 * r[samples_col] + 0.5)}/{int(r[samples_col])}",
                                axis=1
                            ),
                        }
                        # 分母が打数そのものの場合は「打数」列が重複するので出さない
                        if samples_col != "five_win_samples":
                            display_dict["打数"] = res["games"].astype(int)
                        display_df = pd.DataFrame(display_dict)
                        show_table(display_df, hide_index=True, use_container_width=True)
                    else:
                        st.info(f"{empty_label}が{min_samples}以上のプレイヤーがいません")
                else:
                    st.info("データなし")

    # --- t18: 5連勝以上確率 ---
    with t20:
        st.caption("**5連勝以上を達成した回数 ÷ 打数**(50戦以上のプレイヤーのみ表示)。打数あたりどれだけ大型連勝を決めたかの指標。")
        show_streak_prob_ranking(
            "five_win_rate", "five_win_samples",
            "5連勝以上確率", "打数", min_samples=50
        )

    # --- t19: 連勝確率 ---
    with t21:
        st.caption("トップを取った直後の半荘で再度トップを取った確率(サンプル数10以上のプレイヤーのみ表示)。")
        show_streak_prob_ranking(
            "top_after_top_rate", "top_after_top_samples",
            "連勝確率", "トップ数"
        )

    # --- t17: 連続2着率 ---
    with t22:
        st.caption("2着を取った直後の半荘で再度2着を取った確率(サンプル数10以上のプレイヤーのみ表示)。")
        show_streak_prob_ranking(
            "second_after_second_rate", "second_after_second_samples",
            "連続2着率", "2着数"
        )

    # --- t18: 連続ラス率 ---
    with t23:
        st.caption("ラス(3着)を取った直後の半荘で再度ラスを取った確率(サンプル数10以上のプレイヤーのみ表示)。多いと「連ラス」しがちなプレイヤー。")
        show_streak_prob_ranking(
            "last_after_last_rate", "last_after_last_samples",
            "連続ラス率", "ラス数"
        )

    # --- ベスト100半荘表示関数 ---
    def show_best100_ranking(df_g, df_s):
        """連続100半荘の最高成績を表示 (期間明記付き)"""
        c1_, c2_ = st.columns(2)
        for col_obj, df_r, title, icon in [(c1_, df_g, "お客さん", "🧑‍🤝‍🧑"), (c2_, df_s, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title} Top20")
                # 100半荘に達していない (best100_avgがNaN) は除外
                df_valid = df_r[df_r["best100_avg"].notna()].copy() if not df_r.empty else pd.DataFrame()
                if df_valid.empty:
                    st.info("100半荘以上打っているプレイヤーがいません")
                    continue
                # 平均着順が小さい順 (=良い順)、同率は同順位
                ranked = assign_competition_rank(df_valid, "best100_avg", ascending=True)
                res = ranked[ranked["順位"] <= 20].reset_index(drop=True)

                # HTMLテーブル (期間・成績を分かりやすく)
                html = '<table class="stats-table" style="width:100%;">'
                html += """<thead><tr>
                    <th style="width:50px;">順位</th>
                    <th style="text-align:left;">名前</th>
                    <th style="width:75px;">平均着順</th>
                    <th style="width:75px;">1着数</th>
                    <th style="width:75px;">トップ率</th>
                    <th style="text-align:left;">期間 (対局番号 / 日時)</th>
                </tr></thead><tbody>"""
                for r in _rows(res):
                    rank_num = int(r["順位"])
                    if rank_num == 1: rank_disp = "🥇 1"
                    elif rank_num == 2: rank_disp = "🥈 2"
                    elif rank_num == 3: rank_disp = "🥉 3"
                    else: rank_disp = str(rank_num)

                    avg_color = "var(--accent)" if rank_num <= 3 else "var(--text-primary)"
                    first_cnt = int(r["best100_first"])
                    second_cnt = int(r["best100_second"])
                    third_cnt = int(r["best100_third"])
                    top_rate = r["best100_top_rate"]

                    # 期間表示
                    try:
                        start_str = pd.to_datetime(r["best100_start_dt"]).strftime("%Y/%m/%d")
                    except:
                        start_str = "?"
                    try:
                        end_str = pd.to_datetime(r["best100_end_dt"]).strftime("%Y/%m/%d")
                    except:
                        end_str = "?"
                    start_idx = int(r["best100_start_idx"])
                    end_idx = int(r["best100_end_idx"])
                    total_games = int(r["games"])
                    period_html = f'''
                        <div style="font-size:0.85rem;line-height:1.35;">
                            <div style="color:var(--text-primary);font-weight:600;">
                                📅 {start_str} 〜 {end_str}
                            </div>
                            <div style="color:var(--text-muted);font-size:0.75rem;">
                                第{start_idx}戦目 〜 第{end_idx}戦目 / 全{total_games}戦中
                            </div>
                        </div>
                    '''
                    html += f'''<tr>
                        <td style="text-align:center;font-weight:800;">{rank_disp}</td>
                        <td style="text-align:left;font-weight:600;">{r["name"]}</td>
                        <td style="text-align:center;color:{avg_color};font-weight:900;
                                   font-family:'Zen Kaku Gothic New';">{r["best100_avg"]:.3f}</td>
                        <td style="text-align:center;">{first_cnt}
                            <span style="color:var(--text-muted);font-size:0.7rem;"> / 2着{second_cnt} / 3着{third_cnt}</span>
                        </td>
                        <td style="text-align:center;color:var(--green);font-weight:700;">{top_rate:.1f}%</td>
                        <td style="text-align:left;">{period_html}</td>
                    </tr>'''
                html += '</tbody></table>'
                st.markdown(_html(html), unsafe_allow_html=True)

    with t24:
        st.caption("各プレイヤーが**連続100半荘**でもっとも良い平均着順を出した期間を抽出。100半荘未満のプレイヤーは非表示です。")
        show_best100_ranking(stats_guest, stats_staff)

    df_mem = load_member_data()
    df_mem["type"] = df_mem["名前"].apply(lambda x: "staff" if str(x).lower().endswith("s") else "guest")
    df_mem["名前"] = df_mem["名前"].astype(str).str.replace(r'[(\(].*?[)\)]', '', regex=True)
    mem_g = df_mem[df_mem["type"] == "guest"]
    mem_s = df_mem[df_mem["type"] == "staff"]

    def show_mem_ranking(df_g, df_s, col):
        c1, c2 = st.columns(2)
        for col_obj, df_r, title, icon in [(c1, df_g, "お客さん", "🧑‍🤝‍🧑"), (c2, df_s, "スタッフ", "👔")]:
            with col_obj:
                st.markdown(f"#### {icon} {title} Top20")
                if not df_r.empty:
                    # 0より大きいものだけ残してから同率順位付け
                    df_valid = df_r[df_r[col] > 0].copy()
                    if not df_valid.empty:
                        ranked = assign_competition_rank(df_valid, col, ascending=False)
                        res = ranked[ranked["順位"] <= 20].reset_index(drop=True)
                        cols = ["順位", "名前", col]
                        if col == "最大飜数":
                            for extra in ["最大飜数詳細", "最大飜数記録日"]:
                                if extra in res.columns: cols.append(extra)
                        show_table(res[cols], hide_index=True, use_container_width=True)
                    else: st.info("データなし")
                else: st.info("データなし")

    with t25: show_mem_ranking(mem_g, mem_s, "最大飜数")
    with t26: show_mem_ranking(mem_g, mem_s, "役満回数")

    # 段位システム詳細を折りたたみで表示
    with st.expander("📖 レーティング・段位システムの詳細", expanded=False):
        st.markdown("""
        #### 📐 レーティング計算式
        - **1着**: +15 pt / **2着**: −4 pt / **3着**: −9 pt (基本)
        - **卓平均補正**: `(他プレイヤー平均レート − 自レート) ÷ 40`
          - 強い相手に勝つと大幅アップ、弱い相手に負けると大幅ダウン
          - 3人麻雀では自分を除いた2人の平均を使うので、真のゼロサム性が保たれます
        - **調整係数**: 対局数400戦までは徐々に0.2に近づく (安定期は0.2固定)
        - 初期レート **R1500** から始まります

        #### 🏅 段位表
        """)
        st.caption(f"着順ポイント: 1着 **+{DAN_POINTS_1}** / 2着 **{DAN_POINTS_2:+d}** / 3着 **{DAN_POINTS_3:+d}** (全段位共通)")
        dan_table_html = '<table class="stats-table" style="width:100%;">'
        dan_table_html += """<thead><tr>
            <th>段位</th><th style="text-align:center;">到達pt (累積)</th>
        </tr></thead><tbody>"""
        for i, dan in enumerate(DAN_TABLE):
            dname, threshold, col = dan
            badge = render_dan_badge(dname, col, size="small")
            th_display = f"{threshold:+d}" if threshold > -9999 else "初期"
            dan_table_html += f'''<tr>
                <td>{badge}</td>
                <td style="text-align:center;color:{col};font-weight:700;">{th_display} pt</td>
            </tr>'''
        dan_table_html += '</tbody></table>'
        st.markdown(_html(dan_table_html), unsafe_allow_html=True)

    # 手動再計算ボタン
    with st.expander("⚙️ レーティング再計算 (管理用)", expanded=False):
        st.caption("何らかの理由でレーティングがズレた場合、全対局データから再計算できます。通常は「まとめて保存」時に自動再計算されます。")
        if st.button("🔄 レーティングを再計算する", key="btn_recompute_rating_ranking"):
            with st.spinner("再計算中..."):
                try:
                    recompute_and_save_ratings()
                    load_ratings_effective.clear()
                    st.success("✅ レーティングを再計算しました")
                    time.sleep(1)
                    st.rerun()
                except Exception as e:
                    st.error(f"再計算に失敗: {e}")

# ==========================================
# 7. メインルーティング
# ==========================================
if "page" not in st.session_state:
    st.session_state["page"] = "home"

SKELETON_HTML = """
<div class="skel" role="status" aria-label="読み込み中">
  <div class="skel-note">スプレッドシートを読み込んでいます…</div>
  <div class="skel-bar title"></div>
  <div class="skel-bar card"></div>
  <div class="skel-bar"></div><div class="skel-bar short"></div>
  <div class="skel-bar card"></div>
  <div class="skel-bar"></div><div class="skel-bar short"></div>
</div>
"""


def _read_is_cold():
    """これからシートを読みに行く (60秒の置き場が空か古い) なら True。そのときだけスケルトンを出す"""
    try:
        store = _read_store()
        return (not store["disabled"]) and (store["data"] is None or time.time() - store["time"] > _READ_TTL)
    except Exception:
        return False


PAGES = {
    "home": page_home, "personal": page_personal, "history": page_history,
    "versus2": page_versus2, "versus3": page_versus3, "edit": page_edit,
    "ranking": page_ranking, "monthly": page_monthly, "sheets": page_sheets,
    "profitpt": page_profit_pt,
}
page = st.session_state["page"]
if page not in PAGES:
    page = "home"

# 読み込み中のスケルトン: 通信が必要なときだけ、灰色の仮の枠を出して先に読み込む (読み終わったら消す)
_skel = st.empty()
if _read_is_cold():
    _skel.markdown(_html(SKELETON_HTML), unsafe_allow_html=True)
    try:
        _get_batch()
    except Exception:
        pass   # 読み込みの失敗は、各ページの読み込みで今までどおり扱う
    _skel.empty()

# ページごとに別の箱に入れる (ページが変わると箱が作り直され、CSS のフェードが効く)
with st.container(key=f"pg_{page}"):
    PAGES[page]()
