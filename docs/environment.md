# Environment

## Local Setup

Create a local `.env` file from the example:

```sh
cp .env.example .env
```

Then add a Mapbox public access token:

```sh
VITE_MAPBOX_ACCESS_TOKEN=pk.your_mapbox_token_here
VITE_API_BASE_URL=http://127.0.0.1:5174
OPENAI_API_KEY=sk-your_openai_api_key_here
OPENAI_MODEL=gpt-4.1-mini
```

`.env` is ignored by git. `.env.example` is committed as documentation only.

## Variables

### `VITE_MAPBOX_ACCESS_TOKEN`

Mapbox access token used by the browser map.

Use a public Mapbox token (`pk...`) intended for client-side apps. For development, restrict it in Mapbox to local origins once the frontend port is known, for example:

- `http://localhost:5173/*`
- `http://127.0.0.1:5173/*`

If the frontend port changes, add that origin too.

### `VITE_API_BASE_URL`

Base URL for the local SQLite-backed API.

Default:

`http://127.0.0.1:5174`

Start the API with:

```sh
npm run serve:api
```

### `OPENAI_API_KEY`

OpenAI API key used by the local API server for generated fragments.

This value is server-side only. Do not expose it through any `VITE_` variable.

### `OPENAI_MODEL`

Model used for generated archival fragments.

Default:

`gpt-4.1-mini`

The generation endpoint uses OpenAI's Responses API for text output. The implementation is intentionally small so model choice and prompt wording can change quickly during experiments.

## Map Stack Decision

The map prototype will use Mapbox rather than MapLibre for the first build. This is a small adjustment from the original project plan; the data/API shape remains the same.

Keep Mapbox usage isolated behind the frontend map component so the rest of the app continues to depend on ordinary longitude/latitude records and API responses.
