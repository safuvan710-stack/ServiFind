from flask import Flask, render_template
from config import Config
from .models import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.init_app(app)

    from .routes.auth import bp as auth_bp
    from .routes.main import bp as main_bp
    from .routes.customer import bp as customer_bp
    from .routes.provider import bp as provider_bp
    from .routes.admin import bp as admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(customer_bp, url_prefix="/customer")
    app.register_blueprint(provider_bp, url_prefix="/provider")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", code=403, message="You are not allowed to view this page."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.context_processor
    def inject_user():
        from .auth_utils import current_user
        return {"current_user": current_user()}

    with app.app_context():
        db.create_all()
        from .seed import seed_defaults
        seed_defaults()

    return app
