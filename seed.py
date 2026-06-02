"""Добавление 7 тестовых записей. Запуск: python seed.py"""
from datetime import datetime, timezone, timedelta
from app import create_app, db
from app.models import Candidate, ChangeLog

CANDIDATES = [
    dict(
        fio='Асанов Бауыржан Серикович',
        program='8D01503 — Информатика',
        topic='Методы машинного обучения для анализа образовательных данных',
        supervisor='д.т.н., проф. Сейткали Марат Ержанович',
        order_info='№ 145-П от 01.09.2023',
        days_ago=5,
    ),
    dict(
        fio='Нурмаханова Алия Дауреновна',
        program='8D05401 — Химия',
        topic='Синтез и свойства новых координационных соединений переходных металлов',
        supervisor='д.х.н., проф. Жаксыбекова Гульнара Асановна',
        order_info='№ 212-П от 15.09.2023',
        days_ago=12,
    ),
    dict(
        fio='Кенжебаев Дамир Рустемович',
        program='8D07201 — Электроэнергетика',
        topic='Оптимизация режимов работы возобновляемых источников энергии в изолированных системах',
        supervisor='д.т.н., доц. Ахметов Тимур Болатович',
        order_info='№ 89-П от 10.09.2023',
        days_ago=20,
    ),
    dict(
        fio='Сейтжанова Камила Маратовна',
        program='8D03101 — История',
        topic='Советская национальная политика в Казахстане: региональный аспект (1920–1940 гг.)',
        supervisor='д.и.н., проф. Бекова Раушан Кайратовна',
        order_info='№ 301-П от 01.09.2022',
        days_ago=45,
    ),
    dict(
        fio='Оразов Ернар Болатович',
        program='8D06101 — Агрономия',
        topic='Влияние биостимуляторов на урожайность яровой пшеницы в засушливых условиях',
        supervisor='д.с.-х.н., проф. Темирбаев Серик Нурланович',
        order_info='№ 178-П от 05.09.2023',
        days_ago=8,
    ),
    dict(
        fio='Джаксыбекова Сабина Ерлановна',
        program='8D04101 — Математика',
        topic='Качественная теория нелинейных дифференциальных уравнений с запаздывающим аргументом',
        supervisor='д.ф.-м.н., проф. Утешев Руслан Аманович',
        order_info='№ 56-П от 01.03.2023',
        days_ago=60,
    ),
    dict(
        fio='Молдабеков Жандос Кайратович',
        program='8D07601 — Информационные системы',
        topic='Разработка архитектуры распределённых систем хранения данных на основе блокчейн-технологий',
        supervisor='д.т.н., доц. Смагулов Арман Бекович',
        order_info='№ 220-П от 20.09.2023',
        days_ago=2,
    ),
]

app = create_app()

with app.app_context():
    added = 0
    for data in CANDIDATES:
        if Candidate.query.filter_by(fio=data['fio']).first():
            print(f'  уже существует: {data["fio"]}')
            continue
        now = datetime.now(timezone.utc) - timedelta(days=data['days_ago'])
        c = Candidate(
            fio=data['fio'],
            program=data['program'],
            topic=data['topic'],
            supervisor=data['supervisor'],
            order_info=data['order_info'],
            created_at=now,
            updated_at=now,
        )
        db.session.add(c)
        db.session.flush()
        for field in ('fio', 'program', 'topic', 'supervisor', 'order_info'):
            db.session.add(ChangeLog(
                candidate_id=c.id,
                field=field,
                old_value=None,
                new_value=getattr(c, field),
                changed_by='seed',
                action='create',
                timestamp=now,
            ))
        added += 1
        print(f'  добавлен: {data["fio"]}')
    db.session.commit()
    print(f'\nГотово. Добавлено: {added} записей.')
