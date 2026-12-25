// TiDB Cloud の全データを、エックスサーバーの MySQL (MariaDB) に写して照らし合わせる。サーバーの上で move-db.sh から動かす。
//   node copy-db.mjs copy   … 写す側を空にして入れ直し、照らし合わせる (アプリの切りかえ前だけ)
//   node copy-db.mjs verify … 照らし合わせるだけ
// TiDB の側は読むだけで、何も書かない。
import { readFileSync } from "node:fs";
import { connect } from "@tidbcloud/serverless";
import mysql from "mysql2/promise";

const E = process.env, mode = process.argv[2];
if (!["copy", "verify"].includes(mode)) throw new Error("copy か verify を指定してください");
if (mode === "copy" && E.PINE_LIVE === "1") throw new Error("アプリはもう新しいデータベースを使っています。写し直すと新しい成績が消えるので、止めました");

// 表の名前と、並べる鍵 (親の表を先に)
const TABLES = {
  members: ["id"], games: ["id"], game_seats: ["game_id", "seat"], deleted_games: ["id"], logs: ["id"],
  fee_collections: ["id"], day_closings: ["id"], daily_profits: ["business_date", "time_slot"], player_profits: ["player_name", "month"], ratings: ["player_name"],
};
const src = connect({ host: E.TIDB_HOST, username: E.TIDB_USER, password: E.TIDB_PASSWORD, database: E.TIDB_DATABASE });
const dst = await mysql.createConnection({
  ...(E.DB_SOCKET ? { socketPath: E.DB_SOCKET } : { host: E.DB_HOST || "127.0.0.1" }),
  user: E.DB_USER, password: E.DB_PASSWORD, database: E.DB_DATABASE, charset: "utf8mb4_bin", dateStrings: true, multipleStatements: true,
});
await dst.query("SET SESSION sql_mode = 'STRICT_TRANS_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,NO_ENGINE_SUBSTITUTION'");

const sorted = (v) => Array.isArray(v) ? v.map(sorted) : v && typeof v === "object" ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, sorted(v[k])])) : v;
const json = (v) => JSON.stringify(sorted(typeof v === "string" ? JSON.parse(v) : v));
const text = (row, cols) => JSON.stringify(row.map((v, i) => v === null || v === undefined ? null : cols[i] === "game_snapshot" ? json(v) : String(v)));

const tables = (await src.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'", [], { arrayMode: true })).map((r) => r[0]);
const extra = tables.filter((t) => !(t in TABLES)), missing = Object.keys(TABLES).filter((t) => !tables.includes(t));
if (extra.length || missing.length) throw new Error(`表の一覧が想定と違います (余分: ${extra} / 不足: ${missing})`);

const columns = async (t) => (await src.execute(`SHOW COLUMNS FROM ${t}`, [], { arrayMode: true })).map((r) => r[0]);
async function readSource(t, cols) {
  const out = [], n = 5000;
  for (let off = 0; ; off += n) {
    const rows = await src.execute(`SELECT ${cols.map((c) => `\`${c}\``)} FROM ${t} ORDER BY ${TABLES[t]} LIMIT ${n} OFFSET ${off}`, [], { arrayMode: true });
    out.push(...rows);
    if (rows.length < n) return out;
  }
}

if (mode === "copy") {
  await dst.query("SET FOREIGN_KEY_CHECKS = 0");
  for (const t of Object.keys(TABLES).reverse()) await dst.query(`DROP TABLE IF EXISTS ${t}`);
  await dst.query(readFileSync(new URL("./schema.sql", import.meta.url), "utf8"));
  await dst.query("SET FOREIGN_KEY_CHECKS = 1");
}
let bad = 0;
for (const t of Object.keys(TABLES)) {
  const cols = await columns(t), a = await readSource(t, cols);
  if (mode === "copy") {
    await dst.beginTransaction();
    for (let i = 0; i < a.length; i += 1000)
      await dst.query(`INSERT INTO ${t} (${cols.map((c) => `\`${c}\``)}) VALUES ?`, [
        a.slice(i, i + 1000).map((r) => r.map((v, j) => (cols[j] === "game_snapshot" && typeof v !== "string" ? JSON.stringify(v) : v))),
      ]);
    await dst.commit();
  }
  const [b] = await dst.query({ sql: `SELECT ${cols.map((c) => `\`${c}\``)} FROM ${t}`, rowsAsArray: true });
  const want = a.map((r) => text(r, cols)).sort(), got = b.map((r) => text(r, cols)).sort();
  const diff = want.length !== got.length || want.some((x, i) => x !== got[i]);
  if (diff) bad++;
  console.log(`${diff ? "✗ 違います" : "○ 一致"}  ${t}: ${want.length}件 → ${got.length}件`);
}
if (mode === "copy") {
  // 消した回の番号を、次の新しい回に使い回さない (記録と混ざるため)
  const [[r]] = await dst.query("SELECT GREATEST((SELECT COALESCE(MAX(id),0) FROM games), (SELECT COALESCE(MAX(game_id),0) FROM logs), (SELECT COALESCE(MAX(last_game_id),0) FROM day_closings), (SELECT COALESCE(MAX(last_game_id),0) FROM fee_collections)) + 1 AS n");
  await dst.query(`ALTER TABLE games AUTO_INCREMENT = ${Number(r.n)}`);
  await dst.query(readFileSync(new URL("./views.sql", import.meta.url), "utf8"));
  const [[g]] = await dst.query("SELECT COUNT(*) AS n FROM `成績`");
  console.log(`見る用の表: 成績 ${g.n}件 / 次の回の番号 ${r.n}`);
}
await dst.end();
if (bad) { console.log("一致しない表があります"); process.exit(1); }
console.log("すべて一致しました");
