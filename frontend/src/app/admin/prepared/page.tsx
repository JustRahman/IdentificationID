"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/services/api";
import { startActing } from "@/lib/acting";
import { Badge, Button, ButtonLink, EmptyState, type BadgeTone } from "@/components/ui";
import { AppIcon, Field, FormError, PageHeader, inputClass } from "@/components/app";
import { countryName, fullDate, prettyUrl } from "@/components/registry/format";

type Status = "prepared" | "link_sent" | "opened" | "claimed";

interface PreparedCompany {
  id: string;
  display_name: string;
  country_code: string;
  website: string | null;
  contact_email: string;
  manufacturer_id: string | null;
  status: Status;
  products: number;
  published_products: number;
  prepared_at: string;
  link_created_at: string | null;
  link_expires_at: string | null;
  opened_at: string | null;
  claimed_at: string | null;
}

const STATUS: Record<Status, { label: string; tone: BadgeTone }> = {
  prepared: { label: "Prepared", tone: "neutral" },
  link_sent: { label: "Link sent", tone: "info" },
  opened: { label: "Opened", tone: "pending" },
  claimed: { label: "Claimed", tone: "verified" },
};

const errorText = (err: unknown, fallback: string) =>
  (err as { error?: { message?: string } })?.error?.message || fallback;

