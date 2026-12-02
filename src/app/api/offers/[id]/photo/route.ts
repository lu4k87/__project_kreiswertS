import { api, readId } from "@/server/http";
import { getOfferPhoto } from "@/server/dal/offers";

/** GET /api/offers/[id]/photo – the offer's own photo (JPEG) for whoever may open the offer; none → 404. */
export function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  return api(request, "GET /api/offers/[id]/photo", async ({ viewer }) => {
    const bytes = await getOfferPhoto(viewer, await readId(params));
    // the URL carries the change time (?v=…) → the browser may keep it; private: it depends on the login
    return new Response(bytes as BodyInit, {
      headers: { "content-type": "image/jpeg", "cache-control": "private, max-age=3600", "x-content-type-options": "nosniff" },
    });
  });
}
