"use client";

// Applies a GET filter form as soon as one of its fields changes, without the "Apply" button: the address a submit
// would open, as a client-side navigation that keeps the scroll position and everything mounted next to the form.
// Built for the search radius (user, 2026-12-19): the circle on the map next to the filters has to follow the chosen
// kilometres at once – before, it changed only after "Apply", which sits below the fold of the filter panel.
import { useRouter } from "next/navigation";
import { useEffect, useRef } from "react";

/** Name of the field that gets the focus back: the form is rebuilt for the new address (its `key`), and a keyboard
 * user stepping through the values would otherwise lose their place after every step. */
let refocus: string | null = null;

type Props = {
  /** Route of the form without the demo base path (the router adds it). */
  action: string;
  /** Name of the field whose change applies the form. */
  field: string;
  /** A choice the change implies, as "name=value": a chosen radius means the search area "radius". */
  sets?: `${string}=${string}`;
};

export function ApplyOnChange({ action, field, sets }: Props) {
  const anchor = useRef<HTMLInputElement>(null);
  const router = useRouter();

  useEffect(() => {
    const form = anchor.current?.form;
    const control = form?.elements.namedItem(field);
    if (!form || !(control instanceof HTMLElement)) return;
    if (refocus === field) control.focus({ preventScroll: true });
    refocus = null;
    const apply = () => {
      const [name, value] = sets?.split("=") ?? [];
      const implied = name ? form.elements.namedItem(name) : null;
      if (implied instanceof RadioNodeList || implied instanceof HTMLInputElement || implied instanceof HTMLSelectElement) implied.value = value;
      // Like a submit, without the empty fields ("All").
      const params = new URLSearchParams();
      for (const [key, entry] of new FormData(form)) if (typeof entry === "string" && entry !== "") params.append(key, entry);
      refocus = field;
      router.push(`${action}?${params}`, { scroll: false });
    };
    control.addEventListener("change", apply);
    return () => control.removeEventListener("change", apply);
  }, [action, field, sets, router]);

  // Not a field of the search: only the way to the form.
  return <input ref={anchor} type="hidden" disabled />;
}
