import type { FeatureCollection, Point } from "geojson";
import {
  AttributionControl,
  type ExpressionSpecification,
  type GeoJSONSource,
  LngLatBounds,
  Map as MapLibre,
  type MapLayerMouseEvent,
  NavigationControl,
  Popup,
  setWorkerUrl,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { useEffect, useRef } from "react";
import type { DayMap, Place } from "./api/client";
import { BASEMAP_STYLE, LAKE_NAMES, strengthenBasemap } from "./basemap";
import { fill, type Formatter } from "./text";
import { DARK_TEXT, DARK_TEXT_FROM, LIGHT_TEXT, SUN_RAMP, SURFACE } from "./theme";

const FONT_REGULAR = ["Noto Sans Regular"];
const FONT_BOLD = ["Noto Sans Bold"];
const LABEL_PAINT = { "text-color": "#eef2f6", "text-halo-color": SURFACE, "text-halo-width": 2 };
const DISC_PADDING = 9; // from the value to the edge of its disc, which labels keep clear of
const SOURCE = "places";
const START_WIDTH = 2.7; // degrees of longitude, about 200 km
/** Where styles.css puts the panel below the map. */
const PHONE = "(width < 800px)";
/** How long OpenStreetMap asks to show its attribution on an untouched map. */
const SOURCES_SHOWN_MS = 5000;
/** Close enough to tell a place from its neighbours; from here on none are clustered. */
const PLACE_ZOOM = 11;

// MapLibre locates its worker next to its own module, which bundling moves.
setWorkerUrl(workerUrl);

type Props = {
  day: DayMap;
  selectedId: string | null;
  /** Where the map moves to; a new object moves it again. */
  target: Place | null;
  onSelect: (id: string | null) => void;
  format: Formatter;
};

function sunFill(share: ExpressionSpecification): ExpressionSpecification {
  return ["interpolate", ["linear"], share, ...SUN_RAMP.flat()] as ExpressionSpecification;
}

function sunText(share: ExpressionSpecification): ExpressionSpecification {
  return ["step", share, LIGHT_TEXT, DARK_TEXT_FROM, DARK_TEXT];
}

/**
 * A cluster bears the name of its most populous place. Clusters aggregate single values, so
 * population and name share one string that sorts by population.
 */
const POPULATION_DIGITS = 8;
const LARGER_PLACE: ExpressionSpecification = [
  "case",
  [">", ["string", ["accumulated"]], ["string", ["get", "largest"]]],
  ["accumulated"],
  ["get", "largest"],
];

function populationAndName({ name, population }: Place): string {
  return String(population ?? 0).padStart(POPULATION_DIGITS, "0") + name;
}

const PLACE_SHARE: ExpressionSpecification = ["get", "share"];
// A cluster is colored by the mean sunshine share of its places.
const CLUSTER_SHARE: ExpressionSpecification = [
  "/",
  ["get", "share_sum"],
  ["get", "point_count"],
];

function placeBounds(day: DayMap): LngLatBounds {
  return day.places.reduce(
    (bounds, { place }) => bounds.extend([place.lon, place.lat]),
    new LngLatBounds(),
  );
}

/** The middle of the region, as much as fills an upright phone screen. */
function middleBounds(day: DayMap): LngLatBounds {
  const region = placeBounds(day);
  const { lng } = region.getCenter();
  return new LngLatBounds(
    [lng - START_WIDTH / 2, region.getSouth()],
    [lng + START_WIDTH / 2, region.getNorth()],
  );
}

function toGeoJson(day: DayMap, format: Formatter): FeatureCollection<Point> {
  return {
    type: "FeatureCollection",
    features: day.places.map((rated) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [rated.place.lon, rated.place.lat] },
      properties: {
        id: rated.place.id,
        name: rated.place.name,
        largest: populationAndName(rated.place),
        sun: rated.weather.sunshine_h,
        share: rated.sun_share,
        tmax: rated.weather.tmax_c,
        detail: `${rated.weather.tmax_c}° · ${format.note(rated)}`,
      },
    })),
  };
}

