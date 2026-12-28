"""Первичная загрузка или восстановление пропусков. По умолчанию до вчера включительно."""
from argparse import ArgumentParser
from datetime import date
import psycopg
from market.api import Provider, dates
from market.config import DSN, yesterday
from market.storage import replace_day
from backfill import pending


def load(start, end, *, refresh=False, cached_only=False):
    if not DSN:
        raise SystemExit("Заполните .env и выполните python create_db.py")
    api = Provider()
    failed = []
    with psycopg.connect(DSN, autocommit=True) as db:
        done = {r[0] for r in db.execute("""
            SELECT source_day FROM loads
            EXCEPT SELECT source_day FROM sales WHERE purchase_day IS DISTINCT FROM source_day
        """)}
        for day in dates(start, end):
            if day in done and not refresh:
                continue
            if cached_only and pending(day):
                continue
            try:
                path = api.download(day, refresh=refresh or pending(day))
            except RuntimeError as error:
                print(error, flush=True)
                failed.append(day.isoformat())
                continue
            count = replace_day(db, day, path)
            print(f"{day} | {count} строк", flush=True)
    if failed:
        raise RuntimeError("Не загружены даты " + ", ".join(failed))


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--start", type=date.fromisoformat, default=date(2022, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=yesterday())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--refresh", action="store_true", help="Заново запросить и заменить период")
    mode.add_argument("--cached-only", action="store_true", help="Обработать только скачанные даты")
    load(**vars(parser.parse_args()))
