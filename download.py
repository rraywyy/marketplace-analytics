"""Независимая загрузка исходных ответов для повторной обработки без сети."""
from argparse import ArgumentParser
from datetime import date
import time
from market.api import Provider, dates
from market.config import yesterday


def run(start, end):
    api = Provider()
    for day in dates(start, end):
        path = api.download(day)
        print(day, path.stat().st_size, flush=True)
        time.sleep(0.10)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("end", type=date.fromisoformat, nargs="?", default=yesterday())
    args = parser.parse_args()
    run(args.start, args.end)
