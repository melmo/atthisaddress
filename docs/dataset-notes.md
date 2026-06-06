# Sands & McDougall Dataset Notes

Generated: 2026-06-06

Source dataset: Victorian Government Data Vic, "Historical Business Listings from Sands & McDougall directories"

- Dataset page: https://discover.data.vic.gov.au/dataset/historical-business-listings-from-sands-mcdougall-directories
- WFS layer inspected: `open-data-platform:sands_mcdougall_public`
- Metadata UUID: `411d8214-d506-5e2f-bc0b-c93137cc46c8`
- Local inspection files: `data/raw/sands-mcdougall/`
- Full local CSV: `data/raw/sands-mcdougall/sands_mcdougall_public.csv` (`552949` parsed rows, about 270 MB)

## Local Files

- `sands_mcdougall_public.csv`: full all-field WFS CSV, paged with `sortBy=vdpid`; `geom` is WKT `POINT (longitude latitude)`.
- `quality-fields.csv`: all-record narrow QA/year projection used for summary counts.
- `wfs-capabilities.xml`: WFS service/layer metadata.
- `describe-feature-type.xsd`: exact field schema.
- `hits.xml`: authoritative WFS `resultType=hits` response.
- `sample.geojson`: 20-row sample requested as `EPSG:4326`.
- `first-5000.geojson`: capped first page from a direct GeoJSON request.
- `first-5000-shape.zip`: capped first page from `SHAPE-ZIP`.

## Access And Formats

The Data Vic page advertises packaged spatial formats and live map services:

- Packaged/download formats: `DWG`, `DXF`, `GDB`, `SHP`, `MIF`, `TAB`, `Extended TAB`
- Services: `WMS`, `WFS`
- WFS output formats observed from capabilities: GML, `SHAPE-ZIP`, `KML`, `application/json`, `csv`, `text/csv`

Important WFS behaviour:

- `resultType=hits` reports `552949` matched records.
- Plain WFS feature/export requests are capped at `5000` returned records.
- Paged WFS requests require an explicit sort, otherwise GeoServer returns: `Cannot do natural order without a primary key`.
- Use `sortBy=vdpid` with `startIndex` and `count=5000` for repeatable paging.

## Coordinate System

The layer's default CRS is `EPSG:7844` (`GDA2020`, geographic longitude/latitude).

Advertised alternate CRSs include:

- `EPSG:4326`
- `EPSG:4283`
- `EPSG:3857`
- `EPSG:3111`
- `EPSG:28354`, `EPSG:28355`, `EPSG:28356`
- `EPSG:7854`, `EPSG:7855`, `EPSG:7856`
- `EPSG:7899`

For the web app, request or convert to `EPSG:4326`. The inspected GeoJSON sample uses normal GeoJSON coordinate order: `[longitude, latitude]`.

Layer WGS84 bounding box from capabilities:

- Lower corner: `140.98683166503906, -38.82955173485916`
- Upper corner: `149.75239562988284, -34.16682818819783`

## Record Counts

Total records reported by WFS: `552949`.

Counts by directory year:

| Year | Records |
| --- | ---: |
| 1896 | 30069 |
| 1905 | 54077 |
| 1915 | 58826 |
| 1925 | 64046 |
| 1935 | 61560 |
| 1945 | 62674 |
| 1955 | 73018 |
| 1965 | 83797 |
| 1974 | 64882 |

Counts by `qa_locationtype` and year:

| Year | Total | Street Address Match | Street Address Interpolated | Street Level | Locality Level |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1896 | 30069 | 23763 | 21 | 6193 | 92 |
| 1905 | 54077 | 30245 | 203 | 20388 | 3241 |
| 1915 | 58826 | 32355 | 250 | 10527 | 15694 |
| 1925 | 64046 | 34542 | 41 | 8767 | 20696 |
| 1935 | 61560 | 36785 | 291 | 6826 | 17658 |
| 1945 | 62674 | 38487 | 330 | 4937 | 18920 |
| 1955 | 73018 | 45718 | 465 | 5793 | 21042 |
| 1965 | 83797 | 51841 | 405 | 7354 | 24197 |
| 1974 | 64882 | 56940 | 95 | 6280 | 1567 |

