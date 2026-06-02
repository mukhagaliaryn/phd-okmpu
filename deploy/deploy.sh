#!/bin/bash
# Скрипт первоначального развёртывания на VPS (Ubuntu/Debian)
# Запускать от root или через sudo

set -e

APP_DIR="/var/www/dissertation"
SERVICE="dissertation"

echo "=== 1. Обновление пакетов ==="
apt-get update -q
apt-get install -y python3.11 python3.11-venv python3-pip nginx postgresql postgresql-contrib

echo "=== 2. Создание директорий ==="
mkdir -p "$APP_DIR"
mkdir -p /var/log/dissertation

echo "=== 3. Копирование файлов проекта ==="
# Предполагается, что файлы уже загружены в $APP_DIR (git clone или rsync)
# git clone <repo_url> "$APP_DIR"

echo "=== 4. Виртуальное окружение ==="
cd "$APP_DIR"
python3.11 -m venv venv
venv/bin/pip install --upgrade pip
venv/bin/pip install -r requirements.txt

echo "=== 5. Проверка .env ==="
if [ ! -f "$APP_DIR/.env" ]; then
    echo "ОШИБКА: файл .env не найден в $APP_DIR"
    echo "Создайте его по образцу .env.example и повторите."
    exit 1
fi

echo "=== 6. Миграции БД ==="
cd "$APP_DIR"
venv/bin/flask db upgrade

echo "=== 7. Права на директории ==="
chown -R www-data:www-data "$APP_DIR" /var/log/dissertation

echo "=== 8. Systemd-сервис ==="
cp deploy/dissertation.service /etc/systemd/system/"$SERVICE".service
systemctl daemon-reload
systemctl enable "$SERVICE"
systemctl restart "$SERVICE"

echo "=== 9. Nginx ==="
cp deploy/nginx.conf /etc/nginx/sites-available/"$SERVICE"
ln -sf /etc/nginx/sites-available/"$SERVICE" /etc/nginx/sites-enabled/"$SERVICE"
nginx -t && systemctl reload nginx

echo ""
echo "=== Готово! ==="
echo "Приложение запущено. Откройте браузер и проверьте."
echo "Войдите под учётной записью из переменных ADMIN_USERNAME / ADMIN_PASSWORD"
echo "и немедленно смените пароль администратора."
