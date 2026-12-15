import { ButtonLink, ArrowRight } from "@/components/ui/Button";
import { PageHeader } from "@/components/marketing/PageHeader";
import { TutorialVideo } from "@/components/marketing/TutorialVideo";

/** YouTube video ID of the tutorial (the part after "v=" in the YouTube link). Empty = placeholder. */
const YOUTUBE_ID = "9fmw5i45OJE";

const TITLE = "How to register your company and create a Product ID";

const CHAPTERS = [
  { at: 0, title: "Intro" },
  { at: 23, title: "Sign up" },
  { at: 50, title: "Company or brand profile" },
  { at: 125, title: "Add a product" },
  { at: 182, title: "Upload product photos" },
  { at: 199, title: "Upload the manual and safety documents" },
  { at: 221, title: "Description in other languages" },
  { at: 244, title: "Publish and see the result" },
  { at: 281, title: "Recap" },
];

const STEPS = [
  "Create your account with your work email.",
  "Fill in your company profile and get your Manufacturer ID.",
  "Add your product and get a Product ID and QR code.",
  "Add photos, manuals and languages, then publish.",
];

export const metadata = {
  title: "Video tutorial - Identification ID",
  description: `${TITLE}. A 9-minute step-by-step video for manufacturers and brands.`,
};

export default function TutorialPage() {
  return (
    <>
      <PageHeader
        crumbs={[{ label: "Free registration", href: "/founding-manufacturers" }, { label: "Video tutorial" }]}
        eyebrow="Video tutorial"
        title={TITLE}
        description="A short, step-by-step video for manufacturers and brands: create your account, fill in your company profile, add a product, upload photos and manuals, and publish your product page. About 5 minutes."
      />

      <section className="py-12 sm:py-16">
        <div className="mx-auto max-w-6xl px-5 sm:px-6">
          <TutorialVideo youtubeId={YOUTUBE_ID} title={TITLE} chapters={CHAPTERS} />

          <div className="mt-12 grid gap-10 lg:grid-cols-[minmax(0,1fr)_300px] lg:items-start">
            <div>
              <h2 className="text-2xl font-semibold tracking-tight text-slate-900">The steps in short</h2>
              <ol className="mt-5 space-y-3">
                {STEPS.map((s, i) => (
                  <li key={s} className="flex items-baseline gap-3 text-base text-slate-700">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-blue-600 text-xs font-semibold text-white">
                      {i + 1}
                    </span>
                    {s}
                  </li>
                ))}
              </ol>
              <p className="mt-6 text-sm text-slate-500">
                Print the QR code or the Product ID on the box or on the product. A buyer who scans it or types the ID sees your product page.
              </p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-6">
              <p className="text-base font-semibold text-slate-900">Registration is free until July 1, 2027.</p>
              <p className="mt-2 text-sm text-slate-600">No card needed.</p>
              <ButtonLink href="/register" className="mt-5 w-full justify-center">
                Register free <ArrowRight />
              </ButtonLink>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
