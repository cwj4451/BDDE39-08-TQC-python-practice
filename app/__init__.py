from flask import Flask, jsonify

from .controllers.problems import create_problem_blueprint
from .models.catalog import CATEGORIES, Catalog
from .services.judging import normalize
from .services.runner import DockerRunner


def create_app(catalog=None, runner=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 128 * 1024
    app.config.from_object("app.config")
    catalog = catalog if catalog is not None else Catalog()
    runner = runner if runner is not None else DockerRunner()
    app.register_blueprint(create_problem_blueprint(catalog, runner))

    @app.context_processor
    def navigation():
        return {"categories": CATEGORIES}

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="請求資料過大"), 413

    return app
