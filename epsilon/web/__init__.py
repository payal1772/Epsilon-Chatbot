"""Build the Flask app."""
from flask import Flask

from epsilon.web.routes import pages
from epsilon.web.security import require_sign_in


def create_app():
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    app.before_request(require_sign_in)
    app.register_blueprint(pages)
    return app
