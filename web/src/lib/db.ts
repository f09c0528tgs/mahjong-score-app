import "server-only";
import { connect } from "@tidbcloud/serverless";
import { createPool, type Pool, type ResultSetHeader } from "mysql2/promise";
import { io } from "next/cache";

// データベースへの接続。接続情報は web/.env.local (公開先では環境変数) から読む。
// - DB_DATABASE があるとき: エックスサーバーの中の MySQL (MariaDB)。同じサーバーの中なので直接つなぐ
// - 無いとき: TiDB Cloud (インターネット越し)
// 日時 (DATETIME) は "2026-12-15 21:44:09" のような文字のまま返る。すべて日本時間で入っている。

type Options = { arrayMode?: boolean; fullResult?: boolean };
type Runner = { execute(sql: string, params?: unknown[], options?: Options): Promise<unknown> };
type Tx = Runner & { commit(): Promise<unknown>; rollback(): Promise<unknown> };
type Database = Runner & { begin(): Promise<Tx> };

let conn: Database | null = null;

/** エックスサーバーの MySQL を、TiDB の部品と同じ使い方ができるように包む */
function mysqlDatabase(pool: Pool): Database {
  const run = async (c: Pick<Pool, "query">, sql: string, params: unknown[] = [], options: Options = {}) => {
    const [r] = await c.query({ sql, values: params, rowsAsArray: options.arrayMode ?? false });
    if (options.fullResult) return { lastInsertId: String((r as ResultSetHeader).insertId || "") || null };
    return r;
  };
  return {
    execute: (sql, params, options) => run(pool, sql, params, options),
    async begin() {
      const c = await pool.getConnection();
      try {
        await c.beginTransaction();
      } catch (e) {
        c.destroy();
        throw e;
      }
      let open = true;
      const end = async (how: "commit" | "rollback") => {
        if (!open) return;
        try {
          await c[how]();
          open = false;
          c.release();
        } catch (e) {
          if (how === "rollback") {
            open = false;
            c.destroy(); // 途中の書き込みが残らないよう、つなぎ直す
          }
          throw e;
        }
      };
      return {
        execute: (sql, params, options) => run(c, sql, params, options),
        commit: () => end("commit"),
        rollback: () => end("rollback"),
      };
    },
  };
}

export function db(): Database {
  if (conn) return conn;
  const { DB_SOCKET, DB_HOST, DB_USER, DB_PASSWORD, DB_DATABASE } = process.env;
  if (DB_DATABASE) {
    if (!DB_USER || !DB_PASSWORD) throw new Error("MySQL の接続情報 (DB_USER / DB_PASSWORD) がありません");
    const pool = createPool({
      ...(DB_SOCKET ? { socketPath: DB_SOCKET } : { host: DB_HOST || "127.0.0.1" }),
      user: DB_USER,
      password: DB_PASSWORD,
      database: DB_DATABASE,
      charset: "utf8mb4_bin",
      dateStrings: true,
      connectionLimit: 5,
      maxIdle: 0, // 使っていない接続は20秒で閉じる (サーバー側に先に切られて失敗するのを防ぐ)
      idleTimeout: 20_000,
    });
    // 長すぎる文字や正しくない日付を、黙って切りつめずにエラーにする (TiDB と同じ)
    pool.pool.on("connection", (c) => {
      c.query("SET SESSION sql_mode = 'STRICT_TRANS_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'");
    });
    return (conn = mysqlDatabase(pool));
  }
  const { TIDB_HOST, TIDB_USER, TIDB_PASSWORD, TIDB_DATABASE } = process.env;
  if (!TIDB_HOST || !TIDB_USER || !TIDB_PASSWORD) {
    throw new Error("データベースの接続情報 (DB_* か TIDB_HOST / TIDB_USER / TIDB_PASSWORD) がありません");
  }
  return (conn = connect({
    host: TIDB_HOST,
    username: TIDB_USER,
    password: TIDB_PASSWORD,
    database: TIDB_DATABASE || "pine",
  }) as unknown as Database);
}

/** SELECT して行の配列を返す (表示のたびに最新を読む。Next.js に「ここは毎回読む」と伝えるため io() を先に呼ぶ) */
export async function query<T = Record<string, unknown>>(sql: string, params: unknown[] = []): Promise<T[]> {
  await io();
  return (await db().execute(sql, params)) as T[];
}
