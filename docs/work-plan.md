# Work Plan

## Current Focus

Build Phase 1 as a local creative research instrument:

1. Prepare the Sands & McDougall data into a local SQLite database and compact derived datasets where useful.
2. Scaffold a React, TypeScript, and Mapbox map.
3. Support click-to-nearest archival listing lookup.
4. Display the selected listing and its quality metadata.
5. Add a simple OpenAI-backed generation panel for short textual fragments.

## Immediate Next Steps

### 1. Data Pipeline

- [x] Read the full local WFS CSV from `data/raw/sands-mcdougall/sands_mcdougall_public.csv`.
- [x] Parse WKT point geometry into longitude/latitude.
- [x] Apply a default Phase 1 filter:
  - include `Street Address Match`
  - include `Street Address Interpolated`
  - exclude `Locality Level`
  - keep `Street Level` available as an opt-in exploratory mode
- [x] Preserve enough fields for map inspection, prompt grounding, and later experiments.
- [x] Write a generated SQLite database to `data/at-this-address.sqlite`.
- [x] Keep the schema portable enough to move to Postgres/PostGIS later.
- [x] Keep JSON output as a secondary debugging/static-prototype artifact, not the primary app data store.
- [x] Emit stats on record counts by year and quality tier.

### 2. Local API

- [x] Add a small local API backed by SQLite.
- [x] Support `GET /api/listings/:id`.
- [x] Support `GET /api/listings/nearest?longitude=&latitude=`.
- [x] Support viewport queries for the map: `GET /api/listings?bbox=west,south,east,north&year=`.
- [x] Keep the API contract close to a future Postgres/PostGIS implementation.

### 3. Map Prototype

- [x] Scaffold a minimal React and TypeScript app.
- [x] Read `VITE_MAPBOX_ACCESS_TOKEN` from local env.
- [x] Query listings through a small local API backed by SQLite.
- [x] Render Melbourne with Mapbox.
- [x] Add clustered historical points.
- [x] Query nearest listing on map click.
- [ ] Visually QA map rendering in browser once the browser surface is available.

### 4. Generation Prototype

- [x] Add a small server/API route or local endpoint for OpenAI calls.
- [x] Start with the prompt in `project.md`.
- [x] Display generated text beside the selected archival record.
- [ ] Store generated fragments and prompt/model metadata in SQLite.

## Deferred

- Small-model comparison.
- Local model inference.
- Embeddings and latent-space visualisation.
- Location-aware audio walk.
- Any heavy design polish.
