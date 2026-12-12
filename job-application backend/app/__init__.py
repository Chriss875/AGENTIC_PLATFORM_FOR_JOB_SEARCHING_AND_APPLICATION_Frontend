import click
from flask import Flask
from flask_cors import CORS

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    if test_config is None:
        app.config.from_pyfile("config.py")
    else:
        app.config.from_mapping(test_config)

    CORS(app, resources={r"/api/*": {"origins": app.config.get(
        "CORS_ORIGINS", ["http://localhost:3000", "http://127.0.0.1:3000"])}})

    from . import db, preferences
    db.init_app(app)
    app.register_blueprint(preferences.bp)

    @app.cli.command("init-db")
    def init_db_command():
        """Create the user_preferences and custom_options tables."""
        connection = db.get_db()
        connection.execute(preferences.SCHEMA)
        connection.commit()
        click.echo("Tables ready")

    @app.get("/hello")
    def hello():
        return {"message": "agentic job hunting backend is running"}
    return app