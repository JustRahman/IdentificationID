"use client";

import { useState } from "react";
import { useLanguage } from "@/lib/i18n";
import { cn } from "@/lib/utils";
import type { VideoLang } from "./videos";

const OPTIONS: { value: VideoLang; label: string }[] = [
  { value: "en", label: "English" },
  { value: "zh", label: "中文" },
];

/** Video language: follows the site language (Chinese site = Chinese video) until the visitor picks one. */
export function useVideoLang() {
  const { lang } = useLanguage();
  const [picked, setPicked] = useState<{ siteLang: string; value: VideoLang } | null>(null);
  const value: VideoLang = picked?.siteLang === lang ? picked.value : lang === "zh" ? "zh" : "en";
  return [value, (v: VideoLang) => setPicked({ siteLang: lang, value: v })] as const;
}

export function VideoLangSwitch({ value, onChange }: { value: VideoLang; onChange: (v: VideoLang) => void }) {
  return (
    <div role="group" aria-label="Video language" data-no-i18n className="inline-flex rounded-full border border-slate-200 bg-slate-100 p-1">
      {OPTIONS.map((o) => (
        <button
          key={o.value}
          type="button"
          lang={o.value}
          aria-pressed={value === o.value}
          onClick={() => onChange(o.value)}
          className={cn(
            "h-9 rounded-full px-5 text-sm font-semibold transition-colors",
            value === o.value ? "bg-blue-600 text-white shadow-sm" : "text-slate-600 hover:text-slate-900",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
