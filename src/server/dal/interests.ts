import "server-only";
import { and, desc, eq, gt, inArray, isNull, ne, or, sql } from "drizzle-orm";
import { AccessError, RuleError, requireSite, requireVerifiedSite, type Viewer } from "../access";
import { db } from "../db/client";
import { listingInterests, offers, requests, sites } from "../db/schema";
import { decidingSite, sumQuantities } from "../domain/interest";
import { effectiveOfferStatus, type OfferDisplayStatus, type OfferStatus } from "../domain/status";
import type { InterestDecision, InterestInput } from "../validation/interests";
import { requireVerifiedParty, siteNamesOf } from "./negotiations";

type Tx = Parameters<Parameters<typeof db.transaction>[0]>[0];
type InterestRow = typeof listingInterests.$inferSelect;

const MAX_PER_DAY = 30;
const MAX_LISTED = 100;

export async function createInterest(viewer: Viewer, input: InterestInput) {
  const { site, userId } = requireVerifiedSite(viewer);
  return db.transaction(async (tx) => {
    await tx.select({ id: sites.id }).from(sites).where(eq(sites.id, site.id)).for("update");
    const [{ count }] = await tx.select({ count: sql<number>`count(*)::int` }).from(listingInterests)
      .where(and(eq(listingInterests.fromSiteId, site.id), gt(listingInterests.createdAt, new Date(Date.now() - 86400000))));
    if (count >= MAX_PER_DAY) throw new AccessError("RATE_LIMITED");
    const now = new Date();
    // shared lock: the listing is neither closed nor given another unit while the interest is written
    const target = input.targetKind === "offer"
      ? (await tx.select({ siteId: offers.siteId, categoryId: offers.categoryId, unitKey: offers.unitKey }).from(offers).innerJoin(sites, eq(offers.siteId, sites.id))
        .where(and(eq(offers.id, input.offerId!), eq(offers.status, "active"), gt(offers.expiresAt, now), eq(sites.verificationStatus, "verified"))).for("share", { of: offers }))[0]
      : (await tx.select({ siteId: requests.siteId, categoryId: requests.categoryId, unitKey: requests.unitKey }).from(requests).innerJoin(sites, eq(requests.siteId, sites.id))
        .where(and(eq(requests.id, input.requestId!), eq(requests.status, "active"), gt(requests.expiresAt, now), eq(sites.verificationStatus, "verified"))).for("share", { of: requests }))[0];
    if (!target || target.siteId === site.id) throw new AccessError("NOT_FOUND");
    if (input.targetKind === "offer" && input.requestId !== null) {
      const [own] = await tx.select({ id: requests.id, categoryId: requests.categoryId }).from(requests).where(and(eq(requests.id, input.requestId), eq(requests.siteId, site.id), eq(requests.status, "active"), gt(requests.expiresAt, now)));
      if (!own || own.categoryId !== target.categoryId) throw new AccessError("NOT_FOUND");
    }
    if (input.targetKind === "request" && input.offerId !== null) {
      const [own] = await tx.select({ id: offers.id, categoryId: offers.categoryId }).from(offers).where(and(eq(offers.id, input.offerId), eq(offers.siteId, site.id), eq(offers.status, "active"), gt(offers.expiresAt, now)));
      if (!own || own.categoryId !== target.categoryId) throw new AccessError("NOT_FOUND");
    }
    // the unit is always the one of the listing the interest is about
    if (!target.unitKey || input.unitKey !== target.unitKey) throw new RuleError([{ field: "unitKey", code: "INVALID" }]);
    const [existing] = await tx.select({ id: listingInterests.id }).from(listingInterests).where(and(
      eq(listingInterests.fromSiteId, site.id), eq(listingInterests.targetKind, input.targetKind), eq(listingInterests.status, "pending"),
      input.targetKind === "offer" ? eq(listingInterests.offerId, input.offerId!) : eq(listingInterests.requestId, input.requestId!),
    ));
    if (existing) throw new AccessError("CONFLICT");
    const [created] = await tx.insert(listingInterests).values({ ...input, fromSiteId: site.id, toSiteId: target.siteId, senderUserId: userId, senderReadAt: now }).returning({ id: listingInterests.id });
    return created;
  });
}

