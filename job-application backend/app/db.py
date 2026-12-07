import click
import psycopg
from flask import current_app, g
from flask.cli import with_appcontext
from psycopg.rows import dict_row

def get_db():
    if "db" not in g:
        g.db = psycopg.connect(
            current_app.config["DATABASE_URL"],
            row_factory=dict_row,
            connect_timeout=5,
        )
    return g.db


def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


@click.command("check-db")
@with_appcontext
def check_db_command():
    connection = get_db()

    result = connection.execute(
        "SELECT current_database() AS database_name"
    ).fetchone()
    click.echo(f"Connected to {result['database_name']}")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(check_db_command)