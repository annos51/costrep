import unittest

from src.report import PriceError, aggregate, parse_prices

PRICES = {"gpt-small": {"input_per_mtok": 0.5, "output_per_mtok": 1.5}}


class ParsePricesTest(unittest.TestCase):
    def test_reads_rates(self):
        prices = parse_prices(PRICES)
        self.assertEqual(prices["gpt-small"].input_per_mtok, 0.5)

    def test_rejects_negative_rate(self):
        with self.assertRaises(PriceError):
            parse_prices({"m": {"input_per_mtok": -1, "output_per_mtok": 1}})

    def test_rejects_empty_table(self):
        with self.assertRaises(PriceError):
            parse_prices({})


class AggregateTest(unittest.TestCase):
    def setUp(self):
        self.prices = parse_prices(PRICES)

    def test_groups_by_day_and_model(self):
        records = [
            {"date": "2024-05-01", "model": "gpt-small", "input_tokens": 1_000_000, "output_tokens": 0},
            {"date": "2024-05-01", "model": "gpt-small", "input_tokens": 0, "output_tokens": 1_000_000},
            {"date": "2024-05-02", "model": "gpt-small", "input_tokens": 500_000, "output_tokens": 0},
        ]
        report = aggregate(records, self.prices)
        self.assertEqual(len(report["rows"]), 2)
        self.assertEqual(report["rows"][0]["cost"], 2.0)
        self.assertEqual(report["by_day"]["2024-05-02"]["cost"], 0.25)
        self.assertEqual(report["totals"]["total_tokens"], 2_500_000)

    def test_unknown_model_raises(self):
        records = [{"date": "2024-05-01", "model": "ghost", "input_tokens": 1, "output_tokens": 1}]
        with self.assertRaises(PriceError):
            aggregate(records, self.prices)

    def test_missing_field_raises(self):
        records = [{"date": "2024-05-01", "model": "gpt-small"}]
        with self.assertRaises(ValueError):
            aggregate(records, self.prices)
