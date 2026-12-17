"use client";

import { useRef, useState } from "react";

export type Chapter = { at: number; title: string };

const stamp = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** Self-hosted HTML5 video with one big play button before the first play, and a clickable chapter list. */
export function TutorialVideo({
  src,
  poster,
  youtubeUrl,
  title,
  chapters,
}: {
  src: string;
  poster: string;
  youtubeUrl: string;
  title: string;
  chapters: Chapter[];
}) {
  const ref = useRef<HTMLVideoElement>(null);
  const [started, setStarted] = useState(false);

  const play = (at?: number) => {
    const v = ref.current;
    if (!v) return;
    if (at !== undefined) v.currentTime = at;
    // Always start with sound: play() runs from a click, so browsers allow audio.
    v.muted = false;
    v.volume = 1;
    setStarted(true);
    void v.play().catch(() => {});
  };

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_300px] lg:items-start">
      <div>
        <div className="relative aspect-video w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-900 shadow-[0_16px_40px_-20px_rgba(15,23,42,0.35)]">
          <video
            ref={ref}
            src={src}
            poster={poster}
            controls={started}
            preload="metadata"
            playsInline
            aria-label={title}
            onPlay={() => setStarted(true)}
            className="h-full w-full"
          />
          {!started && (
            <button
              type="button"
              onClick={() => play()}
              className="group absolute inset-0 flex flex-col items-center justify-center gap-2 bg-slate-900/30 transition-colors hover:bg-slate-900/20"
            >
              <svg
                className="h-7 w-7 text-white drop-shadow animate-bounce sm:h-9 sm:w-9"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={2.5}
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M12 4v15M5 12l7 7 7-7" />
              </svg>
              <span className="inline-flex items-center gap-3 rounded-full bg-blue-600 py-2.5 pl-2.5 pr-6 text-base font-semibold text-white shadow-[0_12px_30px_-8px_rgba(37,99,235,0.7)] ring-4 ring-white/70 transition-transform group-hover:scale-105 group-hover:bg-blue-700 sm:py-3 sm:pl-3 sm:pr-8 sm:text-xl">
                <span className="flex h-10 w-10 items-center justify-center rounded-full bg-white text-blue-600 sm:h-14 sm:w-14">
                  <svg className="ml-1 h-5 w-5 sm:h-7 sm:w-7" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                    <path d="M7 4.5v15a1 1 0 001.5.86l12.5-7.5a1 1 0 000-1.72L8.5 3.64A1 1 0 007 4.5z" />
                  </svg>
                </span>
                Play the video guide
              </span>
            </button>
          )}
        </div>
        <p className="mt-3 text-right text-sm">
          <a href={youtubeUrl} target="_blank" rel="noopener noreferrer" className="text-slate-500 underline-offset-2 hover:text-slate-700 hover:underline">
            Also on YouTube
          </a>
        </p>
      </div>
      <nav aria-label="Video chapters" className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900 mb-3">Chapters</h2>
        <ol className="space-y-1">
          {chapters.map((c) => (
            <li key={c.at}>
              <button
                type="button"
                onClick={() => play(c.at)}
                className="flex w-full items-baseline gap-3 rounded-lg px-2 py-1.5 text-left text-sm text-slate-700 hover:bg-slate-50"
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
