/**
 * Public registry browsing (company lists, "recently added", category browse) is
 * shown only once the registry has enough manufacturers to look established.
 * Search by name/ID and every company/product page keep working regardless.
 */
export const REGISTRY_BROWSE_MIN_COMPANIES = 20;

export function registryBrowseEnabled(companyCount: number): boolean {
  return companyCount >= REGISTRY_BROWSE_MIN_COMPANIES;
}
