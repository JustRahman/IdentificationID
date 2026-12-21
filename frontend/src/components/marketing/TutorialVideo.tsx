"use client";

import { useRef } from "react";
import { VideoLangSwitch, useVideoLang } from "@/components/video/VideoLangSwitch";
import { VideoPlayer, playWithSound } from "@/components/video/VideoPlayer";
import { TUTORIAL_VIDEOS } from "@/components/video/videos";
import { cn } from "@/lib/utils";

export type Chapter = { at: number; title: string };

const stamp = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** Tutorial in English or Chinese. The clickable chapter list belongs to the English video. */
export function TutorialVideo({ title, chapters }: { title: string; chapters: Chapter[] }) {
  const ref = useRef<HTMLVideoElement>(null);
  const [lang, setLang] = useVideoLang();

  return (
    <div>
      <div className="mb-5">
        <VideoLangSwitch value={lang} onChange={setLang} />
      </div>
      <div className={cn("grid gap-8", lang === "en" && "lg:grid-cols-[minmax(0,1fr)_300px] lg:items-start")}>
        <VideoPlayer key={lang} video={TUTORIAL_VIDEOS[lang]} title={title} videoRef={ref} />
        {lang === "en" && (
          <nav aria-label="Video chapters" className="rounded-2xl border border-slate-200 bg-white p-5">
            <h2 className="text-sm font-semibold text-slate-900 mb-3">Chapters</h2>
            <ol className="space-y-1">
              {chapters.map((c) => (
                <li key={c.at}>
                  <button
                    type="button"
                    onClick={() => playWithSound(ref.current, c.at)}
                    className="flex w-full items-baseline gap-3 rounded-lg px-2 py-1.5 text-left text-sm text-slate-700 hover:bg-slate-50"
                  >
                    <span className="font-mono text-xs text-blue-600 tabular-nums w-10 shrink-0">{stamp(c.at)}</span>
                    <span>{c.title}</span>
                  </button>
                </li>
              ))}
            </ol>
          </nav>
        )}
      </div>
    </div>
  );
}
