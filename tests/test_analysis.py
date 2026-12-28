from pathlib import Path
import unittest
import duckdb

ROOT = Path(__file__).resolve().parents[1]


class Analysis(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.db.execute("""CREATE TABLE paid_sales AS
            SELECT '2023-01-01'::DATE+i::INT AS day, 42 AS client_id,
                   12 AS product_id, 2 AS quantity, 100 AS paid, 200 AS full_value
            FROM (VALUES (0),(0),(30),(89),(90)) AS dates(i)
            UNION ALL SELECT DATE '2023-12-01', 51, 13, 1, 50, 80""")

    def tearDown(self):
        self.db.close()

    def test_customer_windows(self):
        self.db.execute((ROOT / "research/customers.sql").read_text(encoding="utf-8"))
        self.assertEqual(self.db.execute("SELECT active_days, gap, initial, value90 FROM mature").fetchall(),
                         [(4, 30, 200, 400)])
        self.assertEqual(self.db.execute("SELECT n, returned30, late FROM retention").fetchone(), (1, 1, 1))

    def test_sku(self):
        self.db.execute((ROOT / "research/products.sql").read_text(encoding="utf-8"))
        self.assertEqual(self.db.execute("SELECT units, discount, abc FROM sku WHERE product_id=12").fetchone(),
                         (10, 50, "A"))
        self.assertAlmostEqual(self.db.execute("SELECT sum(share) FROM groups_abc").fetchone()[0], 100)
