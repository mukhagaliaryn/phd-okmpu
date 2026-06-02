APP_DIR := /var/www/dissertation
SERVICE := dissertation
PYTHON  := $(APP_DIR)/venv/bin/python
FLASK   := FLASK_APP=run.py $(APP_DIR)/venv/bin/flask
PIP     := $(APP_DIR)/venv/bin/pip

.PHONY: help update restart stop status logs migrate shell backup ssl

help:
	@echo ""
	@echo "  Команды управления Dissertation Registry"
	@echo "  ─────────────────────────────────────────"
	@echo "  make update    — git pull + pip install + migrate + restart"
	@echo "  make restart   — перезапустить сервис"
	@echo "  make stop      — остановить сервис"
	@echo "  make status    — статус сервиса"
	@echo "  make logs      — live-лог приложения"
	@echo "  make migrate   — применить миграции БД"
	@echo "  make shell     — Flask shell (REPL)"
	@echo "  make backup    — дамп PostgreSQL"
	@echo "  make ssl       — установить/обновить SSL (certbot)"
	@echo ""

update:
	@echo "▶ Обновление приложения..."
	cd $(APP_DIR) && git pull
	$(PIP) install -r $(APP_DIR)/requirements.txt -q
	cd $(APP_DIR) && $(FLASK) db upgrade
	systemctl restart $(SERVICE)
	@echo "✔ Обновление завершено"
	@$(MAKE) status

restart:
	systemctl restart $(SERVICE)
	@$(MAKE) status

stop:
	systemctl stop $(SERVICE)

status:
	systemctl status $(SERVICE) --no-pager -l

logs:
	journalctl -u $(SERVICE) -f --no-pager

migrate:
	cd $(APP_DIR) && $(FLASK) db upgrade

shell:
	cd $(APP_DIR) && $(FLASK) shell

backup:
	@BACKUP_FILE="/var/backups/dissertation_$$(date +%Y%m%d_%H%M%S).sql.gz"; \
	sudo -u postgres pg_dump dissertation | gzip > $$BACKUP_FILE; \
	echo "✔ Дамп сохранён: $$BACKUP_FILE"

ssl:
	@echo "Введите домен, например: certbot --nginx -d your-domain.com"
	@read -p "Домен: " domain && certbot --nginx -d $$domain
