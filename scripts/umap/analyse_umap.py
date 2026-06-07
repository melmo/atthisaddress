#!/usr/bin/env python3
"""Summarise an exploratory Sands UMAP run."""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import random
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple


DEFAULT_FREQUENCY_SOURCE = Path("data/raw/sands-mcdougall/sands_mcdougall_public.csv")
PRACTICAL_LOCATION_TYPES = {"Street Address Match", "Street Address Interpolated"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate diagnostics for a Sands UMAP JSON output.")
    parser.add_argument("input", type=Path, help="Path to sands_umap.json")
    parser.add_argument("--output", type=Path, default=None, help="Markdown report path")
    parser.add_argument("--json-output", type=Path, default=None, help="Optional machine-readable report path")
    parser.add_argument("--random-pairs", type=int, default=10000)
    parser.add_argument("--examples", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--frequency-source", type=Path, default=DEFAULT_FREQUENCY_SOURCE)
    parser.add_argument("--no-frequency-source", action="store_true")
    return parser.parse_args()


def counter_table(counter: collections.Counter, limit: int = 12) -> List[Dict[str, Any]]:
    return [{"value": key, "count": value} for key, value in counter.most_common(limit)]


def distance(a: Dict[str, Any], b: Dict[str, Any], x_key: str, y_key: str) -> float:
    return math.hypot(float(a[x_key]) - float(b[x_key]), float(a[y_key]) - float(b[y_key]))


def pearson(xs: Sequence[float], ys: Sequence[float]) -> float:
    if len(xs) < 2:
        return 0.0
    x_mean = sum(xs) / len(xs)
    y_mean = sum(ys) / len(ys)
    numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys))
    x_denominator = sum((x - x_mean) ** 2 for x in xs)
    y_denominator = sum((y - y_mean) ** 2 for y in ys)
    denominator = math.sqrt(x_denominator * y_denominator)
    return numerator / denominator if denominator else 0.0


def nearest_neighbors(records: List[Dict[str, Any]]) -> List[Tuple[float, int, int]]:
    nearest = []
    for index, record in enumerate(records):
        best_distance = float("inf")
        best_index = -1
        for other_index, other in enumerate(records):
            if index == other_index:
                continue
            candidate = distance(record, other, "umap_x", "umap_y")
            if candidate < best_distance:
                best_distance = candidate
                best_index = other_index
        nearest.append((best_distance, index, best_index))
    return nearest


def random_baseline(records: List[Dict[str, Any]], pair_count: int, seed: int) -> Dict[str, Any]:
    rng = random.Random(seed)
    same_trade = 0
    same_year = 0
    same_street = 0
    umap_distances = []
    geo_distances = []
    for _ in range(pair_count):
        first, second = rng.sample(records, 2)
        same_trade += first.get("business_type") == second.get("business_type")
        same_year += first.get("year") == second.get("year")
        same_street += first.get("adopted_street_name") == second.get("adopted_street_name")
        umap_distances.append(distance(first, second, "umap_x", "umap_y"))
        geo_distances.append(distance(first, second, "longitude", "latitude"))

    return {
        "pair_count": pair_count,
        "same_trade_rate": same_trade / pair_count,
        "same_year_rate": same_year / pair_count,
        "same_street_rate": same_street / pair_count,
        "umap_geo_distance_correlation": pearson(umap_distances, geo_distances),
    }


def compact_recurring_trades(records: List[Dict[str, Any]], limit: int = 20) -> List[Dict[str, Any]]:
    by_trade: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for record in records:
        by_trade[record.get("business_type") or "(blank)"].append(record)

    rows = []
    for trade, trade_records in by_trade.items():
        years = sorted({record.get("year") for record in trade_records if record.get("year") is not None})
        if len(trade_records) < 3 or len(years) < 2:
            continue
        center_x = sum(float(record["umap_x"]) for record in trade_records) / len(trade_records)
        center_y = sum(float(record["umap_y"]) for record in trade_records) / len(trade_records)
        average_radius = sum(
            math.hypot(float(record["umap_x"]) - center_x, float(record["umap_y"]) - center_y)
            for record in trade_records
        ) / len(trade_records)
        rows.append(
            {
                "trade": trade,
                "count": len(trade_records),
                "year_count": len(years),
                "years": years,
                "average_radius": average_radius,
            }
        )

    return sorted(rows, key=lambda row: row["average_radius"])[:limit]


