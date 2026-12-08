# メインアプリ `main.py` の詳細メモ

`main.py` を触る前に読む。両アプリ共通のルールは `CLAUDE.md` にある。

ファイルは番号付きのセクションに分かれている：CSS → データ管理関数 → レーティング/段位 → 共通 UI → 各 `page_*()` → メインルーティング。

## データの読み書き
- 保存は追記ではない（メインアプリ）。`conn.update()` でシート全体を DataFrame ごと上書きする。
- 読み込みは2種類ある。表示用の `fetch_data_cached` と、保存直前に使う `fetch_data_fresh`（`st.connection`、失敗時は最大3回リトライ）。
  - メインアプリの表示用読み込みも gspread を直接使う。`_BATCH_SHEETS`（score / members / pending_buffer / player_profits / daily_profits）を `_batch_fetch()` で「シート一覧1回＋`values_batch_get` 1回」で読み、`_read_store()`（`st.cache_resource`、全セッション共通）に60秒置く。`process_score_df()` の結果も同じ読み込み結果に対しては使い回す（`_load_score_processed_fast()`）。
  - 値の変換（`_values_to_df()`）は `st.connection` が内部で使う `gspread_dataframe.get_as_dataframe` と同じにしてある。**シートのグリッドの行数・列数まで空欄で埋めるところも含めて同じにすること**（空行があると数値列が float になるなど、型が変わる）。
  - サービスアカウント以外の設定・通信エラーのときは、従来の `conn.read`（`_fetch_single_cached`）に自動で戻る。
  - キャッシュを捨てるのは今までどおり `fetch_data_cached.clear()`（`_fetch_pending_cached.clear()` / `_fetch_player_profit.clear()` も同じ処理）。書き込み処理は必ず「キャッシュをクリア → `load_score_data_fresh()` で最新を取得 → 変更を加える → `save_score_data()`」の順で行う。複数端末から同時に入力されても上書きで消えないようにするためなので、この流れは崩さないこと。

## 集計・レーティング・段位

### ランキング集計の決まりごと
- 同率スコアは**同率順位**にする。`assign_competition_rank(df, sort_col, ascending)` を使う（1224式）。
- 「5連勝以上回数」のような**カウント系はスコア0の人を対象外**にする。
- **連続記録（最長連勝・最長連続ラス回避など）は単日のみ**。日付をまたいだ連続はカウントしない。
  - 連続記録は**プレイヤーごと**に「日時 → GameNo」の順で並べて数え、**論理日付が変わったらリセット**する。卓をまたいで交互に入力されても、ほかの卓の局は間に入らない（2026-11 にテストデータで確認済み: 3卓同時・途中で卓を移動・0時またぎ・9時またぎ・後から日時指定で入力）。個人ページ（`page_personal` の `_max_streak` / `_current_streak` / `_after_rate`）も同じルール。
- ランキングPT: 各項目で 1位10pt / 2位7pt / 3位5pt / 4位3pt / 5位2pt / 6〜10位1pt。集計対象は8項目（打数・平均着順・トップ率・ラス回避率・最長連勝・最長連続ラス回避・5連勝以上回数・ベスト100半荘。`compute_ranking_points_all()` の `build_ranking_defs()`）。「レーティング」「段位」は含めない。項目を増減したら、ランキング画面と月間ランキングPT画面の説明（項目の一覧・項目数・理論値80pt）も直すこと。

### レーティングと段位
- レーティングは `RATING_INIT = 1500` スタート。基本ポイントは 1着 `+30` / 2着 `-10` / 3着 `-17`。
- 調整係数は `_rating_adjust_factor(games)`。350戦以降は一律 `0.3`。
- 相手レートとの差による補正は `(opp_avg - cur) / 40.0` で、`RATING_CORRECTION_CAP = 5.0` で±5ptに丸める。**この丸め処理はコード中2か所にあるので、片方だけ直さないこと。**
- 段位は**累積pt方式**（リセット無し）。`DAN_TABLE` の閾値と `DAN_POINTS_1/2/3`（+30 / -3 / -15）で決まる。
- 調整の目安: **2000戦で平均着順1.95を切る人が八段以上になること**。定数を触ったらこの基準で確認する。

