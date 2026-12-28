"""Постоянный процесс для запуска в 07:00, в том числе после перезапуска."""
from datetime import datetime, timedelta
import logging
import time

from market.config import DATA, TZ
from load_daily import main as load_daily


def due(now):
    today = now.replace(hour=7, minute=0, second=0, microsecond=0)
    return today if now >= today else today - timedelta(days=1)


def serve():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    DATA.mkdir(parents=True, exist_ok=True)
    state = DATA / "last_daily.txt"
    while True:
        now = datetime.now(TZ)
        target = due(now)
        marker = target.date().isoformat()
        if target.date() == now.date() and (not state.exists() or state.read_text() != marker):
            try:
                load_daily()
                state.write_text(marker)
                logging.info("Загрузка за вчера завершена")
            except Exception:
                logging.exception("Ошибка обновления. Следующая попытка через 15 минут")
                time.sleep(900)
                continue
        next_run = target + timedelta(days=1)
        time.sleep(max(1, min(60, (next_run - datetime.now(TZ)).total_seconds())))


if __name__ == "__main__":
    serve()
