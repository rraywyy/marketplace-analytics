"""Построение двух автономных отчётов из локального архива JSON."""
import os
import duckdb
from market.config import ROOT
from research import customers, products


def build():
    os.chdir(ROOT)
    output = ROOT / "reports"
    output.mkdir(exist_ok=True)
    with duckdb.connect() as db:
        db.execute("SET threads=4")
        db.execute("SET memory_limit='2GB'")
        db.execute((ROOT / "research/base.sql").read_text(encoding="utf-8"))
        result = db.execute("SELECT * FROM quality")
        q = dict(zip([column[0] for column in result.description], result.fetchone()))
        print(q)
        if q["days"] != 365 or q["wrong_date"]:
            raise SystemExit("Нужны все 365 дней без пустых или ошибочных дат. Выполните python backfill.py")
        for topic, module in [("products", products), ("customers", customers)]:
            db.execute((ROOT / f"research/{topic}.sql").read_text(encoding="utf-8"))
            path = output / f"{topic}_2023.html"
            path.write_text(module.report(db, q, False), encoding="utf-8")
            print(path)


if __name__ == "__main__":
    build()
