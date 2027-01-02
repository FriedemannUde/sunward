import type { components } from "./schema";

type Schemas = components["schemas"];
export type DayMap = Schemas["DayMap"];
export type DaySummary = Schemas["DaySummary"];
export type ForecastDays = Schemas["ForecastDays"];
export type ForecastRun = Schemas["ForecastRun"];
export type Hour = Schemas["Hour"];
export type Place = Schemas["Place"];
export type PlaceHours = Schemas["PlaceHours"];
export type RatedPlace = Schemas["RatedPlace"];
export type UiText = Schemas["UiText"];

// Every answer is kept until the page reloads; a promise also joins simultaneous requests.
const responses = new Map<string, Promise<unknown>>();

function get<T>(url: string): Promise<T> {
  let response = responses.get(url);
  if (!response) {
    response = load(url);
    responses.set(url, response);
    response.catch(() => responses.delete(url)); // a failed request can be retried
  }
  return response as Promise<T>;
}

async function load(url: string): Promise<unknown> {
  // Ask the server whether a stored copy is current: the files of one publication belong
  // together and to the code, and a copy may be older than both.
  const response = await fetch(url, { cache: "no-cache" });
  if (!response.ok) throw new Error(`Request for ${url} failed with status ${response.status}`);
  return response.json();
}

const server = {
  text: () => get<UiText>("/v1/text"),
  days: () => get<ForecastDays>("/v1/days"),
  dayMap: (date: string) => get<DayMap>(`/v1/days/${date}`),
  hours: (placeId: string) => get<PlaceHours>(`/v1/places/${placeId}/hours`),
};

const FORECAST = `${import.meta.env.BASE_URL}forecast`;

/** The files of `sunward export`. */
const files: typeof server = {
  text: () => get(`${FORECAST}/text.json`),
  days: () => get(`${FORECAST}/days.json`),
  dayMap: (date) => get(`${FORECAST}/days/${date}.json`),
  hours: (placeId) => get(`${FORECAST}/hours/${placeId}.json`),
};

export const api = import.meta.env.MODE === "static" ? files : server;
