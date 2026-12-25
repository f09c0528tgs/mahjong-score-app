#!/bin/bash
# アプリの起動・停止・見張り。サーバーの ~/pine-app/pine.sh に置く。
#   pine.sh start | stop | restart | status | watch
# watch は cron が5分ごとに呼ぶ (止まっていたら起動する)。stop で止めたあとは、start するまで watch も起動しない。
set -uo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
. "$ROOT/settings"   # PORT と NODE
PIDFILE="$ROOT/run/pid"; LOG="$ROOT/run/app.log"; STOPPED="$ROOT/run/stopped"
mkdir -p "$ROOT/run"; chmod 700 "$ROOT/run"

# 同時に2つ動かさない (flock が無い Mac での試しのときは省く)
if [ "${1:-}" != status ] && command -v flock >/dev/null; then
  exec 9>"$ROOT/run/lock"
  if [ "${1:-}" = watch ]; then flock -n 9 || exit 0; else flock -w 60 9 || { echo "ほかの操作が終わりません"; exit 1; }; fi
fi

pid() { # 動いているアプリの番号 (別のプログラムの番号なら無視する)
  local p; p="$(cat "$PIDFILE" 2>/dev/null)" || return 1
  [ -n "$p" ] && ps -o command= -p "$p" 2>/dev/null | grep -Eq 'next-server|server\.js' && echo "$p"
}
healthy() { curl -fsS -m 15 -o /dev/null "http://127.0.0.1:$PORT/" 2>/dev/null; }

start() {
  if pid >/dev/null; then echo "もう動いています"; return 0; fi
  # 合言葉が空だと入力画面がだれでも開けてしまうので、空なら起動しない
  local need="TIDB_HOST TIDB_USER TIDB_PASSWORD"
  grep -q '^DB_DATABASE=' "$ROOT/env" 2>/dev/null && need="DB_USER DB_PASSWORD DB_DATABASE"
  for k in $need INPUT_KEY; do
    grep -Eq "^$k='[^']+'\$" "$ROOT/env" || { echo "env の $k が空か、'...' で囲まれていません"; return 1; }
  done
  [ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 5000000 ] && mv -f "$LOG" "$LOG.old"
  (
    set -a; . "$ROOT/env"; set +a
    export NODE_ENV=production HOSTNAME=127.0.0.1 PORT NODE_OPTIONS=--max-old-space-size=256
    cd "$ROOT/current" || exit 1
    echo "== 起動 $(date '+%F %T')" >> "$LOG"
    nohup "$NODE" server.js >> "$LOG" 2>&1 < /dev/null 9>&- &
    echo $! > "$PIDFILE"
  )
  for _ in $(seq 20); do
    sleep 1
    pid >/dev/null || break
    if healthy; then echo "起動しました"; return 0; fi
  done
  echo "起動できませんでした"; tail -n 15 "$LOG"; stop; return 1
}
stop() {
  local p; p="$(pid)" || { rm -f "$PIDFILE"; return 0; }
  kill "$p" 2>/dev/null
  for _ in $(seq 10); do kill -0 "$p" 2>/dev/null || break; sleep 1; done
  kill -9 "$p" 2>/dev/null
  rm -f "$PIDFILE"
}

case "${1:-}" in
  start)   rm -f "$STOPPED"; start ;;
  stop)    touch "$STOPPED"; stop; echo "止めました" ;;
  restart) rm -f "$STOPPED"; stop; start ;;
  watch)
    [ -e "$STOPPED" ] && exit 0
    healthy && exit 0
    sleep 5; healthy && exit 0
    echo "== 見張り: 応答がないので起動し直します $(date '+%F %T')" >> "$LOG"
    stop; start >> "$LOG" 2>&1 ;;
  status)
    if p="$(pid)" && healthy; then echo "動いています (メモリ $(( $(ps -o rss= -p "$p") / 1024 ))MB)"; else echo "止まっています"; exit 1; fi ;;
  *) echo "使い方: pine.sh start|stop|restart|status|watch"; exit 1 ;;
esac
