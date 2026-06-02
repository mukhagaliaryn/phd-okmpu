#!/usr/bin/env bash
# =============================================================
#  Установка на VPS с IPv6 (Ubuntu 22.04), без домена
#  Запуск: bash deploy/setup.sh
# =============================================================
set -euo pipefail

APP_DIR="/var/www/dissertation"
SERVICE="dissertation"
DB_NAME="dissertation"
DB_USER="dissertation"
DB_PASS="$(openssl rand -base64 18 | tr -d '=+/')"
SECRET_KEY="$(openssl rand -hex 32)"
REPO="https://github.com/Kuramys-Daulet/dissertation.git"

# Получаем IPv6 адрес сервера автоматически
IPV6=$(ip -6 addr show scope global | grep -oP '(?<=inet6 )[\da-f:]+' | head -1)
IPV6=${IPV6:-"localhost"}

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info() { echo -e "${GREEN}▶ $*${NC}"; }
warn() { echo -e "${YELLOW}⚠  $*${NC}"; }

# ── 1. Пакеты ────────────────────────────────────────────────
info "[1/8] Установка пакетов..."
apt-get update -qq
apt-get install -y -qq \
    python3.11 python3.11-venv python3-pip \
    nginx postgresql postgresql-contrib \
    git curl ufw

# ── 2. PostgreSQL ────────────────────────────────────────────
info "[2/8] Настройка PostgreSQL..."
systemctl enable --now postgresql

sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" \
    | grep -q 1 || sudo -u postgres psql -c "CREATE DATABASE $DB_NAME;"
sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='$DB_USER'" \
    | grep -q 1 || sudo -u postgres psql \
    -c "CREATE USER $DB_USER WITH PASSWORD '$DB_PASS';"
sudo -u postgres psql -c \
    "GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER; \
     ALTER DATABASE $DB_NAME OWNER TO $DB_USER;"

# ── 3. Код ───────────────────────────────────────────────────
info "[3/8] Клонирование репозитория..."
if [ -d "$APP_DIR/.git" ]; then
    git -C "$APP_DIR" pull
else
    git clone "$REPO" "$APP_DIR"
fi
mkdir -p /var/log/dissertation

# ── 4. Виртуальное окружение ─────────────────────────────────
info "[4/8] Python venv + зависимости..."
python3.11 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install --upgrade pip -q
"$APP_DIR/venv/bin/pip" install -r "$APP_DIR/requirements.txt" -q

# ── 5. .env ──────────────────────────────────────────────────
info "[5/8] Создание .env..."
ADMIN_PASS="Admin$(openssl rand -base64 6 | tr -d '=+/')"
cat > "$APP_DIR/.env" <<EOF
SECRET_KEY=$SECRET_KEY
DATABASE_URL=postgresql://$DB_USER:$DB_PASS@localhost:5432/$DB_NAME
ADMIN_USERNAME=admin
ADMIN_PASSWORD=$ADMIN_PASS
FLASK_ENV=production
EOF
chmod 640 "$APP_DIR/.env"

# ── 6. Миграции БД ───────────────────────────────────────────
info "[6/8] Миграции базы данных..."
cd "$APP_DIR"
FLASK_APP=run.py venv/bin/flask db upgrade

# ── 7. Права + systemd ───────────────────────────────────────
info "[7/8] Systemd-сервис..."
chown -R www-data:www-data "$APP_DIR" /var/log/dissertation
cp "$APP_DIR/deploy/dissertation.service" /etc/systemd/system/"$SERVICE".service
systemctl daemon-reload
systemctl enable "$SERVICE"
systemctl restart "$SERVICE"
sleep 2
systemctl is-active --quiet "$SERVICE" \
    || { warn "Сервис не запустился!"; journalctl -u "$SERVICE" -n 20; exit 1; }

# ── 8. Nginx ─────────────────────────────────────────────────
info "[8/8] Nginx..."
sed "s/YOUR_IPV6/$IPV6/g" "$APP_DIR/deploy/nginx.conf" \
    > /etc/nginx/sites-available/"$SERVICE"
ln -sf /etc/nginx/sites-available/"$SERVICE" \
       /etc/nginx/sites-enabled/"$SERVICE"
rm -f /etc/nginx/sites-enabled/default
# Включаем IPv6 в nginx
sed -i 's/^# *\(.*ipv6only\)/\1/' /etc/nginx/nginx.conf || true
nginx -t && systemctl reload nginx

# Firewall
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 80/tcp6 2>/dev/null || true
ufw --force enable

# ── Итог ─────────────────────────────────────────────────────
echo ""
echo "══════════════════════════════════════════════════"
echo -e "${GREEN}✔  Установка завершена успешно!${NC}"
echo ""
echo "  Адрес приложения:  http://[$IPV6]"
echo "  Логин admin:       admin"
echo "  Пароль admin:      $ADMIN_PASS"
echo "  Пароль БД:         $DB_PASS"
echo ""
warn "Сохраните пароли! Смените пароль admin после первого входа."
echo "══════════════════════════════════════════════════"
