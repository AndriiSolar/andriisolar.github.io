/**
 * Typisierter HTTP-Client für Same-Origin-Requests (`/api/v1/...`) ohne externe Abhängigkeiten.
 */

import type {
  AppNotification,
  BundeslandOption,
  ClassificationRule,
  DemoSessionContext,
  FavoriteItem,
  ForeclosureFilters,
  ForeclosureRecord,
  ObjektTypOption,
  PaginatedForeclosuresResponse,
  StatisticsResponse,
  SubscriptionPlanInfo,
  SystemSettings,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";
const API_V1 = `${API_BASE}/api/v1`;

export interface PriceRangeBounds {
  key: string;
  min: number | null;
  max: number | null;
}

export const PRICE_RANGES: readonly PriceRangeBounds[] = [
  { key: "all", min: null, max: null },
  { key: "up_to_100k", min: null, max: 100000 },
  { key: "100k_250k", min: 100000, max: 250000 },
  { key: "250k_500k", min: 250000, max: 500000 },
  { key: "500k_1m", min: 500000, max: 1000000 },
  { key: "over_1m", min: 1000000, max: null },
] as const;

function buildAuthHeaders(session: DemoSessionContext): Record<string, string> {
  const headers: Record<string, string> = {
    Accept: "application/json",
  };
  if (session.tier !== "guest") {
    headers["X-Demo-Tier"] = session.tier;
    headers["X-Demo-Uid"] = "local-subscriber";
  }
  if (session.role === "global_admin") {
    headers["X-Demo-Role"] = "global_admin";
    headers["X-Demo-Uid"] = "local-admin";
  }
  return headers;
}

async function requestJson<T>(
  path: string,
  session: DemoSessionContext,
  init?: RequestInit
): Promise<T> {
  const mergedHeaders: Record<string, string> = {
    ...buildAuthHeaders(session),
    ...(init?.body ? { "Content-Type": "application/json" } : {}),
  };

  const response = await fetch(`${API_V1}${path}`, {
    ...init,
    headers: mergedHeaders,
  });

  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) {
        detail = errBody.detail;
      }
    } catch {
      // Fallback auf HTTP-Statuscode falls Antwort kein JSON ist
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

export const apiClient = {
  getStatistics(session: DemoSessionContext): Promise<StatisticsResponse> {
    return requestJson<StatisticsResponse>("/statistics", session);
  },

  getBundeslaender(session: DemoSessionContext): Promise<BundeslandOption[]> {
    return requestJson<BundeslandOption[]>("/meta/bundeslaender", session);
  },

  getObjektTypen(session: DemoSessionContext): Promise<ObjektTypOption[]> {
    return requestJson<ObjektTypOption[]>("/meta/objekt-typen", session);
  },

  getPlans(session: DemoSessionContext): Promise<SubscriptionPlanInfo[]> {
    return requestJson<SubscriptionPlanInfo[]>("/meta/plans", session);
  },

  getClassificationRules(session: DemoSessionContext): Promise<ClassificationRule[]> {
    return requestJson<ClassificationRule[]>("/classification-rules", session);
  },

  getForeclosures(
    filters: ForeclosureFilters,
    session: DemoSessionContext
  ): Promise<PaginatedForeclosuresResponse> {
    const params = new URLSearchParams();
    if (filters.bundesland !== "all") params.set("bundesland", filters.bundesland);
    if (filters.klassifizierung !== "all") params.set("klassifizierung", filters.klassifizierung);
    if (filters.objektTyp !== "all") params.set("objekt_typ", filters.objektTyp);
    if (filters.dateFrom) params.set("date_from", filters.dateFrom);
    if (filters.dateTo) params.set("date_to", filters.dateTo);
    if (filters.search.trim()) params.set("search", filters.search.trim());

    const range = PRICE_RANGES.find((r) => r.key === filters.priceRangeKey);
    if (range) {
      if (range.min !== null) params.set("price_min", String(range.min));
      if (range.max !== null) params.set("price_max", String(range.max));
    }

    params.set("sort_by", filters.sortBy);
    params.set("page", String(filters.page));
    params.set("page_size", String(filters.pageSize));

    return requestJson<PaginatedForeclosuresResponse>(
      `/foreclosures?${params.toString()}`,
      session
    );
  },

  getForeclosureDetail(id: string, session: DemoSessionContext): Promise<ForeclosureRecord> {
    return requestJson<ForeclosureRecord>(`/foreclosures/${encodeURIComponent(id)}`, session);
  },

  getDocumentStreamUrl(foreclosureId: string, fileId: string): string {
    return `${API_V1}/foreclosures/${encodeURIComponent(foreclosureId)}/documents/${encodeURIComponent(fileId)}`;
  },

  async downloadSingleIcs(foreclosureId: string, session: DemoSessionContext): Promise<void> {
    const response = await fetch(
      `${API_V1}/foreclosures/${encodeURIComponent(foreclosureId)}/ics`,
      { headers: buildAuthHeaders(session) }
    );
    if (!response.ok) {
      throw new Error(`ICS-Download fehlgeschlagen (HTTP ${response.status})`);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `zvg-${foreclosureId}.ics`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  getFavorites(session: DemoSessionContext): Promise<FavoriteItem[]> {
    return requestJson<FavoriteItem[]>("/favorites", session);
  },

  addFavorite(
    foreclosureId: string,
    archivePdfs: boolean,
    session: DemoSessionContext
  ): Promise<FavoriteItem> {
    return requestJson<FavoriteItem>("/favorites", session, {
      method: "POST",
      body: JSON.stringify({
        foreclosure_id: foreclosureId,
        archive_pdfs: archivePdfs,
      }),
    });
  },

  removeFavorite(foreclosureId: string, session: DemoSessionContext): Promise<{ status: string }> {
    return requestJson<{ status: string }>(
      `/favorites/${encodeURIComponent(foreclosureId)}`,
      session,
      { method: "DELETE" }
    );
  },

  getAdminSettings(session: DemoSessionContext): Promise<SystemSettings> {
    return requestJson<SystemSettings>("/admin/settings", session);
  },

  updateAdminSettings(
    payload: Partial<Pick<SystemSettings, "selected_bundeslaender" | "cron_schedule" | "email_notifications_enabled" | "notification_email">>,
    session: DemoSessionContext
  ): Promise<SystemSettings> {
    return requestJson<SystemSettings>("/admin/settings", session, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  triggerAdminScrape(
    session: DemoSessionContext
  ): Promise<{ status: string; message: string; new_count: number; updated_count: number }> {
    return requestJson<{ status: string; message: string; new_count: number; updated_count: number }>(
      "/admin/fetch",
      session,
      { method: "POST" }
    );
  },

  getAdminNotifications(session: DemoSessionContext): Promise<AppNotification[]> {
    return requestJson<AppNotification[]>("/admin/notifications", session);
  },
};
