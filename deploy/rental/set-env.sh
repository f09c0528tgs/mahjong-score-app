#!/bin/bash
# データベースの接続情報 (このMacの web/.env.local) と入力アプリの合言葉を、サーバーに入れる。ユーザーが自分のターミナルで実行する。
#   bash deploy/rental/set-env.sh
set -euo pipefail
cd "$(dirname "$0")"; . ./config
set -a; . ../../web/.env.local; set +a
read -rsp "入力アプリの合言葉 (打っても画面には出ません): " KEY; echo
read -rsp "確認のため、もう一度: " KEY2; echo
[ -n "$KEY" ] && [ "$KEY" = "$KEY2" ] || { echo "合言葉が空か、2回が違います。もう一度実行してください"; exit 1; }
case "$KEY$TIDB_PASSWORD" in *"'"*) echo "' (アポストロフィ) は使えません"; exit 1;; esac
printf "%s='%s'\n" TIDB_HOST "$TIDB_HOST" TIDB_PORT "${TIDB_PORT:-4000}" TIDB_USER "$TIDB_USER" \
  TIDB_PASSWORD "$TIDB_PASSWORD" TIDB_DATABASE "${TIDB_DATABASE:-pine}" INPUT_KEY "$KEY" |
  ssh -i "$SSH_KEY" -p 10022 -o HostName="${SSH_IP:-$SSH_HOST}" -o HostKeyAlias="[$SSH_HOST]:10022" -o ConnectTimeout=15 -o IdentitiesOnly=yes "$SSH_USER@$SSH_HOST" \
    'umask 077; mkdir -p ~/pine-app; cat > ~/pine-app/env.new && mv ~/pine-app/env.new ~/pine-app/env'
echo "サーバーに入れました"
