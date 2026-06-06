import { createReadStream } from "node:fs";
import { mkdir, rename, rm, writeFile } from "node:fs/promises";
import { spawn } from "node:child_process";
import path from "node:path";
import { once } from "node:events";

const DEFAULT_INPUT = "data/raw/sands-mcdougall/sands_mcdougall_public.csv";
const DEFAULT_OUTPUT = "data/at-this-address.sqlite";
const DEFAULT_STATS_OUTPUT = "data/at-this-address.stats.json";

const MODES = {
  strict: new Set(["Street Address Match"]),
  practical: new Set(["Street Address Match", "Street Address Interpolated"]),
  exploratory: new Set([
    "Street Address Match",
    "Street Address Interpolated",
    "Street Level",
  ]),
  all: null,
};

const NUMERIC_FIELDS = new Set([
  "vdpid",
  "unique_id",
  "directory",
  "anzsic_subdivision",
  "anzsic_business_code_vdpid",
]);

const LISTING_COLUMNS = [
  ["vdpid", "INTEGER PRIMARY KEY"],
  ["unique_id", "INTEGER"],
  ["directory", "INTEGER"],
  ["directory_ts", "TEXT"],
  ["business_type", "TEXT"],
  ["business_name", "TEXT"],
  ["anzsic_subdivision", "INTEGER"],
  ["anzsic_subdivision_title", "TEXT"],
  ["address", "TEXT"],
  ["page", "TEXT"],
  ["adopted_street_no", "TEXT"],
  ["adopted_street_name", "TEXT"],
  ["adopted_street_type", "TEXT"],
  ["adopted_corner", "TEXT"],
  ["adopted_locality", "TEXT"],
  ["pregeocode_status", "TEXT"],
  ["returned_street_no", "TEXT"],
  ["returned_street_name", "TEXT"],
  ["returned_street_type", "TEXT"],
  ["returned_locality", "TEXT"],
  ["geocode_partial_match", "TEXT"],
  ["geocode_result_type", "TEXT"],
  ["geocode_location_type", "TEXT"],
  ["geocode_status", "TEXT"],
  ["post_geocode_location_quality", "TEXT"],
  ["qa_status", "TEXT"],
  ["qa_issue", "TEXT"],
  ["qa_locationtype", "TEXT"],
  ["qa_source", "TEXT"],
  ["slv_url", "TEXT"],
  ["vicmapadd", "TEXT"],
  ["vicmapproduct", "TEXT"],
  ["vicmappfi", "TEXT"],
  ["anzsic_business_code_vdpid", "INTEGER"],
  ["longitude", "REAL NOT NULL"],
  ["latitude", "REAL NOT NULL"],
];

function parseArgs(argv) {
  const options = {
    input: DEFAULT_INPUT,
    output: DEFAULT_OUTPUT,
    statsOutput: DEFAULT_STATS_OUTPUT,
    mode: "practical",
    limit: null,
  };

  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    const next = argv[index + 1];

    if (arg === "--input") {
      options.input = next;
      index += 1;
    } else if (arg === "--output") {
      options.output = next;
      index += 1;
    } else if (arg === "--stats-output") {
      options.statsOutput = next;
      index += 1;
    } else if (arg === "--mode") {
      options.mode = next;
      index += 1;
    } else if (arg === "--limit") {
      options.limit = Number.parseInt(next, 10);
      index += 1;
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }

  if (!Object.hasOwn(MODES, options.mode)) {
    throw new Error(`Unknown mode "${options.mode}". Use one of: ${Object.keys(MODES).join(", ")}`);
  }

  if (options.limit !== null && (!Number.isFinite(options.limit) || options.limit < 1)) {
    throw new Error("--limit must be a positive integer");
  }

  return options;
}

async function parseCsv(readable, onRow) {
  let field = "";
  let row = [];
  let inQuotes = false;
  let previousWasQuote = false;

  function pushField() {
    row.push(field);
    field = "";
  }

  async function pushRow() {
    pushField();
    if (row.length > 1 || row[0] !== "") {
      await onRow(row);
    }
    row = [];
  }

  for await (const chunk of readable) {
    const text = chunk.toString("utf8");
    for (let index = 0; index < text.length; index += 1) {
      const char = text[index];

      if (inQuotes) {
        if (char === '"') {
          if (text[index + 1] === '"') {
            field += '"';
            index += 1;
          } else {
            inQuotes = false;
            previousWasQuote = true;
          }
        } else {
          field += char;
        }
        continue;
      }

      if (char === '"' && field === "" && !previousWasQuote) {
        inQuotes = true;
      } else if (char === ",") {
        pushField();
        previousWasQuote = false;
      } else if (char === "\n") {
        await pushRow();
        previousWasQuote = false;
      } else if (char === "\r") {
        previousWasQuote = false;
      } else {
        field += char;
        previousWasQuote = false;
      }
    }
  }

  if (inQuotes) {
    throw new Error("CSV ended inside a quoted field");
  }

  if (field.length > 0 || row.length > 0) {
    await pushRow();
  }
}

function parsePoint(wkt) {
  const match = /^POINT \((-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)\)$/.exec(wkt ?? "");
  if (!match) return null;

  return {
    longitude: Number.parseFloat(match[1]),
    latitude: Number.parseFloat(match[2]),
  };
}

function normalizeValue(field, value) {
  const trimmed = value.trim();
  if (trimmed === "") return null;

  if (NUMERIC_FIELDS.has(field)) {
    const number = Number(trimmed);
    return Number.isFinite(number) ? number : trimmed;
  }

  return value;
}

