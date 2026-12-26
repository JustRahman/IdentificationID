import type { Metadata } from "next";
import ClaimClient from "./ClaimClient";

// The address holds a private link: keep it out of search engines and referrers.
export const metadata: Metadata = {
  title: "Your page is ready | Identification ID",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

export default async function ClaimPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  return <ClaimClient token={token} />;
}
