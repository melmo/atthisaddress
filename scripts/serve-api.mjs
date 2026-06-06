import http from "node:http";
import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execFileAsync = promisify(execFile);

const DEFAULT_DATABASE = "data/at-this-address.sqlite";
const DEFAULT_HOST = "127.0.0.1";
const DEFAULT_PORT = 5174;

const LISTING_FIELDS = [
  "vdpid",
  "unique_id",
  "directory",
  "directory_ts",
  "business_type",
  "business_name",
  "anzsic_subdivision",
  "anzsic_subdivision_title",
  "address",
  "page",
  "adopted_street_no",
  "adopted_street_name",
  "adopted_street_type",
  "adopted_corner",
  "adopted_locality",
  "pregeocode_status",
  "returned_street_no",
  "returned_street_name",
  "returned_street_type",
  "returned_locality",
  "geocode_partial_match",
  "geocode_result_type",
  "geocode_location_type",
  "geocode_status",
  "post_geocode_location_quality",
  "qa_status",
  "qa_issue",
  "qa_locationtype",
  "qa_source",
  "slv_url",
  "vicmapadd",
  "vicmapproduct",
  "vicmappfi",
  "anzsic_business_code_vdpid",
  "longitude",
  "latitude",
];

const POINT_FIELDS = [
  "vdpid",
  "directory",
  "business_type",
  "business_name",
  "address",
  "adopted_locality",
  "qa_locationtype",
  "post_geocode_location_quality",
  "longitude",
  "latitude",
];

function parseArgs(argv) {
  const options = {
    database: DEFAULT_DATABASE,
    host: DEFAULT_HOST,
    port: DEFAULT_PORT,
  };

  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    const next = argv[index + 1];

    if (arg === "--database") {
      options.database = next;
      index += 1;
    } else if (arg === "--host") {
      options.host = next;
      index += 1;
    } else if (arg === "--port") {
      options.port = Number.parseInt(next, 10);
      index += 1;
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }

  if (!Number.isFinite(options.port) || options.port < 1 || options.port > 65535) {
    throw new Error("--port must be between 1 and 65535");
  }

  return options;
}

function sqlIdentifier(value) {
  return `"${value.replaceAll('"', '""')}"`;
}

function fieldList(fields) {
  return fields.map(sqlIdentifier).join(", ");
}

function sqlText(value) {
  return `'${String(value).replaceAll("'", "''")}'`;
}

function jsonResponse(response, status, payload) {
  const body = JSON.stringify(payload);
  response.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "access-control-allow-origin": "*",
  });
  response.end(body);
}

function parseNumber(searchParams, name, { min = -Infinity, max = Infinity } = {}) {
  const raw = searchParams.get(name);
  if (raw === null || raw.trim() === "") return null;

  const value = Number(raw);
  if (!Number.isFinite(value) || value < min || value > max) {
    throw Object.assign(new Error(`Invalid ${name}`), { status: 400 });
  }

  return value;
}

function parseInteger(searchParams, name, { min = -Infinity, max = Infinity } = {}) {
  const value = parseNumber(searchParams, name, { min, max });
  if (value === null) return null;
  if (!Number.isInteger(value)) {
    throw Object.assign(new Error(`Invalid ${name}`), { status: 400 });
  }
  return value;
}

function parseBbox(searchParams) {
  const raw = searchParams.get("bbox");
  if (!raw) {
    throw Object.assign(new Error("Missing bbox"), { status: 400 });
  }

  const parts = raw.split(",").map((part) => Number(part.trim()));
  if (parts.length !== 4 || parts.some((part) => !Number.isFinite(part))) {
    throw Object.assign(new Error("bbox must be west,south,east,north"), { status: 400 });
  }

  const [west, south, east, north] = parts;
  if (west >= east || south >= north) {
    throw Object.assign(new Error("Invalid bbox order"), { status: 400 });
  }

  return { west, south, east, north };
}

async function query(database, sql) {
  const { stdout } = await execFileAsync("sqlite3", ["-json", database, sql], {
    maxBuffer: 50 * 1024 * 1024,
  });

  if (stdout.trim() === "") return [];
  return JSON.parse(stdout);
}

function appendYearFilter(where, searchParams) {
  const year = parseInteger(searchParams, "year", { min: 1800, max: 2100 });
  if (year !== null) {
    where.push(`directory = ${year}`);
  }
}

