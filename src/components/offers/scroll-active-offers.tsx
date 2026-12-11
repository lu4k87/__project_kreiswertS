"use client";

import { useEffect } from "react";

export function ScrollActiveOffers({ targetId = "active-offers" }: { targetId?: string } = {}) {
  useEffect(() => {
    if (window.sessionStorage.getItem("kreiswerts-scroll-active-offers") !== "1") return;
    window.sessionStorage.removeItem("kreiswerts-scroll-active-offers");
    window.setTimeout(() => {
      document.getElementById(targetId)?.scrollIntoView({
        behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
        block: "start",
      });
    }, 220);
  }, []);
  return null;
}
