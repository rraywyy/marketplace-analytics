"""Одна транзакция на день. Ключ — дата запроса и номер строки в ответе."""
import gzip
import json


def records(path, day):
    with gzip.open(path, "rt", encoding="utf-8") as file:
        items = json.load(file)
    if not items:
        raise ValueError(f"{day}: пустой ответ")
    for number, row in enumerate(items, 1):
        if row["purchase_datetime"] != day.isoformat() or None in row.values():
            raise ValueError(f"{day}: ошибочная строка {number}, обновите архив")
        yield (day, number, row["client_id"], row.get("gender"), row["purchase_datetime"],
               row["purchase_time_as_seconds_from_midnight"], row["product_id"],
               row["quantity"], row["price_per_item"], row["discount_per_item"],
               row["total_price"])


def replace_day(db, day, path):
    with db.transaction(), db.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (day.toordinal(),))
        cur.execute("DELETE FROM loads WHERE source_day=%s", (day,))
        rows = list(records(path, day))
        cur.execute("INSERT INTO loads(source_day,row_count) VALUES (%s,%s)", (day, len(rows)))
        with cur.copy("COPY sales FROM STDIN") as stream:
            for row in rows:
                stream.write_row(row)
        cur.execute("""
            INSERT INTO daily_metrics
            SELECT %s::date, coalesce(sum(total_price),0), coalesce(sum(quantity),0),
                   count(DISTINCT client_id), count(DISTINCT product_id), count(*),
                   coalesce(sum(quantity*price_per_item),0)
            FROM valid_sales WHERE source_day=%s
        """, (day, day))
    return len(rows)
