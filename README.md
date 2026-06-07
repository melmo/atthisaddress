# At This Address

At This Address is an early-stage creative research prototype for exploring historical Melbourne through the Sands & McDougall business directories, map interaction, and language-model-generated textual fragments.

The aim is not a polished product yet. The first goal is a fast local instrument for inspecting archival listings, clicking around Melbourne, and observing how models respond when grounded in imperfect historical records.

## Project Shape

Phase 1 is intended to build:

- A repeatable data pipeline for the Victorian Government Historical Business Listings dataset.
- A React, TypeScript, and Mapbox map interface.
- Click-to-nearest-listing exploration.
- A generation panel that sends selected records to an OpenAI model and displays a short textual fragment.

The project is interested in archival traces, spatial uncertainty, material residue, model decay, ambiguity, and unexpected associations.

## Dataset

Primary source:

https://discover.data.vic.gov.au/dataset/historical-business-listings-from-sands-mcdougall-directories

Initial inspection notes are in [docs/dataset-notes.md](docs/dataset-notes.md).

Current local inspection found:

- WFS layer: `open-data-platform:sands_mcdougall_public`
- Total records: `552,949`
- Directory years: `1896`, `1905`, `1915`, `1925`, `1935`, `1945`, `1955`, `1965`, `1974`
- Recommended web coordinates: `EPSG:4326`, longitude/latitude
- Practical Phase 1 filter: prefer `Street Address Match` and `Street Address Interpolated`; keep `Street Level` as lower precision; exclude `Locality Level` from default nearest-click lookup.

Large raw downloads are stored locally under `data/raw/` and intentionally ignored by git.

## Data Pipeline

Build the practical Phase 1 listings dataset from the local raw CSV:

```sh
npm run build:listings
npm run build:sqlite
```

The scripts read `data/raw/sands-mcdougall/sands_mcdougall_public.csv` and write ignored generated files:

- `data/listings.json`
- `data/listings.stats.json`
- `data/at-this-address.sqlite`
- `data/at-this-address.stats.json`

The default `practical` mode includes `Street Address Match` and `Street Address Interpolated` records. Other modes are available:

```sh
npm run build:listings -- --mode strict
npm run build:listings -- --mode exploratory
npm run build:listings -- --mode all
npm run build:sqlite -- --mode exploratory
```

SQLite is the primary Phase 1 data store. It is generated at `data/at-this-address.sqlite`; the JSON output remains useful for debugging and static experiments. SQLite is the Phase 1 choice because the app is local, single-user, and exploratory. The schema and query layer should stay close to a future Postgres/PostGIS shape. See [docs/architecture-decisions.md](docs/architecture-decisions.md).

## Exploratory Research Workflows

The repo also includes standalone Sands research workflows. These use the existing raw CSV and write ignored outputs under `reports/sands/`, `scripts/umap/output/`, and `public/data/umap/`.

Run the UMAP workflow:

```sh
python3 -m pip install -r scripts/umap/requirements.txt
npm run umap:sands -- --run-name semantic-trade-10k --sample-size 10000 --text-mode semantic-trade
npm run umap:analyse -- public/data/umap/semantic-trade-10k/sands_umap.json
```

Run question-driven reports:

```sh
npm run sands:question -- --list
npm run sands:question -- rag-trade
npm run sands:question -- cbd-street-hierarchy
```

See [docs/umap-sands.md](docs/umap-sands.md), [docs/sands-question-reports.md](docs/sands-question-reports.md), and [docs/research-directions.md](docs/research-directions.md).

## Local API

Start the SQLite-backed local API:

```sh
npm run serve:api
```

Default URL:

`http://127.0.0.1:5174`

Current endpoints:

- `GET /api/health`
- `GET /api/listings/:id`
- `GET /api/listings/nearest?longitude=144.9631&latitude=-37.8136&limit=3`
- `GET /api/listings?bbox=144.95,-37.82,144.98,-37.79&year=1896&limit=100`
- `POST /api/generate` with `{ "vdpid": 383113 }`

## Frontend

Run the local API and frontend in separate terminals:

```sh
npm run serve:api
npm run dev
```

Then open:

`http://127.0.0.1:5173`

The map reads `VITE_MAPBOX_ACCESS_TOKEN` and `VITE_API_BASE_URL` from `.env`.

Routes:

- `/`: immersive map experience. The map starts quiet; click anywhere to reveal the nearest five listings, then generate a short fragment from any revealed record.
- `/explore`: archive explorer. Shows clustered listing points and supports year filtering.

## Environment

Copy the example env file and add a Mapbox public access token:

```sh
cp .env.example .env
```

Required for the future map frontend:

- `VITE_MAPBOX_ACCESS_TOKEN`
- `VITE_API_BASE_URL`
- `OPENAI_API_KEY`
- `OPENAI_MODEL`

See [docs/environment.md](docs/environment.md).

## Development Status

This repository currently contains project notes, dataset inspection documentation, JSON/SQLite data pipeline scripts, a small SQLite-backed local API, the first Mapbox map interface, exploratory UMAP workflows, and question-driven Sands research reports.

See [project.md](project.md) for the fuller concept, prompting philosophy, and future experiment ideas.
