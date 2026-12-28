import { COMPANY, FACEBOOK_URL } from "@/lib/constants";
import { PageHeader } from "@/components/marketing/PageHeader";
import { YOUTUBE_CHANNEL_URL } from "@/components/video/videos";

export const metadata = {
  title: "Contact - Identification ID",
  description: "How to contact Identification ID, and where to follow us.",
};

const LINK = "text-accent hover:underline underline-offset-4";

export default function ContactPage() {
  return (
    <>
      <PageHeader
        eyebrow="Contact"
        title="Contact us"
        description="Questions about the registry, your company page or a product? Send us an email."
      />
      <section className="py-16 sm:py-20">
        <div className="mx-auto max-w-6xl px-5 sm:px-6 space-y-4 text-base text-slate-700">
          <p>
            Email:{" "}
            <a href={`mailto:${COMPANY.supportEmail}`} className={LINK}>{COMPANY.supportEmail}</a>
          </p>
          <p>
            Follow us:{" "}
            <a href={FACEBOOK_URL} target="_blank" rel="noopener noreferrer" className={LINK}>Facebook</a>
            {" - "}
            <a href={YOUTUBE_CHANNEL_URL} target="_blank" rel="noopener noreferrer" className={LINK}>YouTube</a>
          </p>
        </div>
      </section>
    </>
  );
}
