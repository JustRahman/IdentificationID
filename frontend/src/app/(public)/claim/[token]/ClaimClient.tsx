"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/services/api";
import { useAuth, type AuthTokens } from "@/lib/auth";
import { AgreementCheckbox, agreementPayload } from "@/components/AgreementCheckbox";
import { PreparedPreview, type PreparedPages } from "@/components/PreparedPreview";
import { Button, ButtonLink } from "@/components/ui/Button";
import { Field, FormError, inputClass } from "@/components/app";

const CONTACT = "hello@identificationid.com";

interface Claim extends PreparedPages {
  email: string;
  agreement_company_name: string;
  free_until: string | null;
}

const errorText = (err: unknown) => (err as { error?: { message?: string } })?.error?.message;

export default function ClaimClient({ token }: { token: string }) {
  const router = useRouter();
  const { applyTokens } = useAuth();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [linkError, setLinkError] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [personName, setPersonName] = useState("");
  const [agreed, setAgreed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const path = `/claim/${encodeURIComponent(token)}`;

  useEffect(() => {
    api
      .get<{ data: Claim }>(path)
      .then((res) => {
        setClaim(res.data);
        setEmail(res.data.email);
      })
      .catch((err) => setLinkError(errorText(err) || `We could not open this page. Please try again, or write to ${CONTACT}.`));
  }, [path]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const tokens = await api.post<AuthTokens>(path, {
        email: email.trim(),
        password,
        agreement: agreementPayload(personName),
      });
      await applyTokens(tokens);
      router.push("/dashboard");
    } catch (err) {
      setError(errorText(err) || "Could not create your login. Please check the fields and try again.");
      setSaving(false);
    }
  }

  if (linkError) {
    return (
      <div className="mx-auto max-w-lg px-5 sm:px-6 py-20 text-center">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">This link can&apos;t be opened</h1>
        <p role="alert" className="mt-3 text-[15px] text-slate-600 leading-relaxed">{linkError}</p>
        <div className="mt-6 flex justify-center gap-2 flex-wrap">
          <ButtonLink href={`mailto:${CONTACT}`}>Email us</ButtonLink>
          <ButtonLink href="/login" variant="secondary">Log in</ButtonLink>
        </div>
      </div>
    );
  }

  if (!claim) {
    return (
      <div className="mx-auto max-w-6xl px-5 sm:px-6 py-16">
        <p className="text-sm text-slate-500">Loading...</p>
      </div>
    );
  }

  const freeUntil =
    claim.free_until &&
    new Date(`${claim.free_until}T00:00:00`).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });

  return (
    <div className="bg-surface">
      <div className="mx-auto max-w-6xl px-5 sm:px-6 py-8 sm:py-10">
        <div className="rounded-2xl border border-blue-200 bg-blue-50 p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center gap-4 mb-8">
          <div className="flex-1 min-w-0">
            <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-slate-900">Your Identification ID page is ready.</h1>
            <p className="mt-1.5 text-[15px] text-slate-700 leading-relaxed">
              Take a look, then create your login to take ownership.
              {freeUntil && ` It's free until ${freeUntil}, with no card required.`}
            </p>
          </div>
          <a href="#claim" className="inline-flex items-center justify-center h-10 px-4 rounded-lg text-sm font-medium bg-accent text-white shadow-sm hover:bg-accent-hover shrink-0">
            Create your login
          </a>
        </div>

        <PreparedPreview pages={claim} />

        <section id="claim" className="scroll-mt-20 mt-10 mx-auto max-w-2xl rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-[0_1px_2px_rgba(15,23,42,0.04),0_12px_32px_-12px_rgba(15,23,42,0.18)]">
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">Create your login</h2>
          <p className="mt-1.5 mb-6 text-sm text-slate-500 leading-relaxed">
            The pages become public and are yours to edit. You can change anything later.
          </p>
          <form onSubmit={submit} className="space-y-5">
            <Field label="Email" htmlFor="claim-email">
              <input id="claim-email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={inputClass} />
            </Field>
            <Field label="Password" htmlFor="claim-password" help="At least 10 characters">
              <input id="claim-password" type="password" required minLength={10} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} className={inputClass} />
            </Field>
            <AgreementCheckbox
              checked={agreed}
              onChange={setAgreed}
              companyName={claim.agreement_company_name}
              personName={personName}
              onPersonNameChange={setPersonName}
            />
            <FormError>{error}</FormError>
            <Button type="submit" size="lg" className="w-full" disabled={saving || !agreed || personName.trim().length < 2}>
              {saving ? "Creating your login..." : "Create login and publish my page"}
            </Button>
            <p className="text-xs text-slate-500 text-center">
              Questions? Write to{" "}
              <a href={`mailto:${CONTACT}`} className="text-accent hover:underline">{CONTACT}</a>.
            </p>
          </form>
        </section>
      </div>
    </div>
  );
}
