"""Загрузка пропусков из API. В первую очередь запрашиваем отчётный год."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import gzip
from threading import local
import time

from market.api import Provider, dates
from market.config import DATA, yesterday

workers = local()


def pending(day):
    path = DATA / "raw" / f"{day}.json.gz"
    if not path.exists():
        return True
    with gzip.open(path) as src:
        return b"null" in src.read()


def retrieve(day):
    if not pending(day):
        return True
    if not hasattr(workers, "api"):
        workers.api = Provider()
    try:
        workers.api.download(day, refresh=True)
        print(day, "OK", flush=True)
        return True
    except RuntimeError as err:
        print(err, flush=True)
        return False
    finally:
        time.sleep(0.25)


def recover(threads=3):
    days = list(dates(date(2022, 1, 1), yesterday()))
    days.sort(key=lambda d: (d.year != 2023, d.year, -d.toordinal()))
    with ThreadPoolExecutor(threads) as pool:
        missing = [d for d, ok in zip(days, pool.map(retrieve, days)) if not ok]
    missing = [d for d in missing if pending(d)]
    if missing:
        raise SystemExit(f"Осталось дат для повторного запуска: {len(missing)}")


if __name__ == "__main__":
    recover()
