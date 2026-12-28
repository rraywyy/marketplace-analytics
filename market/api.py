"""Запрос за один день. Сервер присылает JSON с Content-Type text/html."""
from datetime import timedelta
import gzip
import os
import time
from tempfile import NamedTemporaryFile

import requests

from .config import API, DATA


def dates(start, end):
    if start > end:
        raise ValueError("Начало периода позже конца")
    for offset in range((end - start).days + 1):
        yield start + timedelta(days=offset)


class Provider:
    def __init__(self):
        self.http = requests.Session()
        self.http.trust_env = os.getenv("USE_PROXY", "1") != "0"

    def fetch(self, day):
        for attempt in range(12):
            delay = min(30, 2 ** attempt)
            try:
                response = self.http.get(API, params={"date": day.isoformat()}, timeout=(10, 20))
                if response.status_code == 429:
                    header = response.headers.get("Retry-After", "")
                    delay = max(delay, int(header) if header.isdigit() else 30)
                response.raise_for_status()
                rows = response.json()
                if not isinstance(rows, list) or not rows:
                    raise ValueError("Нет непустого массива продаж")
                required = {"client_id", "gender", "purchase_datetime",
                            "purchase_time_as_seconds_from_midnight", "product_id",
                            "quantity", "price_per_item", "discount_per_item", "total_price"}
                if any(not isinstance(row, dict) or not required.issubset(row)
                       or row.get("purchase_datetime") != str(day) or None in row.values()
                       for row in rows):
                    raise ValueError("Пустые поля или неверный день")
                return response.content
            except (requests.RequestException, ValueError) as error:
                if attempt == 11:
                    raise RuntimeError(f"{day}: {error}") from error
                if isinstance(error, ValueError):
                    delay = min(delay, 3)
                print(f"{day}: {error}, повтор через {delay} с", flush=True)
                time.sleep(delay)

    def download(self, day, refresh=False):
        folder = DATA / "raw"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{day}.json.gz"
        if refresh or not target.exists():
            body = self.fetch(day)
            with NamedTemporaryFile(dir=folder, delete=False) as tmp:
                tmp.write(gzip.compress(body, compresslevel=2))
            os.replace(tmp.name, target)
        return target
