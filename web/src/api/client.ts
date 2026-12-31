import type { components } from "./schema";

type Schemas = components["schemas"];
export type DayIndex = Schemas["DayIndex"];
export type DayMap = Schemas["DayMap"];
export type DayRanking = Schemas["DayRanking"];
export type Hour = Schemas["Hour"];
export type PlaceHours = Schemas["PlaceHours"];
export type RatedPlace = Schemas["RatedPlace"];
export type ForecastRun = Schemas["ForecastRun"];
export type TravelTimes = Schemas["TravelTimes"];
export type UiText = Schemas["UiText"];
export type Origin = Schemas["Origin"];

export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`API request failed with status ${status}`);
  }
}

// Every answer is kept until the page reloads; a promise also joins simultaneous requests.
const responses = new Map<string, Promise<unknown>>();

function get<T>(path: string, params: Record<string, string | number> = {}): Promise<T> {
  const query = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)]));
  const url = query.size ? `${path}?${query}` : path;
  let response = responses.get(url);
  if (!response) {
    response = load(url);
    responses.set(url, response);
    response.catch(() => responses.delete(url)); // a failed request can be retried
  }
  return response as Promise<T>;
}

async function load(url: string): Promise<unknown> {
  const response = await fetch(url);
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}

const server = {
  text: () => get<UiText>("/v1/text"),
  origin: (query?: string) => get<Origin>("/v1/origin", query ? { query } : {}),
  days: () => get<DayIndex>("/v1/days"),
  travel: (origin: string) => get<TravelTimes>("/v1/travel", { origin }),
  dayMap: (date: string) => get<DayMap>(`/v1/days/${date}`),
  hours: (placeId: string) => get<PlaceHours>(`/v1/places/${placeId}/hours`),
  rankings: (dates: string[], origin: string, maxDriveMinutes: number) =>
    Promise.all(
      dates.map((date) =>
        get<DayRanking>(`/v1/days/${date}/ranking`, {
          origin,
          max_drive_minutes: maxDriveMinutes,
        }),
      ),
    ),
};

const FORECAST = `${import.meta.env.BASE_URL}forecast`;

/** The files of `sunward export`; they hold one origin. */
const files: typeof server = {
  text: () => get(`${FORECAST}/text.json`),
  origin: () => get(`${FORECAST}/origin.json`),
  days: () => get(`${FORECAST}/days.json`),
  travel: () => get(`${FORECAST}/travel.json`),
  dayMap: (date) => get(`${FORECAST}/days/${date}.json`),
  hours: (placeId) => get(`${FORECAST}/hours/${placeId}.json`),
  rankings: async (_dates, _origin, maxDriveMinutes) =>
    (await get<DayRanking[]>(`${FORECAST}/rankings.json`)).filter(
      (r) => r.max_drive_minutes === maxDriveMinutes,
    ),
};

const STATIC = import.meta.env.MODE === "static";
export const api = STATIC ? files : server;
export const ORIGIN_IS_FIXED = STATIC;
