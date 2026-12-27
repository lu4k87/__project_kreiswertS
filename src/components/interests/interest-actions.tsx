"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import type { PlatformMessages } from "@/i18n/platform";
import { apiErrorText, apiRequest } from "@/lib/api-client";
import { buttonSecondary } from "@/components/ui/elements";
import { CheckIcon, XIcon } from "@/components/ui/icons";

/** Sends one action on an interest and reloads the page data – also after a conflict, so the current state shows. */
export function useInterestAction(t: PlatformMessages) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();
  async function run(path: string, body: unknown = {}): Promise<boolean> {
    setBusy(true);
    setError("");
    const result = await apiRequest("POST", `/api/my/interests/${path}`, body);
    setBusy(false);
    if (!result.ok) setError(apiErrorText(result.error, t.errors));
    if (result.ok || result.error.status === 409) router.refresh();
    return result.ok;
  }
  return { busy, error, run };
}

export function MarkInterestsRead({ t }: { t: PlatformMessages }) {
  const { busy, error, run } = useInterestAction(t);
  return (
    <div className="flex flex-wrap items-center gap-2">
      <button type="button" className={buttonSecondary} disabled={busy} onClick={() => run("read")}>{t.interests.markRead}</button>
      {error && <span role="alert" className="text-sm text-danger">{error}</span>}
    </div>
  );
}

type Decision = {
  id: number;
  /** The quantity shown: the server refuses to accept another one. */
  quantity: number;
  /** The other site proposed this quantity: the buttons speak of the change. */
  proposal: boolean;
  /** False when less than this quantity is left: it can only be declined. */
  fits: boolean;
  t: PlatformMessages;
};

export function InterestDecisionButtons({ id, quantity, proposal, fits, t }: Decision) {
  const { busy, error, run } = useInterestAction(t);
  const decide = (decision: "accepted" | "declined") => run(`${id}/decision`, { decision, quantity });
  const m = t.interests;
  return (
    <div className="flex flex-wrap items-center gap-2">
      {!fits && <p className="w-full text-[13px] text-danger">{m.exceedsTotal}</p>}
      <button type="button" className="inline-flex min-h-10 items-center justify-center gap-2 rounded-lg bg-map-offer px-4 text-[14px] font-semibold text-white shadow-sm transition-[transform,background-color] hover:-translate-y-px hover:bg-brand-hover disabled:translate-y-0 disabled:opacity-60" disabled={busy || !fits} onClick={() => decide("accepted")}><CheckIcon size={16} />{proposal ? m.acceptCounter : m.accept}</button>
      <button type="button" className="inline-flex min-h-10 items-center justify-center gap-2 rounded-lg border border-danger/40 bg-danger-soft px-4 text-[14px] font-semibold text-danger transition-[transform,background-color] hover:-translate-y-px hover:bg-danger hover:text-white disabled:translate-y-0 disabled:opacity-60" disabled={busy} onClick={() => decide("declined")}><XIcon size={16} />{proposal ? m.rejectCounter : m.decline}</button>
      {error && <span role="alert" className="text-sm text-danger">{error}</span>}
    </div>
  );
}
