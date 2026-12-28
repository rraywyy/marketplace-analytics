"""Создание таблиц и представлений. Существующие продажи сохраняются."""
import os
import psycopg
from psycopg import sql
from market.config import DSN, ROOT


def initialize():
    if not DSN:
        raise SystemExit("Задайте DATABASE_URL в .env по примеру .env.example")
    with psycopg.connect(DSN) as db:
        db.execute((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
        if os.getenv("READ_PASSWORD"):
            if not db.execute("SELECT 1 FROM pg_roles WHERE rolname='analyst'").fetchone():
                db.execute(sql.SQL("CREATE ROLE analyst LOGIN PASSWORD {}").format(
                    sql.Literal(os.environ["READ_PASSWORD"])))
            db.execute("GRANT USAGE ON SCHEMA public TO analyst")
            db.execute("GRANT SELECT ON valid_sales, activity TO analyst")
    print("Таблицы и представления готовы")


if __name__ == "__main__":
    initialize()
