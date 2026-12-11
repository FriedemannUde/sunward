import type { components } from "./schema";

type Schemas = components["schemas"];
export type DayIndex = Schemas["DayIndex"];
export type DayMap = Schemas["DayMap"];
export type DayRanking = Schemas["DayRanking"];
export type RatedPlace = Schemas["RatedPlace"];
export type ForecastRun = Schemas["ForecastRun"];
export type UiText = Schemas["UiText"];
export type Origin = Schemas["Origin"];

export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`API request failed with status ${status}`);
  }
}

async function get<T>(path: string, params: Record<string, string | number> = {}): Promise<T> {
  const query = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)]));
  const response = await fetch(query.size ? `${path}?${query}` : path);
  if (!response.ok) throw new ApiError(response.status);
  return (await response.json()) as T;
}

export const api = {
  text: () => get<UiText>("/v1/text"),
  origin: (query?: string) => get<Origin>("/v1/origin", query ? { query } : {}),
  days: () => get<DayIndex>("/v1/days"),
  dayMap: (date: string, origin: string) => get<DayMap>(`/v1/days/${date}`, { origin }),
  ranking: (date: string, origin: string, maxDriveMinutes: number, limit: number) =>
    get<DayRanking>(`/v1/days/${date}/ranking`, {
      origin,
      max_drive_minutes: maxDriveMinutes,
      limit,
    }),
};
