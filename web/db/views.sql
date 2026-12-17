-- 見る用の表 (ビュー)。TiDB の SQL Editor や TablePlus で、スプレッドシートに近い形・日本語の列名で見るためのもの。
-- 中身は元の表をそのつど読むだけなので、いつも最新。ビューからは書き換えられない (TiDB のビューは読むだけ)。
-- アプリは使っていない。作り直すときは、このファイルをもう一度流せばよい (CREATE OR REPLACE)。
-- 見るとき: SELECT * FROM `修正ログ` LIMIT 100;  (新しい順に並ぶ)
-- 各ビューの最後の LIMIT 100000000 は「並べ替えを守らせる」ため (TiDB は LIMIT の無いビューの ORDER BY を無視する)。

-- 成績 (score シートと同じ形: 1行が1回、A/B/C の席を横に並べる)
CREATE OR REPLACE VIEW `成績` AS
SELECT
  g.id AS `番号`,
  g.legacy_game_no AS `元のGameNo`,
  g.played_at AS `日時`,
  g.table_no AS `卓`,
  g.set_no AS `セット`,
  g.note AS `備考`,
  MAX(CASE WHEN s.seat = 'A' THEN s.player_name END) AS `Aさん`,
  MAX(CASE WHEN s.seat = 'A' THEN s.play_type END) AS `Aタイプ`,
  MAX(CASE WHEN s.seat = 'A' THEN s.rank_no END) AS `A着順`,
  MAX(CASE WHEN s.seat = 'B' THEN s.player_name END) AS `Bさん`,
  MAX(CASE WHEN s.seat = 'B' THEN s.play_type END) AS `Bタイプ`,
  MAX(CASE WHEN s.seat = 'B' THEN s.rank_no END) AS `B着順`,
  MAX(CASE WHEN s.seat = 'C' THEN s.player_name END) AS `Cさん`,
  MAX(CASE WHEN s.seat = 'C' THEN s.play_type END) AS `Cタイプ`,
  MAX(CASE WHEN s.seat = 'C' THEN s.rank_no END) AS `C着順`
FROM games g
JOIN game_seats s ON s.game_id = g.id
GROUP BY g.id, g.legacy_game_no, g.played_at, g.table_no, g.set_no, g.note
ORDER BY g.played_at DESC, g.id DESC
LIMIT 100000000;

-- 修正ログ (logs シート)
CREATE OR REPLACE VIEW `修正ログ` AS
SELECT
  logged_at AS `日時`,
  action AS `操作`,
  game_id AS `番号`,
  legacy_game_no AS `元のGameNo`,
  detail AS `詳細`
FROM logs
ORDER BY logged_at DESC, id DESC
LIMIT 100000000;

-- 消した回 (deleted_scores シート)。消す前の中身を列に広げる
CREATE OR REPLACE VIEW `消した回` AS
SELECT
  deleted_at AS `削除日時`,
  restored_at AS `元に戻した日時`,
  detail AS `削除の詳細`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."日時"')) AS `日時`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$.TableNo')) AS `卓`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."備考"')) AS `備考`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."Aさん"')) AS `Aさん`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."A着順"')) AS `A着順`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."Bさん"')) AS `Bさん`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."B着順"')) AS `B着順`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."Cさん"')) AS `Cさん`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$."C着順"')) AS `C着順`,
  JSON_UNQUOTE(JSON_EXTRACT(game_snapshot, '$.GameNo')) AS `消したときの番号`
FROM deleted_games
ORDER BY deleted_at DESC, id DESC
LIMIT 100000000;

-- 締め (day_closings シート)
CREATE OR REPLACE VIEW `締め` AS
SELECT
  closed_at AS `日時`,
  business_date AS `営業日`,
  kind AS `種類`,
  last_game_id AS `最後の回の番号`,
  games AS `回数`,
  a_guest AS `A客`,
  b_guest AS `B客`,
  a_staff AS `AS`,
  b_staff AS `BS`,
  unknown AS `不明`
FROM day_closings
ORDER BY closed_at DESC, id DESC
LIMIT 100000000;

-- 集金 (fee_collections シート)
CREATE OR REPLACE VIEW `集金` AS
SELECT
  collected_at AS `日時`,
  table_no AS `卓`,
  last_game_id AS `最後の回の番号`,
  chips AS `枚数`,
  breakdown AS `内訳`
FROM fee_collections
ORDER BY collected_at DESC, id DESC
LIMIT 100000000;

-- 会員 (members シート)
CREATE OR REPLACE VIEW `会員` AS
SELECT
  name AS `名前`,
  play_type AS `タイプ`,
  registered_on AS `登録日`,
  max_han AS `最大飜数`,
  max_han_detail AS `最大飜数詳細`,
  max_han_on AS `最大飜数記録日`,
  yakuman_count AS `役満回数`
FROM members
ORDER BY registered_on DESC, id DESC
LIMIT 100000000;

-- お店の収支 (daily_profits シート)
CREATE OR REPLACE VIEW `店の収支` AS
SELECT
  business_date AS `営業日`,
  CASE time_slot WHEN 'Day' THEN '昼の部' WHEN 'Night' THEN '夜の部' ELSE time_slot END AS `時間帯`,
  mix_diff AS `MIX差`,
  real_profit AS `実利益`
FROM daily_profits
ORDER BY business_date DESC, time_slot
LIMIT 100000000;

-- 個人の収支 (player_profits シート)
CREATE OR REPLACE VIEW `個人の収支` AS
SELECT
  player_name AS `名前`,
  month AS `年月`,
  profit_pt AS `収支pt`,
  memo AS `備考`
FROM player_profits
ORDER BY month DESC, player_name
LIMIT 100000000;
