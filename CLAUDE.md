# CLAUDE.md

麻雀店「ぱいんりばー」の三人麻雀の成績管理（Streamlit）。データはすべて Google スプレッドシートに保存する。自動テスト・lint は無い。

## はじめに読むもの

**2本の独立したアプリが、同じスプレッドシートを共有している。コードを触る前に、そのアプリの詳細メモを必ず読むこと**（両方に関わる変更なら両方）。

| ファイル | 役割 | 使う人 | 詳細メモ |
|---|---|---|---|
| `main.py` | 閲覧・分析・修正。新しい成績の入力機能は無い | お客さん・スタッフ | `docs/main-app.md` |
| `ranking_view.py` | 成績入力・着順表・集金・締め・新規登録 | 入力担当スタッフ | `docs/input-app.md` |

- 細かい仕様や注意点を書き足すときは詳細メモへ。このファイルには、両アプリに共通する大事なルールだけを書く。仕様が変わったら古い説明は書き換える。

## 実行と公開

```bash
pip install -r requirements.txt
streamlit run main.py           # メインアプリ
streamlit run ranking_view.py   # 入力アプリ
```

Google スプレッドシートへの接続設定は `.streamlit/secrets.toml` の `[connections.gsheets]` に書く（`st.connection("gsheets", type=GSheetsConnection)` が参照する）。リポジトリには入っていないので、無いと読み込みに失敗する。
- `secrets.toml` と、お客さんの名前が入った CSV は絶対にコミットしない（`.gitignore` で除外済み）。
- `origin` は公開リポジトリ `f09c0528tgs/mahjong-score-app`（`main`）。push すると公開中のアプリにすぐ反映される可能性があるので、**push の前に必ずユーザーに確認する**。

## 片方を直したら、もう片方も確認するもの

`EXPECTED_COLS` / 論理日付 / `parse_datetime_mixed()` / `_normalize_play_type()` / `GAME_FEE_TABLE` / `NOTE_DISCOUNTS`・`_normalize_note`・`note_tags`・`note_discount` / 着順表の `PAPER_CHUNK`・`_split_chunks()`・`_paper_html()`・`_time_html()`（回の番号の下の時刻）と並び順・名前行の出し方

名前を選ぶボトムシートの画面の部品は `name_sheet.py` に1つだけあり、両アプリが読み込む（直すと両方の画面が変わる）。それを使う `name_picker()` と、`_guess_type_from_name()`・タイプと並び順の決め方は両アプリにある。

これ以外にも同じロジックが無いか、必ず両方のファイルを検索する。

## 共有データ（ワークシート）

| 定数 | シート | 中身 |
|---|---|---|
| `SHEET_SCORE` | `score` | 1行が1対局。列は `EXPECTED_COLS`（GameNo, TableNo, SetNo, 日時, 備考, A/B/C の さん・タイプ・着順） |
| `SHEET_MEMBER` | `members` | 名前, 登録日, タイプ, 最大飜数, 最大飜数詳細, 最大飜数記録日, 役満回数 |
| `SHEET_LOG` | `logs` | 日時, 操作（新規登録/修正/削除）, GameNo, 詳細 |
| `SHEET_PROFIT` | `daily_profits` | Date, TimeSlot（Day/Night）, MixDiff, RealProfit |
| `SHEET_PENDING` | `pending_buffer` | 仮保存（まとめて保存前）の対局データ |
| `SHEET_RATING` | `ratings` | 名前, レート, 対局数, 段位Index, 段位pt |
| `SHEET_PLAYER_PROFIT` | `player_profits` | 名前, 年月, 収支pt, 備考（手入力。`PLAYER_PROFIT_COLS`） |
| `SHEET_FEE`（入力アプリのみ） | `fee_collections` | ゲーム代の集金記録＝着順表の区切り。日時, TableNo, LastGameNo, 枚数, 内訳（`FEE_COLS`）。無ければ初回の集金時に自動作成 |
| `SHEET_CLOSE`（入力アプリのみ） | `day_closings` | 中間締め・1日締めの記録。日時, 論理日付, 種類（中間締め/1日締め）, LastGameNo, 回数, A客, B客, AS, BS, 不明（`CLOSE_COLS`）。無ければ初回の締めで自動作成 |

### データを消さないための決まり
- **メインアプリの保存は追記ではなく、`conn.update()` でシート全体を上書きする。** 書き込みは必ず「キャッシュをクリア → `load_score_data_fresh()` で最新を取得 → 変更 → `save_score_data()`」の順にする。複数端末の入力を消さないためなので、この流れは崩さない。
- **入力アプリは gspread を直接使う。** 成績の保存は `append_row` で末尾に1行追記し、修正は変わったセルだけ、削除はその行だけを対象にする。
- 注意: メインアプリの修正・削除はシート全体を上書きするので、その数秒の間に入力アプリが追記した行は消える可能性がある（以前から同じ）。
- `save_score_data()` は `EXPECTED_COLS` の列だけを保存する。`process_score_df()` が付け足す派生列（`日時Obj`, `論理日付`, `DailyNo`）は保存されない。シートに列を追加するときは `EXPECTED_COLS` も更新する。
- `GameNo` は内部用の通し番号（最大値+1）。画面に出す「No.」は `DailyNo`（論理日付×卓ごとの連番）。

