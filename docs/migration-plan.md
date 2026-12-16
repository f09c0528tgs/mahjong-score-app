# 作り直しの計画（Google スプレッドシート + Streamlit → MySQL + Next.js）

2026-12-12 に決めたこと:
- **データベース**: MySQL。置き場所は **TiDB Cloud の無料の枠**（MySQL と同じように使える。サーバーの管理がいらない）。
- **画面**: 最初から **Next.js** で作り直す。完成するまでは、今の2本の Streamlit アプリ（`main.py` / `ranking_view.py`）とスプレッドシートをそのまま使い続ける。
- **公開する場所**: **Cloudflare**（無料の枠でもお店で使ってよい）。TiDB Cloud にはインターネット越しにつなぐ専用の部品（`@tidbcloud/serverless`）があり、Cloudflare からでも使える。

## フォルダ

```
web/              新しいアプリ (Next.js)。お客さん用の閲覧とスタッフ用の入力を1本にまとめる
web/db/schema.sql データの入れ物 (表) の定義
web/.env.local    TiDB への接続情報 (パスワード入り。絶対にコミットしない。.gitignore 済み)
tools/            スプレッドシートから MySQL へデータを移すスクリプトなど
```

## 表とシートの対応（`web/db/schema.sql`）

| 表 | 元のシート | 変わるところ |
|---|---|---|
| `games` + `game_seats` | `score` | 1回を `games`、3つの席を `game_seats` に分ける。**GameNo が重なっている行がある**（12行）ので新しい番号 `id` を振り、元の番号は `legacy_game_no` に残す |
| `members` | `members` | 列名を英語にするだけ |
| `deleted_games` | `deleted_scores` | 消した回の内容を JSON で丸ごと残す |
| `logs` | `logs` | 元の GameNo は `legacy_game_no` に残し、今ある回なら `game_id` にも新しい番号を入れる |
| `fee_collections` | `fee_collections` | `LastGameNo` は新しい番号 `last_game_id` に置き換える（その回が消されていたら、それより前で一番新しい回） |
| `day_closings` | `day_closings` | 同じ（`LastGameNo` は新しい番号に置き換える） |
| `daily_profits` | `daily_profits` | 同じ |
| `player_profits` | `player_profits` | 同じ |
| `ratings` | `ratings` | 計算し直せる控え |
| （なし） | `pending_buffer` | 使わない（新しいアプリは保存ボタンですぐ書き込む） |

- 論理日付（営業日）は保存せず、今までどおり「日時」と1日締めから計算する（CLAUDE.md の決まりのまま）。
- 今後: Excel の売上・お客さんの日ごとの収支を入れる表を足す（中身を確かめてから決める）。

## 進み具合

- 2026-12-16: TiDB Cloud（Starter・AWS Tokyo、名前 `pine`）を作り、接続を確認。`tools/migrate_sheets_to_mysql.py --reset` で全データを移し、件数・人ごとの着順の回数・日ごとの回数がシートと一致（23,598回）。
  - members で同じ名前が2行あった4人（高橋・はやしs・野口s・小松（こまつ））は、今のアプリと同じく下の行のタイプを使い、登録日は上の行から取った。
  - `ratings` シートは無かったので空（対局から計算し直す）。`シート6` は使っていないので移していない。
  - Mac の Python は証明書の場所を知らないので、接続には `certifi` を使う。
- 2026-12-16: 新しいアプリの土台（`web/`）。ホーム（最近の8回を MySQL から読んで牌で表示）。`next build` も通った。
- 2026-12-16: スタッフ用ログインはやめた（ユーザーの判断。今のアプリにも無いので、同じ形にする）。新しいアプリも、今の2本と同じく「閲覧（`/`）」と「入力（`/input`）」の2つの画面に分け、見た目と操作をできるだけそのまま再現する。
- 2026-12-16: 入力アプリ（`/input`）を作った。4つの画面（成績を付ける・今日の着順表・過去の着順表・新規登録）、名前のボトムシート、着順の入れ替え・自動入力、保存と取り消し（10秒）、ゲーム代の集金と取り消し、まちがいを直す（スワイプの一覧）・消す・消したデータ一覧から戻す、中間締め・1日締め（確認の一覧つき）・後から中間締め・取り消し、12時の自動の1日締め。手元のスマホ幅で、保存 → 消す → 戻す → 集金 → 集金の取り消し → 締めの確認（やめる）を本物のデータベースで確かめ、試しに入れた行はあとで消した。
- 次: 閲覧アプリ（`/`）を、ホーム → 個人成績 → ランキング … の順に。

## 新しいアプリ（`web/`）のメモ

