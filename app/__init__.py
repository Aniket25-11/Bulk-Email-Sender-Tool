"""
Application factory: create Flask app, init DB, migrations, scheduler, and register blueprints.
This file was repaired to ensure the Flask app is properly created and all extensions initialized.
"""
from flask import Flask
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from apscheduler.schedulers.background import BackgroundScheduler
from config import Config
from flask_login import LoginManager

# Initialize extensions (singletons)
db = SQLAlchemy()
migrate = Migrate()
scheduler = BackgroundScheduler()
login_manager = LoginManager()
login_manager.login_view = "auth.login"

def create_app():
    """
    Create and configure the Flask application.
    - Initialize extensions (db, migrate, login_manager)
    - Register blueprints for routes
    - Start background scheduler for follow-ups
    """
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)

    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # User loader for Flask-Login
    from app.models import User
    @login_manager.user_loader
    def load_user(user_id):
        try:
            return User.query.get(int(user_id))
        except Exception:
            return None

    # Register blueprints
    from .routes.campaign_routes import bp as campaign_bp
    from .routes.webhook_routes import bp as webhook_bp
    from .routes.dashboard_routes import bp as dashboard_bp
    from .routes.ses_routes import bp as ses_bp
    from .routes.auth_routes import bp as auth_bp

    app.register_blueprint(campaign_bp, url_prefix="/campaigns")
    app.register_blueprint(webhook_bp, url_prefix="/track")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(ses_bp, url_prefix="/ses")
    app.register_blueprint(auth_bp, url_prefix="/auth")

    # Start scheduler for follow-ups (if not already started)
    try:
        from .services.followup import init_followup_scheduler
        init_followup_scheduler(app, scheduler)
    except Exception:
        # If scheduler or job setup fails, log but allow app to run
        app.logger.exception("Failed to start follow-up scheduler")

    return app
