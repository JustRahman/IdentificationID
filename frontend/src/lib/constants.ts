// ── Product categories (single source of truth) ──
export const CATEGORIES = [
  { value: "electronics", label: "Electronics" },
  { value: "home_appliances", label: "Home Appliances" },
  { value: "kitchen_appliances", label: "Kitchen Appliances" },
  { value: "power_tools", label: "Power Tools" },
  { value: "furniture", label: "Furniture" },
  { value: "clothing", label: "Clothing" },
  { value: "toys", label: "Toys" },
  { value: "sports", label: "Sports" },
  { value: "automotive", label: "Automotive" },
  { value: "medical", label: "Medical" },
  { value: "pharmaceuticals", label: "Pharmaceuticals" },
  { value: "food_beverage", label: "Food & Beverage" },
  { value: "baby_children", label: "Baby & Children's Products" },
  { value: "other", label: "Other" },
] as const;

// Regulated categories are published only after an admin review
// (mirrors backend/app/services/regulated.py).
export const REGULATED_CATEGORIES = new Set([
  "medical", "pharmaceuticals", "food_beverage", "toys", "baby_children", "automotive",
]);
export const REGULATED_NOTICE =
  "Additional review may be required for regulated product categories.";

// ── Legal wording (shown verbatim; keep in sync with the Manufacturer Agreement) ──
// Terms of Service and Manufacturer Agreement shown at checkout. Must match
// backend/app/services/agreement.py; the build fails if a hash doesn't match
// the published file (see src/lib/legal.ts).
export const AGREEMENT_VERSION = "1.1";
export const AGREEMENT_HASH = "b4838d41cb56f09d7ca7528d1121ab5d874062e93f15f9b3b9a7a5e804921cac";
export const PRIVACY_VERSION = "1.1";
export const PRIVACY_HASH = "d421fa07d336025ff982109ee860f93db0d5dee20470671d65dda7e098b748d4";
export const CHECKBOX_TEXT_VERSION = "2026-10-05";
export const PRODUCT_DISCLAIMER =
  "Product information is provided and maintained by the manufacturer. Identification ID provides product identity and registry infrastructure and does not manufacture, sell, certify or warrant this product.";
export const REGISTRATION_DISCLAIMER =
  "Registered Manufacturer means that the company registered with Identification ID and publishes its own information here. It is not government certification, product safety approval, or a guarantee of product authenticity or quality.";

export const CATEGORY_LABELS: Record<string, string> = Object.fromEntries(
  CATEGORIES.map((c) => [c.value, c.label])
);

export const ID_FORMAT_EXAMPLE = "IID-4F9A-2K7Q";

// ── Supported description languages (single source of truth) ──
export const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "zh", label: "Chinese" },
  { code: "ru", label: "Russian" },
  { code: "de", label: "German" },
  { code: "fr", label: "French" },
  { code: "es", label: "Spanish" },
  { code: "ar", label: "Arabic" },
  { code: "ko", label: "Korean" },
  { code: "ja", label: "Japanese" },
] as const;

// ── Pricing plans (single source of truth) ──
// `priceCents` is canonical; surfaces render `$${priceCents / 100}` so prices
// can never drift between the homepage, pricing page, and billing page.
export type PlanKey = "standard" | "popular" | "best_value" | "enterprise";

export interface PlanLabels {
  name: string;
  period: string;
  desc: string;
  features: string[];
}

export interface PlanTier {
  key: PlanKey;
  priceCents: number;
  productLimit: number; // -1 = unlimited
  perProduct: boolean; // price is per product per month
  popular: boolean; // carries the "POPULAR" badge
  premium: boolean; // carries the premium/dark "BEST VALUE" treatment
  en: PlanLabels;
  ru: PlanLabels;
}

