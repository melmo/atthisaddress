import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import mapboxgl from "mapbox-gl";
import "mapbox-gl/dist/mapbox-gl.css";
import "./styles.css";

type ListingPoint = {
  vdpid: number;
  directory: number;
  business_type: string | null;
  business_name: string | null;
  address: string | null;
  adopted_locality: string | null;
  qa_locationtype: string | null;
  post_geocode_location_quality: string | null;
  longitude: number;
  latitude: number;
};

type Listing = ListingPoint & {
  unique_id: number | null;
  directory_ts: string | null;
  anzsic_subdivision: number | null;
  anzsic_subdivision_title: string | null;
  page: string | null;
  adopted_street_no: string | null;
  adopted_street_name: string | null;
  adopted_street_type: string | null;
  adopted_corner: string | null;
  pregeocode_status: string | null;
  returned_street_no: string | null;
  returned_street_name: string | null;
  returned_street_type: string | null;
  returned_locality: string | null;
  geocode_partial_match: string | null;
  geocode_result_type: string | null;
  geocode_location_type: string | null;
  geocode_status: string | null;
  qa_status: string | null;
  qa_issue: string | null;
  qa_source: string | null;
  slv_url: string | null;
  vicmapadd: string | null;
  vicmapproduct: string | null;
  vicmappfi: string | null;
  anzsic_business_code_vdpid: number | null;
  distance_degrees?: number;
};

type ApiListResponse = {
  listings: ListingPoint[];
};

type ApiNearestResponse = {
  listings: Listing[];
};

type ApiGenerateResponse = {
  vdpid: number;
  model: string;
  text: string;
  response_id: string;
};

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_ACCESS_TOKEN as string | undefined;
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://127.0.0.1:5174";
const DIRECTORY_YEARS = [1896, 1905, 1915, 1925, 1935, 1945, 1955, 1965, 1974];
const MELBOURNE: [number, number] = [144.9631, -37.8136];
const IMMERSIVE_MAP_STYLE = "mapbox://styles/melmo/cmq1wwm0r000j01sn6ks0ekc3";

function display(value: string | number | null | undefined) {
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}

function listingTitle(listing: Pick<ListingPoint, "business_name" | "business_type"> | null) {
  if (!listing) return "No listing selected";
  return listing.business_name || listing.business_type || "Unnamed listing";
}

function toFeatureCollection(listings: ListingPoint[]): GeoJSON.FeatureCollection<GeoJSON.Point> {
  return {
    type: "FeatureCollection",
    features: listings.map((listing) => ({
      type: "Feature",
      id: listing.vdpid,
      geometry: {
        type: "Point",
        coordinates: [listing.longitude, listing.latitude],
      },
      properties: {
        vdpid: listing.vdpid,
        directory: listing.directory,
        business_type: listing.business_type,
        business_name: listing.business_name,
        address: listing.address,
        qa_locationtype: listing.qa_locationtype,
      },
    })),
  };
}

function toNearestFeatureCollection(listings: Listing[]): GeoJSON.FeatureCollection<GeoJSON.Point> {
  return {
    type: "FeatureCollection",
    features: listings.map((listing, index) => ({
      type: "Feature",
      id: listing.vdpid,
      geometry: {
        type: "Point",
        coordinates: [listing.longitude, listing.latitude],
      },
      properties: {
        index: index + 1,
        vdpid: listing.vdpid,
        directory: listing.directory,
        business_type: listing.business_type,
        business_name: listing.business_name,
        address: listing.address,
      },
    })),
  };
}