export function MapView({ day, selectedId, target, onSelect, format }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibre | null>(null);
  const latest = useRef({ day, format, onSelect });
  latest.current = { day, format, onSelect };
  const selectedRef = useRef(selectedId);
  selectedRef.current = selectedId;

  useEffect(() => {
    // A small map starts closer and clusters finer to show regional differences.
    const small = container.current!.clientWidth < 500;
    const m = new MapLibre({
      container: container.current!,
      style: BASEMAP_STYLE,
      bounds: small ? middleBounds(day) : placeBounds(day),
      fitBoundsOptions: { padding: small ? 0 : 40 },
      attributionControl: false,
      locale: format.text.map_controls,
    });
    map.current = m;
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");
    // On its own, since phones hide the zoom buttons. Also straightens a tilted map.
    m.addControl(new NavigationControl({ showZoom: false, visualizePitch: true }), "top-right");
    m.addControl(new AttributionControl({ compact: true }), "top-left");
    collapseSourcesAfterStart(m);
    const popup = new Popup({ closeButton: false, offset: 18, className: "tip" });

    // Not "load", which waits for all tiles: the markers must not depend on the relief.
    m.once("style.load", () => {
      const { day, format } = latest.current;
      strengthenBasemap(m, day.places.map(({ place }) => place.name));
      m.addSource(SOURCE, {
        type: "geojson",
        data: toGeoJson(day, format),
        cluster: true,
        clusterRadius: small ? 40 : 60,
        clusterMaxZoom: PLACE_ZOOM - 1,
        clusterProperties: {
          largest: [LARGER_PLACE, ["get", "largest"]],
          share_sum: ["+", ["get", "share"]],
          sun_sum: ["+", ["get", "sun"]],
          sun_min: ["min", ["get", "sun"]],
          sun_max: ["max", ["get", "sun"]],
          tmax_min: ["min", ["get", "tmax"]],
          tmax_max: ["max", ["get", "tmax"]],
        },
      });
      const clustered: ExpressionSpecification = ["has", "point_count"];
      const single: ExpressionSpecification = ["!", ["has", "point_count"]];

      // Labels come before the discs, since MapLibre places the topmost layer first: a label
      // then moves around every disc or gives way.
      m.addLayer({
        id: "cluster-labels",
        type: "symbol",
        source: SOURCE,
        filter: clustered,
        layout: {
          "text-field": ["slice", ["get", "largest"], POPULATION_DIGITS],
          "text-font": FONT_REGULAR,
          "text-size": 12,
          "text-max-width": 8,
          "text-variable-anchor": ["top", "bottom", "left", "right"],
          "text-radial-offset": 1.7,
          "text-justify": "auto",
        },
        paint: LABEL_PAINT,
      });
      m.addLayer({
        id: "place-labels",
        type: "symbol",
        source: SOURCE,
        filter: single,
        layout: {
          "text-field": [
            "format",
            ["get", "name"],
            { "text-font": ["literal", FONT_BOLD], "font-scale": 1 },
            "\n",
            {},
            ["get", "detail"],
            { "font-scale": 0.82 },
          ],
          "text-font": FONT_REGULAR,
          "text-size": 13,
          "text-variable-anchor": ["left", "right", "top", "bottom"],
          "text-radial-offset": 1.6,
          "text-justify": "auto",
        },
        paint: LABEL_PAINT,
      });
      m.addLayer({
        id: "clusters",
        type: "circle",
        source: SOURCE,
        filter: clustered,
        paint: {
          "circle-color": sunFill(CLUSTER_SHARE),
          "circle-radius": 17,
          "circle-stroke-color": SURFACE,
          "circle-stroke-width": 2,
        },
      });
      m.addLayer({
        id: "cluster-values",
        type: "symbol",
        source: SOURCE,
        filter: clustered,
        layout: {
          "text-field": [
            "number-format",
            ["/", ["get", "sun_sum"], ["get", "point_count"]],
            { locale: format.text.locale, "min-fraction-digits": 1, "max-fraction-digits": 1 },
          ],
          "text-font": FONT_BOLD,
          "text-size": 13,
          "text-padding": DISC_PADDING,
          "text-allow-overlap": true,
        },
        paint: { "text-color": sunText(CLUSTER_SHARE) },
      });
      m.addLayer({
        id: "cluster-counts",
        type: "symbol",
        source: SOURCE,
        filter: clustered,
        layout: {
          "text-field": ["get", "point_count"],
          "text-font": FONT_BOLD,
          "text-size": 10,
          "text-offset": [1.5, -1.5],
          "text-allow-overlap": true,
        },
        paint: { "text-color": "#fff", "text-halo-color": SURFACE, "text-halo-width": 3 },
      });
      m.addLayer({
        id: "places",
        type: "circle",
        source: SOURCE,
        filter: single,
        paint: {
          "circle-color": sunFill(PLACE_SHARE),
          "circle-radius": 15,
          "circle-stroke-color": SURFACE,
          "circle-stroke-width": 2,
        },
      });
      m.addLayer({
        id: "place-values",
        type: "symbol",
        source: SOURCE,
        filter: single,
        layout: {
          "text-field": [
            "number-format",
            ["get", "sun"],
            { locale: format.text.locale, "min-fraction-digits": 1, "max-fraction-digits": 1 },
          ],
          "text-font": FONT_BOLD,
          "text-size": 13,
          "text-padding": DISC_PADDING,
          "text-allow-overlap": true,
        },
        paint: { "text-color": sunText(PLACE_SHARE) },
      });
      if (m.getLayer(LAKE_NAMES)) m.moveLayer(LAKE_NAMES, "clusters"); // only discs come first
      applySelection(m, selectedRef.current);

      m.on("click", "clusters", async (e: MapLayerMouseEvent) => {
        const feature = e.features?.[0];
        if (!feature) return;
        const source = m.getSource<GeoJSONSource>(SOURCE)!;
        const zoom = await source.getClusterExpansionZoom(feature.properties.cluster_id);
        const [lon, lat] = (feature.geometry as Point).coordinates;
        m.easeTo({ center: [lon, lat], zoom });
      });
      m.on("click", "places", (e: MapLayerMouseEvent) => {
        latest.current.onSelect(e.features?.[0]?.properties.id ?? null);
      });
      m.on("mousemove", "clusters", (e: MapLayerMouseEvent) => {
        const p = e.features?.[0]?.properties;
        if (!p) return;
        const { text } = latest.current.format;
        popup
          .setLngLat(e.lngLat)
          .setHTML(
            [
              `<strong>${fill(text.cluster_places, { count: p.point_count })}</strong>`,
              fill(text.cluster_sunshine, {
                min: latest.current.format.number(p.sun_min),
                max: latest.current.format.number(p.sun_max),
              }),
              fill(text.cluster_tmax, { min: p.tmax_min, max: p.tmax_max }),
              `<small>${text.cluster_zoom}</small>`,
            ].join("<br>"),
          )
          .addTo(m);
      });
      for (const layer of ["clusters", "places"]) {
        m.on("mouseenter", layer, () => (m.getCanvas().style.cursor = "pointer"));
        m.on("mouseleave", layer, () => {
          m.getCanvas().style.cursor = "";
          popup.remove();
        });
      }
    });
    return () => m.remove();
  }, []);

  useEffect(() => {
    const source = map.current?.getSource<GeoJSONSource>(SOURCE);
    source?.setData(toGeoJson(day, format));
  }, [day, format]);

  useEffect(() => {
    if (!target) return;
    // On a phone the details scroll into view below, which leaves only the lowest part of the map.
    const down = matchMedia(PHONE).matches ? container.current!.clientHeight * 0.37 : 0;
    map.current!.flyTo({
      center: [target.lon, target.lat],
      zoom: PLACE_ZOOM,
      offset: [0, down],
    });
  }, [target]);

  useEffect(() => {
    const m = map.current;
    if (m?.getLayer("places")) applySelection(m, selectedId);
  }, [selectedId]);

  return <div ref={container} className="map" />;
}

/** MapLibre itself collapses the map's sources only on dragging. */
function collapseSourcesAfterStart(m: MapLibre): void {
  const collapse = () =>
    m
      .getContainer()
      .querySelector(".maplibregl-ctrl-attrib")
      ?.classList.remove("maplibregl-compact-show");
  m.on("click", collapse);
  m.on("zoomstart", collapse);
  // Counts from "load", since the sources appear only once the base map is there.
  m.once("load", () => setTimeout(collapse, SOURCES_SHOWN_MS));
}

function applySelection(m: MapLibre, selectedId: string | null): void {
  const selected: ExpressionSpecification = ["==", ["get", "id"], selectedId ?? ""];
  m.setPaintProperty("places", "circle-stroke-color", ["case", selected, LIGHT_TEXT, SURFACE]);
  m.setPaintProperty("places", "circle-stroke-width", ["case", selected, 4, 2]);
  m.setLayoutProperty("places", "circle-sort-key", ["case", selected, 1, 0]); // drawn last
  m.setLayoutProperty("place-labels", "symbol-sort-key", ["case", selected, 0, 1]); // placed first
}
