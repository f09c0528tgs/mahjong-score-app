#!/bin/bash
# 組み立てたアプリを、エックスサーバーのレンタルサーバーに公開する。Mac で実行する。
#   bash deploy/rental/deploy.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; . "$HERE/config"
OUT="${PINE_BUILD:-}"
if [ -z "$OUT" ]; then OUT="$(mktemp -d)"; trap 'rm -rf "$OUT"' EXIT; bash "$HERE/build.sh" "$OUT"; fi
REL="$(date +%Y%m%d-%H%M%S)-$(cat "$OUT/version")"
SSH=(ssh -i "$SSH_KEY" -p 10022 -o HostName="${SSH_IP:-$SSH_HOST}" -o HostKeyAlias="[$SSH_HOST]:10022" -o ConnectTimeout=15 -o IdentitiesOnly=yes -o BatchMode=yes "$SSH_USER@$SSH_HOST")

echo "送っています: $REL"
"${SSH[@]}" "umask 077; mkdir -p ~/pine-app/releases/$REL && tar -xz -C ~/pine-app/releases/$REL" < "$OUT/app.tar.gz"
"${SSH[@]}" 'cat > ~/pine-app/pine.sh.new && chmod 700 ~/pine-app/pine.sh.new && mv ~/pine-app/pine.sh.new ~/pine-app/pine.sh' < "$HERE/pine.sh"
sed "s/__PORT__/$PORT/" "$HERE/htaccess" | "${SSH[@]}" 'cat > ~/pine-app/htaccess'
"${SSH[@]}" bash -s -- "$REL" "$DOMAIN" "$PORT" <<'REMOTE'
set -euo pipefail
ROOT="$HOME/pine-app"; NEW="$ROOT/releases/$1"; WEB="$HOME/$2/public_html"; PORT="$3"
NODE_V=v24.13.0; NODE_SHA=e798599612f4bb71333a3397ab0d095fd62214e115aea45aa858a145fc72d67e
NODE="$ROOT/node-$NODE_V-linux-x64/bin/node"
umask 077
if [ ! -x "$NODE" ]; then
  cd "$ROOT"; curl -fsS -o node.tar.xz "https://nodejs.org/dist/$NODE_V/node-$NODE_V-linux-x64.tar.xz"
  echo "$NODE_SHA  node.tar.xz" | sha256sum -c --quiet
  tar -xJf node.tar.xz; rm node.tar.xz
fi
echo "Node.js $("$NODE" -v)"
printf 'PORT=%s\nNODE=%q\n' "$PORT" "$NODE" > "$ROOT/settings"
if [ ! -f "$ROOT/env" ]; then echo "ファイルを置きました。次に set-env.sh で接続情報を入れてから、もう一度 deploy.sh を実行してください"; exit 3; fi

# 公開中のものを止める前に、別の番号で新しい版を試す (書き込みの無いページだけを開く)
T="$ROOT/trial"; mkdir -p "$T"; ln -sfn "$NEW" "$T/current"; ln -sf "$ROOT/env" "$T/env"; cp "$ROOT/pine.sh" "$T/pine.sh"
printf 'PORT=%s\nNODE=%q\n' "$((PORT + 1))" "$NODE" > "$T/settings"
ok=1; bash "$T/pine.sh" start || ok=
code() { curl -s -m 30 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$((PORT + 1))$1"; }
if [ -n "$ok" ]; then
  [ "$(code /personal)" = 200 ] || { echo "成績のページが開きません"; ok=; }
  [ "$(code /input)" = 404 ] || { echo "合言葉なしで入力画面が開けてしまいます"; ok=; }
fi
bash "$T/pine.sh" stop >/dev/null
[ -n "$ok" ] || { echo "新しい版がうまく動かないので、公開しませんでした (今の版はそのまま)"; exit 1; }

# 切りかえ (画面の部品を先に置く)
mkdir -p "$ROOT/backup"
umask 022
mkdir -p "$WEB/_next/static"; cp -R "$NEW/.next/static/." "$WEB/_next/static/"
chmod -R u+rwX,go+rX "$WEB/_next"   # Web の受付ソフトが読めるようにする (無いと見た目が崩れる)
umask 077
OLD="$(readlink "$ROOT/current" || true)"
ln -sfn "$NEW" "$ROOT/current"
if ! bash "$ROOT/pine.sh" restart; then
  if [ -n "$OLD" ]; then ln -sfn "$OLD" "$ROOT/current"; bash "$ROOT/pine.sh" restart; echo "前の版に戻しました"; fi
  exit 1
fi

# 入口の設定。最初の状態は backup に残す
if [ -f "$WEB/.htaccess" ] && [ ! -f "$ROOT/backup/htaccess.first" ]; then cp -p "$WEB/.htaccess" "$ROOT/backup/htaccess.first"; fi
for f in index.html default_page.png; do if [ -f "$WEB/$f" ]; then mv "$WEB/$f" "$ROOT/backup/"; fi; done
cp "$ROOT/htaccess" "$WEB/.htaccess.new"; chmod 644 "$WEB/.htaccess.new"; mv "$WEB/.htaccess.new" "$WEB/.htaccess"

# 見張り (5分ごと)。ほかの cron の設定は残す
LINE="*/5 * * * * /bin/bash $ROOT/pine.sh watch >/dev/null 2>&1"
{ crontab -l 2>/dev/null | grep -vF "$ROOT/pine.sh watch" || true; echo "$LINE"; } | crontab -

# 古い版は3つだけ残す
ls -1dt "$ROOT"/releases/*/ | tail -n +4 | while read -r d; do rm -rf -- "$d"; done
find "$WEB/_next/static" -type f -mtime +60 -delete
bash "$ROOT/pine.sh" status
REMOTE
# 外から見て、ページと見た目の部品が開けるかを確かめる
HTML="$(curl -fsS -m 30 "https://$DOMAIN/")" || { echo "https://$DOMAIN が開きません"; exit 1; }
for f in $(grep -oE '/_next/static/[^"\\]+\.(css|js)' <<< "$HTML" | sort -u); do
  curl -fsS -m 30 -o /dev/null "https://$DOMAIN$f" || { echo "見た目の部品が開きません: $f"; exit 1; }
done
echo "公開しました: https://$DOMAIN"
