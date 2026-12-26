"use client";

import { useRef, useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { ManufacturerProfileView } from "@/components/ManufacturerProfileView";
import ProductPageClient, { type ProductData } from "@/components/ProductPageClient";
import type { ManufacturerProfile } from "@/types";

export interface PreparedPages {
  company: ManufacturerProfile;
  products: ProductData[];
}

const COMPANY = "company";

/** The real public company and product pages of a prepared company, before it is claimed. */
export function PreparedPreview({ pages }: { pages: PreparedPages }) {
  const [open, setOpen] = useState(COMPANY);
  const top = useRef<HTMLDivElement>(null);
  const product = pages.products.find((p) => p.identification_id === open);

  function show(id: string) {
    setOpen(id);
    top.current?.scrollIntoView({ block: "start" });
  }

  const tabs = [
    { id: COMPANY, label: "Company page" },
    ...pages.products.map((p) => ({ id: p.identification_id, label: p.name })),
  ];

  return (
    <div ref={top} className="scroll-mt-20">
      {tabs.length > 1 && (
        <div className="flex flex-wrap gap-1 p-1 mb-4 w-fit max-w-full rounded-lg bg-slate-100 border border-slate-200" role="group" aria-label="Pages to preview">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => show(t.id)}
              aria-pressed={open === t.id}
              className={`h-8 px-3 rounded-md text-sm max-w-[16rem] truncate transition-colors ${
                open === t.id ? "bg-white text-slate-900 font-medium shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      )}
      <div className="rounded-2xl border border-slate-200 bg-white overflow-clip">
        <div className="flex items-center px-4 h-11 border-b border-amber-200 bg-amber-50">
          <Badge tone="pending" dot>Preview - not public yet</Badge>
        </div>
        {product ? (
          <ProductPageClient
            key={product.identification_id}
            id={product.identification_id}
            initialData={product}
            unclaimed
          />
        ) : (
          <div className="p-5 sm:p-8">
            <ManufacturerProfileView data={pages.company} preview unclaimed onOpenProduct={show} />
          </div>
        )}
      </div>
    </div>
  );
}