function sqlValue(value) {
  if (value === null || value === undefined) return "NULL";
  if (typeof value === "number") return Number.isFinite(value) ? String(value) : "NULL";
  return `'${String(value).replaceAll("'", "''")}'`;
}

function sqlIdentifier(value) {
  return `"${value.replaceAll('"', '""')}"`;
}

function count(stats, group, key) {
  const cleanKey = key?.trim() || "(blank)";
  stats[group][cleanKey] = (stats[group][cleanKey] ?? 0) + 1;
}

function makeStats(mode) {
  return {
    generated_at: new Date().toISOString(),
    mode,
    total_read: 0,
    total_included: 0,
    skipped: {
      missing_geometry: 0,
      filtered_precision: 0,
    },
    by_year: {},
    by_qa_locationtype: {},
    by_post_geocode_location_quality: {},
  };
}

async function writeSql(process, value) {
  if (!process.stdin.write(value)) {
    await once(process.stdin, "drain");
  }
}

async function writePreamble(sqlite, mode) {
  const listingColumnSql = LISTING_COLUMNS
    .map(([name, type]) => `  ${sqlIdentifier(name)} ${type}`)
    .join(",\n");

  await writeSql(sqlite, `
PRAGMA journal_mode = OFF;
PRAGMA synchronous = OFF;
PRAGMA temp_store = MEMORY;
PRAGMA foreign_keys = ON;

CREATE TABLE build_metadata (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE listings (
${listingColumnSql}
);

INSERT INTO build_metadata (key, value) VALUES
  ('schema_version', '1'),
  ('source', ${sqlValue(DEFAULT_INPUT)}),
  ('mode', ${sqlValue(mode)}),
  ('generated_at', ${sqlValue(new Date().toISOString())});

BEGIN TRANSACTION;
`);
}

async function writeIndexes(sqlite) {
  await writeSql(sqlite, `
COMMIT;

CREATE INDEX idx_listings_directory ON listings (directory);
CREATE INDEX idx_listings_business_type ON listings (business_type);
CREATE INDEX idx_listings_qa_locationtype ON listings (qa_locationtype);
CREATE INDEX idx_listings_lon_lat ON listings (longitude, latitude);
CREATE INDEX idx_listings_lat_lon ON listings (latitude, longitude);
`);
}

async function buildSqlite(options) {
  await mkdir(path.dirname(options.output), { recursive: true });
  await mkdir(path.dirname(options.statsOutput), { recursive: true });

  const tempOutput = `${options.output}.tmp`;
  await rm(tempOutput, { force: true });
  await rm(`${tempOutput}-wal`, { force: true });
  await rm(`${tempOutput}-shm`, { force: true });

  const sqlite = spawn("sqlite3", [tempOutput], {
    stdio: ["pipe", "pipe", "pipe"],
  });

  let stderr = "";
  sqlite.stderr.on("data", (chunk) => {
    stderr += chunk.toString("utf8");
  });

  const allowedLocationTypes = MODES[options.mode];
  const stats = makeStats(options.mode);
  const input = createReadStream(options.input);
  const columnNames = LISTING_COLUMNS.map(([name]) => name);
  const insertPrefix = `INSERT INTO listings (${columnNames.map(sqlIdentifier).join(", ")}) VALUES `;

  let headers = null;

  await writePreamble(sqlite, options.mode);

  await parseCsv(input, async (row) => {
    if (!headers) {
      headers = row;
      return;
    }

    if (options.limit !== null && stats.total_read >= options.limit) {
      return;
    }

    stats.total_read += 1;

    const source = Object.fromEntries(headers.map((header, index) => [header, row[index] ?? ""]));
    const point = parsePoint(source.geom);
    if (!point) {
      stats.skipped.missing_geometry += 1;
      return;
    }

    const locationType = source.qa_locationtype.trim();
    if (allowedLocationTypes && !allowedLocationTypes.has(locationType)) {
      stats.skipped.filtered_precision += 1;
      return;
    }

    const values = columnNames.map((column) => {
      if (column === "longitude") return point.longitude;
      if (column === "latitude") return point.latitude;
      return normalizeValue(column, source[column] ?? "");
    });

    await writeSql(sqlite, `${insertPrefix}(${values.map(sqlValue).join(", ")});\n`);

    stats.total_included += 1;
    count(stats, "by_year", source.directory);
    count(stats, "by_qa_locationtype", source.qa_locationtype);
    count(stats, "by_post_geocode_location_quality", source.post_geocode_location_quality);
  });

  await writeIndexes(sqlite);
  sqlite.stdin.end();

  const [exitCode] = await once(sqlite, "exit");
  if (exitCode !== 0) {
    throw new Error(`sqlite3 exited with code ${exitCode}: ${stderr.trim()}`);
  }

  await writeFile(options.statsOutput, `${JSON.stringify(stats, null, 2)}\n`);
  await rm(options.output, { force: true });
  await rm(`${options.output}-wal`, { force: true });
  await rm(`${options.output}-shm`, { force: true });
  await rename(tempOutput, options.output);

  return stats;
}

try {
  const options = parseArgs(process.argv.slice(2));
  const stats = await buildSqlite(options);

  console.log(`Read ${stats.total_read.toLocaleString()} records`);
  console.log(`Inserted ${stats.total_included.toLocaleString()} listings into ${options.output}`);
  console.log(`Wrote stats to ${options.statsOutput}`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