/** Companies we build for manufacturers. They claim them with a private link. */
export default function PreparedPagesPage() {
  const router = useRouter();
  const [rows, setRows] = useState<PreparedCompany[]>([]);
  const [loading, setLoading] = useState(true);
  const [adding, setAdding] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ company_name: "", country_code: "", website: "", contact_email: "" });
  // The full link exists only in this browser: the server stores just its hash.
  const [link, setLink] = useState<{ companyId: string; url: string } | null>(null);
  const [copied, setCopied] = useState(false);

  async function load() {
    try {
      const res = await api.get<{ data: PreparedCompany[] }>("/admin/prepared");
      setRows(res.data);
    } catch (err) {
      setError(errorText(err, "Could not load the list."));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function prepare(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post("/admin/prepared", { ...form, website: form.website.trim() || null });
      setForm({ company_name: "", country_code: "", website: "", contact_email: "" });
      setAdding(false);
      await load();
    } catch (err) {
      setError(errorText(err, "Could not prepare the company. Please check the fields."));
    } finally {
      setBusy(false);
    }
  }

  async function createLink(c: PreparedCompany) {
    if (c.link_created_at && !window.confirm(`Create a new link for ${c.display_name}? The old link will stop working.`)) return;
    setBusy(true);
    setError("");
    try {
      const res = await api.post<{ data: { url: string } }>(`/admin/prepared/${c.id}/claim-link`);
      setLink({ companyId: c.id, url: res.data.url });
      setCopied(false);
      await load();
    } catch (err) {
      setError(errorText(err, "Could not create the link."));
    } finally {
      setBusy(false);
    }
  }

  function edit(c: PreparedCompany) {
    startActing({ id: c.id, name: c.display_name });
    router.push("/dashboard");
  }

  const set = (key: keyof typeof form) => (e: { target: { value: string } }) =>
    setForm({ ...form, [key]: key === "country_code" ? e.target.value.toUpperCase().slice(0, 2) : e.target.value });

  return (
    <div>
      <PageHeader
        title="Prepared pages"
        description="Build a manufacturer's company and product pages for them, then send a private link. They preview the pages and create their own login. Nothing is public until they do."
        actions={!adding && <Button onClick={() => setAdding(true)}><AppIcon name="plus" /> Prepare a company</Button>}
      />

      <FormError className="mb-5">{error}</FormError>

      {adding && (
        <form onSubmit={prepare} className="bg-white border border-slate-200 rounded-2xl p-6 mb-6">
          <h2 className="text-[15px] font-semibold text-slate-900 mb-4">Prepare a company</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="Company name" htmlFor="p-name" required>
              <input id="p-name" required minLength={2} maxLength={255} value={form.company_name} onChange={set("company_name")} className={inputClass} />
            </Field>
            <Field label="Country code" htmlFor="p-country" required help={form.country_code.length === 2 ? countryName(form.country_code) : "Two letters, for example TR or CN."}>
              <input id="p-country" required minLength={2} maxLength={2} pattern="[A-Za-z]{2}" placeholder="US" value={form.country_code} onChange={set("country_code")} className={inputClass} />
            </Field>
            <Field label="Website" htmlFor="p-website">
              <input id="p-website" maxLength={500} placeholder="https://" value={form.website} onChange={set("website")} className={inputClass} />
            </Field>
            <Field label="Contact email" htmlFor="p-email" required help="The address you will send the link to.">
              <input id="p-email" type="email" required value={form.contact_email} onChange={set("contact_email")} className={inputClass} />
            </Field>
          </div>
          <div className="flex gap-2 mt-5">
            <Button type="submit" disabled={busy}>{busy ? "Saving..." : "Prepare company"}</Button>
            <Button variant="secondary" onClick={() => setAdding(false)}>Cancel</Button>
          </div>
        </form>
      )}

      {loading ? (
        <p className="text-sm text-slate-500">Loading...</p>
      ) : rows.length === 0 ? (
        <EmptyState icon="building" title="No prepared companies yet" description="Prepare a company, fill in its pages, then create a claim link." />
      ) : (
        <div className="bg-white border border-slate-200 rounded-2xl divide-y divide-slate-100 overflow-hidden">
          {rows.map((c) => {
            const expired = !c.claimed_at && !!c.link_expires_at && new Date(c.link_expires_at) < new Date();
            return (
              <div key={c.id} className="px-5 py-4">
                <div className="flex items-start justify-between gap-4 flex-wrap">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <p className="text-sm font-semibold text-slate-900" data-no-i18n>{c.display_name}</p>
                      <Badge tone={STATUS[c.status].tone} dot size="xs">{STATUS[c.status].label}</Badge>
                      {expired && <Badge tone="error" size="xs">Link expired</Badge>}
                    </div>
                    <p className="text-xs text-slate-500 mt-1" data-no-i18n>
                      {[countryName(c.country_code), c.website && prettyUrl(c.website), c.contact_email].filter(Boolean).join(" - ")}
                    </p>
                    <p className="text-xs text-slate-500 mt-1">
                      {[
                        `${c.published_products} of ${c.products} product${c.products === 1 ? "" : "s"} published`,
                        `Prepared ${fullDate(c.prepared_at)}`,
                        c.opened_at && `Opened ${fullDate(c.opened_at)}`,
                        c.claimed_at
                          ? `Claimed ${fullDate(c.claimed_at)}`
                          : c.link_expires_at && !expired && `Link valid until ${fullDate(c.link_expires_at)}`,
                      ].filter(Boolean).join(" - ")}
                    </p>
                  </div>
                  {c.claimed_at ? (
                    c.manufacturer_id && <ButtonLink href={`/manufacturer/${c.manufacturer_id}`} size="sm" variant="secondary">View public page</ButtonLink>
                  ) : (
                    <div className="flex gap-2 flex-wrap">
                      <Button size="sm" variant="secondary" onClick={() => edit(c)}>Edit pages</Button>
                      <ButtonLink href={`/admin/prepared/${c.id}`} size="sm" variant="secondary">Preview</ButtonLink>
                      <Button size="sm" variant={c.link_created_at ? "secondary" : "primary"} disabled={busy} onClick={() => createLink(c)}>
                        {c.link_created_at ? "New claim link" : "Create claim link"}
                      </Button>
                    </div>
                  )}
                </div>
                {link?.companyId === c.id && !c.claimed_at && (
                  <div className="mt-4 rounded-xl border border-blue-200 bg-blue-50/60 p-4">
                    <p className="text-sm font-medium text-slate-900">Copy this link and send it from your mailbox</p>
                    <div className="mt-2 flex items-center gap-2">
                      <input readOnly value={link.url} aria-label="Claim link" onFocus={(e) => e.target.select()} className={`${inputClass} font-mono`} />
                      <Button onClick={() => navigator.clipboard.writeText(link.url).then(() => setCopied(true), () => {})}>
                        {copied ? "Copied" : "Copy link"}
                      </Button>
                    </div>
                    <p className="mt-2 text-xs text-slate-500">
                      It works once and for 30 days. It is shown only now: if you lose it, create a new one.
                      {c.published_products === 0 && " No product is published yet, so the link shows only the company page."}
                    </p>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
