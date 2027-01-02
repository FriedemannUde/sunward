import type { RatedPlace } from "./api/client";

const LIMIT = 8;

/**
 * Spelling variants of a name become equal: case, accents, umlauts typed as "ue" or "u",
 * hyphens and "Sankt". The beginning of a name stays the beginning of its folded form, so
 * results hold while typing.
 */
function fold(name: string): string {
  return name
    .toLowerCase()
    .replace(/ß/g, "ss")
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .replace(/([aou])e/g, "$1")
    .replace(/[^a-z0-9]+/g, " ")
    .trim()
    .replace(/\bsankt\b/g, "st");
}

/** How well a name matches, lower is better: the whole name, its start, a word in it, any part. */
function rank(name: string, query: string): number {
  if (name === query) return 0;
  if (name.startsWith(query)) return 1;
  if (name.includes(` ${query}`)) return 2;
  return name.includes(query) ? 3 : Infinity;
}

/** The best matches first, larger places before smaller ones. */
export function searchPlaces(places: RatedPlace[], query: string): RatedPlace[] {
  const folded = fold(query);
  if (!folded) return [];
  return places
    .map((rated) => ({ rated, rank: rank(fold(rated.place.name), folded) }))
    .filter((match) => match.rank < Infinity)
    .sort(
      (a, b) =>
        a.rank - b.rank || (b.rated.place.population ?? 0) - (a.rated.place.population ?? 0),
    )
    .slice(0, LIMIT)
    .map((match) => match.rated);
}
