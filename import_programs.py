"""
Импортирует уникальные программы из существующих записей кандидатов.
Запуск: python import_programs.py
"""
import re
from app import create_app, db
from app.models import Candidate, Program

app = create_app()

with app.app_context():
    existing_codes = {p.code for p in Program.query.all()}
    added = 0

    for (program_str,) in db.session.query(Candidate.program).distinct():
        if not program_str:
            continue

        # Пытаемся разбить "8D01503 — Информатика" на код и название
        m = re.match(r'^(\S+)\s*[—\-–]+\s*(.+)$', program_str.strip())
        if m:
            code  = m.group(1).strip()
            title = m.group(2).strip()
        else:
            # Нет разделителя — весь текст как название, код = порядковый номер
            code  = f'PROG{added + 1:03d}'
            title = program_str.strip()

        if code in existing_codes:
            print(f'  пропущен (уже есть): {code} — {title}')
            continue

        prog = Program(code=code, title=title, is_active=True)
        db.session.add(prog)
        existing_codes.add(code)
        added += 1
        print(f'  добавлена: {code} — {title}')

    db.session.commit()
    print(f'\nГотово. Импортировано программ: {added}')
