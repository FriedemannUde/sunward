import type { Map as MapLibre } from "maplibre-gl";

export const BASEMAP_STYLE = "https://tiles.openfreemap.org/styles/dark";

const WATER = "#1d4059";
const COUNTRY_BORDER = "#a3afbc";
const STATE_BORDER = "#5d6976";
const MOTORWAY = "#4b5663";
const LABEL_STRONG = "#dde4eb";
const LABEL = "#aeb8c3";
const HALO = "#0c0c0c";

function label(color: string, size: number) {
  return {
    paint: {
      "text-color": color,
      "text-halo-color": HALO,
      "text-halo-width": 1.6,
      "text-halo-blur": 0,
    },
    layout: { "text-size": size },
  };
}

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
  water: { paint: { "fill-color": WATER } },
  waterway: { paint: { "line-color": WATER } },
  highway_motorway_casing: { paint: { "line-color": MOTORWAY } },
  highway_motorway_subtle: { paint: { "line-color": MOTORWAY } },
  boundary_state: { paint: { "line-color": STATE_BORDER } },
  "boundary_country_z0-4": COUNTRY_LINE,
  "boundary_country_z5-": COUNTRY_LINE,
  place_village: label(LABEL, 11),
  place_town: label(LABEL, 12),
  place_city: label(LABEL_STRONG, 13),
  place_city_large: label(LABEL_STRONG, 16),
  place_state: label(LABEL, 12),
  place_country_minor: label(LABEL_STRONG, 14),
  place_country_major: label(LABEL_STRONG, 14),
};

/** Raise the contrast of the base map; layers the hosted style lacks are skipped. */
export function strengthenBasemap(map: MapLibre): void {
  for (const [id, { paint = {}, layout = {} }] of Object.entries(OVERRIDES)) {
    if (!map.getLayer(id)) continue;
    for (const [name, value] of Object.entries(paint)) map.setPaintProperty(id, name as never, value as never);
    for (const [name, value] of Object.entries(layout)) map.setLayoutProperty(id, name as never, value as never);
  }
}
