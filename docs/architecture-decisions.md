# Architecture Decisions

## ADR 001: Use SQLite For Phase 1, Keep A Postgres Path Open

Date: 2026-06-06

Status: accepted

## Context

Phase 1 is a local, single-user creative research instrument. The project needs fast iteration over the Sands & McDougall listings, spatial lookup, record inspection, prompt experiments, and generated text. The current corpus is about `552949` rows, which is comfortably within local database territory.

The project may later become a hosted application, a heavier spatial analysis tool, or a multi-user research system. If that happens, Postgres with PostGIS may become the better long-term store.

## Decision

Use SQLite now.

Build the pipeline and application around a local generated database file, likely:

`data/at-this-address.sqlite`

Do not treat SQLite as a throwaway dead end. Design the schema and query layer with a future Postgres/PostGIS migration in mind.

## Why SQLite Now

- It is a single local file and needs no database server.
- It keeps the research loop light: rebuild, delete, copy, archive, or inspect the database directly.
- The dataset size is modest for SQLite.
- It avoids Docker, credentials, connection setup, and deployment-shaped complexity before the app exists.
- It is a good fit for a local map/prose instrument and future experiment tables.

## When To Move To Postgres

Move to Postgres, probably with PostGIS, when one or more of these become true:

- The app becomes hosted or multi-user.
- Concurrent writes matter.
- Spatial queries need PostGIS features such as advanced geometry operations, spatial joins, vector tiles, or richer spatial indexes.
- The dataset grows by orders of magnitude.
- Remote access, background jobs, or operational robustness become important.

## Portability Guidelines

Keep the SQLite implementation close to the eventual Postgres shape:

- Use boring relational tables and explicit columns.
- Keep ids stable and portable, e.g. `vdpid` from the source data.
- Store coordinates as `longitude` and `latitude` numeric columns.
- Keep archival text fields separate from generated/model-output fields.
- Avoid SQLite-only SQL where simple portable SQL will do.
- Hide database access behind a small query module or API layer rather than scattering SQL through UI code.
- Use simple migration files once the schema has more than one table.
- Prefer a nearest-record implementation that can later be swapped for PostGIS without changing the app contract.

## Likely Initial Tables

### `listings`

One row per filtered archival listing.

Important columns:

- `vdpid`
- `unique_id`
- `directory`
- `directory_ts`
- `business_type`
- `business_name`
- `address`
- `adopted_*` address fields
- `longitude`
- `latitude`
- QA and geocode quality fields
- ANZSIC classification fields

Likely indexes:

- `directory`
- `business_type`
- `qa_locationtype`
- `longitude`, `latitude`

### Future Tables

- `prompts`
- `models`
- `generation_runs`
- `generated_fragments`
- `embeddings`

These should be additive and not block the Phase 1 map.

## Immediate Consequence

The next pipeline step should add a SQLite build target. The existing JSON output can remain useful for debugging or tiny static prototypes, but the main local app should read through a small API backed by SQLite.
