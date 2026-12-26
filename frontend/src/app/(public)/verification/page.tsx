import Link from "next/link";
import { COMPANY, REGISTRATION_DISCLAIMER } from "@/lib/constants";
import { Badge } from "@/components/ui/Badge";
import { ButtonLink } from "@/components/ui/Button";
import { PageHeader } from "@/components/marketing/PageHeader";

// The address keeps its old name so existing links still work.
export const metadata = {
  title: "How the Registry Works - Identification ID",
  description:
    "What it means when a company is registered with Identification ID, and what it does not mean.",
};

const STEPS = [
  {
    title: "The company registers",
    text: "Someone who confirms that they are authorized to act for the company creates an account and accepts the Manufacturer Agreement.",
  },
  {
    title: "It gets a Manufacturer ID",
    text: "Each registered company receives one permanent Manufacturer ID. It never changes, and it links to all of the company's products.",
  },
  {
    title: "It publishes its own information",
    text: "The manufacturer writes and updates its company page and product pages. Every product gets its own Identification ID and QR code.",
  },
];

const NOT_MEANT = [
  "We do not verify companies, and we do not certify them.",
  "It is not a government, tax, or regulatory approval.",
  "It is not a product safety, quality, or compliance certification.",
  "It does not guarantee that any individual physical item is authentic.",
  "It is not an endorsement of the company or its products.",
];

const H2 = "text-2xl font-semibold tracking-tight text-slate-900";
const LINK = "text-accent hover:underline underline-offset-4";

export default function HowTheRegistryWorksPage() {
  return (
    <>
      <PageHeader
        eyebrow="Registry"
        title="How the registry works"
        description="Identification ID confirms that a company registered. It does not verify companies. This page explains what registration means - and what it does not."
      />

      <section className="py-16 sm:py-20">
        <div className="mx-auto max-w-6xl px-5 sm:px-6">
          <h2 className={H2}>What registration means</h2>
          <p className="mt-4 max-w-prose text-base text-slate-700 leading-relaxed">
            Every company in the registry has the same label:{" "}
            <Badge className="align-middle">Registered Manufacturer</Badge>. There are no levels, and no company can
            buy a different label.
          </p>
          <ol className="mt-8 grid gap-4 lg:grid-cols-3">
            {STEPS.map((s, i) => (
              <li key={s.title} className="rounded-2xl border border-slate-200 bg-white p-6">
                <span className="text-xs font-medium text-slate-500 tabular-nums">Step {i + 1}</span>
                <h3 className="mt-3 text-base font-semibold text-slate-900">{s.title}</h3>
                <p className="mt-2 text-sm text-slate-700 leading-relaxed">{s.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="py-16 sm:py-20 bg-surface border-y border-slate-200">
        <div className="mx-auto max-w-6xl px-5 sm:px-6 grid gap-12 lg:grid-cols-2">
          <div className="max-w-prose">
            <h2 className={H2}>What &ldquo;Registry details&rdquo; are</h2>
            <p className="mt-4 text-base text-slate-700 leading-relaxed">
              When a manufacturer saves its company profile, our system automatically looks at the website and email
              address it provided. For example: is the website online, and does the email domain match the website?
            </p>
            <p className="mt-4 text-base text-slate-700 leading-relaxed">
              A company page can list these facts under Registry details. They describe the website and the email
              address on the day we looked. They do not prove who the company is.
            </p>
          </div>

          {/* The disclaimer - deliberately prominent */}
          <div className="rounded-2xl border border-slate-300 bg-white p-6 sm:p-8">
            <div className="flex items-center gap-2.5">
              <svg className="w-5 h-5 shrink-0 text-slate-500" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" aria-hidden="true">
                <circle cx="8" cy="8" r="6.25" />
                <path d="M8 7.25v4M8 4.9v.1" />
              </svg>
              <h2 className="text-lg font-semibold text-slate-900">What registration does not mean</h2>
            </div>
            <p className="mt-4 text-sm text-slate-700 leading-relaxed">{REGISTRATION_DISCLAIMER}</p>
            <ul className="mt-4 space-y-2 text-sm text-slate-700">
              {NOT_MEANT.map((t) => (
                <li key={t} className="flex items-start gap-2.5">
                  <span aria-hidden="true" className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
                  {t}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="py-16 sm:py-20">
        <div className="mx-auto max-w-6xl px-5 sm:px-6">
          <div className="max-w-prose">
            <h2 className={H2}>Reporting a problem</h2>
            <p className="mt-4 text-base text-slate-700 leading-relaxed">
              If you believe a manufacturer profile is inaccurate or misrepresents a company,
              contact us at{" "}
              <a href={`mailto:${COMPANY.supportEmail}`} className={LINK}>
                {COMPANY.supportEmail}
              </a>
              . We review reports and can suspend a profile from the public registry.
            </p>
            <p className="mt-4 text-sm text-slate-500">
              Full rules:{" "}
              <Link href="/legal" className={LINK}>Legal &amp; Trust Center</Link>.
            </p>
          </div>

          <div className="mt-10 flex flex-col sm:flex-row gap-3">
            <ButtonLink href="/register" size="lg">Register your company</ButtonLink>
            <ButtonLink href="/pricing" variant="secondary" size="lg">View plans</ButtonLink>
          </div>

          <p className="text-xs text-slate-500 mt-12 pt-6 border-t border-slate-200 leading-relaxed">
            The Identification ID registry is operated by {COMPANY.legalName}
          </p>
        </div>
      </section>
    </>
  );
}
