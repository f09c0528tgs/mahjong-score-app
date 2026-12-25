#!/bin/bash
# データベースを TiDB Cloud からエックスサーバーの MySQL へ移す。Mac で実行する (先に deploy.sh と set-db.sh)。
#   move-db.sh rehearse … 写して照らし合わせ、別の番号でアプリを試す (公開中のアプリは TiDB のまま)
#   move-db.sh switch   … アプリを止め、写し直して照らし合わせ、MySQL に切りかえて動かす。1回だけ。だれも入力していないときに行う
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; . "$HERE/config"
MODE="${1:-}"; case "$MODE" in rehearse|switch) ;; *) echo "rehearse か switch を指定してください"; exit 1;; esac
SSH=(ssh -i "$SSH_KEY" -p 10022 -o HostName="${SSH_IP:-$SSH_HOST}" -o HostKeyAlias="[$SSH_HOST]:10022" -o ConnectTimeout=15 -o IdentitiesOnly=yes -o BatchMode=yes "$SSH_USER@$SSH_HOST")
COPYFILE_DISABLE=1 tar --no-xattrs -cz -C "$HERE" copy-db.mjs -C "$HERE/../../web/db" schema.sql views.sql |
  "${SSH[@]}" 'umask 077; mkdir -p ~/pine-app/tools && tar -xz -C ~/pine-app/tools'
"${SSH[@]}" bash -s -- "$MODE" <<'REMOTE'
set -euo pipefail
umask 077
ROOT="$HOME/pine-app"; . "$ROOT/settings"; cd "$ROOT/tools"
[ -f "$ROOT/db.env" ] || { echo "先に set-db.sh を実行してください"; exit 1; }
if grep -q '^DB_DATABASE=' "$ROOT/env"; then echo "もう切りかえてあります。写し直すと新しい成績が消えるので、何もしません"; exit 1; fi
if [ ! -d node_modules/mysql2 ]; then
  export PATH="$(dirname "$NODE"):$PATH"
  npm install --no-audit --no-fund --silent mysql2@3.27.0 @tidbcloud/serverless@0.3.0 </dev/null
fi
copy() { ( set -a; . "$ROOT/env"; . "$ROOT/db.env"; set +a; "$NODE" copy-db.mjs "$1" ) </dev/null; }

if [ "$1" = rehearse ]; then
  copy copy
  T="$ROOT/trial"; mkdir -p "$T"; ln -sfn "$(readlink "$ROOT/current")" "$T/current"
  rm -f "$T/env"; cat "$ROOT/env" "$ROOT/db.env" > "$T/env"; cp "$ROOT/pine.sh" "$T/"
  sed "s/^PORT=.*/PORT=$((PORT + 1))/" "$ROOT/settings" > "$T/settings"
  bash "$T/pine.sh" start
  ok=1; n=0
  # 新旧のページの中身が同じか (毎回変わる部品の番号などは除いて比べる)
  body() { curl -fsS -m 60 "http://127.0.0.1:$1$2" | sed -E 's/<script[^>]*>[^<]*<\/script>//g; s/<[^>]*>/\n/g' | grep -v '^[[:space:]]*$' | sort; }
  for p in /personal /ranking /history /monthly /sheets /profitpt /versus2 /versus3; do
    a="$(body "$PORT" "$p")" || a=NG1; b="$(body "$((PORT + 1))" "$p")" || b=NG2
    if [ "$a" = "$b" ]; then n=$((n + 1)); echo "○ 同じ内容 $p ($(wc -l <<< "$a")行)"; else ok=; echo "✗ 違う内容 $p"; diff <(echo "$a") <(echo "$b") | head -6; fi
  done
  bash "$T/pine.sh" stop >/dev/null; rm -f "$T/env"
  [ -n "$ok" ] && echo "練習は成功です" || exit 1
else
  bash "$ROOT/pine.sh" stop
  if ! copy copy || ! copy verify; then bash "$ROOT/pine.sh" start; echo "切りかえを中止しました (TiDB のまま)"; exit 1; fi
  cp -p "$ROOT/env" "$ROOT/backup/env.tidb"
  { cat "$ROOT/env"; cat "$ROOT/db.env"; } > "$ROOT/env.new" && mv "$ROOT/env.new" "$ROOT/env"
  if ! bash "$ROOT/pine.sh" start; then
    cp -p "$ROOT/backup/env.tidb" "$ROOT/env"; bash "$ROOT/pine.sh" start; echo "起動できないので TiDB に戻しました"; exit 1
  fi
  echo "MySQL に切りかえました"
fi
REMOTE
