"""Command line entry point for the token cost reporter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.report import PriceError, aggregate, parse_prices, render


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="costrep",
        description="Summarise token usage logs into per-day and per-model cost tables.",
    )
    parser.add_argument("usage", type=Path, help="JSONL file with one usage record per line")
    parser.add_argument("--prices", type=Path, required=True, help="JSON file mapping model names to prices")
    parser.add_argument(
        "--model",
        action="append",
        default=None,
        help="only report this model, repeat the flag for more",
    )
    parser.add_argument("--json", action="store_true", help="emit the report as JSON instead of a table")
    return parser


def read_records(path: Path) -> list[dict]:
    """Read a JSONL file, skipping blank lines and reporting the failing line."""
    records: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: {exc.msg}") from exc
    return records


def filter_models(records: list[dict], wanted: list[str] | None) -> list[dict]:
    if not wanted:
        return records
    keep = set(wanted)
    return [record for record in records if record.get("model") in keep]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        prices = parse_prices(json.loads(args.prices.read_text(encoding="utf-8")))
        records = filter_models(read_records(args.usage), args.model)
        report = aggregate(records, prices)
    except (OSError, json.JSONDecodeError, ValueError, PriceError) as exc:
        print(f"costrep: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