async function fetchJson<T>(url: string, signal?: AbortSignal, options: RequestInit = {}): Promise<T> {
  const headers = options.body
    ? {
        "content-type": "application/json",
        ...options.headers,
      }
    : options.headers;
  const response = await fetch(url, {
    ...options,
    signal,
    headers,
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

function ExplorePage() {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<mapboxgl.Map | null>(null);
  const popupRef = useRef<mapboxgl.Popup | null>(null);
  const hoveredPinRef = useRef<string | number | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const selectedYearRef = useRef<number | "all">("all");
  const [selectedYear, setSelectedYear] = useState<number | "all">("all");
  const [selectedListing, setSelectedListing] = useState<Listing | null>(null);
  const [visibleCount, setVisibleCount] = useState(0);
  const [status, setStatus] = useState("Initializing map");
  const [error, setError] = useState<string | null>(null);

  const apiStatus = useMemo(() => API_BASE_URL.replace(/^https?:\/\//, ""), []);

  const loadViewport = useCallback(async () => {
    const map = mapRef.current;
    const source = map?.getSource("listings") as mapboxgl.GeoJSONSource | undefined;
    if (!map || !source) return;

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    const bounds = map.getBounds();
    if (!bounds) return;

    const bbox = [
      bounds.getWest(),
      bounds.getSouth(),
      bounds.getEast(),
      bounds.getNorth(),
    ].join(",");
    const yearParam = selectedYearRef.current === "all" ? "" : `&year=${selectedYearRef.current}`;
    const url = `${API_BASE_URL}/api/listings?bbox=${bbox}${yearParam}&limit=10000`;

    try {
      setStatus("Loading listings");
      const data = await fetchJson<ApiListResponse>(url, controller.signal);
      source.setData(toFeatureCollection(data.listings));
      setVisibleCount(data.listings.length);
      setStatus(data.listings.length === 10000 ? "Showing first 10,000 records in view" : "Ready");
      setError(null);
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === "AbortError") return;
      setError(caught instanceof Error ? caught.message : "Could not load listings");
      setStatus("API unavailable");
    }
  }, []);

  const selectNearest = useCallback(async (longitude: number, latitude: number) => {
    const yearParam = selectedYearRef.current === "all" ? "" : `&year=${selectedYearRef.current}`;
    const url = `${API_BASE_URL}/api/listings/nearest?longitude=${longitude}&latitude=${latitude}&limit=1${yearParam}`;

    try {
      setStatus("Finding nearest listing");
      const data = await fetchJson<ApiNearestResponse>(url);
      const nearest = data.listings[0] ?? null;
      setSelectedListing(nearest);
      setStatus(nearest ? "Ready" : "No nearby listing found");
      setError(null);

      if (nearest && mapRef.current) {
        popupRef.current?.remove();
        popupRef.current = new mapboxgl.Popup({ closeButton: false, offset: 16 })
          .setLngLat([nearest.longitude, nearest.latitude])
          .setHTML(`<strong>${listingTitle(nearest)}</strong><br>${display(nearest.directory)} · ${display(nearest.address)}`)
          .addTo(mapRef.current);
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not find nearest listing");
      setStatus("Nearest lookup failed");
    }
  }, []);

  useEffect(() => {
    selectedYearRef.current = selectedYear;
    void loadViewport();
  }, [selectedYear, loadViewport]);

  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current || !MAPBOX_TOKEN) return;

    mapboxgl.accessToken = MAPBOX_TOKEN;
    const map = new mapboxgl.Map({
      container: mapContainerRef.current,
      style: "mapbox://styles/mapbox/light-v11",
      center: MELBOURNE,
      zoom: 12,
      pitch: 0,
      attributionControl: true,
    });

    mapRef.current = map;
    map.addControl(new mapboxgl.NavigationControl({ visualizePitch: false }), "top-left");

    map.on("load", () => {
      map.addSource("listings", {
        type: "geojson",
        data: toFeatureCollection([]),
        cluster: true,
        clusterMaxZoom: 15,
        clusterRadius: 42,
      });

      map.addLayer({
        id: "clusters",
        type: "circle",
        source: "listings",
        filter: ["has", "point_count"],
        paint: {
          "circle-color": ["step", ["get", "point_count"], "#1b4965", 80, "#5f0f40", 400, "#9a3412"],
          "circle-radius": ["step", ["get", "point_count"], 17, 80, 24, 400, 32],
          "circle-opacity": 0.88,
        },
      });

      map.addLayer({
        id: "cluster-count",
        type: "symbol",
        source: "listings",
        filter: ["has", "point_count"],
        layout: {
          "text-field": ["get", "point_count_abbreviated"],
          "text-font": ["DIN Offc Pro Medium", "Arial Unicode MS Bold"],
          "text-size": 12,
        },
        paint: {
          "text-color": "#ffffff",
        },
      });

      map.addLayer({
        id: "unclustered-point",
        type: "circle",
        source: "listings",
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": [
            "case",
            ["boolean", ["feature-state", "hover"], false],
            "#e11d48",
            "#0f766e",
          ],
          "circle-radius": [
            "case",
            ["boolean", ["feature-state", "hover"], false],
            8,
            5,
          ],
          "circle-stroke-width": [
            "case",
            ["boolean", ["feature-state", "hover"], false],
            2,
            1,
          ],
          "circle-stroke-color": "#f8fafc",
          "circle-opacity": 0.86,
        },
      });

      void loadViewport();
    });

    map.on("moveend", () => {
      void loadViewport();
    });

    map.on("click", (event) => {
      void selectNearest(event.lngLat.lng, event.lngLat.lat);
    });

    map.on("click", "clusters", (event) => {
      const feature = map.queryRenderedFeatures(event.point, { layers: ["clusters"] })[0];
      const clusterId = feature.properties?.cluster_id as number | undefined;
      const source = map.getSource("listings") as mapboxgl.GeoJSONSource;
      if (clusterId === undefined) return;

      source.getClusterExpansionZoom(clusterId, (err, zoom) => {
        if (err || zoom === null || zoom === undefined) return;
        const coordinates = (feature.geometry as GeoJSON.Point).coordinates as [number, number];
        map.easeTo({ center: coordinates, zoom });
      });
    });

    map.on("mouseenter", "clusters", () => {
      map.getCanvas().style.cursor = "pointer";
    });
    map.on("mouseleave", "clusters", () => {
      map.getCanvas().style.cursor = "";
    });

    map.on("mouseenter", "unclustered-point", (event) => {
      const featureId = event.features?.[0]?.id;
      if (featureId === undefined) return;

      map.getCanvas().style.cursor = "pointer";
      hoveredPinRef.current = featureId;
      map.setFeatureState({ source: "listings", id: featureId }, { hover: true });
    });

    map.on("mouseleave", "unclustered-point", () => {
      if (hoveredPinRef.current !== null) {
        map.setFeatureState({ source: "listings", id: hoveredPinRef.current }, { hover: false });
      }

      hoveredPinRef.current = null;
      map.getCanvas().style.cursor = "";
    });

    return () => {
      popupRef.current?.remove();
      abortRef.current?.abort();
      map.remove();
      mapRef.current = null;
    };
  }, [loadViewport, selectNearest]);

  if (!MAPBOX_TOKEN) {
    return (
      <main className="missing-env">
        <section>
          <p className="eyebrow">At This Address</p>
          <h1>Mapbox token required</h1>
          <p>Add <code>VITE_MAPBOX_ACCESS_TOKEN</code> to <code>.env</code>, then restart the dev server.</p>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <div ref={mapContainerRef} className="map-canvas" />
      <aside className="inspect-panel">
        <header className="panel-header">
          <p className="eyebrow">At This Address</p>
          <h1>{listingTitle(selectedListing)}</h1>
          <p>{selectedListing ? display(selectedListing.address) : "Click anywhere in Melbourne to locate the nearest directory listing."}</p>
        </header>

        <section className="controls" aria-label="Map filters">
          <label htmlFor="year">Year</label>
          <select
            id="year"
            value={selectedYear}
            onChange={(event) => setSelectedYear(event.target.value === "all" ? "all" : Number(event.target.value))}
          >
            <option value="all">All years</option>
            {DIRECTORY_YEARS.map((year) => (
              <option key={year} value={year}>{year}</option>
            ))}
          </select>
        </section>

        <dl className="record-grid">
          <div>
            <dt>Year</dt>
            <dd>{display(selectedListing?.directory)}</dd>
          </div>
          <div>
            <dt>Trade</dt>
            <dd>{display(selectedListing?.business_type)}</dd>
          </div>
          <div>
            <dt>Locality</dt>
            <dd>{display(selectedListing?.adopted_locality)}</dd>
          </div>
          <div>
            <dt>Quality</dt>
            <dd>{display(selectedListing?.qa_locationtype)}</dd>
          </div>
          <div>
            <dt>Geocode</dt>
            <dd>{display(selectedListing?.post_geocode_location_quality)}</dd>
          </div>
          <div>
            <dt>Page</dt>
            <dd>{display(selectedListing?.page)}</dd>
          </div>
        </dl>

        <section className="raw-record" aria-label="Original listing fields">
          <h2>Record</h2>
          <p><span>VDPID</span>{display(selectedListing?.vdpid)}</p>
          <p><span>Source address</span>{display(selectedListing?.address)}</p>
          <p><span>Returned address</span>{display(selectedListing?.returned_street_name)}</p>
          <p><span>QA status</span>{display(selectedListing?.qa_status)}</p>
          <p><span>QA source</span>{display(selectedListing?.qa_source)}</p>
        </section>

        <footer className="panel-footer">
          <span>{status}</span>
          <span>{visibleCount.toLocaleString()} visible records</span>
          <span>{apiStatus}</span>
        </footer>
        {error ? <p className="error-text">{error}</p> : null}
      </aside>
    </main>
  );
}

function SiteHeader() {
  return (
    <header className="site-header">
      <h1>Explore Sands &amp; McDougall</h1>
    </header>
  );
}

function SiteFooter() {
  return (
    <footer className="site-footer">
      <a href="https://melaniethewlis.com">melaniethewlis.com</a>
      <span>Copyright 2026</span>
    </footer>
  );
}

function HomePage() {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<mapboxgl.Map | null>(null);
  const [nearestListings, setNearestListings] = useState<Listing[]>([]);
  const [selectedGenerationId, setSelectedGenerationId] = useState<number | null>(null);
  const [generatedText, setGeneratedText] = useState<string | null>(null);
  const [generationStatus, setGenerationStatus] = useState("No fragment generated yet");
  const [status, setStatus] = useState("Click anywhere on the map");
  const [error, setError] = useState<string | null>(null);

  const revealNearest = useCallback(async (longitude: number, latitude: number) => {
    const map = mapRef.current;
    const source = map?.getSource("nearest-listings") as mapboxgl.GeoJSONSource | undefined;
    if (!map || !source) return;

    try {
      setStatus("Reading the nearest records");
      const data = await fetchJson<ApiNearestResponse>(
        `${API_BASE_URL}/api/listings/nearest?longitude=${longitude}&latitude=${latitude}&limit=5&radius=0.08`,
      );
      setNearestListings(data.listings);
      setSelectedGenerationId(null);
      setGeneratedText(null);
      setGenerationStatus("No fragment generated yet");
      source.setData(toNearestFeatureCollection(data.listings));
      setStatus(data.listings.length ? "Nearest records revealed" : "No nearby listings found");
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not load nearby listings");
      setStatus("Lookup failed");
    }
  }, []);

  const generateFragment = useCallback(async (listing: Listing) => {
    try {
      setSelectedGenerationId(listing.vdpid);
      setGenerationStatus("Generating fragment");
      setGeneratedText(null);
      const data = await fetchJson<ApiGenerateResponse>(`${API_BASE_URL}/api/generate`, undefined, {
        method: "POST",
        body: JSON.stringify({ vdpid: listing.vdpid }),
      });
      setGeneratedText(data.text);
      setGenerationStatus(`Generated with ${data.model}`);
      setError(null);
    } catch (caught) {
      setGenerationStatus("Generation failed");
      setError(caught instanceof Error ? caught.message : "Could not generate fragment");
    }
  }, []);

  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current || !MAPBOX_TOKEN) return;

    mapboxgl.accessToken = MAPBOX_TOKEN;
    const map = new mapboxgl.Map({
      container: mapContainerRef.current,
      style: IMMERSIVE_MAP_STYLE,
      center: MELBOURNE,
      zoom: 12.4,
      pitch: 0,
      attributionControl: true,
    });

    mapRef.current = map;
    map.addControl(new mapboxgl.NavigationControl({ visualizePitch: false }), "top-left");

    map.on("load", () => {
      map.addSource("nearest-listings", {
        type: "geojson",
        data: toNearestFeatureCollection([]),
      });

      map.addLayer({
        id: "nearest-listing-halos",
        type: "circle",
        source: "nearest-listings",
        paint: {
          "circle-color": "#f8fafc",
          "circle-radius": 12,
          "circle-opacity": 0.86,
          "circle-blur": 0.15,
        },
      });

      map.addLayer({
        id: "nearest-listing-points",
        type: "circle",
        source: "nearest-listings",
        paint: {
          "circle-color": "#e11d48",
          "circle-radius": 6,
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#111827",
          "circle-opacity": 0.96,
        },
      });

      map.addLayer({
        id: "nearest-listing-labels",
        type: "symbol",
        source: "nearest-listings",
        layout: {
          "text-field": ["to-string", ["get", "index"]],
          "text-size": 11,
          "text-font": ["DIN Offc Pro Medium", "Arial Unicode MS Bold"],
          "text-allow-overlap": true,
        },
        paint: {
          "text-color": "#ffffff",
        },
      });
    });

    map.on("click", (event) => {
      void revealNearest(event.lngLat.lng, event.lngLat.lat);
    });

    map.on("mouseenter", "nearest-listing-points", () => {
      map.getCanvas().style.cursor = "pointer";
    });

    map.on("mouseleave", "nearest-listing-points", () => {
      map.getCanvas().style.cursor = "";
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [revealNearest]);

  if (!MAPBOX_TOKEN) {
    return (
      <main className="missing-env">
        <section>
          <p className="eyebrow">At This Address</p>
          <h1>Mapbox token required</h1>
          <p>Add <code>VITE_MAPBOX_ACCESS_TOKEN</code> to <code>.env</code>, then restart the dev server.</p>
        </section>
      </main>
    );
  }

  return (
    <main className="immersive-shell">
      <div ref={mapContainerRef} className="map-canvas" />
      <aside className="immersive-panel">
        <header className="panel-header">
          <p className="eyebrow">At This Address</p>
          <h1>Click the surface of the city.</h1>
          <p>The map remains quiet until a point is chosen. The five nearest directory records appear as numbered fragments.</p>
        </header>

        <section className="nearest-list" aria-label="Nearest listings">
          {nearestListings.length === 0 ? (
            <p className="empty-state">No records selected yet.</p>
          ) : (
            nearestListings.map((listing, index) => (
              <article key={listing.vdpid} className={selectedGenerationId === listing.vdpid ? "nearest-item is-selected" : "nearest-item"}>
                <span className="nearest-index">{index + 1}</span>
                <div>
                  <h2>{listingTitle(listing)}</h2>
                  <p>{display(listing.directory)} · {display(listing.address)}</p>
                  <p>{display(listing.business_type)} · {display(listing.qa_locationtype)}</p>
                  <button type="button" onClick={() => void generateFragment(listing)}>
                    Generate fragment
                  </button>
                </div>
              </article>
            ))
          )}
        </section>

        <section className="generated-fragment" aria-label="Generated fragment">
          <h2>Fragment</h2>
          <p>{generatedText ?? generationStatus}</p>
        </section>

        <footer className="panel-footer">
          <span>{status}</span>
          <a href="/explore">Open archive explorer</a>
        </footer>
        {error ? <p className="error-text">{error}</p> : null}
      </aside>
    </main>
  );
}

function App() {
  return (
    <>
      <SiteHeader />
      <ExplorePage />
      <SiteFooter />
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
