import { describe, expect, it } from "vitest";
import { countProgress, decidingSite, listingProgress, publicationPeriods, receivedQuantity, sumQuantities, type Receipt } from "./interest";
import type { Unit } from "./units";

const OWNER = 1;
const SENDER = 2;
const units: Unit[] = [
  { key: "kg", dimension: "mass", toBase: 1 },
  { key: "t", dimension: "mass", toBase: 1000 },
  { key: "item", dimension: "count", toBase: 1 },
];

describe("sumQuantities", () => {
  it("adds in the stored precision", () => {
    expect(0.1 + 0.7).toBeLessThan(0.8);
    expect(sumQuantities([0.1, 0.7])).toBe(0.8);
    expect(sumQuantities([])).toBe(0);
  });
});

describe("decidingSite", () => {
  const interest = { fromSiteId: SENDER, toSiteId: OWNER };
  it("is the owner of the listing at first", () => expect(decidingSite({ ...interest, proposedBySiteId: null })).toBe(OWNER));
  it("is never the site that proposed the quantity", () => {
    expect(decidingSite({ ...interest, proposedBySiteId: OWNER })).toBe(SENDER);
    expect(decidingSite({ ...interest, proposedBySiteId: SENDER })).toBe(OWNER);
  });
});

describe("receivedQuantity", () => {
  const receipt: Receipt = { offerId: 7, requestId: null, quantity: 1, unitKey: "t", qualityResult: "accepted" };
  it("converts to the unit of the listing and adds up parts", () => expect(receivedQuantity([receipt, { ...receipt, quantity: 250, unitKey: "kg" }], "kg", units)).toBe(1250));
  it("leaves out rejected batches, missing values and other dimensions", () => {
    const useless: Receipt[] = [{ ...receipt, qualityResult: "rejected" }, { ...receipt, quantity: null }, { ...receipt, qualityResult: null }, { ...receipt, unitKey: "item" }];
    expect(receivedQuantity(useless, "kg", units)).toBe(0);
    expect(receivedQuantity([receipt], null, units)).toBe(0);
  });
});

describe("listingProgress", () => {
  const listing = { status: "active" as const, closureReason: null, quantity: 10, accepted: 0, received: 0 };
  it("counts no draft", () => expect(listingProgress({ ...listing, status: "draft" })).toBeNull());
  it("is fulfilled by accepted interests or by receipts, not by both together", () => {
    expect(listingProgress({ ...listing, accepted: 10 })).toBe("fulfilled");
    expect(listingProgress({ ...listing, received: 10 })).toBe("fulfilled");
    expect(listingProgress({ ...listing, accepted: 5, received: 5 })).toBe("open");
  });
  it("a partial or rejected receipt leaves the offer open", () => expect(listingProgress({ ...listing, received: 4 })).toBe("open"));
  it("what the owner said when closing comes first", () => {
    expect(listingProgress({ ...listing, status: "closed", closureReason: "withdrawn", accepted: 10 })).toBe("withdrawn");
    expect(listingProgress({ ...listing, status: "closed", closureReason: "fulfilled" })).toBe("fulfilled");
  });
  it("has ended when it is closed or expired without the full quantity", () => {
    expect(listingProgress({ ...listing, status: "closed" })).toBe("ended");
    expect(listingProgress({ ...listing, status: "expired" })).toBe("ended");
  });
  it("the counts add up to the total without drafts", () => {
    expect(countProgress([null, "open", "open", "fulfilled", "withdrawn", "ended"])).toEqual({ fulfilled: 1, open: 2, withdrawn: 1, ended: 1, total: 5 });
  });
});

describe("publicationPeriods", () => {
  const at = (publishedAt: string | null, id = 1) => ({ id, title: `Listing ${id}`, publishedAt });
  it("covers the last 12 months and 5 years", () => {
    const { monthly, yearly } = publicationPeriods([], [], "2026-03-31");
    expect(monthly.map((period) => period.key)).toEqual(["2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03"]);
    expect(yearly.map((period) => period.key)).toEqual(["2022", "2023", "2024", "2025", "2026"]);
  });
  it("uses the calendar of the platform at the turn of the year", () => {
    // 23:30 UTC on 31 Dec = 00:30 on 1 Jan in Berlin
    const { monthly, yearly } = publicationPeriods([at("2025-12-31T23:30:00.000Z")], [], "2026-01-01");
    expect(monthly.at(-1)).toEqual({ key: "2026-01", offers: [{ id: 1, title: "Listing 1", day: "2026-01-01" }], requests: [] });
    expect(monthly.at(-2)?.offers).toEqual([]);
    expect(yearly.at(-1)?.offers).toHaveLength(1);
  });
  it("leaves out drafts", () => expect(publicationPeriods([at(null)], [at("2026-01-05T10:00:00.000Z", 2)], "2026-01-31").monthly.at(-1)).toMatchObject({ offers: [], requests: [{ id: 2 }] }));
});
