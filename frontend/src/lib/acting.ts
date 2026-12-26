/**
 * "Editing as" a prepared company (admins only). Kept per browser tab, and sent
 * as X-Prepared-Company so the normal manufacturer pages edit that company.
 * The server allows it only for admins and only until the company is claimed.
 */
const KEY = "prepared_company";

export interface ActingCompany {
  id: string;
  name: string;
}

export function getActing(): ActingCompany | null {
  if (typeof window === "undefined") return null;
  const raw = sessionStorage.getItem(KEY);
  return raw ? (JSON.parse(raw) as ActingCompany) : null;
}

export function startActing(company: ActingCompany): void {
  sessionStorage.setItem(KEY, JSON.stringify(company));
}

export function stopActing(): void {
  sessionStorage.removeItem(KEY);
}
