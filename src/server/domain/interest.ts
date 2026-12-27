// Interests in listings and how far a listing got (docs/FEATURES.md "Interest and discovery"): which site decides, how
// quantities add up, the state of a listing and the publications per month and year of the dashboard.
// Pure → tested on its own (interest.test.ts); used by the server and the dashboard.
import { addDays, calendarDay } from "./dates";
import type { ClosureReason } from "./listing";
import type { QualityResult } from "./negotiation";
import type { OfferDisplayStatus } from "./status";
import { convertQuantity, type Unit } from "./units";

/** Sum in the three decimals quantities are stored with: 0.1 + 0.7 is 0.8, not a little less. */
export function sumQuantities(quantities: number[]): number {
  return Math.round(quantities.reduce((sum, quantity) => sum + quantity, 0) * 1000) / 1000;
}

/** The site an open interest waits for: the owner of the listing, or whoever did not propose the changed quantity. */
export function decidingSite(interest: { fromSiteId: number; toSiteId: number; proposedBySiteId: number | null }): number {
  return interest.proposedBySiteId === interest.toSiteId ? interest.fromSiteId : interest.toSiteId;
}

// ── How far a listing got ───────────────────────────────────────────────────────────────────────────────────

export type Receipt = { offerId: number; requestId: number | null; quantity: number | null; unitKey: string | null; qualityResult: QualityResult | null };

/** What arrived of one listing, in its unit: rejected batches and receipts in another dimension do not count. */
export function receivedQuantity(receipts: Receipt[], unitKey: string | null, units: readonly Unit[]): number {
  const to = units.find((unit) => unit.key === unitKey);
  if (!to) return 0;
  return sumQuantities(
    receipts.map((receipt) => {
      const from = units.find((unit) => unit.key === receipt.unitKey);
      if (!from || receipt.quantity === null || receipt.qualityResult === null || receipt.qualityResult === "rejected") return 0;
      return convertQuantity(receipt.quantity, from, to) ?? 0;
    }),
  );
}

export type ListingProgress = "fulfilled" | "open" | "withdrawn" | "ended";

/**
 * Exactly one state per listing; null for a draft, which was never published. What the owner said when closing comes
 * first. Accepted interests and receipts are not added up: an exchange often delivers what an interest announced.
 */
export function listingProgress(listing: { status: OfferDisplayStatus; closureReason: ClosureReason | null; quantity: number | null; accepted: number; received: number }): ListingProgress | null {
  if (listing.status === "draft") return null;
  if (listing.closureReason) return listing.closureReason;
  if (listing.quantity !== null && Math.max(listing.accepted, listing.received) >= listing.quantity) return "fulfilled";
  return listing.status === "active" ? "open" : "ended";
}

export type ProgressCounts = Record<ListingProgress, number> & { total: number };

export function countProgress(states: (ListingProgress | null)[]): ProgressCounts {
  const counts: ProgressCounts = { fulfilled: 0, open: 0, withdrawn: 0, ended: 0, total: 0 };
  for (const state of states) {
    if (!state) continue;
    counts[state] += 1;
    counts.total += 1;
  }
  return counts;
}

// ── Publications per month and year ─────────────────────────────────────────────────────────────────────────

export type Publication = { id: number; title: string; publishedAt: string | null };
/** `key` is YYYY-MM or YYYY; the entries carry the day of publication (YYYY-MM-DD). */
export type PublicationPeriod = { key: string; offers: { id: number; title: string; day: string }[]; requests: { id: number; title: string; day: string }[] };

/** The last 12 months and 5 years up to `today`, in the calendar of the platform. Drafts have no date and stay out. */
export function publicationPeriods(offers: Publication[], requests: Publication[], today: string = calendarDay()): { monthly: PublicationPeriod[]; yearly: PublicationPeriod[] } {
  const dated = (items: Publication[]) => items.flatMap(({ id, title, publishedAt }) => (publishedAt ? [{ id, title, day: calendarDay(new Date(publishedAt)) }] : []));
  const [offerDays, requestDays] = [dated(offers), dated(requests)];
  const period = (key: string): PublicationPeriod => ({
    key,
    offers: offerDays.filter((item) => item.day.startsWith(`${key}-`)),
    requests: requestDays.filter((item) => item.day.startsWith(`${key}-`)),
  });
  const months = [today.slice(0, 7)];
  // the day before the first of a month lies in the month before
  while (months.length < 12) months.unshift(addDays(`${months[0]}-01`, -1).slice(0, 7));
  const year = Number(today.slice(0, 4));
  return { monthly: months.map(period), yearly: [4, 3, 2, 1, 0].map((back) => period(String(year - back))) };
}
