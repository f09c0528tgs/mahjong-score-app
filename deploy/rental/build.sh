#!/bin/bash
# アプリを Mac で組み立て、サーバーに送る形にまとめる (コミット済みの内容だけ)。
#   bash deploy/rental/build.sh 出力先フォルダ
set -euo pipefail
OUT="${1:?出力先フォルダを指定してください}"
REPO="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
[ -f "$REPO/web/.env.local" ] || { echo "web/.env.local がありません"; exit 1; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if [ "${PINE_WORKTREE:-}" = 1 ]; then # コミット前の内容で試すとき (.gitignore のものは入らない)
  (cd "$REPO" && git ls-files -co --exclude-standard -z web | COPYFILE_DISABLE=1 tar --no-xattrs --null -T - -c) | tar -x -C "$TMP"
  VERSION="$(git -C "$REPO" rev-parse --short HEAD)-wip"
else
  git -C "$REPO" archive HEAD web | tar -x -C "$TMP"
  VERSION="$(git -C "$REPO" rev-parse --short HEAD)"
fi
cd "$TMP/web"
# 必要な部品だけにまとめる指定を、組み立て用の写しにだけ足す (Render 用の設定は変えない)
sed -i.bak 's/^  cacheComponents: true,$/&\n  output: "standalone",/' next.config.ts
grep -q 'output: "standalone"' next.config.ts || { echo "next.config.ts の形が変わったので、build.sh を直してください"; exit 1; }
npm ci --no-audit --no-fund
( set -a; . "$REPO/web/.env.local"; set +a; npm run build )
APP=.next/standalone
[ -f "$APP/server.js" ] || { echo "server.js ができていません"; exit 1; }
cp -R public "$APP/public"
cp -R .next/static "$APP/.next/static"
rm -rf "$APP"/node_modules/@img "$APP"/node_modules/sharp   # Mac 専用の画像の部品 (このアプリでは使わない)
# 接続情報と Mac 専用の部品が混ざっていないことを確かめる
find "$APP" -name '.env*' -delete
if find "$APP" -name '*.node' | grep .; then echo "Mac 専用の部品が混ざっています"; exit 1; fi
PW="$(set -a; . "$REPO/web/.env.local"; printf %s "$TIDB_PASSWORD")"
[ -n "$PW" ] || { echo "TIDB_PASSWORD が読めません"; exit 1; }
if grep -rqF -f <(printf '%s\n' "$PW") "$APP"; then echo "接続情報が混ざっています。送りません"; exit 1; fi
mkdir -p "$OUT"
COPYFILE_DISABLE=1 tar --no-xattrs -czf "$OUT/app.tar.gz" -C "$APP" .
echo "$VERSION" > "$OUT/version"
echo "できました: $(du -h "$OUT/app.tar.gz" | cut -f1) (版 $(cat "$OUT/version"))"
