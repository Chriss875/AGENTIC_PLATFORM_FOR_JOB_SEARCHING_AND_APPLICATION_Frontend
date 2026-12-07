import os
from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    if test_config is None:
        app.config.from_pyfile("config.py")
    else:
        app.config.from_mapping(test_config)

    from . import db
    db.init_app(app)

    @app.get("/hello")
    def hello():
        return {"message": "agentic job hunting backend is running"}

    return app