import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv()

SQL_DIR = Path(__file__).parent / "sql"


def connect():
    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
        connect_timeout=3,
    )


def migrate():
    """Applique les scripts SQL dans l'ordre (tous idempotents)."""
    with connect() as db:
        for script in sorted(SQL_DIR.glob("*.sql")):
            db.execute(script.read_text(encoding="utf-8"))


if __name__ == "__main__":
    migrate()
    print("Schéma à jour.")
