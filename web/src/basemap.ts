import type { ExpressionSpecification, FilterSpecification, LayerSpecification, Map as MapLibre } from "maplibre-gl";

export const BASEMAP_STYLE = "https://tiles.openfreemap.org/styles/dark";
const RELIEF_TILES = "https://tiles.mapterhorn.com/tilejson.json";
export const LAKE_NAMES = "water_name";

const GROUND = "#151a20";
const RELIEF_LIGHT = "#48525e";
const RELIEF_SHADOW = "#04060a";
const WATER = "#1d4059";
const WATER_LABEL = "#7fb2d3";
const COUNTRY_BORDER = "#a3afbc";
const STATE_BORDER = "#5d6976";
const MOTORWAY = "#4b5663";
const LABEL_STRONG = "#dde4eb";
const LABEL = "#aeb8c3";
const HALO = "#0c0c0c";

const GERMAN_NAME: ExpressionSpecification = [
  "coalesce",
  ["get", "name:de"],
  ["get", "name:latin"],
  ["get", "name"],
];

function label(color: string, size: number) {
  return {
    paint: {
      "text-color": color,
      "text-halo-color": HALO,
      "text-halo-width": 1.6,
      "text-halo-blur": 0,
    },
    layout: { "text-field": GERMAN_NAME, "text-size": size, "text-transform": "none" },
  };
}

const LAKE_LABEL = label(WATER_LABEL, 12);

type Override = { paint?: Record<string, unknown>; layout?: Record<string, unknown> };

const COUNTRY_LINE: Override = {
  paint: {
    "line-color": COUNTRY_BORDER,
    "line-blur": 0,
    "line-width": ["interpolate", ["linear"], ["zoom"], 4, 1.2, 10, 2.5],
  },
};

/** What gives orientation; everything else stays dark so the sun values stand out. */
const OVERRIDES: Record<string, Override> = {
  background: { paint: { "background-color": GROUND } },
  water: { paint: { "fill-color": WATER } },
  waterway: { paint: { "line-color": WATER } },
  highway_motorway_casing: { paint: { "line-color": MOTORWAY } },
  highway_motorway_subtle: { paint: { "line-color": MOTORWAY } },
  boundary_state: { paint: { "line-color": STATE_BORDER } },
  "boundary_country_z0-4": COUNTRY_LINE,
  "boundary_country_z5-": COUNTRY_LINE,
  // Lakes are lines along their axis: an upright name in the middle fits at most zoom levels,
  // one that follows the axis at few.
  [LAKE_NAMES]: {
    ...LAKE_LABEL,
    layout: {
      ...LAKE_LABEL.layout,
      "symbol-placement": "line-center",
      "text-rotation-alignment": "viewport",
      "text-max-angle": 180,
      "text-max-width": 6,
    },
  },
  place_other: label(LABEL, 11),
  place_suburb: label(LABEL, 11),
  place_village: label(LABEL, 11),
  place_town: label(LABEL, 12),
  place_city: label(LABEL_STRONG, 13),
  place_city_large: label(LABEL_STRONG, 16),
  place_state: label(LABEL, 12),
  place_country_minor: label(LABEL_STRONG, 14),
  place_country_major: label(LABEL_STRONG, 14),
};

const RELIEF: LayerSpecification = {
  id: "relief",
  type: "hillshade",
  source: "relief",
  paint: {
    "hillshade-highlight-color": RELIEF_LIGHT,
    "hillshade-shadow-color": RELIEF_SHADOW,
    "hillshade-accent-color": RELIEF_SHADOW,
    "hillshade-exaggeration": 0.5,
  },
};

/**
 * Show what gives orientation in the mountains; layers the hosted style lacks are skipped.
 * The markers name the places of the catalogue, so the base map leaves those out.
 */
export function strengthenBasemap(map: MapLibre, catalogue: string[]): void {
  const unnamed: ExpressionSpecification = ["match", GERMAN_NAME, [...new Set(catalogue)], false, true];
  for (const id of ["place_other", "place_suburb", "place_village", "place_town", "place_city", "place_city_large"]) {
    if (map.getLayer(id)) map.setFilter(id, ["all", map.getFilter(id), unnamed] as FilterSpecification);
  }
  for (const [id, { paint = {}, layout = {} }] of Object.entries(OVERRIDES)) {
    if (!map.getLayer(id)) continue;
    for (const [name, value] of Object.entries(paint)) map.setPaintProperty(id, name as never, value as never);
    for (const [name, value] of Object.entries(layout)) map.setLayoutProperty(id, name as never, value as never);
  }
  map.addSource("relief", { type: "raster-dem", url: RELIEF_TILES, encoding: "terrarium", tileSize: 512 });
  map.addLayer(RELIEF, map.getStyle().layers[1]?.id); // directly on the background
}
