from flask import Flask, jsonify

from printhub.config import get_max_content_length
from printhub.routes import bp
from printhub.security import add_security_headers, enforce_security, get_or_create_secret_key


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = get_max_content_length()
    app.config["SECRET_KEY"] = get_or_create_secret_key()
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    app.before_request(enforce_security)
    app.after_request(add_security_headers)
    app.register_blueprint(bp)

    @app.errorhandler(413)
    def handle_too_large(_err):
        return jsonify(ok=False, error="File exceeds maximum upload size"), 413

    return app
