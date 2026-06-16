import os
from functools import wraps

from flask import Flask, abort, jsonify
from flask_login import LoginManager, current_user, login_required
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", "sqlite:///online_exam.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_TAB_SWITCHES"] = int(os.getenv("MAX_TAB_SWITCHES", "3"))

    if config_overrides:
        app.config.update(config_overrides)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.questions import questions_bp
    from app.routes.exams import exams_bp
    from app.routes.attempts import attempts_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(questions_bp, url_prefix="/questions")
    app.register_blueprint(exams_bp, url_prefix="/exams")
    app.register_blueprint(attempts_bp, url_prefix="/attempts")

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.context_processor
    def inject_globals():
        return {"max_tab_switches": app.config["MAX_TAB_SWITCHES"]}

    return app


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)

        return wrapped

    return decorator


def student_required(f):
    return role_required("student")(f)


def instructor_required(f):
    return role_required("instructor", "admin")(f)


def admin_required(f):
    return role_required("admin")(f)
