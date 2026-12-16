import Link from "next/link";
import { Suspense } from "react";
import { query } from "@/lib/db";
import { displayName } from "@/lib/names";
import { RankTile } from "./rank-tile";

type Row = { id: number; played_at: string; table_no: number; seats: string };

async function recentGames() {
  // 最近の8回。3席を「席:名前:着順」で1つの文字にまとめて受け取る
  return query<Row>(
    `SELECT g.id, g.played_at, g.table_no,
            GROUP_CONCAT(CONCAT(s.seat, '\\t', s.player_name, '\\t', s.rank_no) ORDER BY s.seat SEPARATOR '\\n') AS seats
       FROM (SELECT * FROM games ORDER BY id DESC LIMIT 8) g
       JOIN game_seats s ON s.game_id = g.id
      GROUP BY g.id, g.played_at, g.table_no
      ORDER BY g.id DESC`,
  );
}

function fmt(dt: string) {
  // "2026-12-15 21:44:09" → "12/15 21:44"
  const m = /^\d{4}-(\d{2})-(\d{2}) (\d{2}):(\d{2})/.exec(dt);
  return m ? `${Number(m[1])}/${Number(m[2])} ${m[3]}:${m[4]}` : dt;
}

// 最近の回 (毎回データベースから読む。読んでいる間は「読み込み中」を出す)
async function RecentGames() {
  let games: Row[] = [];
  try {
    games = await recentGames();
  } catch (e) {
    return <p className="error">データを読めませんでした: {e instanceof Error ? e.message : String(e)}</p>;
  }
  return (
    <ul className="list">
      {games.map((g) => (
        <li key={g.id} className="game">
          <time>
            {fmt(g.played_at)} {g.table_no}卓
          </time>
          <span>
            {g.seats.split("\n").map((s) => {
              const [seat, name, rank] = s.split("\t");
              return (
                <span key={seat} className="seat">
                  <RankTile rank={Number(rank)} small />
                  {displayName(name)}
                </span>
              );
            })}
          </span>
        </li>
      ))}
    </ul>
  );
}

export default function Home() {
  return (
    <main className="page">
      <div className="band">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/logo.jpg" alt="" />
        <div>
          <b>ぱいん成績管理</b>
          <small>三人麻雀 ぱいんりばー</small>
        </div>
      </div>

      <h2>みんなの順位</h2>
      <ul className="list">
        {["自分の成績", "ランキング", "月間ランキングPT", "過去の着順表"].map((t) => (
          <li key={t}>
            {t}
            <span className="soon">準備中</span>
          </li>
        ))}
      </ul>

      <h2>最近の回</h2>
      <Suspense fallback={<p className="muted">読み込み中…</p>}>
        <RecentGames />
      </Suspense>

      <h2>入力担当の方へ</h2>
      <ul className="list">
        <li>
          <Link className="row" href="/input">
            成績入力アプリ
          </Link>
        </li>
      </ul>
    </main>
  );
}