## 両アプリ共通のルール

### 日付と時間帯
- 営業日（`論理日付`）は朝9時で切り替わる。`論理日付 = 日時 - 9時間` の日付。
- **「日時」の列は必ず `parse_datetime_mixed()` で変換する**（両アプリに同じ関数がある）。シートの日時は「2026-11-09 22:00」(分まで。これまでのデータ) と「2026-11-21 18:53:54」(秒まで。入力アプリが保存する形) が混ざる。`pd.to_datetime(列)` は最初の値で形を決めるので、形の違う方が NaT になり、その対局がどの日にも入らず両アプリの画面から消える（2026-11-21 に本番データのテストで発見・修正）。
- 時間帯は「昼の部 9:00-21:00」と「夜の部 21:00-翌9:00」の2つだけ。
- 時刻はすべて JST（`timezone(timedelta(hours=9))`）で扱う。

### プレイヤーのタイプとゲーム代
- `A客` / `B客` / `AS` / `BS` の4種。末尾が `s`/`S` の名前はスタッフ扱い（`_is_staff_name()`）。
- 表記ゆれは `_normalize_play_type()` で吸収する。
- **ゲーム代**: トップを取った人が払う。枚数は `GAME_FEE_TABLE`（A客3枚 / B客4枚 / AS1枚 / BS1枚）。打数ではなくトップ回数に掛けること。
- ゲーム代の枚数はメインアプリでは `GAME_FEE_TABLE` に1本化（`calculate_set_summary()` / `render_today_quick_stats()` の `FEE_MAP` もこれを指す）。入力アプリにも同じ表がある。
- **備考によるゲーム代の値引き**（両アプリ）: `NOTE_DISCOUNTS`（東１終了 −1 / ２人飛ばし −2 / ５連勝〜 −5）。備考は複数入ることがあるので、`note_discount()` で**含まれている項目の値引きを合計**する（`==` で比べないこと）。表記ゆれは `_normalize_note()` でそろえる（半角数字→全角、「~」「～」→「〜」、「東発終了」「東初終了」→「東１終了」）。この4つ（`NOTE_DISCOUNTS` / `_normalize_note` / `note_tags` / `note_discount`）は両アプリに同じものがあるので、片方を直したらもう片方も直すこと。入力アプリのゲーム代（`calc_game_fee()`）とメインアプリの着順表の「代」も値引き後の枚数で、値引きのあった局はトップのマスに赤い印（`.memo-tag`）を出す。

### デザインと言葉
**デザインは2本とも「卓の緑 × 牌の白」**（明るい灰緑の背景 `#eceee9`・牌の白のキー `#fbfbf7`・卓の緑のアクセント `#1f4d3a`。2026-12-03〜。それまでの「ベージュ＋こげ茶」は、AIが作る画面にありがちな配色なのでやめた）。`.streamlit/config.toml` は両アプリ共通のライトテーマ（背景 `#eceee9`、文字 `#1d2320`、アクセント `#1f4d3a`）。どちらのアプリも、部品の色はテーマに関係なく CSS でも固定している（config が効かない環境でも同じ見た目になるように）。
- 文字と背景のコントラスト比は 4.5 以上を目安にする。明るい背景では、以前の金色 `#f0c040` のような明るいアクセントは読めない（約1.6）。アクセント色はメインアプリの `:root`（`--accent #1f4d3a` / `--green #24633f` / `--red #9a2f2f` / `--blue #274f85` など）の濃さ以上にすること。
- 色付きの背景（緑のボタン・バッジ等）の上の文字は白。メダル色（`.preview-rank`）と紙の着順表（`.paper-table`）の色は別扱い。
- **着順は「牌」の形で見せる**（`.rk` / `.rk1`〜`.rk3`。白い面＋下に緑の牌の背、1着=赤 `#b3261e`・2着=青 `#23507a`・3着=黒）。メインアプリは `rank_tile()`、入力アプリは選手チップと着順キー（選んだキーが牌になる）。両アプリに同じ CSS がある。
- 英字の小見出し（「MENU」「RATING」など）や、すべての見出しに絵文字を付けることはしない。
- **記録の単位は「回」**（2026-11-22〜。以前は「局」）。「N回目」「N回」「この回を修正」など。両アプリとも画面の文字だけで、データの列名は変えていない。
