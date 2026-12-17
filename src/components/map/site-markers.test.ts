import { describe, expect, it } from "vitest";
import { platformDe } from "@/i18n/platform";
import type { MapSite } from "@/server/dal/map";
import { siteMarkers } from "./site-markers";

const site = (overrides: Partial<MapSite>): MapSite => ({
  id: 1,
  name: "Werk",
  companyName: "Firma",
  parkId: null,
  latitude: 51.6,
  longitude: 6.6,
  capabilities: [],
  provenance: "self_declared",
  offerIds: [],
  requestIds: [],
  isOwn: false,
  own: null,
  ...overrides,
});

const markerOf = (entry: MapSite) => siteMarkers([entry], [], platformDe, (id) => `/map?site=${id}`)[0];

describe("siteMarkers", () => {
  it("counts the own active listings on the own site, which the searches leave out", () => {
    const marker = markerOf(site({ isOwn: true, own: { offers: 1, requests: 2 } }));
    expect(marker.kind).toBe("own");
    expect(marker.stats).toEqual([
      { label: "Ihre aktiven Angebote", value: "1" },
      { label: "Ihre aktiven Gesuche", value: "2" },
    ]);
    expect(marker.links.map((link) => link.href)).toEqual(["/my-offers", "/my-requests", "/sites/1"]);
  });

  it("keeps the search results on other sites", () => {
    const marker = markerOf(site({ id: 2, offerIds: [7, 8], requestIds: [9] }));
    expect(marker.kind).toBe("both");
    expect(marker.stats).toEqual([
      { label: "Passende Angebote", value: "2" },
      { label: "Passende Gesuche", value: "1" },
    ]);
    expect(marker.links.map((link) => link.href)).toEqual(["/map?site=2", "/sites/2"]);
  });
});