### ページ遷移
- Streamlit の multipage 機能は使っていない。`st.session_state["page"]` に文字列を入れて `st.rerun()` し、ファイル末尾の if/elif で `page_*()` を呼び分ける。
- ページを追加するときは `NAV_ITEMS`、末尾のルーティング、そしてそのページの先頭で呼ぶ `render_top_nav("<key>")` の3か所を揃える。
- 現在のページ: `home` / `personal` / `history` / `versus2` / `versus3` / `edit` / `ranking` / `monthly` / `sheets` / `profitpt`。
- `edit`（データ修正・削除 `page_edit`）は、**着順表ページ（`sheets`）の各卓の下の「この回を修正」**から開く（`_open_edit_page()` が `editing_game_id` / `edit_return_page` / `page="edit"` をセット）。更新・削除・キャンセルのあとは `edit_return_page` のページに戻る。修正・削除は仮保存（`pending_buffer`）に入り、「まとめて保存」でシートに反映される。**修正・削除には理由が必須**（2026-12-05〜。「修正・削除の理由」欄。空だとエラーを出して仮保存しない）。理由は仮保存の `detail` / `info` の最後に「理由: …」として入り、まとめて保存のときに `logs` の「詳細」に残る。まとめて保存で削除するときは、消す行を丸ごと `deleted_scores` に写してから上書き保存する（`save_deleted_copies()`、gspread で追記。2026-12-08〜。**写せなかったら保存を中止し、仮保存は残す**）。戻すのは入力アプリの「消した回を元に戻す」（メインアプリには戻す画面は無い）。
- 着順表ページ（過去の着順表）の日付の一覧は「今日」（`get_today_logical_date()`）より前の日だけで、昨日から並ぶ（2026-12-05〜。入力アプリと同じ。1日締めをすると締めた日が一覧のいちばん上に入る）。対局数などのバッジの下に「だれが何回打ったか（N人）」をたたみ式で出す（2026-12-06〜。`day_players_html()`。打数・1着・2着・3着・平均着順。入力アプリと同じもの）。選んだ日付は `sheets_date_value` に控えてあり、編集ページから戻っても同じ日付を表示する（一覧に無くなっていたら昨日）。
- 着順表（`render_score_sheet()`）の「回」の欄は、その日・その卓の 1, 2, 3…（セット→日時→GameNo の順に数える。内部用の GameNo は出さない。「この回を修正」の選択肢も「N回目」）で、番号の下にその回を記録した時刻（HH:MM）を出す（`_time_html()`、CSS は `.no-time`。入力アプリと同じ。2026-12-03〜）。
- 一時保存などの結果メッセージ（`success_msg`）は `render_pending_bar()` の先頭で表示する。
- `st.form` の中の部品には `on_change` を付けられない（送信ボタンだけ可）。付けると `StreamlitInvalidFormCallbackError` で画面ごと開かなくなる。編集ページの席入力（`player_input_row_dynamic`）は `type_map=None` で呼んでいるのはこのため。
- ページをまたいで値を渡すときも session_state を使う（`personal_player` / `jump_to_player` / `editing_game_id` / `success_msg` など）。

### 名前を選ぶ
- **閲覧ページの名前はボトムシートで選ぶ**（`name_picker()`。個人成績・2人/3人対戦・データ参照の詳細検索・収支の一覧）。画面の部品は入力アプリと共通の `name_sheet.py`。編集ページ（`page_edit`）だけは `st.form` の中なので、今までどおりプルダウン（表示はかっこの中を除いた名前。`format_func`）。名前の表示は CLAUDE.md の「画面に出す名前」の決まりに従う（ランキングなどの表は `_table_html()` が名前の列を自動で直す。対戦データ・個人成績の見出しや文は `display_name()` を通している）。
  - 選んだ名前は普通の session_state（`personal_player` / `vs2_p1` / `hist_pick_player` / `pp_f_name` など）に入り、未選択は `None`。**ウィジェットのキーではない**ので、ページを移っても消えない。
  - 対戦ページは `name_pickers()`。ほかの欄で選んだ人は一覧に出さない。
  - 並び（今日 → 直近1ヶ月 → 最近打っていない人）とタイプは `_name_sheet_info(today)`。今日の日付で結果が変わるので、`today` は必ず引数で渡す（`@_memo_by_data` のキーに入れるため）。
  - 押すとすぐ反映される部品なので `st.form` に入れない。詳細検索は `st.container` + 普通のボタンで、「絞り込み」を押したときだけ検索する。
  - AppTest（Streamlit の自動テスト）は `st.components.v2` に対応しておらず「bad argument type」になる。部品を差し替えるか、ブラウザで確認する。

