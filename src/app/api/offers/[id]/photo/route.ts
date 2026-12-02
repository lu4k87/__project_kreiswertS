import { api, readId } from "@/server/http";
import { getOfferPhoto } from "@/server/dal/offers";

/**
 * GET /api/offers/[id]/photo – the offer's own photo (JPEG) for whoever may open the offer; none → 404.
 * `no-cache` + ETag: the browser asks every time, and gets 304 only after the access check – a cached photo is
 * never shown after logout or once the offer is closed (security review 2026-12-02).
 */
export function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  return api(request, "GET /api/offers/[id]/photo", async ({ viewer }) => {
    const offerId = await readId(params);
    const { bytes, updatedAt } = await getOfferPhoto(viewer, offerId);
    const etag = `"${offerId}-${updatedAt.getTime()}"`;
    const headers = { etag, "cache-control": "private, no-cache", "x-content-type-options": "nosniff" };
    if (request.headers.get("if-none-match") === etag) return new Response(null, { status: 304, headers });
    return new Response(bytes as BodyInit, { headers: { ...headers, "content-type": "image/jpeg" } });
  });
}