export const PLANS: PlanTier[] = [
  {
    key: "standard",
    priceCents: 300,
    productLimit: -1,
    perProduct: true,
    popular: false,
    premium: false,
    en: {
      name: "Standard",
      period: "per product / mo · billed annually",
      desc: "Pay only per product",
      features: ["Pay per product", "Unique ID", "QR code", "Product page", "Requires Registry Membership"],
    },
    ru: {
      name: "Standard",
      period: "за товар / мес · годовая подписка",
      desc: "Оплата за товар",
      features: ["Оплата за товар", "Уникальный ID", "QR-код", "Карточка товара", "Требуется членство в реестре"],
    },
  },
  {
    key: "popular",
    priceCents: 2900,
    productLimit: 100,
    perProduct: false,
    popular: true,
    premium: false,
    en: {
      name: "Popular",
      period: "/ mo · billed annually",
      desc: "For growing businesses",
      features: ["Up to 100 products", "Registry Membership included", "Document uploads", "Multi-language", "Priority support"],
    },
    ru: {
      name: "Popular",
      period: "/ мес · годовая подписка",
      desc: "Для растущего бизнеса",
      features: ["До 100 товаров", "Членство в реестре включено", "Загрузка документов", "Мультиязычность", "Приоритетная поддержка"],
    },
  },
  {
    key: "best_value",
    priceCents: 9900,
    productLimit: 500,
    perProduct: false,
    popular: false,
    premium: true,
    en: {
      name: "Best Value",
      period: "/ mo · billed annually",
      desc: "For large manufacturers",
      features: ["Up to 500 products", "Registry Membership included", "All Popular features", "API access"],
    },
    ru: {
      name: "Best Value",
      period: "/ мес · годовая подписка",
      desc: "Для крупных производителей",
      features: ["До 500 товаров", "Членство в реестре включено", "Все функции Popular", "API-доступ"],
    },
  },
  {
    key: "enterprise",
    priceCents: 29900,
    productLimit: -1,
    perProduct: false,
    popular: false,
    premium: false,
    en: {
      name: "Enterprise",
      period: "/ mo · billed annually",
      desc: "Individual / Custom",
      features: ["Unlimited products", "Registry Membership included", "API access", "Dedicated support"],
    },
    ru: {
      name: "Enterprise",
      period: "/ мес · годовая подписка",
      desc: "Индивидуально / под заказ",
      features: ["Неограниченно товаров", "Членство в реестре включено", "API-доступ", "Выделенная поддержка"],
    },
  },
];

// ── Manufacturer Registry Membership (required) ──
// Every manufacturer needs it. Popular, Best Value and Enterprise include it;
// Standard is billed on top of it. Activates the Manufacturer ID and profile.
export const REGISTRY_MEMBERSHIP = {
  key: "manufacturer_registry",
  priceCents: 500,
  annualPriceCents: 4900,
  en: {
    name: "Manufacturer Registry Membership",
    period: "/ mo",
    annualNote: "or $49 / year - save $11",
    desc: "Includes your permanent Manufacturer ID, public profile, manufacturer QR code, API visibility, basic analytics, and your first 3 Product IDs at no additional cost.",
    features: [
      "Permanent Manufacturer ID (MID-XXXX-XXXX)",
      "Public manufacturer profile",
      "Manufacturer QR code",
      "API visibility",
      "Basic analytics",
      "First 3 Product IDs at no additional cost",
    ],
  },
  ru: {
    name: "Членство в реестре производителей",
    period: "/ мес",
    annualNote: "или $49 / год - экономия $11",
    desc: "Включает постоянный Manufacturer ID, публичный профиль, QR-код производителя, видимость через API, базовую аналитику и первые 3 Product ID без доплаты.",
    features: [
      "Постоянный Manufacturer ID (MID-XXXX-XXXX)",
      "Публичный профиль производителя",
      "QR-код производителя",
      "Видимость через API",
      "Базовая аналитика",
      "Первые 3 Product ID без доплаты",
    ],
  },
};

/** Format a plan's price for display, e.g. "$29". */
export function formatPlanPrice(plan: PlanTier): string {
  return `$${plan.priceCents / 100}`;
}

// ── Company / legal entity (product brand stays "Identification ID") ──
export const COMPANY = {
  legalName: "Global Product Identification Inc.",
  product: "Identification ID",
  jurisdiction: "Canada",
  entityType: "Canadian Federal Corporation",
  supportEmail: "support@identificationid.com",
};

export const FACEBOOK_URL = "https://www.facebook.com/IdentificationIDGlobal";

/** Current year, used in copyright lines. */
export function copyrightLine(): string {
  return `© ${new Date().getFullYear()} ${COMPANY.legalName} All rights reserved.`;
}
