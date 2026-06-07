# Sands UMAP Workflow

This workflow embeds Sands & McDougall historical business listing records and reduces the embeddings to two dimensions with UMAP for visual inspection.

It uses the existing raw Sands CSV at `data/raw/sands-mcdougall/sands_mcdougall_public.csv`. It does not duplicate the source dataset.

## What It Does

The script reads usable Sands records, using the same location-quality modes as the existing data scripts:

- `strict`: `Street Address Match`
- `practical`: `Street Address Match`, `Street Address Interpolated`
- `exploratory`: practical plus `Street Level`
- `all`: no location-quality filter

For each record it builds text in this form:

```text
YEAR: 1897
ADDRESS: 101 Collins Street
NAME: Dr J E Nihill
TRADE: Medical Practitioner
LAT: -37.x
LON: 144.x
```

It preserves structured metadata including ids, year, address, adopted street name, business name, business type, latitude, longitude, and location-quality fields.

Embeddings are generated with `sentence-transformers/all-MiniLM-L6-v2` by default, cached to disk, then reduced to 2D with `umap-learn`.

## Setup

Install the Python dependencies:

```sh
python3 -m pip install -r scripts/umap/requirements.txt
```

## Run

For a first inspectable stratified sample:

```sh
npm run umap:sands -- --run-name stratified-full-10k --sample-size 10000
```

Or call Python directly:

```sh
python3 scripts/umap/sands_umap.py --run-name stratified-full-10k --sample-size 10000
```

Omit `--sample-size` to process all records included by the selected mode. The default mode is `practical`.

`--sample-size` reads all usable records for the selected mode, then samples them before embedding. This avoids taking the first records in source order. The default sampler is `year-trade`, which round-robins across `(year, business_type)` groups with a fixed seed.

`--limit` still exists, but it truncates the source stream before sampling. Use it only for parser/debug runs where source-order bias is acceptable.

Useful options:

```sh
python3 scripts/umap/sands_umap.py --mode exploratory --sample-size 25000
python3 scripts/umap/sands_umap.py --sample-size 10000 --sample-strategy year
python3 scripts/umap/sands_umap.py --sample-size 10000 --sample-seed 7
python3 scripts/umap/sands_umap.py --run-name trade-name-year-10k --sample-size 10000 --text-mode trade-name-year
python3 scripts/umap/sands_umap.py --run-name address-year-10k --sample-size 10000 --text-mode address-year
python3 scripts/umap/sands_umap.py --run-name semantic-trade-10k --sample-size 10000 --text-mode semantic-trade
python3 scripts/umap/sands_umap.py --run-name geo-year-10k --sample-size 10000 --feature-mode geo-year
python3 scripts/umap/sands_umap.py --run-name semantic-trade-geo-year-10k --sample-size 10000 --text-mode semantic-trade --feature-mode text-geo-year --geo-weight 0.35 --year-weight 0.2
python3 scripts/umap/sands_umap.py --run-name latest-experiment --sample-size 10000 --publish-latest
python3 scripts/umap/sands_umap.py --force-embeddings
python3 scripts/umap/sands_umap.py --n-neighbors 30 --min-dist 0.05
```

## Outputs

With `--run-name my-run`, outputs are non-destructive:

- `scripts/umap/output/my-run/sands_embeddings.jsonl`: cached embeddings plus source text and metadata.
- `public/data/umap/my-run/sands_umap.json`: UMAP coordinates plus preserved metadata for frontend/static use.
- `scripts/umap/output/my-run/sands_umap.html`: basic Plotly scatter plot, coloured by decade, with hover text for year, address, business name, trade, and location quality.

Without `--run-name`, the script keeps the original prototype defaults and overwrites:

- `scripts/umap/output/sands_embeddings.jsonl`
- `public/data/sands_umap.json`
- `scripts/umap/output/sands_umap.html`

Use `--publish-latest` with a named run to also write `public/data/sands_umap.json`.

The JSON output includes both geographic coordinates (`latitude`, `longitude`) and latent coordinates (`umap_x`, `umap_y`) so the two spaces can be compared.

When `--sample-size` is used, `public/data/sands_umap.json` records the sample size, strategy, and seed.

## Text Modes

The default `--text-mode full` embeds year, address, business name, trade, latitude, and longitude.

Comparison modes:

- `trade-name-year`: embeds only year, business name, and trade/business type.
- `semantic-trade`: embeds only business name and trade/business type.
- `address-year`: embeds only year, address, and adopted street name.

## Feature Modes

The default `--feature-mode text` runs UMAP on text embeddings only.

Comparison modes:

- `geo-year`: runs UMAP on numeric longitude, latitude, and year only. These values are min/max scaled before weighting.
- `text-geo-year`: concatenates text embeddings with scaled numeric longitude, latitude, and year.

Weights:

- `--text-weight`: scales the text embedding block.
- `--geo-weight`: scales both longitude and latitude.
- `--year-weight`: scales year.

The weights are interpretive controls. If `geo-weight` is high, the projection becomes more map-like. If `text-weight` is high, geographic structure becomes weaker.

## Analysis Reports

Generate a compact Markdown report for any named JSON output:

```sh
npm run umap:analyse -- public/data/umap/semantic-trade-10k/sands_umap.json
```

The default report path is `analysis.md` beside the input JSON. Reports include year/trade/street distributions, nearest-neighbour same-trade/year/street rates, a random baseline, compact recurring trades, and closest example pairs.

Reports also include common-vs-rare trade bins using the practical Sands corpus as the frequency reference.

## UMAP Parameters

Defaults:

- `n_neighbors`: `15`
- `min_dist`: `0.1`
- `metric`: `cosine`
- `random_state`: `42`

## Caveats

UMAP is exploratory and can produce visually persuasive nonsense.

Clusters need inspection before interpretation.

OCR/address noise and inconsistent trade names may dominate structure.

This is not evidence of historical truth; it is a way to look for patterns.
