# At This Address

At This Address is an early-stage creative research prototype for exploring historical Melbourne through the Sands & McDougall business directories, map interaction, and language-model-generated textual fragments.

The aim is not a polished product yet. The first goal is a fast local instrument for inspecting archival listings, clicking around Melbourne, and observing how models respond when grounded in imperfect historical records.

## Project Shape

Phase 1 is intended to build:

- A repeatable data pipeline for the Victorian Government Historical Business Listings dataset.
- A React, TypeScript, and MapLibre map interface.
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

## Development Status

This repository currently contains project notes and dataset inspection documentation. The application and data pipeline have not been scaffolded yet.

See [project.md](project.md) for the fuller concept, prompting philosophy, and future experiment ideas.
