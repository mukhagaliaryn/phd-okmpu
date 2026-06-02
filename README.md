# Реестр диссертационных работ — Zhanibekov University

Веб-приложение мониторинга докторских диссертаций ЮКПУ им. Өзбекәлі Жәнібеков.

## Стек
Python 3.11 · Flask · PostgreSQL · Gunicorn · Nginx · Ubuntu 22.04

---

## Быстрый старт (локальная разработка)

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # заполнить переменные
# Для локальной разработки использовать: DATABASE_URL=sqlite:///dissertation.db

flask db upgrade
python run.py
# → http://127.0.0.1:5000   логин: admin / пароль из .env
```

---

## Деплой на VPS (Ubuntu 22.04)

### Требования к серверу
- Ubuntu 22.04 LTS (минимум 1 CPU, 1 GB RAM, 10 GB диск)
- Root-доступ по SSH
- Домен или IP-адрес

### Шаг 1 — Подключитесь к серверу

```bash
ssh root@IP_АДРЕС_СЕРВЕРА
```

### Шаг 2 — Скачайте проект

```bash
git clone https://github.com/Kuramys-Daulet/dissertation.git /var/www/dissertation
cd /var/www/dissertation
```

### Шаг 3 — Настройте скрипт установки

Откройте файл и укажите ваш домен:
```bash
nano deploy/setup.sh
```
Измените строку:
```bash
DOMAIN="your-domain.com"   # ← ваш домен или IP
```

### Шаг 4 — Запустите установку

```bash
sudo bash deploy/setup.sh
```

Скрипт автоматически:
- Установит Python 3.11, Nginx, PostgreSQL
- Создаст базу данных и пользователя
- Создаст виртуальное окружение и установит зависимости
- Сгенерирует `.env` с паролями
- Применит миграции БД
- Настроит systemd-сервис (Gunicorn)
- Настроит Nginx
- Включит firewall (ufw)

В конце скрипт выведет **логин/пароль администратора** — сохраните их.

### Шаг 5 — Установите SSL (Let's Encrypt)

```bash
certbot --nginx -d your-domain.com
```

### Готово!

Приложение доступно на `https://your-domain.com`

---

## Управление на сервере

```bash
cd /var/www/dissertation

# Статус
sudo systemctl status dissertation

# Логи в реальном времени
sudo journalctl -u dissertation -f

# Обновить приложение (git pull + migrate + restart)
sudo bash deploy/update.sh

# Бэкап БД
sudo -u postgres pg_dump dissertation > backup_$(date +%Y%m%d).sql
```

Или через Makefile (если установлен `make`):
```bash
sudo make -f /var/www/dissertation/Makefile update
sudo make -f /var/www/dissertation/Makefile logs
sudo make -f /var/www/dissertation/Makefile backup
```

---

## Структура проекта

```
dissertation/
├── app/
│   ├── __init__.py          # фабрика приложения
│   ├── models.py            # User, Candidate, Program, ChangeLog
│   ├── decorators.py        # @operator_required, @admin_required
│   ├── translations.py      # RU / KZ переводы
│   ├── auth/                # авторизация
│   ├── main/                # главная страница + экспорт Excel
│   ├── candidates/          # CRUD докторантов
│   ├── admin/               # пользователи, программы, аудит
│   ├── static/              # CSS, логотип
│   └── templates/           # Jinja2-шаблоны
├── migrations/              # Alembic-миграции
├── deploy/
│   ├── setup.sh             # полная установка на VPS
│   ├── update.sh            # обновление без переустановки
│   ├── nginx.conf           # конфиг Nginx
│   └── dissertation.service # systemd unit
├── gunicorn.conf.py         # конфиг Gunicorn
├── Makefile                 # команды управления
├── config.py
├── run.py                   # запуск для разработки
├── wsgi.py                  # точка входа для Gunicorn
└── requirements.txt
```

---

## Роли

| Действие | Гость | Оператор | Администратор |
|---|---|---|---|
| Просмотр реестра и карточек | ✅ | ✅ | ✅ |
| Добавление / редактирование | ❌ | ✅ | ✅ |
| Удаление докторанта | ❌ | ❌ | ✅ |
| Управление программами | ❌ | ❌ | ✅ |
| Журнал аудита | ❌ | ❌ | ✅ |
| Управление пользователями | ❌ | ❌ | ✅ |

---

**Разработчик:** [kuramys.daulet](mailto:kuramys.daulet@okmpu.kz)
