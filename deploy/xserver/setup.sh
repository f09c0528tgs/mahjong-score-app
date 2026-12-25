#!/bin/bash
# XServer VPS (Ubuntu 24.04) の最初の準備。サーバーの上で、root で1回だけ実行する。
#   bash setup.sh score.example.com
set -euo pipefail
DOMAIN="${1:?使い方: bash setup.sh アプリの住所 (例 score.example.com)}"
[[ "$DOMAIN" =~ ^[a-z0-9.-]+\.[a-z]+$ ]] || { echo "住所の形が正しくありません: $DOMAIN"; exit 1; }
[ "$(id -u)" = 0 ] || { echo "root で実行してください"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y ca-certificates curl gnupg caddy ufw unattended-upgrades

# Node.js 24 (アプリを動かす土台)
if ! /usr/bin/node -v 2>/dev/null | grep -q '^v24\.'; then
  curl -fsSL https://deb.nodesource.com/gpgkey/nodesource.gpg.key | gpg --dearmor --yes -o /usr/share/keyrings/nodesource.gpg
  echo "deb [signed-by=/usr/share/keyrings/nodesource.gpg] https://deb.nodesource.com/node_24.x nodistro main" > /etc/apt/sources.list.d/nodesource.list
  apt-get update
  apt-get install -y nodejs
fi

# メモリが足りないときの予備 (2GB)
if [ -z "$(swapon --show --noheadings)" ]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# アプリ専用のユーザー (管理者の権限は無い) と置き場所
id pine >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin pine
install -d -o pine -g pine /srv/pine-score /srv/pine-score/releases
if [ ! -e /srv/pine-score/env ]; then
  printf '%s\n' "TIDB_HOST=''" "TIDB_PORT='4000'" "TIDB_USER=''" "TIDB_PASSWORD=''" "TIDB_DATABASE='pine'" "INPUT_KEY=''" > /srv/pine-score/env
fi
chown root:pine /srv/pine-score/env && chmod 640 /srv/pine-score/env

install -m 644 "$HERE/pine-score.service" /etc/systemd/system/pine-score.service
systemctl daemon-reload && systemctl enable pine-score

# Caddy: 外からの入口。https の証明書は自動で取り、自動で更新する
cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
	encode gzip
	reverse_proxy 127.0.0.1:3000
}
CADDY
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
systemctl enable caddy && systemctl restart caddy

# 開ける入口は SSH・http・https だけ。安全対策の更新は自動
ufw allow OpenSSH && ufw allow 80/tcp && ufw allow 443/tcp && ufw --force enable
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades

echo "準備ができました。次は: nano /srv/pine-score/env で接続情報と合言葉を入れる"
