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
- 2026-12-16: 新しいアプリの土台（`web/`）。ホーム（最近の8回を MySQL から読んで牌で表示）、スタッフ用ログイン、スタッフ用メニュー（中身は準備中）。手元でログイン・パスワード違い・ログアウト・未ログインでの締め出しを確認、`next build` も通った。
- 次: 入力の機能（成績を付ける）から。

## 新しいアプリ（`web/`）のメモ

- **Next.js 16**（2026-12 時点の最新）。昔の Next.js と違うところがあるので、書く前に `web/node_modules/next/dist/docs/` を読む（`web/AGENTS.md` にも書いてある）。
  - `middleware.ts` は **`proxy.ts`** に名前が変わった（`web/src/proxy.ts`）。
  - **Cache Components** が有効。`export const dynamic = "force-dynamic"` は使えない。データベースや cookie・今の時刻を読む部品は `<Suspense>` の中に置き、読む前に `await io()`（`next/cache`）を呼ぶ（`query()` と `isStaff()` の中で呼んでいる）。
- データベース: `web/src/lib/db.ts` の `query()`。日時は "2026-12-15 21:44:09" の文字のまま（日本時間）。
- 名前の表示: `web/src/lib/names.ts` の `displayName()`（かっこの中を出さない。Streamlit 版と同じ）。
- **スタッフ用ログイン**: お店で1つのパスワード（`STAFF_PASSWORD`）。合えば署名付きの cookie（`SESSION_SECRET` で署名、約180日）を渡す。`/staff` 以下は `proxy.ts` で締め出し、さらに各画面・書き込みの直前に `requireStaff()` で確かめる（proxy だけに頼らない）。お客さん用の閲覧はログインなし。
- 色・牌の見た目は `web/src/app/globals.css`（Streamlit 版と同じ色）。ロゴは `web/public/logo.jpg`（main.py の `LOGO_DATA_URI` と同じ画像）。
- 動かし方: `cd web && npm install && npm run dev` → http://localhost:3000 。接続情報は `web/.env.local`（見本は `web/.env.example`）。

## 進め方

1. **準備**（ユーザー）: TiDB Cloud のアカウントとクラスター（無料の Starter）を作り、接続情報を `web/.env.local` に書く（手順は下）。
2. **データの移し替え**: 表を作り、スプレッドシートの全データを MySQL に入れるスクリプト（`tools/migrate_sheets_to_mysql.py`）を作る。何度でもやり直せるようにし（表を空にしてから入れる）、入れたあとに件数と中身を元のシートと照らし合わせる。
3. **新しいアプリの土台**: Next.js のひな形、デザイン（卓の緑 × 牌の白）、MySQL への接続、スタッフ用のログイン（パスワード）。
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
