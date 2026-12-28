"""Запускать при доступной БД с переменной RUN_PG_TESTS=1."""
from datetime import date
import gzip
import json
import os
from pathlib import Path
import tempfile
import unittest

import psycopg
from market.config import DSN, ROOT
from market.storage import replace_day


@unittest.skipUnless(os.getenv("RUN_PG_TESTS")=="1", "нужен локальный PostgreSQL")
class Postgres(unittest.TestCase):
    def test_reload_and_rollback(self):
        day = date(2023, 5, 1)
        item = dict(client_id=7, gender="F", product_id=5, purchase_datetime=str(day),
                    purchase_time_as_seconds_from_midnight=100, quantity=2, price_per_item=5,
                    discount_per_item=1, total_price=8)
        with tempfile.TemporaryDirectory() as folder, psycopg.connect(DSN) as db:
            # Временные таблицы отдельного сеанса, без доступа к реальным продажам.
            db.execute("SET LOCAL search_path=pg_temp")
            schema = (ROOT / "sql/schema.sql").read_text(encoding="utf-8")
            db.execute(schema.replace("CREATE TABLE", "CREATE TEMP TABLE").replace(
                "CREATE OR REPLACE VIEW", "CREATE TEMP VIEW"))
            file = Path(folder) / "day.json.gz"
            with gzip.open(file, "wt") as stream:
                json.dump([item, dict(item, quantity=0, total_price=0)], stream)
            replace_day(db, day, file)
            replace_day(db, day, file)
            self.assertEqual(db.execute("SELECT count(*) FROM sales").fetchone()[0], 2)
            self.assertEqual(db.execute("SELECT buyers, revenue, excluded_lines FROM activity").fetchone(),
                             (1, 8, 1))
            with gzip.open(file, "wt") as stream:
                json.dump([dict(item, purchase_datetime=None)], stream)
            with self.assertRaises(ValueError):
                replace_day(db, day, file)
            self.assertEqual(db.execute("SELECT count(*) FROM sales").fetchone()[0], 2)
