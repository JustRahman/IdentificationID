"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { COMPANY, FACEBOOK_URL, copyrightLine } from "@/lib/constants";
import { YOUTUBE_CHANNEL_URL } from "@/components/video/videos";
import { Logo } from "./Logo";

const COLUMNS: { title: string; links: { href: string; label: string }[] }[] = [
  {
    title: "Registry",
    links: [
      { href: "/search", label: "Search" },
      { href: "/lookup", label: "Look up an ID" },
      { href: "/verification", label: "How the registry works" },
      { href: "/api", label: "API" },
    ],
  },
  {
    title: "Manufacturers",
    links: [
      { href: "/founding-manufacturers", label: "Free registration" },
      { href: "/register", label: "Register your company" },
      { href: "/tutorial", label: "Video tutorial" },
      { href: "/pricing", label: "Pricing" },
      { href: "/login", label: "Log in" },
    ],
  },
  {
    title: "Company",
    links: [
      { href: "/about", label: "About" },
      { href: "/faq", label: "FAQ" },
      { href: "/contact", label: "Contact" },
    ],
  },
  {
    title: "Legal",
    links: [
      { href: "/legal", label: "Legal & Trust Center" },
      { href: "/legal/terms", label: "Terms & Manufacturer Agreement" },
      { href: "/legal/privacy", label: "Privacy" },
      { href: "/legal/refund", label: "Refund Policy" },
      { href: "/cookies", label: "Cookies" },
    ],
  },
];

/** Calm public footer: columns, legal entity line, report link. */
export function SiteFooter() {
  const pathname = usePathname();
  const reportHref = `mailto:${COMPANY.supportEmail}?subject=${encodeURIComponent("Report a problem on a page")}&body=${encodeURIComponent(
    `Page: https://identificationid.com${pathname}\n\nWhat is wrong:\n`,
  )}`;

  return (
    <footer className="mt-auto border-t border-slate-200 bg-surface">
      <div className="mx-auto max-w-6xl px-5 sm:px-6 pt-14 pb-10">
        <div className="grid grid-cols-2 md:grid-cols-6 gap-x-8 gap-y-10">
          <div className="col-span-2">
            <Logo />
            <p className="mt-4 text-sm text-slate-600 leading-relaxed max-w-xs">
              A global encyclopedia of manufacturers and products. Permanent Manufacturer IDs and Identification IDs,
              with information published by the manufacturer.
            </p>
            <div className="mt-4 flex gap-2">
              <a
                href={YOUTUBE_CHANNEL_URL}
                target="_blank"
                rel="noopener noreferrer"
                aria-label="Identification ID on YouTube"
                className="inline-flex h-11 w-11 items-center justify-center rounded-lg border border-slate-200 bg-white text-red-600 transition-colors hover:border-slate-300 hover:bg-slate-50"
              >
                <svg className="h-6 w-6" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <path fillRule="evenodd" d="M5 5h14a4 4 0 014 4v6a4 4 0 01-4 4H5a4 4 0 01-4-4V9a4 4 0 014-4zm5 3.5v7l6-3.5z" />
                </svg>
              </a>
              <a
                href={FACEBOOK_URL}
                target="_blank"
                rel="noopener noreferrer"
                aria-label="Identification ID on Facebook"
                className="inline-flex h-11 w-11 items-center justify-center rounded-lg border border-slate-200 bg-white text-blue-600 transition-colors hover:border-slate-300 hover:bg-slate-50"
              >
                <svg className="h-6 w-6" viewBox="-2 -2 28 28" fill="currentColor" aria-hidden="true">
                  <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z" />
                </svg>
              </a>
            </div>
          </div>
          {COLUMNS.map((col) => (
            <div key={col.title}>
              <h2 className="text-xs font-semibold text-slate-900 mb-3">{col.title}</h2>
              <ul className="space-y-2.5 text-sm">
                {col.links.map((l) => (
                  <li key={l.href}>
                    <Link href={l.href} className="text-slate-600 hover:text-slate-900 transition-colors">
                      {l.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="mt-12 text-sm text-slate-600 flex flex-wrap items-center gap-x-2 gap-y-1">
          <svg className="w-4 h-4 text-slate-400" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M3 14V2.5M3 2.5h8.5l-1.75 3 1.75 3H3" />
          </svg>
          <span>Something wrong on this page?</span>
          <a href={reportHref} className="font-medium text-accent hover:underline underline-offset-4">
            Report it
          </a>
        </div>

        <div className="mt-8 pt-6 border-t border-slate-200 text-xs text-slate-500 flex flex-col md:flex-row md:items-center md:justify-between gap-2">
          <p>
            Identification ID&trade; is a product of {COMPANY.legalName} - {COMPANY.entityType}.
          </p>
          <p>{copyrightLine()}</p>
        </div>
      </div>
    </footer>
  );
}
