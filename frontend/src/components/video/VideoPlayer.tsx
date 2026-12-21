"use client";

import { useRef, useState, type RefObject } from "react";
import { cn } from "@/lib/utils";
import { PlayIcon } from "./PlayIcon";
import type { SiteVideo } from "./videos";

/** Always start with sound: call only from a click, so browsers allow audio. */
export function playWithSound(v: HTMLVideoElement | null, at?: number) {
  if (!v) return;
  if (at !== undefined) v.currentTime = at;
  v.muted = false;
  v.volume = 1;
  void v.play().catch(() => {});
}

/** Self-hosted HTML5 video with one big play button until the first play. Give it a `key` per video. */
export function VideoPlayer({
  video,
  title,
  videoRef,
  buttonLow = false,
}: {
  video: SiteVideo;
  title: string;
  videoRef?: RefObject<HTMLVideoElement | null>;
  /** Play button near the bottom and no arrow, for posters with a centered logo. */
  buttonLow?: boolean;
}) {
  const ownRef = useRef<HTMLVideoElement>(null);
  const ref = videoRef ?? ownRef;
  const [started, setStarted] = useState(false);

  return (
    <div>
      <div className="relative aspect-video w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-900 shadow-[0_16px_40px_-20px_rgba(15,23,42,0.35)]">
        <video
          ref={ref}
          src={video.src}
          poster={video.poster}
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
            onClick={() => playWithSound(ref.current)}
            className={cn(
              "group absolute inset-0 flex flex-col items-center gap-2 bg-slate-900/30 transition-colors hover:bg-slate-900/20",
              buttonLow ? "justify-end pb-3 sm:pb-5" : "justify-center",
            )}
          >
            {!buttonLow && (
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
            )}
            <span className="inline-flex items-center gap-3 rounded-full bg-blue-600 py-2.5 pl-2.5 pr-6 text-base font-semibold text-white shadow-[0_12px_30px_-8px_rgba(37,99,235,0.7)] ring-4 ring-white/70 transition-transform group-hover:scale-105 group-hover:bg-blue-700 sm:py-3 sm:pl-3 sm:pr-8 sm:text-xl">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-white text-blue-600 sm:h-14 sm:w-14">
                <PlayIcon className="ml-1 h-5 w-5 sm:h-7 sm:w-7" />
              </span>
              {video.playLabel}
            </span>
          </button>
        )}
      </div>
      <p className="mt-3 text-right text-sm">
        <a href={video.youtubeUrl} target="_blank" rel="noopener noreferrer" className="text-slate-500 underline-offset-2 hover:text-slate-700 hover:underline">
          Also on YouTube
        </a>
      </p>
    </div>
  );
}
