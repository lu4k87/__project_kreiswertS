// Data Access Layer: platform figures for the start page (guests may see them – only totals, no details) and the
// listing totals next to the demo logins.
import "server-only";
import { and, count, eq, gt, inArray, isNotNull } from "drizzle-orm";
import { db } from "../db/client";
import { auth_users } from "../db/auth-schema";
import { industrialParks, offers, requests, sites } from "../db/schema";
import type { DemoLoginCounts } from "@/lib/demo";

export type PlatformStats = {
  /** Verified sites on the platform */
  businesses: number;
  /** Active, not expired offers of verified sites */
  materials: number;
  /** Industrial parks in the reference data */
  parks: number;
};

export async function getPlatformStats(): Promise<PlatformStats> {
  const verified = eq(sites.verificationStatus, "verified");
  const [[siteRow], [offerRow], [parkRow]] = await Promise.all([
    db.select({ n: count() }).from(sites).where(verified),
    db
      .select({ n: count() })
      .from(offers)
      .innerJoin(sites, eq(offers.siteId, sites.id))
      .where(and(verified, eq(offers.status, "active"), gt(offers.expiresAt, new Date()))),
    db.select({ n: count() }).from(industrialParks),
  ]);
  return { businesses: siteRow?.n ?? 0, materials: offerRow?.n ?? 0, parks: parkRow?.n ?? 0 };
}

/**
 * How many offers and requests the site of each of these logins has – every status, as on "My offers" and
 * "My requests". A login without a site (the administrator) or without an account is left out.
 * Only for the list of demo logins: the login page calls it with the fixed demo user names and only where that
 * list is shown (static demo, `next dev` on 127.0.0.1).
 */
export async function getListingCountsByLogin(logins: readonly string[]): Promise<DemoLoginCounts> {
  if (!logins.length) return {};
  const ofSite = and(inArray(auth_users.username, [...logins]), isNotNull(auth_users.site_id));
  // count(<id>) over a left join: a site without listings gets 0 instead of no row
  const [offerRows, requestRows] = await Promise.all([
    db
      .select({ login: auth_users.username, n: count(offers.id) })
      .from(auth_users)
      .leftJoin(offers, eq(offers.siteId, auth_users.site_id))
      .where(ofSite)
      .groupBy(auth_users.username),
    db
      .select({ login: auth_users.username, n: count(requests.id) })
      .from(auth_users)
      .leftJoin(requests, eq(requests.siteId, auth_users.site_id))
      .where(ofSite)
      .groupBy(auth_users.username),
  ]);
  const counts: DemoLoginCounts = {};
  for (const row of offerRows) if (row.login) counts[row.login] = { offers: row.n, requests: 0 };
  for (const row of requestRows) {
    const entry = row.login ? counts[row.login] : undefined;
    if (entry) entry.requests = row.n;
  }
  return counts;
}
