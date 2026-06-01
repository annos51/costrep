import json
import tempfile
import unittest
from pathlib import Path

from src.costrep import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.usage = root / "usage.jsonl"
        self.prices = root / "prices.json"
        self.prices.write_text(
            json.dumps({"m": {"input_per_mtok": 1.0, "output_per_mtok": 2.0}}),
            encoding="utf-8",
        )
        record = {"date": "2024-05-01", "model": "m", "input_tokens": 1000, "output_tokens": 500}
        self.usage.write_text(json.dumps(record) + "\n", encoding="utf-8")

    def test_success_exit_code(self):
        self.assertEqual(main([str(self.usage), "--prices", str(self.prices)]), 0)

    def test_json_flag_exit_code(self):
        self.assertEqual(main([str(self.usage), "--prices", str(self.prices), "--json"]), 0)

    def test_bad_prices_exit_two(self):
        self.prices.write_text("{not json", encoding="utf-8")
        self.assertEqual(main([str(self.usage), "--prices", str(self.prices)]), 2)

    def test_missing_usage_file_exit_two(self):
        missing = Path(self.tmp.name) / "nope.jsonl"
        self.assertEqual(main([str(missing), "--prices", str(self.prices)]), 2)