/**
 * The quantities of open and accepted interests count in the unit of their listing. Called by the update of a listing,
 * after its row was changed (and so locked): another unit is refused while such an interest exists.
 */
export async function requireInterestUnit(tx: Tx, kind: "offer" | "request", listingId: number, unitKey: string | null): Promise<void> {
  const [other] = await tx.select({ id: listingInterests.id }).from(listingInterests).where(and(
    eq(listingInterests.targetKind, kind), eq(kind === "offer" ? listingInterests.offerId : listingInterests.requestId, listingId),
    inArray(listingInterests.status, ["pending", "accepted"]), unitKey === null ? undefined : ne(listingInterests.unitKey, unitKey),
  )).limit(1);
  if (other) throw new RuleError([{ field: "unitKey", code: "UNIT_IN_USE" }]);
}

/** Locks an interest of the site; for any other site it does not exist. */
async function lockInterest(tx: Tx, siteId: number, id: number, allowed: InterestRow["status"][]): Promise<InterestRow> {
  const [interest] = await tx.select().from(listingInterests).where(and(
    eq(listingInterests.id, id),
    or(eq(listingInterests.fromSiteId, siteId), eq(listingInterests.toSiteId, siteId)),
  )).for("update");
  if (!interest) throw new AccessError("NOT_FOUND");
  if (!allowed.includes(interest.status)) throw new AccessError("CONFLICT");
  return interest;
}

/** Locks the listing of an interest; nothing is agreed or reopened once it is closed or expired. */
async function lockOpenListing(tx: Tx, interest: InterestRow): Promise<{ quantity: number | null }> {
  const listing = interest.targetKind === "offer"
    ? (await tx.select({ quantity: offers.quantity, status: offers.status, expiresAt: offers.expiresAt }).from(offers).where(eq(offers.id, interest.offerId!)).for("update"))[0]
    : (await tx.select({ quantity: requests.quantity, status: requests.status, expiresAt: requests.expiresAt }).from(requests).where(eq(requests.id, interest.requestId!)).for("update"))[0];
  if (!listing || effectiveOfferStatus(listing.status as OfferStatus, listing.expiresAt) !== "active") throw new AccessError("CONFLICT", { reason: interest.targetKind === "offer" ? "UNAVAILABLE" : "REQUEST_UNAVAILABLE" });
  return { quantity: listing.quantity == null ? null : Number(listing.quantity) };
}

/** Read marks after a change: the site that acted has seen it, for the other one it is new. */
const readBy = (interest: InterestRow, siteId: number, now: Date) => ({
  senderReadAt: interest.fromSiteId === siteId ? now : null,
  receiverReadAt: interest.toSiteId === siteId ? now : null,
});

/** Accepts or declines. `quantity` is the one the site was looking at: a change made in the meantime is not accepted unseen. */
export async function decideInterest(viewer: Viewer, id: number, { decision, quantity }: InterestDecision) {
  const { site } = requireVerifiedSite(viewer);
  return db.transaction(async (tx) => {
    const interest = await lockInterest(tx, site.id, id, ["pending", "accepted", "declined"]);
    // the sender decides only on a quantity the owner proposed
    if (interest.proposedBySiteId === null && interest.toSiteId !== site.id) throw new AccessError("NOT_FOUND");
    if (interest.status !== "pending" || decidingSite(interest) !== site.id) throw new AccessError("CONFLICT");
    const agreed = Number(interest.proposedQuantity ?? interest.quantity);
    if (quantity !== undefined && quantity !== agreed) throw new AccessError("CONFLICT", { reason: "QUANTITY_CHANGED" });

    if (decision === "accepted") {
      const listing = await lockOpenListing(tx, interest);
      await requireVerifiedParty(tx, interest.fromSiteId === site.id ? interest.toSiteId : interest.fromSiteId);
      const [{ taken }] = await tx.select({ taken: sql<string>`coalesce(sum(${listingInterests.quantity}), 0)` }).from(listingInterests).where(and(
        eq(listingInterests.status, "accepted"), eq(listingInterests.targetKind, interest.targetKind),
        interest.targetKind === "offer" ? eq(listingInterests.offerId, interest.offerId!) : eq(listingInterests.requestId, interest.requestId!),
      ));
      if (listing.quantity !== null && sumQuantities([Number(taken), agreed]) > listing.quantity) throw new AccessError("CONFLICT", { reason: "EXCEEDS_REMAINING" });
    }

    const now = new Date();
    await tx.update(listingInterests).set({
      status: decision,
      quantity: decision === "accepted" ? agreed : interest.quantity,
      decidedAt: now,
      proposedQuantity: null,
      proposedBySiteId: null,
      heldAt: null,
      heldBySiteId: null,
      ...readBy(interest, site.id, now),
    }).where(eq(listingInterests.id, id));
    return { id };
  });
}

