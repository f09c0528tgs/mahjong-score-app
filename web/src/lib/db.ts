import "server-only";
import { connect } from "@tidbcloud/serverless";
import { io } from "next/cache";

// TiDB Cloud への接続。接続情報は web/.env.local (公開先では環境変数) から読む。
// @tidbcloud/serverless はインターネット越し (HTTPS) につなぐ部品 (公開先の Render からも同じようにつなぐ)。
// 日時 (DATETIME) は "2026-12-15 21:44:09" のような文字のまま返る。すべて日本時間で入っている。
let conn: ReturnType<typeof connect> | null = null;

export function db() {
  if (!conn) {
    const { TIDB_HOST, TIDB_USER, TIDB_PASSWORD, TIDB_DATABASE } = process.env;
    if (!TIDB_HOST || !TIDB_USER || !TIDB_PASSWORD) {
      throw new Error("web/.env.local に TiDB の接続情報 (TIDB_HOST / TIDB_USER / TIDB_PASSWORD) がありません");
    }
    conn = connect({
      host: TIDB_HOST,
      username: TIDB_USER,
      password: TIDB_PASSWORD,
      database: TIDB_DATABASE || "pine",
    });
  }
  return conn;
}

/** SELECT して行の配列を返す (表示のたびに最新を読む。Next.js に「ここは毎回読む」と伝えるため io() を先に呼ぶ) */
export async function query<T = Record<string, unknown>>(sql: string, params: unknown[] = []): Promise<T[]> {
  await io();
  return (await db().execute(sql, params)) as T[];
}
