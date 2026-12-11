"use client";

import Link from "next/link";
import type { MouseEvent, ReactNode } from "react";
import { DEMO } from "@/lib/demo";

export function SlowCategoryLink({
  href,
  className,
  current,
  children,
}: {
  href: string;
  className: string;
  current: boolean;
  children: ReactNode;
}) {
  function navigate(event: MouseEvent<HTMLAnchorElement>) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    window.sessionStorage.setItem("kreiswerts-scroll-active-offers", "1");
    const demoBase = DEMO.basePath;
    const resolved =
      href.startsWith(demoBase) || !window.location.pathname.startsWith(demoBase)
        ? href
        : `${demoBase}${href.startsWith("/") ? href : `/${href}`}`;
    window.location.assign(resolved);
  }

  return (
    <Link href={href} onClick={navigate} aria-current={current ? "page" : undefined} className={className}>
      {children}
    </Link>
  );
}
