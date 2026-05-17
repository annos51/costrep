"""Aggregate token usage records into per-day and per-model cost tables.

The maths lives here instead of the CLI so the aggregation can be tested
without touching the filesystem.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Mapping

MILLION = 1_000_000
REQUIRED_FIELDS = ("date", "model", "input_tokens", "output_tokens")


class PriceError(ValueError):
    """Raised when the price table is empty or holds a bad entry."""


@dataclass(frozen=True)
class Price:
    """Dollar rates for one model, expressed per million tokens."""

    input_per_mtok: float
    output_per_mtok: float

    def cost(self, input_tokens: int, output_tokens: int) -> float:
        dollars = input_tokens / MILLION * self.input_per_mtok
        dollars += output_tokens / MILLION * self.output_per_mtok
        return round(dollars, 6)


@dataclass
class Bucket:
    """Running token and cost totals for one grouping key."""

    input_tokens: int = 0
    output_tokens: int = 0
    cost: float = 0.0

    def add(self, input_tokens: int, output_tokens: int, cost: float) -> None:
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.cost = round(self.cost + cost, 6)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


def parse_prices(raw: Mapping[str, object]) -> dict[str, Price]:
    """Turn the decoded prices JSON into a mapping of model name to Price."""
    prices: dict[str, Price] = {}
    for model, entry in raw.items():
        if not isinstance(entry, Mapping):
            raise PriceError(f"price for {model} must be an object")
        try:
            input_rate = float(entry["input_per_mtok"])
            output_rate = float(entry["output_per_mtok"])
        except KeyError as exc:
            raise PriceError(f"price for {model} is missing {exc.args[0]}") from exc
        except (TypeError, ValueError) as exc:
            raise PriceError(f"price for {model} is not numeric") from exc
        if input_rate < 0 or output_rate < 0:
            raise PriceError(f"price for {model} must not be negative")
        prices[model] = Price(input_rate, output_rate)
    if not prices:
        raise PriceError("price table is empty")
    return prices


def normalize_record(record: Mapping[str, object], line_no: int) -> dict:
    """Validate one usage record and coerce its token counts to integers."""
    if not isinstance(record, Mapping):
        raise ValueError(f"line {line_no}: record must be a JSON object")
    missing = [name for name in REQUIRED_FIELDS if name not in record]
    if missing:
        raise ValueError(f"line {line_no}: missing {', '.join(missing)}")
    date = str(record["date"])
    model = str(record["model"])
    if not date or not model:
        raise ValueError(f"line {line_no}: date and model must be non-empty")
    try:
        input_tokens = int(record["input_tokens"])
        output_tokens = int(record["output_tokens"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"line {line_no}: token counts must be integers") from exc
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError(f"line {line_no}: token counts must not be negative")
    return {
        "date": date,
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
    }


def _summary(bucket: Bucket) -> dict:
    return {
        "input_tokens": bucket.input_tokens,
        "output_tokens": bucket.output_tokens,
        "total_tokens": bucket.total_tokens,
        "cost": bucket.cost,
    }


def aggregate(records: Iterable[Mapping[str, object]], prices: Mapping[str, Price]) -> dict:
    """Group records by date and model, returning rows, day totals and a grand total."""
    rows: dict[tuple[str, str], Bucket] = defaultdict(Bucket)
    days: dict[str, Bucket] = defaultdict(Bucket)
    totals = Bucket()
    for line_no, record in enumerate(records, start=1):
        clean = normalize_record(record, line_no)
        model = clean["model"]
        if model not in prices:
            raise PriceError(f"line {line_no}: no price for model {model}")
        cost = prices[model].cost(clean["input_tokens"], clean["output_tokens"])
        rows[(clean["date"], model)].add(clean["input_tokens"], clean["output_tokens"], cost)
        days[clean["date"]].add(clean["input_tokens"], clean["output_tokens"], cost)
        totals.add(clean["input_tokens"], clean["output_tokens"], cost)
    ordered = []
    for (date, model), bucket in sorted(rows.items()):
        entry = {"date": date, "model": model}
        entry.update(_summary(bucket))
        ordered.append(entry)
    return {
        "rows": ordered,
        "by_day": {day: _summary(bucket) for day, bucket in sorted(days.items())},
        "totals": _summary(totals),
    }


def render(report: Mapping[str, object]) -> str:
    """Render the report as a fixed width text table."""
    header = f"{'date':<12}{'model':<20}{'in':>10}{'out':>10}{'cost':>12}"
    lines = [header, "-" * len(header)]
    for row in report["rows"]:
        lines.append(
            f"{row['date']:<12}{row['model']:<20}{row['input_tokens']:>10}"
            f"{row['output_tokens']:>10}{row['cost']:>12.4f}"
        )
    totals = report["totals"]
    lines.append("-" * len(header))
    lines.append(
        f"{'total':<32}{totals['input_tokens']:>10}"
        f"{totals['output_tokens']:>10}{totals['cost']:>12.4f}"
    )
    return "\n".join(lines)