async function handleHealth(database) {
  const rows = await query(database, "SELECT count(*) AS listings FROM listings;");
  return {
    ok: true,
    database,
    listings: rows[0]?.listings ?? 0,
  };
}

async function handleGetListing(database, id) {
  if (!/^\d+$/.test(id)) {
    throw Object.assign(new Error("Invalid listing id"), { status: 400 });
  }

  const rows = await query(
    database,
    `SELECT ${fieldList(LISTING_FIELDS)} FROM listings WHERE vdpid = ${id} LIMIT 1;`,
  );

  if (rows.length === 0) {
    throw Object.assign(new Error("Listing not found"), { status: 404 });
  }

  return rows[0];
}

async function handleNearest(database, searchParams) {
  const longitude = parseNumber(searchParams, "longitude", { min: -180, max: 180 });
  const latitude = parseNumber(searchParams, "latitude", { min: -90, max: 90 });
  const radius = parseNumber(searchParams, "radius", { min: 0.001, max: 2 }) ?? 0.02;
  const limit = parseInteger(searchParams, "limit", { min: 1, max: 50 }) ?? 1;

  if (longitude === null || latitude === null) {
    throw Object.assign(new Error("longitude and latitude are required"), { status: 400 });
  }

  const where = [
    `longitude BETWEEN ${longitude - radius} AND ${longitude + radius}`,
    `latitude BETWEEN ${latitude - radius} AND ${latitude + radius}`,
  ];
  appendYearFilter(where, searchParams);

  return query(
    database,
    `
SELECT ${fieldList(LISTING_FIELDS)},
  ((longitude - ${longitude}) * (longitude - ${longitude})) +
  ((latitude - ${latitude}) * (latitude - ${latitude})) AS distance_degrees
FROM listings
WHERE ${where.join(" AND ")}
ORDER BY distance_degrees ASC
LIMIT ${limit};
`.trim(),
  );
}

async function handleList(database, searchParams) {
  const { west, south, east, north } = parseBbox(searchParams);
  const limit = parseInteger(searchParams, "limit", { min: 1, max: 10000 }) ?? 2000;
  const businessType = searchParams.get("business_type");
  const where = [
    `longitude BETWEEN ${west} AND ${east}`,
    `latitude BETWEEN ${south} AND ${north}`,
  ];

  appendYearFilter(where, searchParams);

  if (businessType) {
    where.push(`business_type = ${sqlText(businessType)}`);
  }

  return query(
    database,
    `
SELECT ${fieldList(POINT_FIELDS)}
FROM listings
WHERE ${where.join(" AND ")}
ORDER BY directory, vdpid
LIMIT ${limit};
`.trim(),
  );
}

async function route(database, request) {
  const url = new URL(request.url, "http://localhost");

  if (request.method === "OPTIONS") {
    return { status: 204, body: null };
  }

  if (request.method !== "GET") {
    throw Object.assign(new Error("Method not allowed"), { status: 405 });
  }

  if (url.pathname === "/api/health") {
    return { status: 200, body: await handleHealth(database) };
  }

  if (url.pathname === "/api/listings") {
    return { status: 200, body: { listings: await handleList(database, url.searchParams) } };
  }

  if (url.pathname === "/api/listings/nearest") {
    return { status: 200, body: { listings: await handleNearest(database, url.searchParams) } };
  }

  const listingMatch = /^\/api\/listings\/(\d+)$/.exec(url.pathname);
  if (listingMatch) {
    return { status: 200, body: await handleGetListing(database, listingMatch[1]) };
  }

  throw Object.assign(new Error("Not found"), { status: 404 });
}

try {
  const options = parseArgs(process.argv.slice(2));
  const server = http.createServer(async (request, response) => {
    try {
      const result = await route(options.database, request);
      if (result.status === 204) {
        response.writeHead(204, {
          "access-control-allow-origin": "*",
          "access-control-allow-methods": "GET, OPTIONS",
          "access-control-allow-headers": "content-type",
        });
        response.end();
      } else {
        jsonResponse(response, result.status, result.body);
      }
    } catch (error) {
      jsonResponse(response, error.status ?? 500, {
        error: error.message,
      });
    }
  });

  server.on("error", (error) => {
    console.error(`Failed to start API server: ${error.message}`);
    process.exitCode = 1;
  });

  server.listen(options.port, options.host, () => {
    console.log(`API listening at http://${options.host}:${options.port}`);
    console.log(`Using database ${options.database}`);
  });
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
