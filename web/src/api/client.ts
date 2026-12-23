import type { components } from "./schema";

type Schemas = components["schemas"];
export type DayIndex = Schemas["DayIndex"];
export type DayMap = Schemas["DayMap"];
export type DayRanking = Schemas["DayRanking"];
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

export const api = {
  text: () => get<UiText>("/v1/text"),
  origin: (query?: string) => get<Origin>("/v1/origin", query ? { query } : {}),
  days: () => get<DayIndex>("/v1/days"),
  travel: (origin: string) => get<TravelTimes>("/v1/travel", { origin }),
  dayMap: (date: string) => get<DayMap>(`/v1/days/${date}`),
  ranking: (date: string, origin: string, maxDriveMinutes: number, limit: number) =>
    get<DayRanking>(`/v1/days/${date}/ranking`, {
      origin,
      max_drive_minutes: maxDriveMinutes,
      limit,
    }),
};
