"use client";

import { useRef, useState } from "react";
import { PlayIcon } from "@/components/video/PlayIcon";
import { VideoLangSwitch, useVideoLang } from "@/components/video/VideoLangSwitch";
import { VideoPlayer } from "@/components/video/VideoPlayer";
import { INTRO_VIDEOS } from "@/components/video/videos";

/** Hero button that opens the introduction video in a modal. Native <dialog>: Escape and focus handling built in. */
export function IntroVideo() {
  const dialog = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  const [lang, setLang] = useVideoLang();

  return (
    <>
      <button
        type="button"
        onClick={() => {
          setOpen(true);
          dialog.current?.showModal();
        }}
        className="inline-flex items-center gap-3 rounded-full border-2 border-violet-500 bg-white py-1.5 pl-1.5 pr-6 text-base sm:text-lg font-semibold text-slate-900 shadow-[0_14px_34px_-16px_rgba(79,70,229,0.6)] transition-all hover:bg-violet-50 hover:-translate-y-0.5"
      >
        <span className="flex h-10 w-10 sm:h-11 sm:w-11 shrink-0 items-center justify-center rounded-full bg-linear-to-r from-blue-600 to-violet-600 text-white">
          <PlayIcon className="ml-0.5 h-5 w-5" />
        </span>
        Watch Introduction Video
      </button>

      <dialog
        ref={dialog}
        aria-label="Introduction video"
        onClose={() => setOpen(false)}
        onClick={(e) => e.target === e.currentTarget && e.currentTarget.close()}
        className="m-auto w-[calc(100%-1.5rem)] max-w-4xl rounded-2xl bg-white text-left shadow-2xl backdrop:bg-slate-950/75"
      >
        {/* Mounted only while open, so closing always stops the video. */}
        {open && (
          <div className="p-4 sm:p-6">
            <div className="mb-4 flex items-center justify-between gap-3">
              <VideoLangSwitch value={lang} onChange={setLang} />
              <button
                type="button"
                onClick={() => dialog.current?.close()}
                aria-label="Close video"
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border border-slate-300 text-slate-700 hover:bg-slate-100"
              >
                <svg className="h-5 w-5" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" aria-hidden="true">
                  <path d="M5 5l10 10M15 5L5 15" />
                </svg>
              </button>
            </div>
            <VideoPlayer key={lang} video={INTRO_VIDEOS[lang]} title="Introduction video" buttonLow />
          </div>
        )}
      </dialog>
    </>
  );
}
