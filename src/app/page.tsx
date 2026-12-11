// Start page (Figma "Overview"): hero with the way in, map, platform numbers, features, call to action, teaser.
import Image from "next/image";
import Link from "next/link";
import { headers } from "next/headers";
import type { ReactNode } from "react";
import { getLocale } from "@/i18n/locale";
import { messages } from "@/i18n/messages";
import { getViewerOrGuest } from "@/server/viewer";
import { getPlatformStats, type PlatformStats } from "@/server/dal/stats";
import { publicMap, type PublicMap } from "@/server/dal/map";
import { SiteHeader } from "@/components/layout/site-header";
import { SiteFooter } from "@/components/layout/site-footer";
import { ROUTES } from "@/components/layout/links";
import { MaterialMap } from "@/components/home/material-map";
import { buttonPrimary, buttonSecondary } from "@/components/ui/elements";
import {
  ArrowRightIcon,
  ArrowUpRightIcon,
  BuildingIcon,
  HandshakeIcon,
  MapIcon,
  PackageIcon,
  RecycleIcon,
  SearchIcon,
  ShieldCheckIcon,
} from "@/components/ui/icons";

async function loadMap(): Promise<PublicMap | null> {
  try {
    return await publicMap();
  } catch {
    return null; // the map still shows the region, without park areas
  }
}

async function loadStats(): Promise<PlatformStats | null> {
  try {
    return await getPlatformStats();
  } catch {
    return null; // page still renders; numbers show "–"
  }
}

