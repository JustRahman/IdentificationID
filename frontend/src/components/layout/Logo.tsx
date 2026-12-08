/* eslint-disable @next/next/no-img-element */
import Link from "next/link";
import { cn } from "@/lib/utils";

/** Wordmark: "iD" mark + name. tone="light" for dark backgrounds. */
export function Logo({ className, tone = "dark" }: { className?: string; tone?: "dark" | "light" }) {
  return (
    <Link href="/" className={cn("inline-flex items-center gap-3 font-semibold tracking-tight whitespace-nowrap shrink-0", className)} aria-label="Identification ID home">
      <img src="/logo-mark.png" alt="" width={40} height={40} className="w-10 h-10 rounded-xl shadow-sm" aria-hidden="true" />
      <span className={cn("text-lg", tone === "light" ? "text-white" : "text-slate-900")}>
        Identification <span className={tone === "light" ? "text-sky-300" : "text-[#1b8fc2]"}>ID</span>
      </span>
    </Link>
  );
}