/** Proposes another quantity; the other site decides on it. An accepted interest is open again until then. */
export async function counterInterest(viewer: Viewer, id: number, quantity: number) {
  const { site } = requireVerifiedSite(viewer);
  return db.transaction(async (tx) => {
    const interest = await lockInterest(tx, site.id, id, ["pending", "accepted"]);
    const listing = await lockOpenListing(tx, interest);
    if (listing.quantity !== null && quantity > listing.quantity) throw new AccessError("CONFLICT", { reason: "EXCEEDS_REMAINING" });
    await tx.update(listingInterests).set({
      status: "pending",
      proposedQuantity: quantity,
      proposedBySiteId: site.id,
      decidedAt: null,
      ...readBy(interest, site.id, new Date()),
    }).where(eq(listingInterests.id, id));
    return { id, quantity };
  });
}

/** Opens an accepted interest again, on hold. Not after the listing has ended: it could never be accepted again. */
export async function moveInterestToManagement(viewer: Viewer, id: number) {
  const { site } = requireVerifiedSite(viewer);
  return db.transaction(async (tx) => {
    const interest = await lockInterest(tx, site.id, id, ["accepted"]);
    await lockOpenListing(tx, interest);
    const now = new Date();
    await tx.update(listingInterests).set({ status: "pending", decidedAt: null, heldAt: now, heldBySiteId: site.id, ...readBy(interest, site.id, now) }).where(eq(listingInterests.id, id));
    return { id, moved: true };
  });
}

/** Marks an open interest as on hold, or lifts the hold; it can be decided either way. */
export async function holdInterest(viewer: Viewer, id: number, held: boolean) {
  const { site } = requireVerifiedSite(viewer);
  return db.transaction(async (tx) => {
    const interest = await lockInterest(tx, site.id, id, ["pending"]);
    const now = new Date();
    await tx.update(listingInterests).set({ heldAt: held ? now : null, heldBySiteId: held ? site.id : null, ...readBy(interest, site.id, now) }).where(eq(listingInterests.id, id));
    return { id, held };
  });
}

/** Ends an accepted interest and frees its quantity – also after the listing has ended. */
export async function removeInterest(viewer: Viewer, id: number) {
  const { site } = requireVerifiedSite(viewer);
  return db.transaction(async (tx) => {
    const interest = await lockInterest(tx, site.id, id, ["accepted"]);
    const now = new Date();
    await tx.update(listingInterests).set({ status: "declined", decidedAt: now, removedAt: now, ...readBy(interest, site.id, now) }).where(eq(listingInterests.id, id));
    return { id, removed: true };
  });
}

export type AllocationPart = { id: number; site: string | null; quantity: number; priceAmount: number | null };
export type AllocatedListing = { kind: "offer" | "request"; listingId: number; title: string; status: OfferDisplayStatus; total: number; accepted: number; left: number; unitKey: string; parts: AllocationPart[] };
export type AllocationElsewhere = AllocationPart & { title: string; unitKey: string; active: boolean };

/**
 * Dashboard view of the accepted interests, all of them: how the quantity of each own listing is shared out (the active
 * listings, and ended ones that still have accepted shares), and what this site takes from or provides to listings of others.
 */
