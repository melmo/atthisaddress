import { createReadStream, createWriteStream } from "node:fs";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { once } from "node:events";

const DEFAULT_INPUT = "data/raw/sands-mcdougall/sands_mcdougall_public.csv";
const DEFAULT_OUTPUT = "data/listings.json";
const DEFAULT_STATS_OUTPUT = "data/listings.stats.json";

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

const OUTPUT_FIELDS = [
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

async function writeJson(stream, value) {
  if (!stream.write(value)) {
    await once(stream, "drain");
  }
}

async function buildListings(options) {
  await mkdir(path.dirname(options.output), { recursive: true });
  await mkdir(path.dirname(options.statsOutput), { recursive: true });

  const allowedLocationTypes = MODES[options.mode];
  const stats = makeStats(options.mode);
  const input = createReadStream(options.input);
  const output = createWriteStream(options.output, { encoding: "utf8" });

  let headers = null;
  let wroteAny = false;

  await writeJson(output, JSON.stringify({
    schema_version: 1,
    mode: options.mode,
    fields: ["longitude", "latitude", ...OUTPUT_FIELDS],
  }).replace(/}$/, ',"records":['));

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

    const listing = [point.longitude, point.latitude];
    for (const field of OUTPUT_FIELDS) {
      listing.push(normalizeValue(field, source[field] ?? ""));
    }

    if (wroteAny) {
      await writeJson(output, ",");
    }

    await writeJson(output, JSON.stringify(listing));
    wroteAny = true;

    stats.total_included += 1;
    count(stats, "by_year", source.directory);
    count(stats, "by_qa_locationtype", source.qa_locationtype);
    count(stats, "by_post_geocode_location_quality", source.post_geocode_location_quality);
  });

  await writeJson(output, "]}\n");
  output.end();
  await once(output, "finish");

  await writeFile(options.statsOutput, `${JSON.stringify(stats, null, 2)}\n`);

  return stats;
}

try {
  const options = parseArgs(process.argv.slice(2));
  const stats = await buildListings(options);

  console.log(`Read ${stats.total_read.toLocaleString()} records`);
  console.log(`Wrote ${stats.total_included.toLocaleString()} listings to ${options.output}`);
  console.log(`Wrote stats to ${options.statsOutput}`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
