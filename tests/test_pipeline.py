from datetime import date, datetime
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from market.api import dates, Provider
from market.config import TZ
from market.storage import records
from scheduler import due

DAY = date(2023, 1, 1)
ITEM = dict(client_id=0, product_id=0, gender="M", purchase_datetime="2023-01-01",
            purchase_time_as_seconds_from_midnight=86400, price_per_item=100,
            discount_per_item=20, quantity=3, total_price=240.0)


def response(payload):
    reply = Mock(status_code=200, content=json.dumps(payload).encode())
    reply.json.return_value = payload
    return reply


class Pipeline(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(len(list(dates(date(2024, 1, 1), date(2024, 12, 31)))), 366)
        self.assertEqual(list(dates(DAY, DAY)), [DAY])
        with self.assertRaises(ValueError):
            list(dates(date(2024, 1, 1), DAY))

    def test_clock(self):
        self.assertEqual(due(datetime(2024, 1, 1, 6, 59, tzinfo=TZ)).date(), date(2023, 12, 31))
        self.assertEqual(due(datetime(2024, 1, 1, 7, tzinfo=TZ)).date(), date(2024, 1, 1))

    @patch("market.api.time.sleep")
    def test_retry_invalid_payload(self, sleep):
        api = Provider()
        api.http.get = Mock(side_effect=[response([]), response([dict(ITEM, client_id=None)]),
                                         response([dict(ITEM, purchase_datetime="2023-02-01")]),
                                         response([ITEM])])
        self.assertEqual(json.loads(api.fetch(DAY)), [ITEM])
        self.assertEqual(sleep.call_count, 3)

    @patch("market.api.time.sleep")
    def test_throttling(self, sleep):
        from requests import HTTPError
        api = Provider()
        error = Mock(status_code=429, headers={"Retry-After": "45"})
        error.raise_for_status.side_effect = HTTPError("429")
        api.http.get = Mock(side_effect=[error, response([ITEM])])
        api.fetch(DAY)
        sleep.assert_called_once_with(45)

    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp, patch("market.api.DATA", Path(tmp)):
            api = Provider()
            api.http.get = Mock(return_value=response([ITEM, ITEM]))
            file = api.download(DAY)
            api.download(DAY)
            api.http.get.assert_called_once()
            self.assertEqual(len(list(records(file, DAY))), 2)
            with gzip.open(file, "wt") as stream:
                json.dump([dict(ITEM, purchase_datetime=None)], stream)
            with self.assertRaises(ValueError):
                list(records(file, DAY))

    def test_no_partial_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, patch("market.api.DATA", Path(tmp)):
            api = Provider()
            api.http.get = Mock(return_value=response([ITEM]))
            file = api.download(DAY)
            with patch.object(api, "fetch", side_effect=RuntimeError("отказ")):
                with self.assertRaises(RuntimeError):
                    api.download(DAY, refresh=True)
            self.assertEqual(list(records(file, DAY))[0][-1], 240)