## Available Fields

Schema fields from `DescribeFeatureType`:

| Field | Type | Notes |
| --- | --- | --- |
| `vdpid` | int | Stable sortable id exposed by the service; not dense. |
| `geom` | point | Feature geometry. |
| `unique_id` | double | Source unique id. |
| `directory` | short | Directory year. |
| `directory_ts` | dateTime | Directory timestamp, e.g. `1896-01-01T00:00:00Z`. |
| `business_type` | string | Directory business/trade category. |
| `business_name` | string | Listed business/person name. |
| `anzsic_subdivision` | int | ANZSIC subdivision code. |
| `anzsic_subdivision_title` | string | ANZSIC subdivision title. |
| `address` | string | Original or extracted directory address string. |
| `page` | string | Directory page reference. |
| `adopted_street_no` | string | Adopted street number. |
| `adopted_street_name` | string | Adopted street name. |
| `adopted_street_type` | string | Adopted street type, often blank. |
| `adopted_corner` | string | Corner/intersection text where present. |
| `adopted_locality` | string | Adopted locality/postcode string. |
| `pregeocode_status` | string | Pre-geocode issue/status. |
| `returned_street_no` | string | Geocoder returned street number. |
| `returned_street_name` | string | Geocoder returned street/address string. |
| `returned_street_type` | string | Geocoder returned street type. |
| `returned_locality` | string | Geocoder returned locality. |
| `geocode_partial_match` | string | Partial match indicator. |
| `geocode_result_type` | string | Geocoder result category. |
| `geocode_location_type` | string | Geocoder precision category. |
| `geocode_status` | string | Geocoder/pre-geocoder issue/status. |
| `post_geocode_location_quality` | string | Derived quality label. |
| `qa_status` | string | Manual QA/review status. |
| `qa_issue` | string | QA issue label. |
| `qa_locationtype` | string | QA-derived location precision. |
| `qa_source` | string | Source used for QA verification/shift. |
| `slv_url` | string | State Library Victoria URL or note. |
| `vicmapadd` | string | Matched Vicmap address text. |
| `vicmapproduct` | string | Vicmap product/source label. |
| `vicmappfi` | string | Vicmap persistent feature identifier. |
| `anzsic_business_code_vdpid` | int | ANZSIC/business-code reference id. |

## Quality And Confidence Fields

Most useful quality fields for Phase 1:

- `qa_locationtype`: most direct spatial precision label.
- `qa_status`: whether a point was reviewed/adopted/shifted/verified.
- `post_geocode_location_quality`: broad quality label from geocoding.
- `geocode_location_type`: geocoder precision such as `ROOFTOP` or `APPROXIMATE`.
- `geocode_result_type`: geocoder result category such as `street_address`, `premise`, `route`, `locality`.
- `geocode_partial_match`: indicates partial geocoder matches.
- `qa_issue`: rare issue labels, mostly blank.
- `qa_source`: verification source, populated mainly for reviewed records.

Whole-corpus value counts:

### `qa_locationtype`

| Value | Records |
| --- | ---: |
| `Street Address Match` | 350676 |
| `Locality Level` | 123107 |
| `Street Level` | 77065 |
| `Street Address Interpolated` | 2101 |

### `qa_status`

| Value | Records |
| --- | ---: |
| `UNREVIEWED` | 460409 |
| `REVIEWED VERIFIED AND SHIFTED` | 34677 |
| `REVIEWED VERIFIED AND ADOPTED` | 32922 |
| `REVIEWED LOCATED AND SHIFTED` | 13397 |
| `REVIEWED LOCATED AND ADOPTED` | 11508 |
| `REVIEWED BUT NOT VERIFIED` | 28 |
| `REVIEWED BUT NOT CERTIFIED` variants | 8 |

