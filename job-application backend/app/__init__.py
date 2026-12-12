import click
from flask import Flask
from flask_cors import CORS

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    if test_config is None:
        app.config.from_pyfile("config.py")
    else:
        app.config.from_mapping(test_config)

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from . import db, preferences, profile
    db.init_app(app)
    app.register_blueprint(preferences.bp)
    app.register_blueprint(profile.bp)

    @app.cli.command("init-db")
    def init_db_command():
        """Create the preferences, profile and custom_options tables."""
        connection = db.get_db()
        connection.execute(preferences.SCHEMA)
        connection.execute(profile.SCHEMA)
        connection.commit()
        click.echo("Tables ready")

    @app.get("/hello")
    def hello():
        return {"message": "agentic job hunting backend is running"}
    return app