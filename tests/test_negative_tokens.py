import unittest

from src.report import aggregate, parse_prices


class NegativeTokensTest(unittest.TestCase):
    def test_negative_count_rejected(self):
        prices = parse_prices({"m": {"input_per_mtok": 1.0, "output_per_mtok": 1.0}})
        records = [{"date": "2024-05-01", "model": "m", "input_tokens": -5, "output_tokens": 10}]
        with self.assertRaises(ValueError):
            aggregate(records, prices)
