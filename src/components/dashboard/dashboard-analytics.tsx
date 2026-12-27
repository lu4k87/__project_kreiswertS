"use client";
// Dashboard: published offers and requests per month or year as bars (a bar opens the list behind it), and how many of
// the own listings are fulfilled. The figures and all date texts come from the server (src/server/domain/interest.ts),
// so the first render in the browser is the same.
import { useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { DashboardIcon, RecycleIcon, XIcon } from "@/components/ui/icons";
import { Section } from "@/components/ui/elements";
import { PercentRing } from "@/components/ui/percent-ring";
import type { PlatformMessages } from "@/i18n/platform";
import type { ProgressCounts } from "@/server/domain/interest";

type Entry = { id: number; title: string; day: string; date: string };
/** `label` names the period in full, `short` and `narrow` stand below the bar (wide and small screens). */
export type ChartPeriod = { key: string; label: string; short: string; narrow: string; offers: Entry[]; requests: Entry[] };

type Props = {
  periods: { monthly: ChartPeriod[]; yearly: ChartPeriod[] };
  progress: { offers: ProgressCounts; requests: ProgressCounts };
  t: PlatformMessages["dashboard"];
  closeLabel: string;
};

export function DashboardAnalytics({ periods, progress, t, closeLabel }: Props) {
  const [step, setStep] = useState<"monthly" | "yearly">("monthly");
  const [activeKey, setActiveKey] = useState<string | null>(null);
  const [popup, setPopup] = useState<ChartPeriod | null>(null);
  const bar = useRef<HTMLButtonElement>(null);
  const popupTitle = useId();

  const rows = periods[step];
  const active = rows.find((row) => row.key === activeKey) ?? rows[rows.length - 1];
  const max = Math.max(1, ...rows.map((row) => Math.max(row.offers.length, row.requests.length)));
  const hasData = rows.some((row) => row.offers.length + row.requests.length > 0);
  const columns = { gridTemplateColumns: `repeat(${rows.length}, minmax(0, 1fr))` };
  const height = (count: number) => ({ height: `${(count / max) * 90}%`, minHeight: count ? 4 : 0 });
  const percent = (counts: ProgressCounts) => (counts.total === 0 ? 0 : Math.round((counts.fulfilled / counts.total) * 100));
  const figures = [
    { label: `${t.offers} · ${t.open}`, value: progress.offers.open },
    { label: `${t.requests} · ${t.open}`, value: progress.requests.open },
    { label: `${t.offers} · ${t.ended}`, value: progress.offers.ended },
    { label: `${t.requests} · ${t.ended}`, value: progress.requests.ended },
    { label: `${t.requests} · ${t.withdrawn}`, value: progress.requests.withdrawn },
  ];

  return (
    <Section title={t.analyticsTitle} icon={<DashboardIcon size={18} />} id="analytics">
      <p className="mb-5 text-[15px] leading-relaxed">{t.analyticsText}</p>
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.65fr)_minmax(17rem,0.75fr)]">
        <div className="grid min-w-0 grid-rows-[auto_1fr] gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div role="group" aria-label={t.chartPeriod} className="flex rounded-xl bg-mint p-1">
              {(["monthly", "yearly"] as const).map((option) => (
                <button
                  key={option}
                  type="button"
                  aria-pressed={step === option}
                  onClick={() => {
                    setStep(option);
                    setActiveKey(null);
                  }}
                  className={`min-h-9 rounded-lg px-3 text-[13px] font-semibold transition-colors ${step === option ? "bg-surface shadow-sm ring-1 ring-ink/25" : "hover:bg-surface/60"}`}
                >
                  {t[option]}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-4 text-[13px]">
              <span className="inline-flex items-center gap-2"><span className="size-2.5 rounded-full bg-map-park" />{t.offers}</span>
              <span className="inline-flex items-center gap-2"><span className="size-2.5 rounded-full bg-blue" />{t.requests}</span>
            </div>
          </div>

          {hasData ? (
            <div className="grid grid-rows-[minmax(12rem,1fr)_auto_auto] gap-2">
              <div className="grid items-end gap-1.5 border-b border-line" style={columns} data-testid="listing-chart">
                {rows.map((row) => (
                  <button
                    key={row.key}
                    type="button"
                    aria-haspopup="dialog"
                    aria-label={`${row.label}: ${row.offers.length} ${t.offers}, ${row.requests.length} ${t.requests}`}
                    disabled={row.offers.length + row.requests.length === 0}
                    onMouseEnter={() => setActiveKey(row.key)}
                    onFocus={() => setActiveKey(row.key)}
                    onClick={(event) => {
                      bar.current = event.currentTarget;
                      setPopup(row);
                    }}
                    className="flex h-full min-w-0 items-end justify-center gap-[6%] rounded-t-md enabled:hover:bg-mint"
                  >
                    <span className="w-[36%] rounded-t-[5px] bg-map-park transition-[height] duration-300 motion-reduce:transition-none" style={height(row.offers.length)} />
                    <span className="w-[36%] rounded-t-[5px] bg-blue transition-[height] duration-300 motion-reduce:transition-none" style={height(row.requests.length)} />
                  </button>
                ))}
              </div>
              <div aria-hidden="true" className="grid gap-1.5 text-center text-[13px] whitespace-nowrap" style={columns}>
                {rows.map((row) => (
                  <span key={row.key} className={row.key === active.key ? "font-semibold" : ""}>
                    <span className="sm:hidden">{row.narrow}</span>
                    <span className="max-sm:hidden">{row.short}</span>
                  </span>
                ))}
              </div>
              <p className="flex flex-wrap gap-x-5 gap-y-1 rounded-lg bg-canvas px-3 py-2 text-[13px] tabular-nums" aria-live="polite">
                <span className="font-semibold">{active.label}</span>
                <span>{t.offers}: {active.offers.length}</span>
                <span>{t.requests}: {active.requests.length}</span>
              </p>
            </div>
          ) : (
            <p className="grid min-h-48 place-items-center rounded-xl border border-dashed border-line px-4 text-center text-[15px]">{t.noChartData}</p>
          )}
        </div>

        <div className="grid min-w-0 content-start gap-5 rounded-2xl border border-line bg-canvas p-4">
          <div className="flex items-center gap-3">
            <span className="grid size-10 flex-none place-items-center rounded-xl bg-mint"><RecycleIcon size={20} /></span>
            <div className="min-w-0">
              <h3 className="text-lg leading-tight font-semibold">{t.fulfilmentTitle}</h3>
              <p className="text-[13px] leading-normal">{t.fulfilmentText}</p>
            </div>
          </div>
          <div className="grid gap-5 sm:max-xl:grid-cols-2">
            {([[progress.offers, t.fulfilmentOffers, "brand"], [progress.requests, t.fulfilmentRequests, "blue"]] as const).map(([counts, label, tone]) => (
              <div key={tone} className="flex min-w-0 items-center gap-4">
                <PercentRing percent={percent(counts)} label={label} tone={tone} />
                <p className="grid min-w-0 gap-1">
                  <span className="text-[13px] leading-normal">{label}</span>
                  <span className="text-[1.375rem] leading-tight font-semibold tabular-nums">{counts.fulfilled} / {counts.total}</span>
                </p>
              </div>
            ))}
          </div>
          <dl className="grid grid-cols-2 gap-x-4 gap-y-2 border-t border-line pt-4 text-[13px]">
            {figures.map((figure) => (
              <div key={figure.label} className="min-w-0">
                <dt className="break-words hyphens-auto">{figure.label}</dt>
                <dd className="text-[15px] font-semibold tabular-nums">{figure.value}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>

      {popup && createPortal(
        <dialog
          ref={(dialog) => { if (dialog && !dialog.open) dialog.showModal(); }}
          aria-labelledby={popupTitle}
          onClick={(event) => {
            if (event.target === event.currentTarget) event.currentTarget.close();
          }}
          onClose={() => {
            setPopup(null);
            bar.current?.focus({ preventScroll: true });
          }}
          className="m-auto max-h-[min(38rem,calc(100dvh-2rem))] w-[min(38rem,calc(100%-2rem))] flex-col overflow-hidden rounded-2xl border border-line bg-surface p-0 text-ink shadow-2xl backdrop:bg-black/40 open:flex"
        >
          <div className="flex flex-none items-center justify-between gap-4 border-b border-line px-5 py-3">
            <h2 id={popupTitle} className="min-w-0 text-[1.375rem] leading-tight font-semibold text-balance break-words">{t.chartPopupTitle} {popup.label}</h2>
            <button type="button" aria-label={closeLabel} onClick={(event) => event.currentTarget.closest("dialog")?.close()} className="grid size-11 flex-none place-items-center rounded-full border border-line hover:bg-mint">
              <XIcon size={18} />
            </button>
          </div>
          <div className="scroll-thin grid min-h-0 content-start gap-5 overflow-y-auto p-5">
            {([[t.offers, popup.offers], [t.requests, popup.requests]] as const).map(([label, entries]) => entries.length > 0 && (
              <section key={label} className="grid gap-2">
                <h3 className="text-lg leading-tight font-semibold">{label} ({entries.length})</h3>
                <ul className="grid gap-2">
                  {entries.map((entry) => (
                    <li key={entry.id} className="flex items-baseline justify-between gap-3 rounded-lg border border-line px-3 py-2 text-[15px]">
                      <span className="min-w-0 break-words">{entry.title}</span>
                      <time className="flex-none text-[13px] tabular-nums" dateTime={entry.day}>{entry.date}</time>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>
        </dialog>,
        document.body,
      )}
    </Section>
  );
}
