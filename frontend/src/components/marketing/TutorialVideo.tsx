"use client";

import { useState } from "react";

export type Chapter = { at: number; title: string };

const stamp = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** YouTube player (privacy-enhanced domain) with a clickable chapter list. Shows a placeholder until a video ID is set. */
export function TutorialVideo({ youtubeId, title, chapters }: { youtubeId: string; title: string; chapters: Chapter[] }) {
  const [start, setStart] = useState<number | null>(null);
  const src = youtubeId
    ? `https://www.youtube-nocookie.com/embed/${youtubeId}?rel=0${start !== null ? `&start=${start}&autoplay=1` : ""}`
    : null;

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_300px] lg:items-start">
      <div className="aspect-video w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 shadow-[0_16px_40px_-20px_rgba(15,23,42,0.35)]">
        {src ? (
          <iframe
            key={src}
            src={src}
            title={title}
            className="h-full w-full"
            loading="lazy"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center p-6 text-center text-sm text-slate-500">
            The video tutorial will appear here soon.
          </div>
        )}
      </div>
      <nav aria-label="Video chapters" className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900 mb-3">Chapters</h2>
        <ol className="space-y-1">
          {chapters.map((c) => (
            <li key={c.at}>
              <button
                type="button"
                disabled={!src}
                onClick={() => setStart(c.at)}
                className="flex w-full items-baseline gap-3 rounded-lg px-2 py-1.5 text-left text-sm text-slate-700 hover:bg-slate-50 disabled:cursor-default disabled:hover:bg-transparent"
              >
                <span className="font-mono text-xs text-blue-600 tabular-nums w-10 shrink-0">{stamp(c.at)}</span>
                <span>{c.title}</span>
              </button>
            </li>
          ))}
        </ol>
      </nav>
    </div>
  );
}
