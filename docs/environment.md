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

## Map Stack Decision

The map prototype will use Mapbox rather than MapLibre for the first build. This is a small adjustment from the original project plan; the data/API shape remains the same.

Keep Mapbox usage isolated behind the frontend map component so the rest of the app continues to depend on ordinary longitude/latitude records and API responses.
