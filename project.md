# At This Address

## Project Overview

This project explores historical Melbourne through the Sands & McDougall directories and small language models.

The immediate goal is NOT to build a polished product.

The immediate goal is to build a tool for exploring:

* historical business listings
* geographic distribution of businesses through time
* generated text derived from archival records
* the behaviour of large and small language models when grounded in archival material
* model breakdown, decay, ambiguity, traces, and unexpected associations

The project sits somewhere between:

* historical GIS
* digital humanities
* generative literature
* urban exploration
* creative machine learning

The user is intentionally interested in what happens when models are imperfect.

A technically correct poem is less interesting than a strange, evocative, partially-decayed response that still feels connected to the archive.

## Data Source

Use the Victorian Government Historical Business Listings dataset:

https://discover.data.vic.gov.au/dataset/historical-business-listings-from-sands-mcdougall-directories

This dataset contains geocoded business listings extracted from selected Sands & McDougall directories.

Important fields include:

* directory year
* business type
* business name
* address
* adopted street name
* locality
* geocode quality
* location precision
* latitude / longitude

The Sands & McDougall directories are a major historical resource covering Melbourne businesses, trades, streets and occupants. The downloadable dataset contains geocoded business listings from selected years between 1896 and 1974.

## Phase 1 Goal

Build a local web application that allows exploration of the archive.

The workflow should be:

1. Load the Sands & McDougall dataset.
2. Display records on a map.
3. User clicks somewhere on the map.
4. Find the nearest valid directory listing.
5. Display the archival record.
6. Send the record to a frontier model using a prompt.
7. Display generated text beside the map.

Do NOT optimise for poetry quality.

Optimise for speed of experimentation.

## Phase 1 Deliverables

### Data Pipeline

Create a repeatable process for:

* downloading dataset
* extracting usable fields
* converting into a lightweight web-friendly format

Suggested output:

data/listings.json

Keep enough metadata to support future experiments.

### Map Interface

Use:

* React
* TypeScript
* MapLibre

Requirements:

* Melbourne map
* historical points visible
* clustering if necessary
* click anywhere to query nearby entries
* inspect selected entry

The map is the primary interface.

### Generation Panel

When an entry is selected:

Show:

* year
* business name
* business type
* address
* original listing fields

Then generate text using an LLM.

For now:

* use OpenAI API
* use o3 or a comparable reasoning model
* generation can happen client-side or via a simple server route

Do not build a complex architecture yet.

## Prompting Philosophy

Avoid:

* nostalgia
* ghosts
* sentimentality
* "echoes of the past"
* historical tourism language

Instead explore:

* traces
* occupation
* decay
* materials
* weathering
* accidental poetry
* urban residue
* life flourishing in cracks

The model should behave more like an archivist, field naturalist, or psychogeographer than a poet.

### Initial Prompt

Given this historical directory entry:

[entry]

Write a short textual fragment inspired by the record.

Do not explain the history.

Do not tell a story.

Stay close to the physical details.

Focus on materials, trades, streets, weathering, absence, persistence and unexpected connections.

Maximum 80 words.

The output may be poetic, fragmentary, observational or incomplete.

## Future Directions (Do Not Build Yet)

The architecture should make these future experiments possible:

### Experiment 1

Compare frontier model output versus:

* Qwen 3B
* Llama 3B
* TinyLlama

using the same prompt.

### Experiment 2

Fine-tune a small model on:

* public-domain poetry
* Sands & McDougall listings
* synthetic bridge examples

### Experiment 3

Visualise latent-space behaviour.

Examples:

* nearest-neighbour listings
* embedding clusters by trade
* temporal drift between decades
* interpolation between business types

### Experiment 4

Generate text locally from an open-weight model.

### Experiment 5

Transform the system into a location-aware audio walk.

This is intentionally out of scope for Phase 1.

## Success Criteria

A successful Phase 1 prototype allows a user to:

* click anywhere in Melbourne
* inspect nearby historical directory records
* generate textual responses from those records
* rapidly iterate on prompts
* begin exploring how different models respond to archival material

The prototype should feel more like a creative research instrument than an application.
