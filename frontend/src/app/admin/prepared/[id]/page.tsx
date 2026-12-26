"use client";

import { use, useEffect, useState } from "react";
import { api } from "@/services/api";
import { FormError, PageHeader } from "@/components/app";
import { PreparedPreview, type PreparedPages } from "@/components/PreparedPreview";

/** What the manufacturer will see on their claim link. */
export default function PreparedPreviewPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [pages, setPages] = useState<PreparedPages | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<{ data: PreparedPages }>(`/admin/prepared/${id}/preview`)
      .then((res) => setPages(res.data))
      .catch(() => setError("Could not load the preview."));
  }, [id]);

  return (
    <div>
      <PageHeader
        back={{ href: "/admin/prepared", label: "Prepared pages" }}
        title={pages?.company.display_name ?? "Preview"}
        description="This is what the manufacturer sees on the claim link. Only published products are shown."
      />
      <FormError>{error}</FormError>
      {pages ? <PreparedPreview pages={pages} /> : !error && <p className="text-sm text-slate-500">Loading...</p>}
    </div>
  );
}
