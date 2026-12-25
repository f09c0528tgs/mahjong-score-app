#!/bin/bash
# エックスサーバーの MySQL のパスワードを、サーバーに入れる。ユーザーが自分のターミナルで実行する。
#   bash deploy/rental/set-db.sh
# これだけではアプリの使うデータベースは変わらない (切りかえは move-db.sh switch)。
set -euo pipefail
cd "$(dirname "$0")"; . ./config
read -rsp "MySQLユーザーのパスワード (打っても画面には出ません): " PW; echo
[ -n "$PW" ] || { echo "パスワードが空です"; exit 1; }
case "$PW" in *"'"*) echo "' (アポストロフィ) は使えません。XServer の画面で別のパスワードに変えてください"; exit 1;; esac
printf "%s='%s'\n" DB_SOCKET /var/lib/mysql/mysql.sock DB_USER "$DB_USER" DB_PASSWORD "$PW" DB_DATABASE "$DB_NAME" |
  ssh -i "$SSH_KEY" -p 10022 -o HostName="${SSH_IP:-$SSH_HOST}" -o HostKeyAlias="[$SSH_HOST]:10022" -o ConnectTimeout=15 -o IdentitiesOnly=yes "$SSH_USER@$SSH_HOST" '
    umask 077; cat > ~/pine-app/db.env.new; set -a; . ~/pine-app/db.env.new; set +a
    if MYSQL_PWD="$DB_PASSWORD" mysql --no-defaults -S "$DB_SOCKET" -u "$DB_USER" "$DB_DATABASE" -e "SELECT 1" >/dev/null; then
      mv ~/pine-app/db.env.new ~/pine-app/db.env; echo "つながりました。サーバーに入れました"
    else rm -f ~/pine-app/db.env.new; echo "つながりません。パスワードと、データベースへのアクセス権を確かめてください"; exit 1; fi'