### 計算の速さ
- **重い集計は `@_memo_by_data` で結果を使い回している**（`get_all_member_names` / `load_ratings_effective` / `get_player_rating_history` / `get_player_top5_rankings` / `compute_ranking_points_all` / `compute_period_basic_stats`）。キーは「引数＋元データ（成績・メンバー・仮保存）の指紋（`_data_key()`）」なので、データが1件でも変われば計算し直しになる。全セッション共通で、返り値は複製して返す。
  - 付けてよいのは「成績・メンバー・仮保存だけから結果が決まり、画面に何も描かない」関数だけ。今日の日付・`session_state`・他のシートを見る関数や、`st.*` で描画する関数に付けると、古い結果が出たり表示が消えたりする。
  - 消すときは `<関数>.clear()`（全部の使い回しが消える）。
- **画面の切り替えと読み込み中の表示**（2026-12-03〜）: ページは `PAGES` の表から呼び、`st.container(key=f"pg_{page}")` で包む。ページが変わると箱が作り直され、CSS の `pine-fade`（透明度だけ。`transform` は fixed の部品がずれるので使わない）でふわっと出る。タブ（`[data-baseweb="tab-panel"]`）も同じ。
  - 読み込み中のスケルトン: ページを描く前に `_read_is_cold()`（60秒の置き場 `_read_store()` が空か古い）なら、`SKELETON_HTML`（灰色の仮の枠）を出してから `_get_batch()` で先に読み、読み終わったら消す。すぐ読み終わるときにチラつかないよう、CSS で0.3秒たってから出す。
  - ランキングページ（`.st-key-pg_ranking`）の表は、行を上から少しずつずらして出す（CSS `pine-rise`。11行目以降は同時）。エラー（`st.error`）は出た瞬間に左右に小さく揺れる（`pine-shake`。入力アプリにも同じものがある）。
- **一覧の表は `st.dataframe` ではなく `show_table()` を使う**（2026-12-02〜）。スマホの幅（約375px）で横にはみ出さないよう、小さめの文字・詰めた余白の HTML の表（`.fit-wrap` / `.fit-table`）にしている。
  - 列が多い表は `split=[[...], [...]]` で複数の表に分ける（先頭 `key_cols` 列＝席・年月、順位と名前などを毎回付ける）。`height` を渡すと縦スクロール（見出し固定）。
  - 「123 (45.6%)」の形の値は、数字の下に小さく割合を出して幅を詰める。数字の列は右寄せ、文字の列は左寄せ。
  - 対戦ページの試合一覧は `_versus_game_list()` で「日時・卓・各席（着順の印＋名前）・備考」にまとめている。
  - 自前の HTML の表（`.stats-table` など）も、スマホで6列を超えるならそれを段に分ける。収支ランキングの表（`.profit-rank`）だけは列が多いので、わざと横スクロールにしている。
- **行のループは `df.iterrows()` ではなく `_rows(df)` を使う**（行は dict。`row["列名"]` / `row.get()` で読む）。iterrows は数千行で遅い。数値列だけの表では iterrows と同じ結果にするため自動で iterrows に戻る。
- 「1行=1対局」を「1行=1人の1対局」（name / rank / date / dt / game_no / player_type / seat）に展開するのは `_build_score_records(df)`。ランキング系の集計はこれを使う。

