"use client";
// Dashboard: how the own listings are shared out, what this site takes from or provides to listings of others, and the
// open interests to decide on, adjust or put on hold. Who may do what comes from the server (listInterests, listAllocations).
import { useState } from "react";
import type { Locale } from "@/i18n/messages";
import type { PlatformMessages } from "@/i18n/platform";
import { makeFormatters, type Formatters } from "@/components/offers/format";
import { Badge, buttonQuiet } from "@/components/ui/elements";
import { HandshakeIcon } from "@/components/ui/icons";
import { PercentRing } from "@/components/ui/percent-ring";
import type { AllocatedListing, AllocationElsewhere, listAllocations, listInterests } from "@/server/dal/interests";
import type { CatalogueUnit } from "@/server/domain/catalogue";
import { InterestDecisionButtons, useInterestAction } from "./interest-actions";

type Interest = Awaited<ReturnType<typeof listInterests>>[number];
type Kind = "offer" | "request";
/** `canAct`: only a verified site may change an interest. */
type Shared = { t: PlatformMessages; format: Formatters; money: (amount: number | null) => string | null; canAct: boolean };

const KINDS: Kind[] = ["offer", "request"];
const buttonOutline = `${buttonQuiet} border border-line bg-surface`;
const emptyClass = "rounded-xl border border-dashed border-line px-4 py-3 text-[15px]";

type Props = {
  data: Awaited<ReturnType<typeof listAllocations>>;
  /** Every open interest, sent and received. */
  open: Interest[];
  units: CatalogueUnit[];
  t: PlatformMessages;
  locale: Locale;
  canAct: boolean;
};

export function AllocationPanel({ data, open, units, t, locale, canAct }: Props) {
  const m = t.interests;
  const [chosen, setChosen] = useState<Kind | null>(null);
  // until a tab is chosen: the one that has something to show, also after an interest was reopened
  const kind = chosen ?? (open.length > 0 && open.every((item) => item.kind === "request") ? "request" : "offer");
  const euro = new Intl.NumberFormat(locale, { style: "currency", currency: "EUR" });
  const shared: Shared = {
    t,
    format: makeFormatters(locale, t, units),
    money: (amount) => (amount === null ? null : amount === 0 ? m.free : euro.format(amount)),
    canAct,
  };
  const shown = open.filter((item) => item.kind === kind);
  const groups = [...new Set(shown.map((item) => item.listingId))].map((listingId) => ({ listingId, items: shown.filter((item) => item.listingId === listingId) }));

  return (
    <div className="grid gap-6">
      <div className="grid items-start gap-4 lg:grid-cols-2">
        {KINDS.map((column) => {
          const listings = data.listings.filter((listing) => listing.kind === column);
          return (
            <section key={column} className="grid min-w-0 gap-3">
              <Heading count={listings.length}>{column === "offer" ? m.myOffers : m.myRequests}</Heading>
              {listings.length === 0 ? <p className={emptyClass}>{m.noListings}</p> : listings.map((listing) => <ListingCard key={listing.listingId} listing={listing} {...shared} />)}
            </section>
          );
        })}
      </div>

      {([[m.allocIncoming, data.incoming], [m.allocOutgoing, data.outgoing]] as const).map(([title, items]) => items.length > 0 && (
        <section key={title} className="grid gap-3">
          <Heading count={items.length}>{title}</Heading>
          <ul className="grid gap-2">{items.map((item) => <Share key={item.id} part={item} unitKey={item.unitKey} title={item.title} active={item.active} {...shared} />)}</ul>
        </section>
      ))}

      <section className="grid gap-3" data-testid="open-interests">
        <h3 className="flex items-center gap-2 text-lg leading-tight font-semibold"><HandshakeIcon size={18} />{m.candidatesTitle}</h3>
        <p className="text-[15px] leading-normal">{m.managerText}</p>
        <div role="group" aria-label={m.candidatesTitle} className="flex rounded-xl bg-mint p-1">
          {KINDS.map((option) => (
            <button
              key={option}
              type="button"
              aria-pressed={kind === option}
              onClick={() => setChosen(option)}
              className={`min-h-10 flex-1 rounded-lg px-3 text-[13px] font-semibold tabular-nums ${kind === option ? "bg-surface shadow-sm ring-1 ring-ink/25" : "hover:bg-surface/60"}`}
            >
              {option === "offer" ? m.forOffers : m.forRequests} ({open.filter((item) => item.kind === option).length})
            </button>
          ))}
        </div>
        {groups.length === 0 && <p className={emptyClass}>{m.noOpen}</p>}
        {groups.map(({ listingId, items }) => (
          <article key={listingId} className="min-w-0 overflow-hidden rounded-2xl border border-line bg-canvas">
            <header className="grid justify-items-start gap-2 border-b border-line px-4 py-3">
              {/* all interests in one listing are either received (it is the own one) or sent */}
              <Badge tone="outline">{items[0].received ? (kind === "offer" ? m.myOffer : m.myRequest) : kind === "offer" ? m.otherOffer : m.otherRequest}</Badge>
              <h4 className="max-w-full text-[15px] leading-snug font-semibold break-words">{items[0].title}</h4>
            </header>
            <ul className="grid gap-2 p-3">{items.map((item) => <OpenInterest key={item.id} item={item} {...shared} />)}</ul>
          </article>
        ))}
      </section>
    </div>
  );
}

