#!/usr/bin/env bash
# Обновление уже установленного приложения
# Запуск: sudo bash deploy/update.sh
set -euo pipefail

APP_DIR="/var/www/dissertation"
SERVICE="dissertation"

echo "▶ Получение изменений из GitHub..."
git -C "$APP_DIR" pull

echo "▶ Обновление зависимостей..."
"$APP_DIR/venv/bin/pip" install -r "$APP_DIR/requirements.txt" -q

echo "▶ Применение миграций..."
cd "$APP_DIR" && FLASK_APP=run.py venv/bin/flask db upgrade

echo "▶ Перезапуск сервиса..."
systemctl restart "$SERVICE"
sleep 2
systemctl is-active --quiet "$SERVICE" \
    && echo "✔ Готово! Сервис работает." \
    || { echo "❌ Ошибка! Лог:"; journalctl -u "$SERVICE" -n 30; exit 1; }
