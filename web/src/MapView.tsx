import type { FeatureCollection, Point } from "geojson";
import {
  AttributionControl,
  type ExpressionSpecification,
  type GeoJSONSource,
  LngLatBounds,
  Map as MapLibre,
  type MapLayerMouseEvent,
  Marker,
  NavigationControl,
  Popup,
  setWorkerUrl,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { useEffect, useRef } from "react";
import type { DayMap, Origin } from "./api/client";
import { BASEMAP_STYLE, strengthenBasemap } from "./basemap";
import { fill, type Formatter } from "./text";
import { ACCENT, DARK_TEXT, DARK_TEXT_FROM, LIGHT_TEXT, SUN_RAMP, SURFACE } from "./theme";

const FONT_REGULAR = ["Noto Sans Regular"];
const FONT_BOLD = ["Noto Sans Bold"];
const SOURCE = "places";
const NEARBY_LON = 1.35; // degrees, about 100 km

// MapLibre locates its worker next to its own module, which bundling moves.
setWorkerUrl(workerUrl);

type Props = {
  day: DayMap;
  origin: Origin;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  format: Formatter;
};

function sunFill(share: ExpressionSpecification): ExpressionSpecification {
  return ["interpolate", ["linear"], share, ...SUN_RAMP.flat()] as ExpressionSpecification;
}

function sunText(share: ExpressionSpecification): ExpressionSpecification {
  return ["step", share, LIGHT_TEXT, DARK_TEXT_FROM, DARK_TEXT];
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

/** The part of the region around the origin that fills an upright phone screen. */
function nearbyBounds(day: DayMap, origin: Origin): LngLatBounds {
  const region = placeBounds(day);
  return new LngLatBounds(
    [origin.lon - NEARBY_LON, region.getSouth()],
    [origin.lon + NEARBY_LON, region.getNorth()],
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
        sun: rated.weather.sunshine_h,
        share: rated.sun_share,
        tmax: rated.weather.tmax_c,
        detail: `${rated.weather.tmax_c}° · ${format.note(rated)}`,
      },
    })),
  };
}

export function MapView({ day, origin, selectedId, onSelect, format }: Props) {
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
      bounds: small ? nearbyBounds(day, origin) : placeBounds(day),
      fitBoundsOptions: { padding: small ? 0 : 40 },
      attributionControl: false,
    });
    map.current = m;
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");
    m.addControl(new AttributionControl({ compact: true }), "top-left");
    const popup = new Popup({ closeButton: false, offset: 18, className: "tip" });

    m.once("style.load", () => strengthenBasemap(m));
    m.on("load", () => {
      const { day, format } = latest.current;
      m.addSource(SOURCE, {
        type: "geojson",
        data: toGeoJson(day, format),
        cluster: true,
        clusterRadius: small ? 40 : 60,
        clusterMaxZoom: 11,
        clusterProperties: {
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
          "text-allow-overlap": true,
        },
        paint: { "text-color": sunText(PLACE_SHARE) },
      });
      m.addLayer({
        id: "place-labels",
        type: "symbol",
        source: SOURCE,
        filter: single,
        minzoom: 8,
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
          "text-anchor": "left",
          "text-justify": "left",
          "text-offset": [1.6, 0],
          "text-optional": true,
        },
        paint: { "text-color": "#eef2f6", "text-halo-color": SURFACE, "text-halo-width": 2 },
      });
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
    const element = document.createElement("div");
    element.className = "origin-marker";
    const marker = new Marker({ element }).setLngLat([origin.lon, origin.lat]).addTo(map.current!);
    return () => void marker.remove();
  }, [origin]);

  useEffect(() => {
    const m = map.current;
    if (m?.getLayer("places")) applySelection(m, selectedId);
  }, [selectedId]);

  return <div ref={container} className="map" />;
}

function applySelection(m: MapLibre, selectedId: string | null): void {
  const selected: ExpressionSpecification = ["==", ["get", "id"], selectedId ?? ""];
  m.setPaintProperty("places", "circle-stroke-color", ["case", selected, ACCENT, SURFACE]);
  m.setPaintProperty("places", "circle-stroke-width", ["case", selected, 4, 2]);
}