export async function listAllocations(viewer: Viewer): Promise<{ listings: AllocatedListing[]; incoming: AllocationElsewhere[]; outgoing: AllocationElsewhere[] }> {
  const { site } = requireSite(viewer);
  const [rows, ownOffers, ownRequests] = await Promise.all([
    db.select({
      interest: listingInterests,
      offer: { title: offers.title, status: offers.status, expiresAt: offers.expiresAt },
      request: { title: requests.title, status: requests.status, expiresAt: requests.expiresAt },
    })
      .from(listingInterests).leftJoin(offers, eq(listingInterests.offerId, offers.id)).leftJoin(requests, eq(listingInterests.requestId, requests.id))
      .where(and(eq(listingInterests.status, "accepted"), or(eq(listingInterests.fromSiteId, site.id), eq(listingInterests.toSiteId, site.id))))
      .orderBy(desc(listingInterests.decidedAt), desc(listingInterests.id)),
    db.select({ id: offers.id, title: offers.title, quantity: offers.quantity, unitKey: offers.unitKey, status: offers.status, expiresAt: offers.expiresAt })
      .from(offers).where(and(eq(offers.siteId, site.id), ne(offers.status, "draft"))).orderBy(desc(offers.updatedAt), desc(offers.id)),
    db.select({ id: requests.id, title: requests.title, quantity: requests.quantity, unitKey: requests.unitKey, status: requests.status, expiresAt: requests.expiresAt })
      .from(requests).where(and(eq(requests.siteId, site.id), ne(requests.status, "draft"))).orderBy(desc(requests.updatedAt), desc(requests.id)),
  ]);
  const names = await siteNamesOf(rows.map(({ interest }) => interest.fromSiteId === site.id ? interest.toSiteId : interest.fromSiteId));
  const shares = new Map<string, AllocationPart[]>();
  const incoming: AllocationElsewhere[] = [];
  const outgoing: AllocationElsewhere[] = [];
  for (const { interest, offer, request } of rows) {
    const other = names.get(interest.fromSiteId === site.id ? interest.toSiteId : interest.fromSiteId);
    const part: AllocationPart = {
      id: interest.id,
      site: other ? `${other.companyName} – ${other.name}` : null,
      quantity: Number(interest.quantity),
      priceAmount: interest.priceAmount == null ? null : Number(interest.priceAmount),
    };
    if (interest.toSiteId === site.id) {
      const key = `${interest.targetKind}:${interest.targetKind === "offer" ? interest.offerId : interest.requestId}`;
      shares.set(key, [...(shares.get(key) ?? []), part]);
      continue;
    }
    // an interest in an offer takes material from it, one in a request provides it
    const listing = (interest.targetKind === "offer" ? offer : request)!;
    const active = effectiveOfferStatus(listing.status as OfferStatus, listing.expiresAt) === "active";
    (interest.targetKind === "offer" ? incoming : outgoing).push({ ...part, title: listing.title, unitKey: interest.unitKey, active });
  }
  const listings = (["offer", "request"] as const).flatMap((kind) => (kind === "offer" ? ownOffers : ownRequests).flatMap((listing): AllocatedListing[] => {
    const parts = shares.get(`${kind}:${listing.id}`) ?? [];
    const status = effectiveOfferStatus(listing.status as OfferStatus, listing.expiresAt);
    if ((status !== "active" && parts.length === 0) || listing.quantity == null || listing.unitKey == null) return [];
    const total = Number(listing.quantity);
    const accepted = sumQuantities(parts.map((part) => part.quantity));
    return [{ kind, listingId: listing.id, title: listing.title, status, total, accepted, left: Math.max(0, sumQuantities([total, -accepted])), unitKey: listing.unitKey, parts }];
  }));
  return { listings, incoming, outgoing };
}

/** The accepted quantity per listing ("offer:12") of the given interests. */
async function acceptedTotals(interests: InterestRow[]): Promise<Map<string, number>> {
  const idsOf = (kind: "offer" | "request") => interests.filter((interest) => interest.targetKind === kind).map((interest) => (kind === "offer" ? interest.offerId! : interest.requestId!));
  if (interests.length === 0) return new Map();
  const listingId = sql<number>`case when ${listingInterests.targetKind} = 'offer' then ${listingInterests.offerId} else ${listingInterests.requestId} end`.mapWith(Number);
  const rows = await db.select({ kind: listingInterests.targetKind, listingId, total: sql<string>`sum(${listingInterests.quantity})` }).from(listingInterests)
    .where(and(eq(listingInterests.status, "accepted"), or(
      and(eq(listingInterests.targetKind, "offer"), inArray(listingInterests.offerId, idsOf("offer"))),
      and(eq(listingInterests.targetKind, "request"), inArray(listingInterests.requestId, idsOf("request"))),
    )))
    .groupBy(listingInterests.targetKind, listingId);
  return new Map(rows.map((row) => [`${row.kind}:${row.listingId}`, Number(row.total)]));
}