### UI の注意点
- カード類は `st.markdown(..., unsafe_allow_html=True)` で HTML を直接組み立てている。
- **HTML を `st.markdown` に渡すときは必ず `_html()` を通すこと。** 行頭に4つ以上の空白が入った HTML は Markdown にコードブロックと解釈され、タグがそのまま画面に出る。`_html()` は改行とインデントを除去する。過去に役満回数タブでこのバグが出ている。
- グラフは Altair。背景・目盛りの色は `configure_view(fill="#f1edec")` / `configure_axis(gridColor="#e2dbd6", labelColor="#5a504a")` に合わせる（暗い色を戻さないこと）。
- **ホーム（2026-12-03〜）**: 卓の緑の帯（`.home-band`、ロゴと名前）の下に、「自分の成績」（個人成績だけを大きな牌のキーで。1・3・2の牌は CSS の SVG）、「みんなの順位」「お店の記録」の一覧（1枚の白い枠に行を並べる）。以前の8枚のカード（`st-key-menu-*` の CSS）は使っていない。ページの見出し（`st.title`）には絵文字を付けない。個人成績のレーティング変動では、着順を牌（`rank_tile()`）で出し、直近の着順を牌で横に並べる。
- 配色の上書きは `hide_style` の末尾「デザイン統一 (2026-11-20)」にまとめてある（ボタン・タブ・入力欄・プルダウン・お知らせ枠・`st.metric` など）。ボタンの CSS は `.stButton button`（子孫）で書く。`st.form_submit_button` は `.stButton` ではなく `[data-testid="stFormSubmitButton"]` なので別に指定している。
- **`st.markdown('<div class="...">')` で Streamlit の部品を囲むことはできない**（div はその場で閉じられ、部品は外に出る。空の要素ができて余白だけ増える）。部品に CSS を当てたいときは `st.container(key="...")` で囲み、Streamlit が付ける `st-key-<key>` クラスを目印にする（上部ナビ `st-key-topnav`、ホームの個人成績 `st-key-hm_main`・ほかの一覧 `st-key-hm_list_<番号>`）。
- Streamlit 1.5x では `.main .block-container` が効かない。ページ全体の余白は `[data-testid="stMainBlockContainer"]` に当てる。
- スマホ (幅640px以下) 向けの調整は CSS 末尾の「UI改善 (2026-11)」にまとめてある: 上部ナビは横1列で横スクロール、`st.metric` を並べた列は2列、`.stats-table` は文字単位で折り返さず横スクロール。タッチ端末で押した後もボタンが光ったままになる (hover が残る) のは `@media (hover: none)` で消している。
- 収支管理ページ（`profitpt` / `page_profit_pt`）は閲覧だけ（2026-11-22 に入力フォームを削除。`player_profits` シートに直接書き込む）。収支ランキングの「1半荘平均」「月あたり最高/最低1半荘平均」は `compute_profit_per_game_stats()` が、月ごとの収支を同じ月（論理日付の月）の打数で割って出す。「平均着順」「トップ率」「ラス回避率」も、打数と同じく**収支が登録されている月の対局だけ**で計算する（`_monthly_ranks_by_name()`）。
- 個人成績ページの「収支」欄も同じ `compute_profit_per_game_stats()` の値を出す（1半荘平均・打数・月あたり最高/最低1半荘平均・平均着順・トップ率・ラス回避率と、1半荘平均の店内順位）。店内順位は `PROFIT_RANK_MIN_GAMES`（20打。収支ランキングの規定打数の初期値と同じ）以上の人の中で数える。月ごとの打数・着順の付け合わせは `_profit_months_with_games()` に1本化。
  - 表は HTML（`.profit-rank`）。横スクロールで、名前の列を左に固定している。各項目の1位（表に出ている人の中。同じ値なら全員）を金色（`td.best`、文字 `#8a6100`・背景 `#fff4cf`）と👑で示す。平均着順だけは小さいほど良い。打数・月数には付けない。`PROFIT_MIN_GAMES_COLS` の項目は、規定打数（期間）に届いた人から選ぶ。
- 論理日付は `process_score_df()` が `compute_logical_dates()` で決める（1日締めの前なら 9:00〜12:00 の対局は前の日。1日締めの後は9時前でも次の日。CLAUDE.md の「日付と時間帯」）。1日締めの記録は `load_close_times()` が `day_closings` から読む（書き込みはしない）。ホームの「今日」と名前の一覧の「今日」は `get_today_logical_date()`。
- **セットは画面に出さない**（2026-12-05〜。入力アプリにセットの入力欄が無くなったため）。データ参照の詳細検索の集計表（`render_paper_sheet()`）は卓ごとに1つの表（見出しは「1卓」）。編集ページの見出しにもセットは出さない。`SetNo` の列自体は残っていて、並び順（セット→日時→GameNo）には今までどおり使う。
- 個人成績ページの「上位5位以内の項目」は、全プレイヤーの成績の表を `_top5_all_stats()`（`@_memo_by_data`）で1回だけ作って使い回す（2026-12-05〜。以前は名前を選ぶたびに全員分を計算し直していた）。`_monthly_ranks_by_name()` も同じく使い回す。
