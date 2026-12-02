import { api, readId, readJson } from "@/server/http";
import { setOfferPhoto } from "@/server/dal/offers";
import { MAX_PHOTO_CHARS, offerPhoto } from "@/server/validation/offers";

/** PUT /api/my/offers/[id]/photo – own photo of an own offer as JPEG data URL; `photo: null` removes it. */
export function PUT(request: Request, { params }: { params: Promise<{ id: string }> }) {
  return api(request, "PUT /api/my/offers/[id]/photo", async ({ viewer }) => {
    const { photo } = await readJson(request, offerPhoto, MAX_PHOTO_CHARS + 1024);
    return setOfferPhoto(viewer, await readId(params), photo);
  });
}