function Heading({ children, count }: { children: string; count: number }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <h3 className="text-lg leading-tight font-semibold">{children}</h3>
      <span className="rounded-lg bg-canvas px-2 py-1 text-[13px] font-semibold tabular-nums">{count}</span>
    </div>
  );
}

/** Label and value in rows; `wide` puts them side by side from 640 px. */
function Figures({ rows, wide = false }: { rows: [label: string, value: string][]; wide?: boolean }) {
  return (
    <dl className={`grid gap-x-6 gap-y-1.5 text-[15px] ${wide ? "sm:grid-cols-3" : ""}`}>
      {rows.map(([label, value]) => (
        <div key={label} className={`flex min-w-0 items-baseline justify-between gap-4 ${wide ? "sm:grid sm:justify-start sm:gap-0" : ""}`}>
          <dt className="min-w-0 text-[13px]">{label}</dt>
          <dd className="flex-none font-semibold tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function ListingCard({ listing, ...shared }: { listing: AllocatedListing } & Shared) {
  const { t, format } = shared;
  const m = t.interests;
  const active = listing.status === "active";
  return (
    <article className="min-w-0 overflow-hidden rounded-2xl border border-line bg-canvas">
      <div className="grid gap-3 p-4">
        <div className="flex items-center gap-4">
          <PercentRing percent={listing.total > 0 ? Math.round((listing.accepted / listing.total) * 100) : 0} label={m.allocatedQuantity} tone={listing.kind === "offer" ? "brand" : "blue"} />
          <div className="grid min-w-0 justify-items-start gap-2">
            {!active && <Badge tone="attention">{t.labels.offerStatus[listing.status]}</Badge>}
            <h4 className="max-w-full text-[15px] leading-snug font-semibold break-words">{listing.title}</h4>
          </div>
        </div>
        <Figures rows={[
          [m.originalQuantity, format.quantity(listing.total, listing.unitKey)],
          [m.allocatedQuantity, format.quantity(listing.accepted, listing.unitKey)],
          [m.remainingQuantity, format.quantity(listing.left, listing.unitKey)],
        ]} />
      </div>
      {listing.parts.length > 0 && (
        <ul className="grid gap-2 border-t border-line p-3">{listing.parts.map((part) => <Share key={part.id} part={part} unitKey={listing.unitKey} active={active} {...shared} />)}</ul>
      )}
    </article>
  );
}

/** One accepted share: who, how much, for what price – and the ways back out of it. */
function Share({ part, unitKey, title, active, t, format, money, canAct }: { part: AllocatedListing["parts"][number] | AllocationElsewhere; unitKey: string; title?: string; active: boolean } & Shared) {
  const { busy, error, run } = useInterestAction(t);
  const m = t.interests;
  const site = part.site ?? t.common.unknown;
  const price = money(part.priceAmount);
  return (
    <li className="grid gap-2 rounded-lg border border-line bg-surface p-3 text-[15px]">
      {title && <p className="font-semibold break-words">{title}</p>}
      <p className="flex flex-wrap justify-between gap-x-4 gap-y-1">
        <span className="min-w-0 break-words">{site}</span>
        <span className="font-semibold tabular-nums">{format.quantity(part.quantity, unitKey)}{price && ` · ${price}`}</span>
      </p>
      {canAct && (
        <div className="flex flex-wrap gap-2">
          {/* an ended listing takes no new decision, so its shares can only be removed */}
          {active && <button type="button" className={buttonOutline} disabled={busy} onClick={() => run(`${part.id}/manage`)}>{m.moveToManage}</button>}
          <button type="button" className={buttonQuiet} disabled={busy} onClick={() => window.confirm(`${m.confirmRemove}\n\n${site}`) && run(`${part.id}/remove`)}>{m.removeAccepted}</button>
        </div>
      )}
      {error && <p role="alert" className="text-[13px] text-danger">{error}</p>}
    </li>
  );
}

function OpenInterest({ item, t, format, money, canAct }: { item: Interest } & Shared) {
  const { busy, error, run } = useInterestAction(t);
  /** Text of the quantity field while it is open. */
  const [draft, setDraft] = useState<string | null>(null);
  const m = t.interests;
  const current = item.proposedQuantity ?? item.quantity;
  const price = money(item.priceAmount);
  return (
    <li className={`grid gap-3 rounded-xl border p-4 bg-surface ${item.canDecide ? "border-amber/50" : "border-line"}`}>
      <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-2">
        <div className="grid min-w-0 gap-1">
          <p className="text-[15px] font-semibold break-words">{item.otherSite?.companyName ?? t.common.unknown}</p>
          <p className="text-[13px] break-words">{item.received ? m.receivedInterest : m.sentInterest}{item.relatedTitle && ` · ${m.related}: ${item.relatedTitle}`}</p>
        </div>
        <span className="flex flex-wrap gap-2">
          {item.held && <Badge tone="attention">{m.held}</Badge>}
          {!item.canDecide && <Badge>{m.pending}</Badge>}
        </span>
      </div>
      <Figures wide rows={[
        [item.proposedQuantity === null ? m.quantity : m.originalQuantity, format.quantity(item.quantity, item.unitKey)],
        ...(item.proposedQuantity === null ? [] : [[m.proposed, format.quantity(item.proposedQuantity, item.unitKey)] as [string, string]]),
        ...(price ? [[m.totalPrice, price] as [string, string]] : []),
      ]} />
      {canAct && item.canDecide && <InterestDecisionButtons id={item.id} quantity={current} proposal={item.proposedQuantity !== null} fits={item.fits} t={t} />}
      {canAct && (draft === null ? (
        <div className="flex flex-wrap gap-2">
          <button type="button" className={buttonOutline} disabled={busy} onClick={() => setDraft(String(current))}>{m.adjust}</button>
          <button type="button" className={buttonQuiet} disabled={busy} onClick={() => run(`${item.id}/hold`, { held: !item.held })}>{item.held ? m.release : m.hold}</button>
        </div>
      ) : (
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={async (event) => {
            event.preventDefault();
            if (await run(`${item.id}/counter`, { quantity: Number(draft) })) setDraft(null);
          }}
        >
          <label className="grid gap-1 text-[13px] font-medium">
            {m.newQuantity} ({format.unitName(item.unitKey)})
            <input type="number" required min="0.001" step="0.001" value={draft} onChange={(event) => setDraft(event.target.value)} className="min-h-10 w-40 rounded-lg border border-line bg-surface px-3 text-[15px] tabular-nums" />
          </label>
          <button type="submit" className={`${buttonOutline} min-h-10`} disabled={busy}>{m.propose}</button>
          <button type="button" className={`${buttonQuiet} min-h-10`} onClick={() => setDraft(null)}>{m.cancel}</button>
        </form>
      ))}
      {error && <p role="alert" className="text-[13px] text-danger">{error}</p>}
    </li>
  );
}
