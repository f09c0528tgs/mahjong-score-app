#!/bin/bash
# アプリを XServer VPS に公開する。Mac で実行する (コミット済みの内容だけが送られる)。
#   bash deploy/xserver/deploy.sh SSHの接続名
set -euo pipefail
HOST="${1:?使い方: bash deploy/xserver/deploy.sh SSHの接続名}"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
REL="$(date +%Y%m%d-%H%M%S)-$(git rev-parse --short HEAD)"
echo "公開する内容: $(git log -1 --format='%h %s')"

git archive HEAD web | ssh "$HOST" "set -e; mkdir /srv/pine-score/releases/$REL; tar -x -C /srv/pine-score/releases/$REL; chown -R pine:pine /srv/pine-score/releases/$REL"
ssh "$HOST" bash -s -- "$REL" <<'REMOTE'
set -euo pipefail
ROOT=/srv/pine-score; NEW="$ROOT/releases/$1"
# 合言葉が空だと入力画面がだれでも開けてしまうので、空なら公開しない
for k in TIDB_HOST TIDB_USER TIDB_PASSWORD INPUT_KEY; do
  grep -Eq "^$k='[^']+'\$" "$ROOT/env" || { echo "$ROOT/env の $k が空か、'...' で囲まれていません"; exit 1; }
done
ln -s "$ROOT/env" "$NEW/web/.env.production.local"
runuser -u pine -- env HOME=/home/pine bash -c 'cd "$1" && npm ci && npm run build' _ "$NEW/web" </dev/null

OLD="$(readlink "$ROOT/current" || true)"
ln -sfn "$NEW" "$ROOT/current"
systemctl restart pine-score
ok=
for _ in $(seq 30); do
  sleep 1
  if curl -fsS -o /dev/null http://127.0.0.1:3000/ 2>/dev/null; then ok=1; break; fi
done
if [ -n "$ok" ] && [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/input)" != 404 ]; then
  echo "合言葉なしで入力画面が開けてしまいます"; ok=
fi
if [ -z "$ok" ]; then
  journalctl -u pine-score -n 30 --no-pager
  if [ -n "$OLD" ]; then
    ln -sfn "$OLD" "$ROOT/current"; systemctl restart pine-score; echo "うまく動かないので、前の版に戻しました"
  else
    systemctl stop pine-score; echo "うまく動かないので、止めました"
  fi
  exit 1
fi
# 古い版は3つだけ残す
ls -1dt "$ROOT"/releases/*/ | tail -n +4 | xargs -r rm -rf --
echo "公開しました: $1"
REMOTE
