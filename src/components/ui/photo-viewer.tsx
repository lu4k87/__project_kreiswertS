"use client";
// A picture that opens larger in a dialog (user 2026-12-10: "click on the picture → preview window", e.g. the thumbnail
// of a material request). Native <dialog>: Escape closes, the focus stays inside and returns to the picture; a click
// on the dark backdrop closes too. The thumbnail itself is passed as children and rendered by the caller.
import { useId, useRef, type ReactNode } from "react";
import { XIcon } from "./icons";

type Props = {
  /** The pictures shown in the dialog (a request may show up to three forms), with their caption. */
  photos: { src: string; caption: string }[];
  /** Heading of the dialog, e.g. the title of the offer. */
  title: string;
  /** Accessible name of the button, e.g. "Enlarge picture: <title>". */
  label: string;
  closeLabel: string;
  /** Classes of the button around the thumbnail (size, visibility). */
  className?: string;
  children: ReactNode;
};

export function PhotoViewer({ photos, title, label, closeLabel, className = "", children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  if (photos.length === 0) return <>{children}</>;
  return (
    <>
      <button
        type="button"
        onClick={() => dialog.current?.showModal()}
        aria-label={label}
        aria-haspopup="dialog"
        className={`block cursor-zoom-in rounded-xl text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand ${className}`}
      >
        {children}
      </button>
      <dialog
        ref={dialog}
        aria-labelledby={titleId}
        // a click on the backdrop lands on the dialog element itself, one inside on the box below
        onClick={(event) => {
          if (event.target === event.currentTarget) event.currentTarget.close();
        }}
        className="scroll-thin m-auto max-h-[calc(100dvh-2rem)] w-[min(60rem,calc(100%-2rem))] overflow-y-auto rounded-2xl border border-line bg-surface p-0 text-left text-ink shadow-2xl backdrop:bg-black/70"
      >
        <div className="grid gap-4 p-4 sm:p-6">
          <div className="flex items-start justify-between gap-4">
            <h2 id={titleId} className="min-w-0 text-xl leading-tight font-semibold text-balance break-words">
              {title}
            </h2>
            <button
              type="button"
              onClick={() => dialog.current?.close()}
              aria-label={closeLabel}
              className="grid size-11 flex-none place-items-center rounded-full border border-line hover:bg-mint"
            >
              <XIcon size={20} />
            </button>
          </div>
          <div className={`grid gap-4 ${photos.length > 1 ? "sm:grid-cols-2" : ""}`}>
            {photos.map((photo) => (
              <figure key={photo.src} className="grid content-start gap-2">
                {/* a plain <img>: an own photo needs the session cookie, which next/image's optimiser would not send */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={photo.src} alt={photo.caption} loading="lazy" decoding="async" className="block max-h-[calc(100dvh-12rem)] w-full rounded-xl bg-map object-contain" />
                <figcaption className="text-[13px] leading-normal text-pretty">{photo.caption}</figcaption>
              </figure>
            ))}
          </div>
        </div>
      </dialog>
    </>
  );
}
