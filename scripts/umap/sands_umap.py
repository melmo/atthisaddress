#!/usr/bin/env python3
"""Build an exploratory UMAP projection for Sands & McDougall listings."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


DEFAULT_INPUT = Path("data/raw/sands-mcdougall/sands_mcdougall_public.csv")
DEFAULT_EMBEDDINGS = Path("scripts/umap/output/sands_embeddings.jsonl")
DEFAULT_JSON_OUTPUT = Path("public/data/sands_umap.json")
DEFAULT_HTML_OUTPUT = Path("scripts/umap/output/sands_umap.html")
DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

MODES = {
    "strict": {"Street Address Match"},
    "practical": {"Street Address Match", "Street Address Interpolated"},
    "exploratory": {"Street Address Match", "Street Address Interpolated", "Street Level"},
    "all": None,
}

POINT_RE = re.compile(r"^POINT \((-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)\)$")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Embed Sands & McDougall records and reduce them to 2D with UMAP."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--embeddings-output", type=Path, default=DEFAULT_EMBEDDINGS)
    parser.add_argument("--json-output", type=Path, default=DEFAULT_JSON_OUTPUT)
    parser.add_argument("--html-output", type=Path, default=DEFAULT_HTML_OUTPUT)
    parser.add_argument("--run-name", default=None)
    parser.add_argument(
        "--publish-latest",
        action="store_true",
        help="Also write public/data/sands_umap.json for the app/latest view.",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument(
        "--text-mode",
        choices=("full", "trade-name-year", "semantic-trade", "address-year"),
        default="full",
        help="Record text representation to embed.",
    )
    parser.add_argument(
        "--feature-mode",
        choices=("text", "geo-year", "text-geo-year"),
        default="text",
        help="Feature matrix to pass to UMAP.",
    )
    parser.add_argument("--text-weight", type=float, default=1.0)
    parser.add_argument("--geo-weight", type=float, default=1.0)
    parser.add_argument("--year-weight", type=float, default=1.0)
    parser.add_argument("--mode", choices=MODES.keys(), default="practical")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--sample-size", type=int, default=None)
    parser.add_argument(
        "--sample-strategy",
        choices=("year", "year-trade"),
        default="year-trade",
        help="Stratification strategy used with --sample-size.",
    )
    parser.add_argument("--sample-seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--n-neighbors", type=int, default=15)
    parser.add_argument("--min-dist", type=float, default=0.1)
    parser.add_argument("--metric", default="cosine")
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--force-embeddings", action="store_true")
    return parser.parse_args()


def require_dependencies(needs_text_model: bool) -> Tuple[Any, Any, Any]:
    missing = []
    try:
        import numpy as np
    except ImportError:
        missing.append("numpy")
        np = None
    try:
        import umap
    except ImportError:
        missing.append("umap-learn")
        umap = None
    if needs_text_model:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            missing.append("sentence-transformers")
            SentenceTransformer = None
    else:
        SentenceTransformer = None

    if missing:
        names = ", ".join(missing)
        raise SystemExit(
            f"Missing Python dependencies: {names}\n"
            "Install them with: python3 -m pip install -r scripts/umap/requirements.txt"
        )

    return np, umap, SentenceTransformer


def parse_point(wkt: str) -> Optional[Tuple[float, float]]:
    match = POINT_RE.match(wkt or "")
    if not match:
        return None
    return float(match.group(1)), float(match.group(2))


def clean(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def clean_int(value: Any) -> Optional[int]:
    text = clean(value)
    if text is None:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def make_id(row: Dict[str, str], longitude: float, latitude: float) -> str:
    for field in ("vdpid", "unique_id"):
        value = clean(row.get(field))
        if value:
            return value
    key = "|".join(
        clean(row.get(field)) or ""
        for field in ("directory", "address", "business_name", "business_type")
    )
    key = f"{key}|{longitude:.7f}|{latitude:.7f}"
    return hashlib.sha1(key.encode("utf8")).hexdigest()[:16]


def make_text(record: Dict[str, Any]) -> str:
    return "\n".join(
        [
            f"YEAR: {record['year'] or ''}",
            f"ADDRESS: {record['address'] or ''}",
            f"NAME: {record['business_name'] or ''}",
            f"TRADE: {record['business_type'] or ''}",
            f"LAT: {record['latitude']}",
            f"LON: {record['longitude']}",
        ]
    )


def make_trade_name_year_text(record: Dict[str, Any]) -> str:
    return "\n".join(
        [
            f"YEAR: {record['year'] or ''}",
            f"NAME: {record['business_name'] or ''}",
            f"TRADE: {record['business_type'] or ''}",
        ]
    )


def make_semantic_trade_text(record: Dict[str, Any]) -> str:
    return "\n".join(
        [
            f"NAME: {record['business_name'] or ''}",
            f"TRADE: {record['business_type'] or ''}",
        ]
    )


def make_address_year_text(record: Dict[str, Any]) -> str:
    return "\n".join(
        [
            f"YEAR: {record['year'] or ''}",
            f"ADDRESS: {record['address'] or ''}",
            f"ADOPTED STREET: {record['adopted_street_name'] or ''}",
        ]
    )


def make_record_text(record: Dict[str, Any], text_mode: str) -> str:
    if text_mode == "trade-name-year":
        return make_trade_name_year_text(record)
    if text_mode == "semantic-trade":
        return make_semantic_trade_text(record)
    if text_mode == "address-year":
        return make_address_year_text(record)
    return make_text(record)


def apply_run_name(args: argparse.Namespace) -> None:
    if not args.run_name:
        return
    safe_run_name = re.sub(r"[^A-Za-z0-9._-]+", "-", args.run_name).strip("-")
    if not safe_run_name:
        raise SystemExit("--run-name must contain at least one filename-safe character")
    args.run_name = safe_run_name
    args.embeddings_output = Path("scripts/umap/output") / safe_run_name / "sands_embeddings.jsonl"
    args.html_output = Path("scripts/umap/output") / safe_run_name / "sands_umap.html"
    args.json_output = Path("public/data/umap") / safe_run_name / "sands_umap.json"


def read_records(input_path: Path, mode: str, limit: Optional[int]) -> List[Dict[str, Any]]:
    allowed_location_types = MODES[mode]
    records: List[Dict[str, Any]] = []

    with input_path.open("r", encoding="utf8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            point = parse_point(row.get("geom", ""))
            if point is None:
                continue

            qa_locationtype = clean(row.get("qa_locationtype"))
            if allowed_location_types is not None and qa_locationtype not in allowed_location_types:
                continue

            longitude, latitude = point
            record = {
                "id": make_id(row, longitude, latitude),
                "vdpid": clean_int(row.get("vdpid")),
                "unique_id": clean_int(row.get("unique_id")),
                "year": clean_int(row.get("directory")),
                "directory_ts": clean(row.get("directory_ts")),
                "address": clean(row.get("address")),
                "adopted_street_name": clean(row.get("adopted_street_name")),
                "business_name": clean(row.get("business_name")),
                "business_type": clean(row.get("business_type")),
                "latitude": latitude,
                "longitude": longitude,
                "qa_locationtype": qa_locationtype,
                "post_geocode_location_quality": clean(row.get("post_geocode_location_quality")),
            }
            record["decade"] = (record["year"] // 10 * 10) if record["year"] else None
            records.append(record)

            if limit is not None and len(records) >= limit:
                break

    return records


def grouped_round_robin(
    records: Sequence[Dict[str, Any]],
    group_keys: Sequence[str],
    sample_size: int,
    seed: int,
) -> List[Dict[str, Any]]:
    rng = random.Random(seed)
    groups: Dict[Tuple[Any, ...], List[Dict[str, Any]]] = {}
    for record in records:
        key = tuple(record.get(field) or "(blank)" for field in group_keys)
        groups.setdefault(key, []).append(record)

    for group in groups.values():
        rng.shuffle(group)

    group_keys_order = list(groups.keys())
    rng.shuffle(group_keys_order)

    sampled: List[Dict[str, Any]] = []
    while len(sampled) < sample_size and group_keys_order:
        next_group_keys = []
        for key in group_keys_order:
            group = groups[key]
            if group:
                sampled.append(group.pop())
                if len(sampled) >= sample_size:
                    break
            if group:
                next_group_keys.append(key)
        group_keys_order = next_group_keys

    rng.shuffle(sampled)
    return sampled


def stratified_sample(records: List[Dict[str, Any]], args: argparse.Namespace) -> List[Dict[str, Any]]:
    if args.sample_size is None:
        return records
    if args.sample_size < 1:
        raise SystemExit("--sample-size must be a positive integer")
    if args.sample_size >= len(records):
        return records

    if args.sample_strategy == "year":
        group_keys = ("year",)
    else:
        group_keys = ("year", "business_type")

    sampled = grouped_round_robin(records, group_keys, args.sample_size, args.sample_seed)
    print(
        f"Selected {len(sampled):,} records from {len(records):,} usable records "
        f"with {args.sample_strategy} stratified sampling."
    )
    return sampled


def cache_header(args: argparse.Namespace, records: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "schema_version": 1,
        "kind": "sands_embeddings",
        "model": args.model,
        "text_mode": args.text_mode,
        "feature_mode": args.feature_mode,
        "input": str(args.input),
        "mode": args.mode,
        "limit": args.limit,
        "sample_size": args.sample_size,
        "sample_strategy": args.sample_strategy,
        "sample_seed": args.sample_seed,
        "record_count": len(records),
        "record_ids_hash": hashlib.sha256(
            "\n".join(str(record["id"]) for record in records).encode("utf8")
        ).hexdigest(),
    }


def load_embedding_cache(path: Path, header: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    if not path.exists():
        return None

    with path.open("r", encoding="utf8") as handle:
        first = handle.readline()
        if not first:
            return None
        cached_header = json.loads(first)
        if cached_header.get("metadata") != header:
            return None
        return [json.loads(line) for line in handle if line.strip()]


def write_embedding_cache(path: Path, header: Dict[str, Any], rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(f"{path.suffix}.tmp")
    with temp_path.open("w", encoding="utf8") as handle:
        handle.write(json.dumps({"metadata": header}, ensure_ascii=False) + "\n")
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    temp_path.replace(path)


def embed_records(args: argparse.Namespace, records: List[Dict[str, Any]], SentenceTransformer: Any) -> List[Dict[str, Any]]:
    header = cache_header(args, records)
    if not args.force_embeddings:
        cached = load_embedding_cache(args.embeddings_output, header)
        if cached is not None:
            print(f"Using cached embeddings from {args.embeddings_output}")
            return cached

    print(f"Embedding {len(records):,} records with {args.model}")
    model = SentenceTransformer(args.model)
    texts = [record["text"] for record in records]
    embeddings = model.encode(
        texts,
        batch_size=args.batch_size,
        show_progress_bar=True,
        normalize_embeddings=True,
    )

    rows = []
    for record, embedding in zip(records, embeddings):
        rows.append(
            {
                "id": record["id"],
                "text": record["text"],
                "metadata": {key: value for key, value in record.items() if key != "text"},
                "embedding": [float(value) for value in embedding],
            }
        )

    write_embedding_cache(args.embeddings_output, header, rows)
    print(f"Wrote embeddings to {args.embeddings_output}")
    return rows


def write_json_output(path: Path, args: argparse.Namespace, points: List[Dict[str, Any]]) -> None:
    payload = {
        "schema_version": 1,
        "source": "Sands & McDougall historical business listings",
        "mode": args.mode,
        "model": args.model,
        "text_mode": args.text_mode,
        "feature_mode": args.feature_mode,
        "weights": {
            "text": args.text_weight,
            "geo": args.geo_weight,
            "year": args.year_weight,
        },
        "run_name": args.run_name,
        "sample": {
            "size": args.sample_size,
            "strategy": args.sample_strategy if args.sample_size is not None else None,
            "seed": args.sample_seed if args.sample_size is not None else None,
        },
        "umap": {
            "n_neighbors": args.n_neighbors,
            "min_dist": args.min_dist,
            "metric": args.metric,
            "random_state": args.random_state,
        },
        "records": points,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
    print(f"Wrote UMAP JSON to {path}")


def min_max_scale(values: List[float]) -> List[float]:
    minimum = min(values)
    maximum = max(values)
    if maximum == minimum:
        return [0.0 for _ in values]
    return [((value - minimum) / (maximum - minimum) * 2.0) - 1.0 for value in values]


def numeric_feature_matrix(records: List[Dict[str, Any]], np: Any, args: argparse.Namespace) -> Any:
    latitudes = min_max_scale([float(record["latitude"]) for record in records])
    longitudes = min_max_scale([float(record["longitude"]) for record in records])
    years = min_max_scale([float(record["year"] or 0) for record in records])
    rows = [
        [
            longitudes[index] * args.geo_weight,
            latitudes[index] * args.geo_weight,
            years[index] * args.year_weight,
        ]
        for index in range(len(records))
    ]
    return np.array(rows, dtype=np.float32)


def build_feature_matrix(
    args: argparse.Namespace,
    records: List[Dict[str, Any]],
    np: Any,
    SentenceTransformer: Any,
) -> Tuple[Any, Optional[List[Dict[str, Any]]]]:
    if args.feature_mode == "geo-year":
        return numeric_feature_matrix(records, np, args), None

    embedded_rows = embed_records(args, records, SentenceTransformer)
    text_matrix = np.array([row["embedding"] for row in embedded_rows], dtype=np.float32) * args.text_weight
    if args.feature_mode == "text":
        return text_matrix, embedded_rows

    numeric_matrix = numeric_feature_matrix(records, np, args)
    return np.concatenate([text_matrix, numeric_matrix], axis=1), embedded_rows


def write_html_output(path: Path, json_path: Path, points: List[Dict[str, Any]]) -> None:
    try:
        import plotly.graph_objects as go
        from plotly.offline import plot
    except ImportError:
        print("Skipping HTML output because plotly is not installed.")
        return

    hover = [
        "<br>".join(
            [
                f"Year: {point.get('year') or ''}",
                f"Address: {point.get('address') or ''}",
                f"Name: {point.get('business_name') or ''}",
                f"Trade: {point.get('business_type') or ''}",
                f"Quality: {point.get('qa_locationtype') or ''}",
            ]
        )
        for point in points
    ]

    figure = go.Figure(
        data=[
            go.Scattergl(
                x=[point["umap_x"] for point in points],
                y=[point["umap_y"] for point in points],
                mode="markers",
                marker={
                    "size": 5,
                    "opacity": 0.7,
                    "color": [point.get("decade") for point in points],
                    "colorscale": "Viridis",
                    "colorbar": {"title": "Decade"},
                },
                text=hover,
                hoverinfo="text",
            )
        ]
    )
    figure.update_layout(
        title="Sands & McDougall UMAP projection",
        xaxis_title="UMAP 1",
        yaxis_title="UMAP 2",
        template="plotly_white",
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    html = plot(figure, include_plotlyjs=True, output_type="div")
    relative_json = json_path.as_posix()
    path.write_text(
        "\n".join(
            [
                "<!doctype html>",
                '<html lang="en">',
                "<head>",
                '  <meta charset="utf-8">',
                "  <title>Sands & McDougall UMAP</title>",
                '  <meta name="viewport" content="width=device-width, initial-scale=1">',
                "</head>",
                "<body>",
                html,
                f'  <p style="font: 14px system-ui, sans-serif">Data: <code>{relative_json}</code></p>',
                "</body>",
                "</html>",
            ]
        ),
        encoding="utf8",
    )
    print(f"Wrote Plotly HTML to {path}")


def main() -> None:
    args = parse_args()
    apply_run_name(args)
    if args.limit is not None and args.limit < 1:
        raise SystemExit("--limit must be a positive integer")

    needs_text_model = args.feature_mode != "geo-year"
    np, umap, SentenceTransformer = require_dependencies(needs_text_model)
    records = read_records(args.input, args.mode, args.limit)
    records = stratified_sample(records, args)
    for record in records:
        record["text"] = make_record_text(record, args.text_mode)
    if len(records) < 2:
        raise SystemExit("Need at least two usable records to run UMAP.")

    matrix, embedded_rows = build_feature_matrix(args, records, np, SentenceTransformer)

    print(
        "Running UMAP "
        f"(n_neighbors={args.n_neighbors}, min_dist={args.min_dist}, "
        f"metric={args.metric}, random_state={args.random_state})"
    )
    reducer = umap.UMAP(
        n_neighbors=args.n_neighbors,
        min_dist=args.min_dist,
        metric=args.metric,
        random_state=args.random_state,
    )
    coordinates = reducer.fit_transform(matrix)

    points = []
    point_records = [row["metadata"] for row in embedded_rows] if embedded_rows is not None else records
    for record, (umap_x, umap_y) in zip(point_records, coordinates):
        point = {key: value for key, value in record.items() if key != "text"}
        point["umap_x"] = float(umap_x)
        point["umap_y"] = float(umap_y)
        points.append(point)

    write_json_output(args.json_output, args, points)
    if args.publish_latest and args.json_output != DEFAULT_JSON_OUTPUT:
        write_json_output(DEFAULT_JSON_OUTPUT, args, points)
    write_html_output(args.html_output, args.json_output, points)


if __name__ == "__main__":
    main()