def nearest_summary(records: List[Dict[str, Any]], nearest: List[Tuple[float, int, int]], examples: int) -> Dict[str, Any]:
    same_trade = 0
    same_year = 0
    same_street = 0
    geo_distances = []
    example_rows = []

    for umap_distance, index, other_index in nearest:
        record = records[index]
        other = records[other_index]
        same_trade += record.get("business_type") == other.get("business_type")
        same_year += record.get("year") == other.get("year")
        same_street += record.get("adopted_street_name") == other.get("adopted_street_name")
        geo_distances.append(distance(record, other, "longitude", "latitude"))

    seen = set()
    for umap_distance, index, other_index in sorted(nearest, key=lambda row: row[0]):
        key = tuple(sorted((index, other_index)))
        if key in seen:
            continue
        seen.add(key)
        record = records[index]
        other = records[other_index]
        example_rows.append(
            {
                "umap_distance": umap_distance,
                "a": describe_record(record),
                "b": describe_record(other),
            }
        )
        if len(example_rows) >= examples:
            break

    return {
        "same_trade_count": same_trade,
        "same_trade_rate": same_trade / len(records),
        "same_year_count": same_year,
        "same_year_rate": same_year / len(records),
        "same_street_count": same_street,
        "same_street_rate": same_street / len(records),
        "median_geo_distance_degrees": sorted(geo_distances)[len(geo_distances) // 2],
        "examples": example_rows,
    }


def describe_record(record: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "year": record.get("year"),
        "address": record.get("address"),
        "business_name": record.get("business_name"),
        "business_type": record.get("business_type"),
        "adopted_street_name": record.get("adopted_street_name"),
    }


def load_trade_frequencies(path: Path) -> collections.Counter:
    frequencies = collections.Counter()
    if not path.exists():
        return frequencies
    with path.open("r", encoding="utf8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if (row.get("qa_locationtype") or "").strip() not in PRACTICAL_LOCATION_TYPES:
                continue
            trade = (row.get("business_type") or "").strip()
            if trade:
                frequencies[trade] += 1
    return frequencies


def frequency_bin(count: int) -> str:
    if count <= 0:
        return "missing"
    if count == 1:
        return "singleton"
    if count <= 3:
        return "rare_2_to_3"
    if count <= 10:
        return "uncommon_4_to_10"
    if count <= 100:
        return "medium_11_to_100"
    if count <= 1000:
        return "common_101_to_1000"
    return "dominant_1001_plus"


def trade_frequency_summary(
    records: List[Dict[str, Any]],
    frequencies: collections.Counter,
    source: Path,
) -> Dict[str, Any]:
    if not frequencies:
        return {}
    bins = collections.Counter()
    examples: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for record in records:
        trade = record.get("business_type") or ""
        count = frequencies[trade]
        bin_name = frequency_bin(count)
        bins[bin_name] += 1
        if len(examples[bin_name]) < 8:
            examples[bin_name].append(
                {
                    "trade": trade,
                    "global_count": count,
                    "year": record.get("year"),
                    "business_name": record.get("business_name"),
                }
            )
    return {
        "source": str(source),
        "bin_counts": [{"value": key, "count": bins[key]} for key in sorted(bins)],
        "examples": dict(examples),
    }


def frequency_nearest_summary(
    records: List[Dict[str, Any]],
    nearest: List[Tuple[float, int, int]],
    frequencies: collections.Counter,
) -> List[Dict[str, Any]]:
    if not frequencies:
        return []

    totals = collections.Counter()
    same_trade = collections.Counter()
    same_year = collections.Counter()
    same_street = collections.Counter()

    for _, index, other_index in nearest:
        record = records[index]
        other = records[other_index]
        bin_name = frequency_bin(frequencies[record.get("business_type") or ""])
        totals[bin_name] += 1
        same_trade[bin_name] += record.get("business_type") == other.get("business_type")
        same_year[bin_name] += record.get("year") == other.get("year")
        same_street[bin_name] += record.get("adopted_street_name") == other.get("adopted_street_name")

    order = [
        "singleton",
        "rare_2_to_3",
        "uncommon_4_to_10",
        "medium_11_to_100",
        "common_101_to_1000",
        "dominant_1001_plus",
    ]
    rows = []
    for bin_name in order:
        total = totals[bin_name]
        if not total:
            continue
        rows.append(
            {
                "bin": bin_name,
                "count": total,
                "same_trade_rate": same_trade[bin_name] / total,
                "same_year_rate": same_year[bin_name] / total,
                "same_street_rate": same_street[bin_name] / total,
            }
        )
    return rows


def make_report(data: Dict[str, Any], args: argparse.Namespace) -> Dict[str, Any]:
    records = data["records"]
    nearest = nearest_neighbors(records)
    trade_frequencies = collections.Counter()
    if not args.no_frequency_source:
        trade_frequencies = load_trade_frequencies(args.frequency_source)
    return {
        "input": str(args.input),
        "run_name": data.get("run_name"),
        "text_mode": data.get("text_mode"),
        "mode": data.get("mode"),
        "model": data.get("model"),
        "sample": data.get("sample"),
        "umap": data.get("umap"),
        "record_count": len(records),
        "by_year": counter_table(collections.Counter(record.get("year") for record in records), 20),
        "by_quality": counter_table(collections.Counter(record.get("qa_locationtype") for record in records), 20),
        "top_trades": counter_table(collections.Counter(record.get("business_type") or "(blank)" for record in records), 20),
        "top_streets": counter_table(collections.Counter(record.get("adopted_street_name") or "(blank)" for record in records), 20),
        "nearest_neighbors": nearest_summary(records, nearest, args.examples),
        "random_baseline": random_baseline(records, args.random_pairs, args.seed),
        "compact_recurring_trades": compact_recurring_trades(records),
        "trade_frequency": trade_frequency_summary(records, trade_frequencies, args.frequency_source),
        "trade_frequency_nearest": frequency_nearest_summary(records, nearest, trade_frequencies),
    }


def percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def list_table(rows: Iterable[Dict[str, Any]], key_label: str = "Value") -> str:
    lines = [f"| {key_label} | Count |", "| --- | ---: |"]
    for row in rows:
        lines.append(f"| {row['value']} | {row['count']} |")
    return "\n".join(lines)


def render_markdown(report: Dict[str, Any]) -> str:
    nearest = report["nearest_neighbors"]
    random_base = report["random_baseline"]
    lines = [
        "# Sands UMAP Analysis",
        "",
        f"- Input: `{report['input']}`",
        f"- Run: `{report.get('run_name')}`",
        f"- Text mode: `{report.get('text_mode')}`",
        f"- Records: `{report['record_count']}`",
        f"- Sample: `{report.get('sample')}`",
        f"- UMAP: `{report.get('umap')}`",
        "",
        "## Nearest-Neighbor Diagnostics",
        "",
        "| Measure | UMAP nearest | Random baseline |",
        "| --- | ---: | ---: |",
        f"| Same trade | {percent(nearest['same_trade_rate'])} | {percent(random_base['same_trade_rate'])} |",
        f"| Same year | {percent(nearest['same_year_rate'])} | {percent(random_base['same_year_rate'])} |",
        f"| Same adopted street | {percent(nearest['same_street_rate'])} | {percent(random_base['same_street_rate'])} |",
        "",
        f"- UMAP/geographic distance correlation: `{random_base['umap_geo_distance_correlation']:.3f}`",
        f"- Median geographic distance between UMAP nearest neighbours: `{nearest['median_geo_distance_degrees']:.4f}` degrees",
        "",
        "## Years",
        "",
        list_table(report["by_year"], "Year"),
        "",
        "## Top Trades",
        "",
        list_table(report["top_trades"], "Trade"),
        "",
        "## Top Streets",
        "",
        list_table(report["top_streets"], "Street"),
        "",
        "## Compact Recurring Trades",
        "",
        "| Trade | Count | Year count | Average radius | Years |",
        "| --- | ---: | ---: | ---: | --- |",
    ]

    for row in report["compact_recurring_trades"]:
        years = ", ".join(str(year) for year in row["years"])
        lines.append(
            f"| {row['trade']} | {row['count']} | {row['year_count']} | "
            f"{row['average_radius']:.3f} | {years} |"
        )

    lines.extend(["", "## Closest Pairs", ""])
    for example in report["nearest_neighbors"]["examples"]:
        a = example["a"]
        b = example["b"]
        lines.extend(
            [
                f"- Distance `{example['umap_distance']:.4f}`",
                f"  - A: {a['year']} | {a['address']} | {a['business_name']} | {a['business_type']}",
                f"  - B: {b['year']} | {b['address']} | {b['business_name']} | {b['business_type']}",
            ]
        )

    if report.get("trade_frequency"):
        lines.extend(["", "## Common Vs Rare Trades", ""])
        lines.append(list_table(report["trade_frequency"]["bin_counts"], "Global frequency bin"))
        if report.get("trade_frequency_nearest"):
            lines.extend(
                [
                    "",
                    "| Global frequency bin | Count | Same trade | Same year | Same adopted street |",
                    "| --- | ---: | ---: | ---: | ---: |",
                ]
            )
            for row in report["trade_frequency_nearest"]:
                lines.append(
                    f"| {row['bin']} | {row['count']} | {percent(row['same_trade_rate'])} | "
                    f"{percent(row['same_year_rate'])} | {percent(row['same_street_rate'])} |"
                )
        lines.append("")
        for bin_name, examples in report["trade_frequency"]["examples"].items():
            lines.append(f"### {bin_name}")
            lines.append("")
            for example in examples:
                lines.append(
                    f"- `{example['global_count']}` | {example['year']} | "
                    f"{example['trade']} | {example['business_name']}"
                )
            lines.append("")

    return "\n".join(lines) + "\n"


def main() -> None:
    args = parse_args()
    data = json.loads(args.input.read_text(encoding="utf8"))
    report = make_report(data, args)

    output = args.output
    if output is None:
        output = args.input.with_name("analysis.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_markdown(report), encoding="utf8")
    print(f"Wrote analysis report to {output}")

    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
        print(f"Wrote analysis JSON to {args.json_output}")


if __name__ == "__main__":
    main()