### `post_geocode_location_quality`

| Value | Records |
| --- | ---: |
| `Very High` | 187878 |
| `Very Low` | 130094 |
| `Low` | 114878 |
| `Medium` | 47508 |
| `High` | 42522 |
| blank | 30069 |

### `geocode_location_type`

| Value | Records |
| --- | ---: |
| `ROOFTOP` | 263727 |
| `APPROXIMATE` | 123286 |
| `RANGE_INTERPOLATED` | 70057 |
| `GEOMETRIC_CENTER` | 66955 |
| blank | 28924 |

### `geocode_result_type`

Most common values:

| Value | Records |
| --- | ---: |
| `street_address` | 277821 |
| `locality` | 116551 |
| `premise` | 72278 |
| `route` | 71634 |
| `colloquial_area` | 5928 |
| `subpremise` | 4585 |
| `establishment` | 2388 |
| `intersection` | 584 |
| `neighborhood` | 334 |

There are many small modern place-type values, e.g. `bar`, `cafe`, `church`, `bank`, `bakery`, `airport`. These should probably be treated as geocoder artifacts rather than archival business types.

### Other QA Signals

- `geocode_partial_match`: `Yes` for `98599`; blank for `452100`; whitespace-only for `2250`.
- `pregeocode_status` and `geocode_status` have the same observed counts: blank `514282`, `No Street Number` `35528`, whitespace-only `2917`, `Street number range` `222`.
- `qa_issue` is blank for `552855` records. Non-blank issues are rare: `ERROR IN OCR` `70`, `ERROR IN DIRECTORY` `21`, plus one each for `RENAMED LOCALITY`, `RENAMED STREET`, and `UNIDENTIFIABLE LOCATION`.
- `qa_source` is blank for `460411` records. Common populated sources include `MMBW`, `VicMap`, `VM_ADD`, `UBD1950 and VM_ADD`, `UBD1974 and VM_ADD`, and fire map sources.

## Recommended Filtering Strategy

For Phase 1, keep filtering simple and expose uncertainty rather than hiding it.

Recommended map/search dataset:

1. Require non-null point geometry.
2. Request/export coordinates as `EPSG:4326`.
3. Keep all directory years.
4. Prefer `qa_locationtype` in:
   - `Street Address Match`
   - `Street Address Interpolated`
   - optionally `Street Level`
5. Exclude `Locality Level` by default for nearest-click lookup, but keep it available for later experiments or a lower-confidence layer.
6. Preserve all original fields in the web-friendly output, even if the UI initially displays only year, business name, business type, address, locality, QA status, and coordinates.

Suggested Phase 1 tiers:

- Strict: `qa_locationtype = Street Address Match` (`350676` records).
- Practical default: `Street Address Match` or `Street Address Interpolated` (`352777` records).
- Exploratory map layer: include `Street Level` as lower precision (`429842` records total when excluding only `Locality Level`).
- Avoid for nearest-record click lookup: `Locality Level` (`123107` records), because many entries will collapse to broad suburb/locality positions and distort nearest-neighbour results.

Also keep these fields in the eventual `data/listings.json` output:

- Identity/time: `vdpid`, `unique_id`, `directory`, `directory_ts`, `page`, `slv_url`
- Listing text: `business_type`, `business_name`, `address`
- Adopted address: `adopted_street_no`, `adopted_street_name`, `adopted_street_type`, `adopted_corner`, `adopted_locality`
- Coordinates: longitude, latitude
- Quality metadata: `qa_status`, `qa_issue`, `qa_locationtype`, `qa_source`, `post_geocode_location_quality`, `geocode_partial_match`, `geocode_result_type`, `geocode_location_type`, `geocode_status`, `pregeocode_status`
- Classification: `anzsic_subdivision`, `anzsic_subdivision_title`, `anzsic_business_code_vdpid`

For the first browser prototype, a compact JSON object per record should be enough. Avoid pre-optimising beyond filtering and field selection until the map performance is measured.
