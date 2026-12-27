import { z } from "zod";
import { decimal, idParam, line, nullable } from "./common";

export const interestInput = z.object({
  targetKind: z.enum(["offer", "request"]),
  offerId: nullable(idParam),
  requestId: nullable(idParam),
  quantity: decimal(3).refine((value) => value > 0),
  unitKey: line(10).min(1),
  priceAmount: nullable(decimal(2, 1e8)),
}).superRefine((value, context) => {
  if (value.targetKind === "offer" && (value.offerId == null || value.priceAmount != null)) context.addIssue({ code: "custom", path: ["offerId"], message: "INVALID" });
  if (value.targetKind === "request" && (value.requestId == null || value.priceAmount == null)) context.addIssue({ code: "custom", path: ["priceAmount"], message: "INVALID" });
});

/** Accepting names the quantity that is accepted, so a quantity changed in the meantime is noticed. */
export const interestDecision = z.object({ decision: z.enum(["accepted", "declined"]), quantity: decimal(3).optional() })
  .refine((value) => value.decision === "declined" || value.quantity !== undefined, { path: ["quantity"] });
export const interestCounter = z.object({ quantity: decimal(3).refine((value) => value > 0) });
export const interestHold = z.object({ held: z.boolean() });
export type InterestInput = z.infer<typeof interestInput>;
export type InterestDecision = z.infer<typeof interestDecision>;
