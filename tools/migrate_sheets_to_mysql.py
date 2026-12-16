"""
スプレッドシートの全データを MySQL (TiDB Cloud) に移すスクリプト。

使い方 (アプリのフォルダで):
    python3 tools/migrate_sheets_to_mysql.py            # 読むだけ。移す件数を見せる (何も書かない)
    python3 tools/migrate_sheets_to_mysql.py --reset    # MySQL の表を作り直して、全部入れ直す

- スプレッドシートは読むだけ (書き込まない)。
- --reset は MySQL 側の表を空にして入れ直すので、何度でもやり直せる。
  ※ 新しいアプリで入力を始めたあとに --reset すると、その入力は消える。切り替え後は使わないこと。
- 入れたあとに、件数・人ごとの打数と着順・日ごとの回数を、シートと照らし合わせる。

接続情報: スプレッドシートは .streamlit/secrets.toml、MySQL は web/.env.local。
必要なもの: pip3 install gspread pandas pymysql certifi
"""
import json
import os
import ssl
import sys
import tomllib
from collections import Counter

import certifi
import gspread
import pandas as pd
import pymysql

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA = os.path.join(ROOT, "web", "db", "schema.sql")
SEATS = "ABC"
# 子の表から先に消す (game_seats は games を参照している)
TABLES = ["game_seats", "games", "members", "deleted_games", "logs", "fee_collections",
          "day_closings", "daily_profits", "player_profits", "ratings"]


