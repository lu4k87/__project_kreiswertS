// Where a search starts when the address names no area: 50 km around the own site, nearest first (user, 2026-12-18).
// Starting in the own industrial park (L1-013) hid new offers of every other park: their sites stood on the map with
// "0 matching offers". The own park stays a choice of the filter, and the start for a site without a known location.
import type { RADIUS_STEPS_KM } from "./listing";

/** Wide enough to reach the parks of the region from Kleve. */
export const START_RADIUS_KM: (typeof RADIUS_STEPS_KM)[number] = 50;

type Area = { scope: "park" | "radius"; parkId?: number | "all"; radiusKm: number };
type SiteArea = { parkId: number | null; latitude: number | null; longitude: number | null };

/** `raw` are the search parameters of the address: an area chosen there always counts, also "own park". */
export function withStartArea<Query extends Area>(query: Query, raw: Record<string, unknown>, site: SiteArea | null): Query {
  if (raw.scope || query.parkId != null || !site || site.latitude == null || site.longitude == null) return query;
  return { ...query, scope: "radius", radiusKm: raw.radiusKm ? query.radiusKm : START_RADIUS_KM };
}
