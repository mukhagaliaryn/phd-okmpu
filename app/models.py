from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(16), nullable=False, default='operator')
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    def is_operator(self):
        return self.role in ('admin', 'operator')

    def get_id(self):
        return str(self.id)

    def __repr__(self):
        return f'<User {self.username}>'


class Program(db.Model):
    __tablename__ = 'programs'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(300), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc))

    @property
    def full_name(self):
        return f'{self.code} — {self.title}'

    def __repr__(self):
        return f'<Program {self.code}>'


class Supervisor(db.Model):
    __tablename__ = 'supervisors'

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(300), nullable=False)
    degree = db.Column(db.String(200), nullable=True)
    orcid = db.Column(db.String(200), nullable=True)
    scopus = db.Column(db.String(200), nullable=True)
    wos = db.Column(db.String(200), nullable=True)
    scholar = db.Column(db.String(200), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc))

    @property
    def display_name(self):
        if self.degree:
            return f'{self.degree}, {self.full_name}'
        return self.full_name

    def __repr__(self):
        return f'<Supervisor {self.full_name}>'


# Таблица связи многие-ко-многим
candidate_supervisors = db.Table(
    'candidate_supervisors',
    db.Column('candidate_id', db.Integer, db.ForeignKey('candidates.id'), primary_key=True),
    db.Column('supervisor_id', db.Integer, db.ForeignKey('supervisors.id'), primary_key=True)
)


class Candidate(db.Model):
    __tablename__ = 'candidates'

    id = db.Column(db.Integer, primary_key=True)
    fio = db.Column(db.String(300), nullable=False)
    program = db.Column(db.String(300), nullable=False)

    # Тема на трёх языках
    topic_kz = db.Column(db.Text, nullable=True)
    topic_ru = db.Column(db.Text, nullable=True)
    topic_en = db.Column(db.Text, nullable=True)

    # Приказ — два поля
    order_number = db.Column(db.String(150), nullable=True)
    order_date = db.Column(db.String(50), nullable=True)

    # Статус защиты
    is_defended = db.Column(db.Boolean, nullable=False, default=False)
    defended_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Жетекшілер — many-to-many
    supervisors = db.relationship(
        'Supervisor',
        secondary=candidate_supervisors,
        backref=db.backref('candidates', lazy='dynamic'),
        lazy='select',
        order_by='Supervisor.full_name'
    )

    changelog = db.relationship('ChangeLog', backref='candidate', lazy='dynamic',
                                cascade='all, delete-orphan')

    @property
    def supervisor_obj(self):
        """Бірінші жетекші (артқа үйлесімділік үшін)."""
        return self.supervisors[0] if self.supervisors else None

    @property
    def topic_display(self):
        return self.topic_kz or self.topic_ru or self.topic_en or ''

    def __repr__(self):
        return f'<Candidate {self.fio}>'


class ChangeLog(db.Model):
    __tablename__ = 'changelog'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id'), nullable=False)
    field = db.Column(db.String(64), nullable=True)
    old_value = db.Column(db.Text, nullable=True)
    new_value = db.Column(db.Text, nullable=True)
    changed_by = db.Column(db.String(64), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False,
                          default=lambda: datetime.now(timezone.utc))
    action = db.Column(db.String(16), nullable=False)

    FIELD_LABELS = {
        'fio': 'Аты-жөні',
        'program': 'Білім беру бағдарламасы',
        'topic': 'Диссертация тақырыбы',
        'supervisor': 'Ғылыми жетекші',
        'supervisors': 'Ғылыми жетекшілер',
        'order_info': 'Бұйрықтың нөмірі мен күні',
        'topic_kz': 'Тақырып (қазақша)',
        'topic_ru': 'Тақырып (орысша)',
        'topic_en': 'Тақырып (ағылшынша)',
        'supervisor_id': 'Ғылыми жетекші',
        'order_number': 'Бұйрық нөмірі',
        'order_date': 'Бұйрық күні',
        'is_defended': 'Қорғау мәртебесі',
    }

    def field_label(self):
        return self.FIELD_LABELS.get(self.field, self.field or '')

    def __repr__(self):
        return f'<ChangeLog {self.id} {self.action}>'