export default async function HomePage() {
  const locale = await getLocale();
  const t = messages[locale];
  const [viewer, stats, map] = await Promise.all([getViewerOrGuest(await headers()), loadStats(), loadMap()]);
  const isMember = viewer.role !== "guest";
  // Guests continue to the public regional map; accounts go to the offers (the platform checks the site status).
  const exploreHref = isMember ? ROUTES.offers : ROUTES.regionalMap;
  // a logged-in member is not a guest → same label as the teaser button at the bottom
  const exploreLabel = isMember ? t.home.teaser.button : t.home.cta.guest;
  const number = new Intl.NumberFormat(locale);
  const statItems = [
    { value: stats?.businesses, label: t.home.stats.businesses, icon: <BuildingIcon size={18} /> },
    { value: stats?.materials, label: t.home.stats.materials, icon: <RecycleIcon size={18} /> },
    { value: stats?.parks, label: t.home.stats.parks, icon: <MapIcon size={18} /> },
  ];
  const features: { icon: ReactNode; title: string; text: string; href: string }[] = [
    { icon: <SearchIcon />, href: isMember ? ROUTES.offers : ROUTES.regionalMap, ...t.home.features.find },
    { icon: <PackageIcon />, href: isMember ? ROUTES.newOffer : `${ROUTES.login}?next=${encodeURIComponent(ROUTES.newOffer)}`, ...t.home.features.surplus },
    { icon: <HandshakeIcon />, href: isMember ? ROUTES.matches : `${ROUTES.login}?next=${encodeURIComponent(ROUTES.companies)}`, ...t.home.features.connect },
  ];

  return (
    <>
      <SiteHeader t={t} locale={locale} variant="home" isMember={isMember} />

      <main className="w-full flex-1">
        <section className="mx-auto max-w-[1320px] px-5 pt-12 pb-16 sm:px-8 sm:pt-16 sm:pb-20 lg:px-12">
          <div className="grid items-center gap-10 lg:grid-cols-[minmax(0,0.92fr)_minmax(520px,1.08fr)] lg:gap-12">
            <div className="min-w-0">
              <p className="mb-5 text-[12px] font-semibold tracking-[0.16em] text-muted uppercase">{t.home.kicker}</p>
              <h1 className="max-w-[14ch] text-[clamp(3.25rem,4.8vw,4.25rem)] leading-[0.92] font-semibold tracking-[-0.07em] text-balance">
                {t.home.titleLine1}
                <br />
                <span className="text-[#9b9b96]">{t.home.titleLine2}</span>
              </h1>
              <p className="mt-7 max-w-[48ch] text-[17px] leading-[1.7] text-muted sm:text-[19px]">{t.home.subline}</p>
              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Link href={exploreHref} className={`${buttonPrimary} h-12 rounded-xl px-5`}>
                  {exploreLabel}
                  <ArrowRightIcon size={17} />
                </Link>
                <Link href={ROUTES.howItWorks} className="inline-flex h-12 items-center gap-2 px-2 text-[14px] font-semibold text-ink hover:underline">
                  {t.home.features.heading}
                  <ArrowRightIcon size={16} />
                </Link>
              </div>
            </div>

            <div className="relative isolate min-h-[390px] overflow-hidden rounded-[1.75rem] border border-line/70 bg-[#edf2f6] shadow-[0_30px_80px_rgb(38_49_53/0.14)] sm:min-h-[500px]" aria-label="KreiswertS platform preview">
              <div aria-hidden="true" className="absolute top-1/2 left-1/2 h-[330px] w-[520px] -translate-x-1/2 -translate-y-[42%] rotate-[-3deg] rounded-[1.6rem] border-[10px] border-[#cfd4d6] bg-[#f7f9f8] shadow-[0_35px_55px_rgb(26_38_43/0.24)] sm:h-[390px] sm:w-[650px] sm:border-[14px]">
                <div className="absolute inset-x-0 top-0 flex h-9 items-center justify-between border-b border-[#dde4e2] px-4 text-[7px] font-semibold text-[#4c5c57]">
                  <span>KREISWERTS</span>
                  <span className="rounded-full bg-[#19372b] px-2 py-1 text-white">+ Neues Angebot</span>
                </div>
                <div className="grid h-full grid-cols-[78px_1fr] pt-9">
                  <aside className="border-r border-[#dde4e2] px-2 py-3">
                    {[BuildingIcon, RecycleIcon, MapIcon, HandshakeIcon].map((Icon, index) => (
                      <div key={index} className={`mb-2 grid size-8 place-items-center rounded-lg ${index === 0 ? "bg-[#dcebe5] text-[#19372b]" : "text-[#83918d]"}`}>
                        <Icon size={13} />
                      </div>
                    ))}
                  </aside>
                  <div className="p-3 sm:p-5">
                    <div className="mb-3 flex items-end justify-between">
                      <div>
                        <p className="text-[7px] text-[#7a8984]">ÜBERSICHT</p>
                        <p className="mt-1 text-[15px] font-semibold text-[#263135] sm:text-[18px]">Material-Netzwerk</p>
                      </div>
                      <p className="text-[7px] text-[#7a8984]">Heute, 09:41</p>
                    </div>
                    <div className="grid grid-cols-3 gap-2">
                      {[
                        ["5.647", "kg verfügbar"],
                        ["12", "Partner"],
                        ["38%", "CO₂ gespart"],
                      ].map(([value, label], index) => (
                        <div key={label} className="rounded-lg border border-[#dde4e2] bg-white p-2 sm:p-3">
                          <p className={`text-[13px] font-semibold sm:text-[16px] ${index === 2 ? "text-[#2e7d60]" : "text-[#263135]"}`}>{value}</p>
                          <p className="mt-1 text-[6px] text-[#84918d] sm:text-[7px]">{label}</p>
                        </div>
                      ))}
                    </div>
                    <div className="mt-2 grid grid-cols-[1.25fr_0.75fr] gap-2">
                      <div className="rounded-lg border border-[#dde4e2] bg-white p-2 sm:p-3">
                        <p className="text-[8px] font-semibold text-[#263135]">Aktive Materialien</p>
                        {[["PET-Flakes", 72], ["HDPE", 58], ["PVC", 41]].map(([label, width]) => (
                          <div key={String(label)} className="mt-2">
                            <div className="mb-1 flex justify-between text-[6px] text-[#84918d]"><span>{label}</span><span>{width}%</span></div>
                            <div className="h-1 rounded-full bg-[#edf1ef]"><div className="h-full rounded-full bg-[#5f8f7b]" style={{ width: `${width}%` }} /></div>
                          </div>
                        ))}
                      </div>
                      <div className="rounded-lg border border-[#dde4e2] bg-[#19372b] p-2 text-white sm:p-3">
                        <p className="text-[7px] text-[#c4d2c8]">Wert erhalten</p>
                        <p className="mt-2 text-[16px] font-semibold sm:text-[20px]">€12.480</p>
                        <div className="mt-4 h-16 overflow-hidden rounded-md bg-[linear-gradient(135deg,#315846,#234431)]">
                          <svg viewBox="0 0 120 60" className="h-full w-full" aria-hidden="true"><path d="M0 48 C18 44,25 30,42 35 S67 24,78 28 S102 12,120 8" fill="none" stroke="#dbe9e2" strokeWidth="3" /></svg>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              <div className="absolute top-8 right-3 z-10 rounded-xl border border-white/70 bg-white/95 px-4 py-3 text-[#263135] shadow-[0_14px_35px_rgb(38_49_53/0.16)] backdrop-blur sm:top-12 sm:right-6">
                <p className="text-[10px] text-[#84918d]">Neue Nachfrage</p>
                <p className="mt-1 text-[13px] font-semibold">PET · 850 kg</p>
              </div>
              <div className="absolute bottom-7 left-3 z-10 flex items-center gap-3 rounded-xl border border-white/70 bg-[#19372b] px-4 py-3 text-white shadow-[0_14px_35px_rgb(38_49_53/0.22)] sm:bottom-10 sm:left-6">
                <span className="grid size-9 place-items-center rounded-full bg-white/10"><RecycleIcon size={18} /></span>
                <div><p className="text-[10px] text-[#c4d2c8]">CO₂ vermieden</p><p className="text-[16px] font-semibold">38%</p></div>
              </div>
            </div>
          </div>
        </section>

        <section aria-label={t.home.stats.label} className="border-y border-line/80 bg-app">
          <div className="mx-auto max-w-[1320px] px-5 py-12 sm:px-8 sm:py-16 lg:px-12">
            <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="mb-2 text-[12px] font-semibold tracking-[0.14em] text-muted uppercase">{t.home.map.badge}</p>
                <h2 className="text-[1.75rem] leading-tight font-semibold tracking-[-0.035em] text-balance sm:text-[2rem]">{t.home.stats.label}</h2>
              </div>
              <Link href={ROUTES.regionalMap} className="inline-flex items-center gap-1.5 text-[14px] font-semibold text-brand hover:underline">
                {t.home.map.open}
                <ArrowUpRightIcon size={16} />
              </Link>
            </div>
            <div className="grid items-stretch gap-5 xl:grid-cols-[minmax(0,1.8fr)_minmax(280px,0.8fr)]">
              <MaterialMap t={t.home.map} platform={t.platform} map={map} />
              <aside className="relative flex flex-col overflow-hidden rounded-[1.75rem] border border-line bg-surface p-5 shadow-[0_12px_36px_rgb(25_55_43/0.06)] sm:p-6">
                <div aria-hidden="true" className="pointer-events-none absolute -top-16 -right-14 size-40 rounded-full bg-mint/70 blur-3xl" />
                <dl className="relative grid flex-1 content-center gap-3">
                  {statItems.map((item, index) => (
                    <div
                      key={item.label}
                      className="group flex items-center justify-between gap-3 rounded-2xl border border-line/80 bg-canvas/70 px-3.5 py-3 transition-[transform,border-color,box-shadow] duration-200 hover:-translate-y-0.5 hover:border-highlight/50 hover:shadow-[0_8px_20px_rgb(25_55_43/0.08)] motion-reduce:transition-none sm:px-4"
                    >
                      <dt className="flex min-w-0 items-center gap-3 text-[13px] leading-snug text-muted sm:text-[14px]">
                        <span className={`grid size-10 flex-none place-items-center rounded-xl transition-transform duration-200 group-hover:scale-110 group-hover:-rotate-3 motion-reduce:transition-none ${index === 1 ? "bg-blue-soft text-blue" : index === 2 ? "bg-clay-soft text-clay" : "bg-amber-soft text-amber"}`}>
                          {item.icon}
                        </span>
                        <span>{item.label}</span>
                      </dt>
                      <dd className="flex-none text-[1.8rem] leading-none font-semibold tracking-[-0.05em] text-ink tabular-nums sm:text-[2rem]">
                        {item.value == null ? <span aria-label={t.home.stats.unavailable}>–</span> : number.format(item.value)}
                      </dd>
                    </div>
                  ))}
                </dl>
                <div className="relative mt-5 border-t border-line pt-5">
                  <p className="flex items-start gap-2 text-[13px] leading-relaxed text-muted">
                    <span className="grid size-8 flex-none place-items-center rounded-full bg-mint text-highlight">
                      <ShieldCheckIcon size={17} />
                    </span>
                    {t.home.stats.verified}
                  </p>
                  <Link href={exploreHref} className={`${buttonPrimary} group mt-5 w-full justify-between`}>
                    <ArrowUpRightIcon size={17} />
                    {exploreLabel}
                    <ArrowRightIcon size={16} className="transition-transform duration-200 group-hover:translate-x-1 motion-reduce:transition-none" />
                  </Link>
                </div>
              </aside>
            </div>
          </div>
        </section>

        <section id="how-it-works" aria-labelledby="how-it-works-heading" className="scroll-mt-6 mx-auto max-w-[1320px] px-5 py-14 sm:px-8 sm:py-20 lg:px-12">
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <h2 id="how-it-works-heading" className="text-[2rem] leading-tight font-semibold tracking-[-0.04em] sm:text-[2.5rem]">
              {t.home.features.heading}
            </h2>
            <p className="max-w-[48ch] text-[15px] leading-relaxed text-muted">{t.home.cta.text}</p>
          </div>
          <ul className="grid gap-4 md:grid-cols-3">
            {features.map((f, index) => (
              <li key={f.title} className="min-w-0">
                <Link
                  href={f.href}
                  className="group flex h-full min-h-[220px] flex-col rounded-[1.5rem] border border-line bg-surface p-6 shadow-[0_8px_24px_rgb(32_39_42/0.08)] transition-[border-color,box-shadow,transform] duration-200 hover:-translate-y-1 hover:border-highlight/60 hover:shadow-[0_18px_40px_rgb(32_39_42/0.14)] sm:p-7"
                >
                  <div className="mb-7 flex items-center justify-between">
                    <span className={`grid size-12 place-items-center rounded-2xl transition-[color,background-color,transform] duration-200 group-hover:scale-110 group-hover:-rotate-3 motion-reduce:transition-none ${index === 0 ? "bg-blue-soft text-blue group-hover:bg-blue group-hover:text-white" : index === 1 ? "bg-amber-soft text-amber group-hover:bg-amber group-hover:text-white" : "bg-clay-soft text-clay group-hover:bg-clay group-hover:text-white"}`}>{f.icon}</span>
                    <span className="text-[13px] font-semibold tracking-[0.12em] text-muted tabular-nums">0{index + 1}</span>
                  </div>
                  <h3 className="flex items-start justify-between gap-3 text-[18px] leading-snug font-semibold tracking-[-0.02em] text-balance">
                    {f.title}
                    <ArrowUpRightIcon size={17} className="mt-1 flex-none text-muted transition-[color,transform] duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-ink motion-reduce:transition-none" />
                  </h3>
                  <p className="mt-2 text-[14px] leading-[1.7] text-muted">{f.text}</p>
                </Link>
              </li>
            ))}
          </ul>
        </section>

        <section className="mx-auto mb-14 w-full max-w-[1320px] px-5 sm:mb-20 sm:px-8 lg:px-12">
          <div className="grid overflow-hidden rounded-[2rem] bg-brand text-white shadow-[0_24px_70px_rgb(25_55_43/0.14)] md:grid-cols-[0.9fr_1.1fr]">
            <div className="group relative min-h-[240px] md:min-h-[360px]">
              <Image
                src="/images/renders/pet-flakes.jpg"
                alt={t.home.teaser.imageAlt}
                fill
                loading="eager"
                sizes="(max-width: 768px) 100vw, 42vw"
                className="object-cover transition-transform duration-700 ease-out group-hover:scale-[1.035] motion-reduce:transition-none"
              />
              <div className="absolute inset-0 bg-gradient-to-r from-transparent via-transparent to-[#19372b]/30 md:bg-gradient-to-l" />
            </div>
            <div className="flex flex-col items-start justify-center p-7 sm:p-10 lg:p-14">
              <p className="mb-4 flex items-center gap-2 text-[12px] font-semibold tracking-[0.12em] text-white uppercase">
                <BuildingIcon size={15} />
                {t.home.cta.badge}
              </p>
              <h2 className="max-w-[22ch] text-[clamp(1.7rem,3vw,2.5rem)] leading-[1.1] font-semibold tracking-[-0.04em] text-balance">
                <Link href={ROUTES.about} className="rounded hover:underline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white">
                  {t.home.teaser.title}
                </Link>
              </h2>
              <p className="mt-4 max-w-[52ch] text-[15px] leading-relaxed text-on-brand-muted">{t.home.teaser.text}</p>
              <Link href={exploreHref} className="mt-7 inline-flex min-h-12 items-center gap-2 rounded-xl bg-surface px-5 py-3 text-[14px] font-semibold text-ink transition-transform hover:-translate-y-0.5 hover:bg-mint">
                {t.home.teaser.button}
                <ArrowRightIcon size={17} />
              </Link>
            </div>
          </div>
        </section>
      </main>

      <SiteFooter t={t} />
    </>
  );
}
