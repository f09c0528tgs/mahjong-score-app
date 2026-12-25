-- ぱいん成績管理: MySQL (TiDB Cloud) のデータの入れ物
-- いまの Google スプレッドシートの各シートを、表にしたもの。
-- 文字は utf8mb4 (日本語・絵文字も入る)。日時はすべて日本時間 (JST) のまま入れる。
-- 名前などの比べ方は utf8mb4_bin (大文字小文字・全角半角を区別する)。TiDB の初期値と同じで、MariaDB では書かないと変わってしまう。
-- AUTO_ID_CACHE=1: TiDB は番号 (AUTO_INCREMENT) をまとめて先取りするので、飛び飛びになることがある。
--   これを付けると MySQL と同じく 1 ずつ順に振られる (MySQL ではただのコメントとして無視される)。

-- お客さん・スタッフ (members シート)
CREATE TABLE IF NOT EXISTS members (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  name            VARCHAR(64)  NOT NULL,            -- 登録名 (読みがな付きならそのまま。例: 錦織（にしきおり）s)
  play_type       VARCHAR(8)   NULL,                -- A客 / B客 / AS / BS
  registered_on   DATE         NULL,
  max_han         INT          NULL,                -- 最大飜数
  max_han_detail  VARCHAR(255) NULL,
  max_han_on      DATE         NULL,
  yakuman_count   INT          NOT NULL DEFAULT 0,
  UNIQUE KEY uq_members_name (name)
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin /*T![auto_id_cache] AUTO_ID_CACHE = 1 */;

-- 1回 (半荘) の記録 (score シートの1行)
-- いまの GameNo には同じ番号が重なっている行がある (2026-12 時点で12行) ので、
-- 新しい番号 id を振り、元の番号は legacy_game_no に残す。
CREATE TABLE IF NOT EXISTS games (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  legacy_game_no  INT          NULL,                -- スプレッドシートの GameNo
  table_no        INT          NOT NULL,
  set_no          INT          NOT NULL,
  played_at       DATETIME     NOT NULL,            -- 終わった時刻 (シートの「日時」)
  note            VARCHAR(255) NOT NULL DEFAULT '', -- 備考 (複数なら「、」でつなぐ)
  created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY ix_games_played_at (played_at),
  KEY ix_games_legacy (legacy_game_no)
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin /*T![auto_id_cache] AUTO_ID_CACHE = 1 */;

-- 1回の中の3つの席 (A/B/C)。名前は文字のまま持つ (members に無い名前の昔の記録もあるため)
CREATE TABLE IF NOT EXISTS game_seats (
  game_id         INT          NOT NULL,
  seat            CHAR(1)      NOT NULL,            -- A / B / C
  player_name     VARCHAR(64)  NOT NULL,
  play_type       VARCHAR(8)   NOT NULL,            -- そのときのタイプ (A客 / B客 / AS / BS)
  rank_no         TINYINT      NOT NULL,            -- 1 / 2 / 3
  PRIMARY KEY (game_id, seat),
  KEY ix_seats_player (player_name),
  CONSTRAINT fk_seats_game FOREIGN KEY (game_id) REFERENCES games (id) ON DELETE CASCADE
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin;

-- 消した回の控え (deleted_scores シート)。消す直前の内容を丸ごと残す
CREATE TABLE IF NOT EXISTS deleted_games (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  deleted_at      DATETIME     NOT NULL,
  detail          VARCHAR(500) NOT NULL DEFAULT '',
  game_snapshot   JSON         NOT NULL,            -- games と3席の内容
  restored_at     DATETIME     NULL                 -- 元に戻したとき
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin /*T![auto_id_cache] AUTO_ID_CACHE = 1 */;

-- 操作の記録 (logs シート)
CREATE TABLE IF NOT EXISTS logs (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  logged_at       DATETIME     NOT NULL,
  action          VARCHAR(16)  NOT NULL,            -- 新規登録 / 修正 / 削除 / 復活
  game_id         INT          NULL,                -- 今ある回なら games.id
  legacy_game_no  INT          NULL,                -- スプレッドシート時代の GameNo (消した回も入る)
  detail          TEXT         NULL,
  KEY ix_logs_at (logged_at)
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin /*T![auto_id_cache] AUTO_ID_CACHE = 1 */;

-- ゲーム代の集金 = 着順表の区切り (fee_collections シート)
CREATE TABLE IF NOT EXISTS fee_collections (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  collected_at    DATETIME     NOT NULL,
  table_no        INT          NOT NULL,
  last_game_id    INT          NOT NULL,            -- この回までを集めた
  chips           INT          NOT NULL,            -- 枚数
  breakdown       VARCHAR(500) NOT NULL DEFAULT ''  -- 内訳
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin /*T![auto_id_cache] AUTO_ID_CACHE = 1 */;

-- 中間締め・1日締め (day_closings シート)
CREATE TABLE IF NOT EXISTS day_closings (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  closed_at       DATETIME     NOT NULL,
  business_date   DATE         NOT NULL,            -- 論理日付 (営業日)
  kind            VARCHAR(8)   NOT NULL,            -- 中間締め / 1日締め
  last_game_id    INT          NULL,
  games           INT          NOT NULL DEFAULT 0,  -- 回数
  a_guest         INT          NOT NULL DEFAULT 0,
  b_guest         INT          NOT NULL DEFAULT 0,
  a_staff         INT          NOT NULL DEFAULT 0,
  b_staff         INT          NOT NULL DEFAULT 0,
  unknown         INT          NOT NULL DEFAULT 0,
  KEY ix_closings_date (business_date)
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin /*T![auto_id_cache] AUTO_ID_CACHE = 1 */;

-- お店の日ごとの利益 (daily_profits シート)
CREATE TABLE IF NOT EXISTS daily_profits (
  business_date   DATE         NOT NULL,
  time_slot       VARCHAR(8)   NOT NULL,            -- Day / Night
  mix_diff        INT          NULL,
  real_profit     INT          NULL,
  PRIMARY KEY (business_date, time_slot)
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin;

-- 個人の月ごとの収支pt (player_profits シート)
CREATE TABLE IF NOT EXISTS player_profits (
  player_name     VARCHAR(64)  NOT NULL,
  month           CHAR(7)      NOT NULL,            -- 2026-12
  profit_pt       INT          NOT NULL,
  memo            VARCHAR(255) NOT NULL DEFAULT '',
  PRIMARY KEY (player_name, month)
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin;

-- レーティング・段位 (ratings シート)。対局から計算し直せるので、表示を速くするための控え
CREATE TABLE IF NOT EXISTS ratings (
  player_name     VARCHAR(64)  NOT NULL PRIMARY KEY,
  rate            DECIMAL(8,1) NOT NULL,
  games           INT          NOT NULL,
  dan_index       INT          NOT NULL,
  dan_pt          INT          NOT NULL
) DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_bin;
