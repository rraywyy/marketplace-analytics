"""Проверка календаря и сверка продаж в БД с расчётами DuckDB."""
from datetime import date
from hashlib import sha256
import os

import duckdb
import psycopg
from market.api import dates
from market.config import DSN, ROOT, yesterday


def verify():
    os.chdir(ROOT)
    with psycopg.connect(DSN) as db:
        known = {row[0] for row in db.execute("SELECT source_day FROM activity")}
        gaps = sorted(set(dates(date(2022,1,1), yesterday())) - known)
        print("Дней в БД", len(known), "пропусков", len(gaps), gaps[:5])
        print("Строк в БД", db.execute("SELECT sum(row_count) FROM loads").fetchone()[0])
        actual = {d:(count,amount) for d,count,amount in db.execute("""
            SELECT source_day,paid_lines,revenue FROM activity
            WHERE source_day BETWEEN '2023-01-01' AND '2023-12-31'
        """)}
        yearly = db.execute("""
            SELECT extract(year from source_day)::int, min(source_day), max(source_day),
                   count(*), sum(paid_lines + excluded_lines), sum(paid_lines), sum(revenue)
            FROM activity GROUP BY 1 ORDER BY 1
        """).fetchall()
        wrong = db.execute("SELECT count(*) FROM sales WHERE purchase_day IS DISTINCT FROM source_day").fetchone()[0]
        print("Пустых или неверных дат", wrong)
        print("Дней за 2023 в PostgreSQL", len(actual))
    with duckdb.connect() as local:
        local.execute((ROOT / "research/base.sql").read_text(encoding="utf-8"))
        expected = {d:(count,amount) for d,count,amount in local.execute("""
            SELECT day,count(*),sum(paid) FROM paid_sales GROUP BY day
        """).fetchall()}
        print("DuckDB за 2023", local.execute("SELECT days,n_paid,revenue FROM quality").fetchone())
    differences = [d for d in dates(date(2023,1,1), date(2023,12,31))
                   if d not in expected or actual.get(d) != expected[d]]
    if differences:
        print("Расхождения за 2023 год", differences)
    if gaps or wrong or differences:
        raise SystemExit("Требуется дозагрузка или сверка БД и архива")
    digest = sha256()
    for path in sorted((ROOT / "data/raw").glob("2023-*.json.gz")):
        digest.update(path.read_bytes())
    lines = ["# Контроль загрузки", "",
             "В PostgreSQL есть все календарные дни с 01.01.2022 по " +
             yesterday().strftime("%d.%m.%Y") + " включительно. Пустых и неверных дат нет.", "",
             "| Год | Начало | Конец | Дней | Исходных строк | Оплаченных строк | Выручка, д. е. |",
             "|---|---|---|---:|---:|---:|---:|"]
    for year, start, end, days, raw, paid, amount in yearly:
        lines.append(f"| {year} | {start} | {end} | {days} | {raw:,} | {paid:,} | {amount:,.0f} |".replace(",", " "))
    lines += ["", "За каждый день 2023 года число оплаченных строк и выручка в PostgreSQL "
              "совпадают с независимым расчётом DuckDB по архиву API.", "",
              "SHA-256 архива за 2023 год, рассчитанный по содержимому gzip-файлов в порядке дат",
              "", "`" + digest.hexdigest() + "`"]
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/validation.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print("Календарь полный, контрольные суммы совпадают")


if __name__ == "__main__":
    verify()
