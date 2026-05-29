import os
from datetime import datetime
from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, AnonymousUserMixin
from config import SECRET_KEY, SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS, UPLOAD_FOLDER

db = SQLAlchemy()
login_manager = LoginManager()


class AnonymousUser(AnonymousUserMixin):
    def is_admin(self):
        return False


login_manager.anonymous_user = AnonymousUser
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录后再访问。'


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = SECRET_KEY
    app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = SQLALCHEMY_TRACK_MODIFICATIONS
    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

    db.init_app(app)
    login_manager.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.images import images_bp
    from app.routes.analysis import analysis_bp
    from app.routes.warnings import warnings_bp
    from app.routes.interventions import interventions_bp
    from app.routes.settings import settings_bp
    from app.routes.export import export_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(images_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(warnings_bp)
    app.register_blueprint(interventions_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(export_bp)

    # Serve uploaded images
    from config import UPLOAD_FOLDER as UPLOAD_DIR
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(UPLOAD_DIR, filename)

    @app.context_processor
    def inject_globals():
        return {'datetime': datetime}

    with app.app_context():
        db.create_all()
        from app.models import seed_data
        seed_data()

    return app