# ---------- 読み込み ----------
def read_env():
    env = {}
    with open(os.path.join(ROOT, "web", ".env.local"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    missing = [k for k in ("TIDB_HOST", "TIDB_USER", "TIDB_PASSWORD") if not env.get(k)]
    if missing:
        sys.exit(f"web/.env.local に {', '.join(missing)} がありません")
    return env


def read_sheets():
    with open(os.path.join(ROOT, ".streamlit", "secrets.toml"), "rb") as f:
        info = dict(tomllib.load(f)["connections"]["gsheets"])
    target = info.pop("spreadsheet")
    info.pop("worksheet", None)
    sh = gspread.service_account_from_dict(info).open_by_url(target)
    titles = [w.title for w in sh.worksheets()]
    res = sh.values_batch_get([f"'{t}'" for t in titles])
    data = {}
    for t, r in zip(titles, res["valueRanges"]):
        vals = r.get("values", [])
        if not vals:
            data[t] = pd.DataFrame()
            continue
        head = [h.strip() for h in vals[0]]
        rows = [(row + [""] * len(head))[:len(head)] for row in vals[1:]]
        df = pd.DataFrame(rows, columns=head)
        df = df.loc[:, [c for c in df.columns if c]]          # 見出しの無い列は捨てる
        data[t] = df
    return data


def connect(env, db=True):
    return pymysql.connect(
        host=env["TIDB_HOST"], port=int(env.get("TIDB_PORT") or 4000),
        user=env["TIDB_USER"], password=env["TIDB_PASSWORD"],
        database=(env.get("TIDB_DATABASE") or "pine") if db else None,
        ssl=ssl.create_default_context(cafile=certifi.where()),
        charset="utf8mb4", autocommit=False, connect_timeout=20,
    )


# ---------- 変換の部品 ----------
def to_dt(s):
    """日時: 分まで / 秒まで / 時が1桁 が混ざるので1件ずつ判断する (parse_datetime_mixed と同じ考え方)"""
    return pd.to_datetime(s, errors="coerce", format="mixed")


def py_dt(x):
    return None if pd.isna(x) else x.to_pydatetime().replace(microsecond=0)


def py_date(x):
    v = pd.to_datetime(x, errors="coerce", format="mixed")
    return None if pd.isna(v) else v.date()


def to_int(x, default=None):
    s = str(x).strip().replace(",", "")
    if s == "":
        return default
    try:
        return int(float(s))
    except ValueError:
        return default


def text(x):
    return str(x).strip() if x is not None else ""


def col(df, name):
    return df[name] if name in df.columns else pd.Series([""] * len(df), index=df.index)


# ---------- シート → 行 ----------
def build(data):
    out, notes = {}, []

    # score → games + game_seats (新しい番号 id はシートの並び順に 1, 2, 3…)
    sc = data["score"].copy()
    sc["_dt"] = to_dt(sc["日時"])
    bad = sc["_dt"].isna().sum()
    if bad:
        notes.append(f"score: 日時が読めない {bad} 行は入れていません")
        sc = sc[sc["_dt"].notna()]
    games, seats, legacy_to_id = [], [], {}
    for gid, (_, r) in enumerate(sc.iterrows(), start=1):
        legacy = to_int(r["GameNo"])
        dt = py_dt(r["_dt"])
        games.append((gid, legacy, to_int(r["TableNo"], 1), to_int(r["SetNo"], 1), dt, text(r["備考"]), dt))
        if legacy is not None:
            legacy_to_id.setdefault(legacy, []).append(gid)
        for s in SEATS:
            seats.append((gid, s, text(r[f"{s}さん"]), text(r[f"{s}タイプ"]), to_int(r[f"{s}着順"], 0)))
    dups = {k: v for k, v in legacy_to_id.items() if len(v) > 1}
    if dups:
        notes.append(f"score: GameNo が重なっていた {len(dups)} 個の番号 ({sum(len(v) for v in dups.values())} 行) に別々の新しい番号を振りました")
    out["games"], out["game_seats"] = games, seats
    legacy_sorted = sorted((k, max(v)) for k, v in legacy_to_id.items())

    def map_last(no):
        """集金・締めの LastGameNo → 新しい番号。その回が消されていたら、それより前で一番新しい回"""
        if no is None:
            return None
        if no in legacy_to_id:
            return max(legacy_to_id[no])
        best = None
        for k, gid in legacy_sorted:
            if k > no:
                break
            best = gid
        return best

    # members (同じ名前が2回あれば、今のアプリと同じく下の行のタイプなどを使う。空欄は上の行で埋める)
    m = data["members"]
    merged = {}
    for i, r in m.iterrows():
        name = text(r["名前"])
        if not name:
            continue
        rec = {"type": text(col(m, "タイプ")[i]) or None, "reg": py_date(col(m, "登録日")[i]),
               "han": to_int(col(m, "最大飜数")[i]), "detail": text(col(m, "最大飜数詳細")[i]) or None,
               "han_on": py_date(col(m, "最大飜数記録日")[i]), "yakuman": to_int(col(m, "役満回数")[i])}
        if name in merged:
            notes.append(f"members: 同じ名前が2回ありました (下の行のタイプ {rec['type']} を使います): {name}")
            old = merged[name]
            reg = old["reg"] or rec["reg"]
            rec = {k: (v if v is not None else old[k]) for k, v in rec.items()}
            rec["reg"] = reg
        merged[name] = rec
    mem = [(n, r["type"], r["reg"], r["han"], r["detail"], r["han_on"], r["yakuman"] or 0) for n, r in merged.items()]
    out["members"] = mem

    # logs
    lg = data.get("logs", pd.DataFrame())
    logs = []
    for _, r in lg.iterrows():
        legacy = to_int(r.get("GameNo"))
        ids = legacy_to_id.get(legacy, [])
        logs.append((py_dt(to_dt(pd.Series([r["日時"]]))[0]), text(r["操作"]),
                     ids[0] if len(ids) == 1 else None, legacy, text(r.get("詳細"))))
    out["logs"] = logs

    # fee_collections
    fc = data.get("fee_collections", pd.DataFrame())
    out["fee_collections"] = [
        (py_dt(to_dt(pd.Series([r["日時"]]))[0]), to_int(r["TableNo"], 1), map_last(to_int(r["LastGameNo"])),
         to_int(r["枚数"], 0), text(r.get("内訳")))
        for _, r in fc.iterrows()]

    # day_closings
    dc = data.get("day_closings", pd.DataFrame())
    out["day_closings"] = [
        (py_dt(to_dt(pd.Series([r["日時"]]))[0]), py_date(r["論理日付"]), text(r["種類"]), map_last(to_int(r["LastGameNo"])),
         to_int(r["回数"], 0), to_int(r["A客"], 0), to_int(r["B客"], 0), to_int(r["AS"], 0), to_int(r["BS"], 0), to_int(r["不明"], 0))
        for _, r in dc.iterrows()]

    # deleted_scores → deleted_games (消した回の中身は JSON で丸ごと)
    ds = data.get("deleted_scores", pd.DataFrame())
    snap_cols = [c for c in ds.columns if c not in ("削除日時", "削除の詳細")]
    out["deleted_games"] = [
        (py_dt(to_dt(pd.Series([r["削除日時"]]))[0]), text(r["削除の詳細"]),
         json.dumps({c: text(r[c]) for c in snap_cols}, ensure_ascii=False))
        for _, r in ds.iterrows()]

    # daily_profits (同じ日・時間帯が2回あれば後の行を使う)
    dp = {}
    for _, r in data.get("daily_profits", pd.DataFrame()).iterrows():
        d = py_date(r["Date"])
        if d is None:
            continue
        key = (d, text(r["TimeSlot"]))
        if key in dp:
            notes.append(f"daily_profits: {key[0]} {key[1]} が2回あったので後の行を使いました")
        dp[key] = (d, key[1], to_int(r["MixDiff"]), to_int(r["RealProfit"]))
    out["daily_profits"] = list(dp.values())

    # player_profits
    pp = {}
    for _, r in data.get("player_profits", pd.DataFrame()).iterrows():
        name, month = text(r["名前"]), text(r["年月"])[:7]
        if not name or not month:
            continue
        key = (name, month)
        if key in pp:
            notes.append(f"player_profits: {name} {month} が2回あったので後の行を使いました")
        pp[key] = (name, month, to_int(r["収支pt"], 0), text(col(data["player_profits"], "備考")[_]))
    out["player_profits"] = list(pp.values())

    # ratings (シートがあれば)
    rt = data.get("ratings", pd.DataFrame())
    out["ratings"] = [
        (text(r["名前"]), float(r["レート"] or 0), to_int(r["対局数"], 0), to_int(r["段位Index"], 0), to_int(r["段位pt"], 0))
        for _, r in rt.iterrows() if text(r.get("名前"))] if len(rt) else []
    return out, notes, sc


INSERTS = {
    "games": "INSERT INTO games (id, legacy_game_no, table_no, set_no, played_at, note, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s)",
    "game_seats": "INSERT INTO game_seats (game_id, seat, player_name, play_type, rank_no) VALUES (%s,%s,%s,%s,%s)",
    "members": "INSERT INTO members (name, play_type, registered_on, max_han, max_han_detail, max_han_on, yakuman_count) VALUES (%s,%s,%s,%s,%s,%s,%s)",
    "logs": "INSERT INTO logs (logged_at, action, game_id, legacy_game_no, detail) VALUES (%s,%s,%s,%s,%s)",
    "fee_collections": "INSERT INTO fee_collections (collected_at, table_no, last_game_id, chips, breakdown) VALUES (%s,%s,%s,%s,%s)",
    "day_closings": "INSERT INTO day_closings (closed_at, business_date, kind, last_game_id, games, a_guest, b_guest, a_staff, b_staff, unknown) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
    "deleted_games": "INSERT INTO deleted_games (deleted_at, detail, game_snapshot) VALUES (%s,%s,%s)",
    "daily_profits": "INSERT INTO daily_profits (business_date, time_slot, mix_diff, real_profit) VALUES (%s,%s,%s,%s)",
    "player_profits": "INSERT INTO player_profits (player_name, month, profit_pt, memo) VALUES (%s,%s,%s,%s)",
    "ratings": "INSERT INTO ratings (player_name, rate, games, dan_index, dan_pt) VALUES (%s,%s,%s,%s,%s)",
}
ORDER = ["games", "game_seats", "members", "logs", "fee_collections", "day_closings",
         "deleted_games", "daily_profits", "player_profits", "ratings"]


def reset_and_load(env, rows):
    c = connect(env, db=False)
    cur = c.cursor()
    db = env.get("TIDB_DATABASE") or "pine"
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db}` DEFAULT CHARSET utf8mb4")
    cur.execute(f"USE `{db}`")
    for t in TABLES:
        cur.execute(f"DROP TABLE IF EXISTS `{t}`")
    with open(SCHEMA, encoding="utf-8") as f:
        sql = "\n".join(l for l in f.read().splitlines() if not l.strip().startswith("--"))
    for stmt in sql.split(";"):
        if stmt.strip():
            cur.execute(stmt)
    c.commit()
    for t in ORDER:
        data = rows[t]
        for i in range(0, len(data), 2000):
            cur.executemany(INSERTS[t], data[i:i + 2000])
        c.commit()
        print(f"  {t}: {len(data)} 行")
    if rows["games"]:
        cur.execute(f"ALTER TABLE games AUTO_INCREMENT = {len(rows['games']) + 1}")
        c.commit()
    return c


def verify(c, rows, sc):
    cur = c.cursor()
    ok = True
    print("\n照らし合わせ:")
    for t in ORDER:
        cur.execute(f"SELECT COUNT(*) FROM `{t}`")
        n = cur.fetchone()[0]
        mark = "OK" if n == len(rows[t]) else "ちがう"
        ok &= n == len(rows[t])
        print(f"  {t}: シート {len(rows[t])} / MySQL {n}  {mark}")

    # 人ごとの打数・1着〜3着の回数
    sheet = Counter()
    for s in SEATS:
        for name, rk in zip(sc[f"{s}さん"].str.strip(), sc[f"{s}着順"]):
            sheet[(name, to_int(rk, 0))] += 1
    cur.execute("SELECT player_name, rank_no, COUNT(*) FROM game_seats GROUP BY player_name, rank_no")
    db = Counter({(n, r): k for n, r, k in cur.fetchall()})
    diff = {k for k in set(sheet) | set(db) if sheet[k] != db[k]}
    print(f"  人ごとの着順の回数 ({len({k[0] for k in sheet})} 人): {'OK' if not diff else f'{len(diff)} 件ちがう'}")
    ok &= not diff

    # 日ごと (日時の日付) の回数
    sheet_d = Counter(d.date() for d in sc["_dt"])
    cur.execute("SELECT DATE(played_at), COUNT(*) FROM games GROUP BY DATE(played_at)")
    db_d = Counter({d: k for d, k in cur.fetchall()})
    diff_d = {k for k in set(sheet_d) | set(db_d) if sheet_d[k] != db_d[k]}
    print(f"  日ごとの回数 ({len(sheet_d)} 日): {'OK' if not diff_d else f'{len(diff_d)} 日ちがう'}")
    ok &= not diff_d

    # 最初と最後の回の中身
    for gid in (1, len(rows["games"])):
        cur.execute("SELECT g.legacy_game_no, g.played_at, GROUP_CONCAT(CONCAT(s.seat,':',s.player_name,':',s.rank_no) ORDER BY s.seat) "
                    "FROM games g JOIN game_seats s ON s.game_id=g.id WHERE g.id=%s GROUP BY g.id", (gid,))
        print(f"  {gid} 番目の回: {cur.fetchone()}")
    return ok


def main():
    reset = "--reset" in sys.argv
    env = read_env()
    print("スプレッドシートを読んでいます…")
    data = read_sheets()
    for need in ("score", "members"):
        if need not in data:
            sys.exit(f"シート {need} がありません")
    rows, notes, sc = build(data)
    print("移す件数:")
    for t in ORDER:
        print(f"  {t}: {len(rows[t])}")
    for n in notes:
        print("  ※", n)
    if not reset:
        print("\n(読むだけでした。入れるときは --reset を付けて実行)")
        return
    print("\nMySQL の表を作り直して入れています…")
    c = reset_and_load(env, rows)
    ok = verify(c, rows, sc)
    c.close()
    print("\nすべて一致しました" if ok else "\n一致しないところがあります")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
