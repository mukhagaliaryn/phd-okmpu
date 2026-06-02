"""add supervisors, split topic and order fields

Revision ID: 88a76ec1c35a
Revises: e18da06d366e
Create Date: 2026-05-31 02:46:46.031209

"""
import re
from datetime import datetime, timezone
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import text


revision = '88a76ec1c35a'
down_revision = 'e18da06d366e'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # 1. Создаём таблицу supervisors
    op.create_table('supervisors',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('full_name', sa.String(length=300), nullable=False),
        sa.Column('degree', sa.String(length=200), nullable=True),
        sa.Column('orcid', sa.String(length=200), nullable=True),
        sa.Column('scopus', sa.String(length=200), nullable=True),
        sa.Column('wos', sa.String(length=200), nullable=True),
        sa.Column('scholar', sa.String(length=200), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # 2. Добавляем новые колонки (пока НЕ удаляем старые)
    with op.batch_alter_table('candidates', schema=None) as batch_op:
        batch_op.add_column(sa.Column('topic_kz', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('topic_ru', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('topic_en', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('supervisor_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('order_number', sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column('order_date', sa.String(length=50), nullable=True))

    # 3. Перенос данных: topic → topic_ru
    conn.execute(text("UPDATE candidates SET topic_ru = topic WHERE topic IS NOT NULL"))

    # 4. Перенос данных: order_info → order_number + order_date
    rows = conn.execute(text("SELECT id, order_info FROM candidates WHERE order_info IS NOT NULL")).fetchall()
    for row in rows:
        oid, order_info = row[0], row[1]
        if not order_info:
            continue
        # Пробуем разбить "№ 145-П от 01.09.2023"
        m = re.match(r'^(.*?)\s+от\s+(\d.*)$', order_info.strip(), re.IGNORECASE)
        if m:
            num, date = m.group(1).strip(), m.group(2).strip()
        else:
            num, date = order_info.strip(), None
        conn.execute(text(
            "UPDATE candidates SET order_number = :num, order_date = :date WHERE id = :id"
        ), {'num': num, 'date': date, 'id': oid})

    # 5. Перенос данных: supervisor (строка) → supervisors таблица + supervisor_id
    now_str = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    sup_rows = conn.execute(text(
        "SELECT DISTINCT supervisor FROM candidates WHERE supervisor IS NOT NULL AND supervisor != ''"
    )).fetchall()

    sup_map = {}  # supervisor_string → id
    for (sup_str,) in sup_rows:
        # Вставляем руководителя
        conn.execute(text(
            "INSERT INTO supervisors (full_name, is_active, created_at) VALUES (:name, 1, :now)"
        ), {'name': sup_str.strip(), 'now': now_str})
        sup_id = conn.execute(text("SELECT last_insert_rowid()")).scalar()
        sup_map[sup_str.strip()] = sup_id

    # Обновляем supervisor_id у каждого кандидата
    for sup_str, sup_id in sup_map.items():
        conn.execute(text(
            "UPDATE candidates SET supervisor_id = :sid WHERE supervisor = :name"
        ), {'sid': sup_id, 'name': sup_str})

    # 6. Теперь удаляем старые колонки
    with op.batch_alter_table('candidates', schema=None) as batch_op:
        batch_op.create_foreign_key('fk_candidate_supervisor', 'supervisors', ['supervisor_id'], ['id'])
        batch_op.drop_column('order_info')
        batch_op.drop_column('topic')
        batch_op.drop_column('supervisor')


def downgrade():
    with op.batch_alter_table('candidates', schema=None) as batch_op:
        batch_op.add_column(sa.Column('supervisor', sa.VARCHAR(length=300), nullable=True))
        batch_op.add_column(sa.Column('topic', sa.VARCHAR(length=500), nullable=True))
        batch_op.add_column(sa.Column('order_info', sa.VARCHAR(length=300), nullable=True))
        batch_op.drop_constraint('fk_candidate_supervisor', type_='foreignkey')
        batch_op.drop_column('order_date')
        batch_op.drop_column('order_number')
        batch_op.drop_column('supervisor_id')
        batch_op.drop_column('topic_en')
        batch_op.drop_column('topic_ru')
        batch_op.drop_column('topic_kz')

    op.drop_table('supervisors')
