"""Обновление продаж за вчера с учётом часового пояса магазина."""
from load_history import load
from market.config import yesterday


def main():
    day = yesterday()
    load(day, day, refresh=True)


if __name__ == "__main__":
    main()
