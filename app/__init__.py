from flask import Flask, session as flask_session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Жүйеге кіру қажет.'
    login_manager.login_message_category = 'warning'

    from app.main import bp as main_bp
    app.register_blueprint(main_bp)

    from app.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.candidates import bp as candidates_bp
    app.register_blueprint(candidates_bp, url_prefix='/candidates')

    from app.admin import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')

    @app.context_processor
    def inject_lang():
        from app.translations import TRANSLATIONS
        lang = 'kz'
        def t(key):
            return TRANSLATIONS['kz'].get(key, key)
        return dict(t=t, lang=lang)

    with app.app_context():
        _create_admin_if_needed(app)

    return app


def _create_admin_if_needed(app):
    from sqlalchemy import inspect as sa_inspect
    from sqlalchemy.exc import OperationalError
    from app.models import User
    try:
        inspector = sa_inspect(db.engine)
        if 'users' not in inspector.get_table_names():
            return
        if User.query.filter_by(role='admin').first():
            return
        admin = User(
            username=app.config['ADMIN_USERNAME'],
            full_name='Жүйе әкімшісі',
            role='admin',
            is_active=True,
        )
        admin.set_password(app.config['ADMIN_PASSWORD'])
        db.session.add(admin)
        db.session.commit()
        app.logger.info('Создан администратор по умолчанию: %s', admin.username)
    except OperationalError:
        pass


@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return db.session.get(User, int(user_id))
