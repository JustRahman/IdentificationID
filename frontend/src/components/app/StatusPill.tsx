import { Badge } from "@/components/ui";

/**
 * Product / company status pill. Green = published/active/paid, amber = pending, red = rejected.
 * The internal company status "verified" only means registered, so it reads "Registered" in grey.
 */
export function StatusPill({ status, className }: { status: string; className?: string }) {
  const s = (status || "").toLowerCase();
  const tone =
    s === "published" || s === "active" || s === "paid" || s === "succeeded"
      ? "verified"
      : s === "pending" || s === "pending_review" || s === "open"
        ? "pending"
        : s === "rejected" || s === "failed"
          ? "error"
          : "neutral";
  const label = s === "verified" ? "registered" : s.replace(/_/g, " ");
  return (
    <Badge tone={tone} dot size="xs" className={className ? `capitalize ${className}` : "capitalize"}>
      {label.charAt(0).toUpperCase() + label.slice(1)}
    </Badge>
  );
}