/** Sent and received interests: unread ones first, then the newest, at most 100 – or, for the dashboard, every open one. */
export async function listInterests(viewer: Viewer, scope: "recent" | "open" = "recent") {
  const { site } = requireSite(viewer);
  const unread = sql`(case when ${listingInterests.fromSiteId} = ${site.id} then ${listingInterests.senderReadAt} else ${listingInterests.receiverReadAt} end is null)`;
  const query = db.select({
    interest: listingInterests,
    offerTitle: offers.title,
    offerQuantity: offers.quantity,
    requestTitle: requests.title,
    requestQuantity: requests.quantity,
  })
    .from(listingInterests).leftJoin(offers, eq(listingInterests.offerId, offers.id)).leftJoin(requests, eq(listingInterests.requestId, requests.id))
    .where(and(scope === "open" ? eq(listingInterests.status, "pending") : undefined, or(eq(listingInterests.fromSiteId, site.id), eq(listingInterests.toSiteId, site.id))))
    .orderBy(desc(unread), desc(listingInterests.createdAt), desc(listingInterests.id));
  const rows = scope === "open" ? await query : await query.limit(MAX_LISTED);
  const taken = await acceptedTotals(rows.map(({ interest }) => interest).filter((interest) => interest.status === "pending"));
  const names = await siteNamesOf(rows.map(({ interest }) => interest.fromSiteId === site.id ? interest.toSiteId : interest.fromSiteId));
  return rows.map(({ interest, offerTitle, offerQuantity, requestTitle, requestQuantity }) => {
    const received = interest.toSiteId === site.id;
    const listingQuantity = interest.targetKind === "offer" ? offerQuantity : requestQuantity;
    const listingId = interest.targetKind === "offer" ? interest.offerId! : interest.requestId!;
    const pending = interest.status === "pending";
    const proposedQuantity = interest.proposedQuantity == null ? null : Number(interest.proposedQuantity);
    const wanted = sumQuantities([taken.get(`${interest.targetKind}:${listingId}`) ?? 0, proposedQuantity ?? Number(interest.quantity)]);
    return {
      id: interest.id,
      kind: interest.targetKind as "offer" | "request",
      listingId,
      title: (interest.targetKind === "offer" ? offerTitle : requestTitle) ?? "",
      relatedTitle: interest.targetKind === "offer" ? requestTitle : offerTitle,
      otherSite: names.get(received ? interest.fromSiteId : interest.toSiteId) ?? null,
      quantity: interest.quantity,
      unitKey: interest.unitKey,
      priceAmount: interest.priceAmount,
      status: interest.status as "pending" | "accepted" | "declined",
      proposedQuantity,
      held: interest.heldAt !== null,
      removed: interest.removedAt !== null,
      received,
      /** This site is the one to accept or decline. */
      canDecide: pending && decidingSite(interest) === site.id,
      /** The quantity to decide on is still left. Both sites see only this, not how much other sites were promised. */
      fits: !pending || listingQuantity == null || wanted <= Number(listingQuantity),
      read: (received ? interest.receiverReadAt : interest.senderReadAt) !== null,
      createdAt: interest.createdAt.toISOString(),
      decidedAt: interest.decidedAt?.toISOString() ?? null,
    };
  });
}

export async function unreadInterestCount(siteId: number) {
  const [{ count }] = await db.select({ count: sql<number>`count(*)::int` }).from(listingInterests).where(or(
    and(eq(listingInterests.toSiteId, siteId), isNull(listingInterests.receiverReadAt)),
    and(eq(listingInterests.fromSiteId, siteId), isNull(listingInterests.senderReadAt)),
  ));
  return count;
}

export async function markInterestsRead(viewer: Viewer) {
  const { site } = requireSite(viewer);
  const now = new Date();
  await db.transaction(async (tx) => {
    await tx.update(listingInterests).set({ receiverReadAt: now }).where(and(eq(listingInterests.toSiteId, site.id), isNull(listingInterests.receiverReadAt)));
    await tx.update(listingInterests).set({ senderReadAt: now }).where(and(eq(listingInterests.fromSiteId, site.id), isNull(listingInterests.senderReadAt)));
  });
  return { ok: true };
}
