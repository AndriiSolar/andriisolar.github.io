/**
 * Strikte TypeScript-Domänentypen für das ZVG Portal Multi-User-SaaS (ohne `any`).
 */

export type LanguageCode = "uk" | "de";
export type UserTier = "guest" | "trial_pro" | "pro" | "investor_plus";
export type UserRole = "user" | "global_admin";
export type SubscriptionStatus = "none" | "trialing" | "active" | "canceled" | "past_due";
export type ForeclosureStatus = "scheduled" | "cancelled" | "rescheduled";
export type AttachmentCategory = "bekanntmachung" | "gutachten" | "expose" | "fotos" | "sonstiges";
export type SortOption = "termin_asc" | "termin_desc" | "price_asc" | "price_desc";
export type ActiveSection = "dashboard" | "foreclosures" | "favorites" | "pricing" | "admin" | "legal";
export type LegalTopic = "impressum" | "privacy" | "terms" | "cancellation";

export interface ZvgAttachment {
  file_id: string;
  label: string;
  category: AttachmentCategory;
  size_hint: string | null;
}

export interface ForeclosureParsedDetails {
  grundbuch: string | null;
  flaeche_text: string | null;
  versteigerungsort: string | null;
  beschreibung_lang: string | null;
  termin_hinweis: string | null;
}

export interface AiGutachtenSummary {
  wohn_nutzflaeche_qm: number | null;
  grundstuecksflaeche_qm: number | null;
  baujahr: number | null;
  zustand_kurz: string | null;
  risiken_abteilung_ii: string[];
  zusammenfassung: string;
  disclaimer: string;
  analyzed_at: string;
}

export interface ForeclosureRecord {
  id: string;
  zvg_id: string;
  land_abk: string;
  bundesland: string;
  bundesland_code: string;
  aktenzeichen: string;
  gericht: string;
  status: ForeclosureStatus;
  termin_datum: string;
  termin_zeit: string | null;
  termin_iso: string | null;
  adresse: string | null;
  plz: string | null;
  ort: string | null;
  objekt_typ: string;
  objekt_typ_id: string;
  klassifizierung: string;
  verkehrswert: string | null;
  verkehrswert_cents: number | null;
  beschreibung: string | null;
  portal_updated_at: string | null;
  attachments: ZvgAttachment[];
  details: ForeclosureParsedDetails;
  ai_analysis: AiGutachtenSummary | null;
  created_at: string;
  updated_at: string;
  is_masked?: false;
}

export interface ForeclosurePublicTeaser {
  id: string;
  bundesland: string;
  bundesland_code: string;
  ort: string | null;
  plz_region: string | null;
  aktenzeichen_masked: string;
  termin_month: string;
  status: ForeclosureStatus;
  objekt_typ: string;
  objekt_typ_id: string;
  klassifizierung: string;
  verkehrswert: string | null;
  verkehrswert_cents: number | null;
  attachment_count: number;
  has_gutachten: boolean;
  is_masked: true;
}

export type ForeclosureListItem = ForeclosureRecord | ForeclosurePublicTeaser;

export function isMaskedTeaser(item: ForeclosureListItem): item is ForeclosurePublicTeaser {
  return item.is_masked === true;
}

export interface PaginatedForeclosuresResponse {
  items: ForeclosureListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  viewer_tier: UserTier;
  viewer_role: UserRole;
}

export interface UserProfileRecord {
  uid: string;
  email: string | null;
  display_name: string | null;
  phone_number: string | null;
  phone_verified: boolean;
  telegram_chat_id: string | null;
  role: UserRole;
  tier: UserTier;
  subscription_status: SubscriptionStatus;
  trial_used: boolean;
  trial_ends_at: string | null;
  billing_mode: "stripe_live" | "sandbox_simulation";
  language: LanguageCode;
  created_at: string;
  updated_at: string;
}

export interface TelegramVerificationInitResponse {
  token: string;
  bot_username: string;
  deep_link_url: string;
  sandbox_available: boolean;
}

export interface CheckoutSessionResponse {
  mode: "stripe_redirect" | "sandbox_activated";
  checkout_url: string | null;
  profile: UserProfileRecord;
  trial_granted: boolean;
  message: string;
}

export interface CustomerPortalResponse {
  mode: "stripe_portal" | "sandbox_canceled";
  portal_url: string | null;
  profile: UserProfileRecord;
  message: string;
}

export interface StatisticsResponse {
  total: number;
  scheduled_count: number;
  cancelled_count: number;
  by_classification: Record<string, number>;
  by_state: Record<string, number>;
  last_scrape_at: string | null;
}

export interface BundeslandOption {
  code: string;
  name: string;
}

export interface ObjektTypOption {
  id: string;
  name: string;
}

export interface ClassificationRule {
  id: string;
  name: string;
  objekt_typ_ids: string[];
  active: boolean;
}

export interface SystemSettings {
  id: string;
  selected_bundeslaender: string[];
  cron_schedule: string;
  email_notifications_enabled: boolean;
  notification_email: string | null;
  updated_at: string;
}

export interface AppNotification {
  id: string;
  message: string;
  type: "info" | "success" | "warning" | "error";
  read: boolean;
  created_at: string;
}

export interface FavoriteItem {
  id: string;
  user_uid: string;
  foreclosure_id: string;
  archive_pdfs: boolean;
  archived_gcs_paths: string[];
  note: string | null;
  created_at: string;
}

export interface SubscriptionPlanInfo {
  tier_id: UserTier;
  title_de: string;
  title_uk: string;
  monthly_price_eur: number;
  trial_days: number;
  requires_card: boolean;
  highlights_de: string[];
  highlights_uk: string[];
}

export interface ForeclosureFilters {
  bundesland: string;
  klassifizierung: string;
  objektTyp: string;
  priceRangeKey: string;
  dateFrom: string;
  dateTo: string;
  search: string;
  sortBy: SortOption;
  page: number;
  pageSize: number;
}

export interface AuthSessionContext {
  idToken: string | null;
  tier: UserTier;
  role: UserRole;
  authenticated: boolean;
  email: string | null;
}
