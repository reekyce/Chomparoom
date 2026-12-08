
import os
from flask import Flask, redirect, url_for, session, request

from config import Config
from app.extensions import db, login_manager, migrate, csrf


def create_app():
    app = Flask(__name__, instance_relative_config=True)

    app.config.from_object(Config)

    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # Language settings
    SUPPORTED_LANGUAGES = ["en", "km"]

    @app.before_request
    def set_language():
        language = session.get("language", "en")

        if language not in SUPPORTED_LANGUAGES:
            session["language"] = "en"

    @app.context_processor
    def inject_language():
        return {
            "current_language": session.get("language", "en")
        }

    @app.route("/set-language/<language>")
    def set_language_route(language):
        if language in SUPPORTED_LANGUAGES:
            session["language"] = language

        return redirect(request.referrer or url_for("dashboard.index"))

    # Navbar notifications
    @app.context_processor
    def inject_navbar_notifications():
        from flask_login import current_user

        if not current_user.is_authenticated:
            return {
                "navbar_notifications": [],
                "navbar_unread_count": 0
            }

        from app.models.notification import Notification

        unread_count = Notification.query.filter_by(
            user_id=current_user.user_id,
            is_read=False
        ).count()

        latest_notifications = (
            Notification.query
            .filter_by(user_id=current_user.user_id)
            .order_by(Notification.created_at.desc())
            .limit(5)
            .all()
        )

        return {
            "navbar_notifications": latest_notifications,
            "navbar_unread_count": unread_count,
        }

    login_manager.login_view = "auth.login"

    # Import models
    from app import models

    # Import blueprints
    from app.routes.user_routes import users_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.dashboard_routes import dashboard_bp
    from app.routes.permission_routes import permission_bp
    from app.routes.room_routes import room_bp
    from app.routes.tenant_routes import tenant_bp
    from app.routes.booking_routes import booking_bp
    from app.routes.utility_routes import utility_bp
    from app.routes.payment_routes import payment_bp
    from app.routes.notifications_routes import notification_bp
    from app.routes.invoices_routes import invoice_bp
    from app.routes.settings_routes import settings_bp
    from app.routes.github_routes import github_bp
    from app.routes.profile_routes import profile_bp
    from app.routes.utility_report_routes import utility_report_bp
    from app.routes.search_routes import search_bp

    from app.models.invoice_template import InvoiceTemplate
    from app.models.invoice_snapshot import InvoiceSnapshot

    # Register blueprints
    app.register_blueprint(users_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(permission_bp)
    app.register_blueprint(room_bp)
    app.register_blueprint(tenant_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(utility_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(invoice_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(github_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(utility_report_bp)
    app.register_blueprint(search_bp)
    
    # Homepage
    @app.route("/")
    def home():
        return redirect(url_for("auth.login"))

    return app