- **Next.js 16**（2026-12 時点の最新）。昔の Next.js と違うところがあるので、書く前に `web/node_modules/next/dist/docs/` を読む（`web/AGENTS.md` にも書いてある）。
  - `middleware.ts` は **`proxy.ts`** に名前が変わった（今は使っていない）。
  - **Cache Components** が有効。`export const dynamic = "force-dynamic"` は使えない。データベースや cookie・今の時刻を読む部品は `<Suspense>` の中に置き、読む前に `await io()`（`next/cache`）を呼ぶ（`query()` の中で呼んでいる）。
- データベース: `web/src/lib/db.ts` の `query()`。日時は "2026-12-15 21:44:09" の文字のまま（日本時間）。
- 名前の表示: `web/src/lib/names.ts` の `displayName()`（かっこの中を出さない。Streamlit 版と同じ）。
- **決まりごとの計算は `web/src/lib/pine/logic.ts`**（論理日付・ゲーム代・値引き・A/B の表・Aスタッフゲームバック・着順表の並び順など。ranking_view.py をそのまま移したもの。画面とサーバーの両方から使う）。データベースを読むのは `web/src/lib/pine/data.ts`、書き込みは `web/src/app/input/actions.ts`（書く直前に最新を読み直す）。
- 入力アプリ（`web/src/app/input/`）: 4つの画面はずっと作ったままにして、見えるものだけ出す（切り替えて戻っても入れかけの内容が残る）。書き込んだあとと、画面に戻ったとき・1分ごとに最新を読み直す。見た目は `input.css`（ranking_view.py の CSS を移したもの）。
- **番号（`games.id` など）は飛ぶことがある**（TiDB Starter では AUTO_ID_CACHE=1 を付けても 23598 の次が 24007 になった）。画面に出すのはその日・その卓の連番なので困らない。番号の大小で順番を決めるところ（集金・締めの区切り）は、新しい回ほど大きい番号になるので今までどおり使える。
- 過去の着順表の日付の一覧は、重くならないよう「日時 − 9時間」の日付で数える（正午までの持ち越しのせいで、対局0回の日がまれに混ざることがある）。
- **ログインは無い**（今のアプリと同じ。入力アプリのアドレスはスタッフだけが知っている形）。
- 色・牌の見た目は `web/src/app/globals.css`（Streamlit 版と同じ色）。ロゴは `web/public/logo.jpg`（main.py の `LOGO_DATA_URI` と同じ画像）。
- 動かし方: `cd web && npm install && npm run dev` → http://localhost:3000 。接続情報は `web/.env.local`（見本は `web/.env.example`）。

## 進め方

1. **準備**（ユーザー）: TiDB Cloud のアカウントとクラスター（無料の Starter）を作り、接続情報を `web/.env.local` に書く（手順は下）。
2. **データの移し替え**: 表を作り、スプレッドシートの全データを MySQL に入れるスクリプト（`tools/migrate_sheets_to_mysql.py`）を作る。何度でもやり直せるようにし（表を空にしてから入れる）、入れたあとに件数と中身を元のシートと照らし合わせる。
3. **新しいアプリの土台**: Next.js のひな形、デザイン（卓の緑 × 牌の白）、MySQL への接続。
4. **入力アプリの機能**: 成績を付ける（名前のボトムシート・着順・備考・保存と取り消し）→ 今日の着順表 → 集金 → 締め → 修正・削除・元に戻す → 新規登録。
5. **閲覧の機能**: ホーム → 個人成績 → ランキング → 月間 → 着順表 → 対戦データ → 収支管理 → データ参照・修正。
6. **並べて使う期間**: 本番の前にもう一度データを移し、数日間、新旧の数字（ランキング・ゲーム代・締め）が同じになるか確かめる。
7. **切り替え**: スタッフに新しいアドレスを伝え、スプレッドシートへの書き込みを止める（スプレッドシートは控えとして残す）。

## TiDB Cloud の準備（ユーザーにお願いすること）

1. https://tidbcloud.com でアカウントを作る（Google アカウントでも可）。
2. 「My TiDB」→「Create Resource」で **Starter** を選ぶ。種類は **MySQL Compatible**（PostgreSQL のほうではない）。リージョンは選べれば **AWS Tokyo（ap-northeast-1）**。**Spending limit（使ってよい金額の上限）は 0** のままにする（0 なら無料のまま。クレジットカードの登録もいらない）。
   - 無料の枠: 1つにつき 5GiB まで（今のデータは数MBなので十分）。
3. できたら、その画面の「Connect」で、パスワードを作る（Generate Password）。
4. 表示される接続情報のうち、**Host / Port / User / Password** を、`web/.env.local` に次の形で書く（このファイルはコミットされない）:

```
TIDB_HOST=gateway01.ap-northeast-1.prod.aws.tidbcloud.com
TIDB_PORT=4000
TIDB_USER=xxxxxxxx.root
TIDB_PASSWORD=ここにパスワード
TIDB_DATABASE=pine
```

パスワードはチャットに貼らず、このファイルに直接書くこと。
