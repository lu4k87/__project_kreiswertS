// Own photo of an offer, prepared in the browser before upload: re-encoded as JPEG, at most 1280 px on the long
// side. Re-encoding drops EXIF data (camera, GPS position of the site) and keeps the upload small.
import { MAX_PHOTO_CHARS } from "@/server/validation/offers";

const LONG_SIDE = 1280;

/** JPEG data URL of the picture, or null when the browser cannot read the file as a picture (or it stays too big). */
export async function photoFromFile(file: File): Promise<string | null> {
  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    return null;
  }
  const scale = Math.min(1, LONG_SIDE / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(bitmap.width * scale));
  canvas.height = Math.max(1, Math.round(bitmap.height * scale));
  const context = canvas.getContext("2d");
  if (!context) return null;
  context.fillStyle = "#fff"; // transparent PNG areas become white, not black
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  // a very detailed photo can stay too big at the first quality → step down before giving up
  for (const quality of [0.82, 0.7, 0.55]) {
    const dataUrl = canvas.toDataURL("image/jpeg", quality);
    if (dataUrl.length <= MAX_PHOTO_CHARS) return dataUrl;
  }
  return null;
}
