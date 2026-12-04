/* eslint-disable @next/next/no-img-element */
/**
 * Illustrations of how Identification ID is used. Images are illustrations,
 * not real registry data, and are labelled as such.
 */
const ITEMS = [
  {
    src: "/images/home/registration.jpg",
    alt: "A manufacturer holding a tablet with a company profile and Manufacturer ID",
    title: "Register your company",
    text: "Get a permanent Manufacturer ID and a public company page that buyers, distributors and partners can find.",
    tint: "from-blue-50 to-white border-blue-100",
    pos: "object-[50%_68%]",
  },
  {
    src: "/images/home/product-passport.jpg",
    alt: "A product box with an Identification ID label and a phone showing the product page",
    title: "Scan the box, open the official page",
    text: "Buyers scan the QR code on the packaging and see the product page published by the registered manufacturer.",
    tint: "from-emerald-50 to-white border-emerald-100",
    pos: "object-center",
  },
  {
    src: "/images/home/one-id-all-languages.jpg",
    alt: "Paper manuals in a bin next to a product box with a QR code and a phone showing the product page in several languages",
    title: "One Product ID, every language",
    text: "Specifications, manuals and safety information on one official page, one QR scan away, in the buyer's language.",
    tint: "from-violet-50 to-white border-violet-100",
    pos: "object-center",
  },
  {
    src: "/images/home/marketplace-ready.jpg",
    alt: "A product box with an Identification ID label and a phone showing the product page",
    title: "Marketplace-ready product data",
    text: "One official page with your product data, ready to reuse when you list the product on marketplaces and in catalogs.",
    tint: "from-amber-50 to-white border-amber-100",
    pos: "object-center",
  },
];

export function Illustrations() {
  return (
    <section className="py-16 sm:py-20" aria-labelledby="illustrations-title">
      <div className="mx-auto max-w-6xl px-5 sm:px-6">
        <h2 id="illustrations-title" className="text-3xl sm:text-4xl font-semibold tracking-tight text-slate-900 text-balance">
          See it in practice. <span className="text-slate-400">For manufacturers and their buyers.</span>
        </h2>
        <div className="mt-10 grid grid-cols-1 md:grid-cols-2 gap-5">
          {ITEMS.map((it) => (
            <figure
              key={it.src}
              className={`flex flex-col rounded-2xl border bg-linear-to-b ${it.tint} overflow-hidden shadow-[0_20px_50px_-30px_rgba(79,70,229,0.35)]`}
            >
              <div className="relative overflow-hidden aspect-[16/10]">
                <img src={it.src} alt={it.alt} loading="lazy" className={`absolute inset-0 w-full h-full object-cover ${it.pos}`} />
                <span className="absolute top-3 left-3 rounded-md bg-white/90 backdrop-blur px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-slate-600 ring-1 ring-slate-200">
                  Illustration
                </span>
              </div>
              <figcaption className="p-5 sm:p-6">
                <p className="text-lg font-semibold text-slate-900">{it.title}</p>
                <p className="mt-1.5 text-sm sm:text-base text-slate-600 leading-relaxed">{it.text}</p>
              </figcaption>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}
