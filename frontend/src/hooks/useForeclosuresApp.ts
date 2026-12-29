/**
 * Zentraler Geschäftslogik-Hook (strikt getrennt von den präsentationalen UI-Komponenten).
 */

import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type {
  ActiveSection,
  AppNotification,
  BundeslandOption,
  ClassificationRule,
  DemoSessionContext,
  FavoriteItem,
  ForeclosureFilters,
  ForeclosureListItem,
  ForeclosureRecord,
  LegalTopic,
  ObjektTypOption,
  StatisticsResponse,
  SubscriptionPlanInfo,
  SystemSettings,
  UserTier,
} from "../types/api";
import { isMaskedTeaser } from "../types/api";

export const INITIAL_FILTERS: ForeclosureFilters = {
  bundesland: "all",
  klassifizierung: "all",
  objektTyp: "all",
  priceRangeKey: "all",
  dateFrom: "",
  dateTo: "",
  search: "",
  sortBy: "termin_asc",
  page: 1,
  pageSize: 25,
};

export function useForeclosuresApp() {
  const [session, setSession] = useState<DemoSessionContext>({
    tier: "guest",
    role: "user",
  });
  const [activeSection, setActiveSection] = useState<ActiveSection>("dashboard");
  const [activeLegalTopic, setActiveLegalTopic] = useState<LegalTopic>("impressum");

  const [filters, setFilters] = useState<ForeclosureFilters>(INITIAL_FILTERS);
  const [items, setItems] = useState<ForeclosureListItem[]>([]);
  const [total, setTotal] = useState<number>(0);
  const [totalPages, setTotalPages] = useState<number>(1);
  const [statistics, setStatistics] = useState<StatisticsResponse | null>(null);
  const [bundeslaender, setBundeslaender] = useState<BundeslandOption[]>([]);
  const [objektTypen, setObjektTypen] = useState<ObjektTypOption[]>([]);
  const [rules, setRules] = useState<ClassificationRule[]>([]);
  const [plans, setPlans] = useState<SubscriptionPlanInfo[]>([]);
  const [favorites, setFavorites] = useState<FavoriteItem[]>([]);
  const [adminSettings, setAdminSettings] = useState<SystemSettings | null>(null);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);

  const [loading, setLoading] = useState<boolean>(true);
  const [scraping, setScraping] = useState<boolean>(false);
  const [bannerMessage, setBannerMessage] = useState<{
    type: "success" | "error" | "info";
    text: string;
  } | null>(null);

  const [selectedDetail, setSelectedDetail] = useState<ForeclosureRecord | null>(null);
  const [onboardingOpen, setOnboardingOpen] = useState<boolean>(false);
  const [onboardingTargetTier, setOnboardingTargetTier] = useState<UserTier>("pro");

  const hasSubscriberAccess =
    session.role === "global_admin" ||
    session.tier === "trial_pro" ||
    session.tier === "pro" ||
    session.tier === "investor_plus";

  const loadForeclosures = useCallback(async () => {
    setLoading(true);
    try {
      const response = await apiClient.getForeclosures(filters, session);
      setItems(response.items);
      setTotal(response.total);
      setTotalPages(response.total_pages);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unbekannter Netzwerkfehler";
      setBannerMessage({ type: "error", text: message });
    } finally {
      setLoading(false);
    }
  }, [filters, session]);

  const loadReferenceData = useCallback(async () => {
    try {
      const [statsData, statesData, typesData, rulesData, plansData] = await Promise.all([
        apiClient.getStatistics(session),
        apiClient.getBundeslaender(session),
        apiClient.getObjektTypen(session),
        apiClient.getClassificationRules(session),
        apiClient.getPlans(session),
      ]);
      setStatistics(statsData);
      setBundeslaender(statesData);
      setObjektTypen(typesData);
      setRules(rulesData);
      setPlans(plansData);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Fehler beim Laden der Stammdaten";
      setBannerMessage({ type: "error", text: message });
    }
  }, [session]);

  const loadSubscriberExtras = useCallback(async () => {
    if (!hasSubscriberAccess) {
      setFavorites([]);
      return;
    }
    try {
      const favs = await apiClient.getFavorites(session);
      setFavorites(favs);
    } catch {
      setFavorites([]);
    }
  }, [hasSubscriberAccess, session]);

  const loadAdminExtras = useCallback(async () => {
    if (session.role !== "global_admin") {
      setAdminSettings(null);
      setNotifications([]);
      return;
    }
    try {
      const [settingsData, notifData] = await Promise.all([
        apiClient.getAdminSettings(session),
        apiClient.getAdminNotifications(session),
      ]);
      setAdminSettings(settingsData);
      setNotifications(notifData);
    } catch {
      // Ignorieren falls Rolle nicht berechtigt
    }
  }, [session]);

  useEffect(() => {
    void loadReferenceData();
  }, [loadReferenceData]);

  useEffect(() => {
    void loadForeclosures();
  }, [loadForeclosures]);

  useEffect(() => {
    void loadSubscriberExtras();
    void loadAdminExtras();
  }, [loadSubscriberExtras, loadAdminExtras]);

  const updateFilter = useCallback(
    <K extends keyof ForeclosureFilters>(key: K, value: ForeclosureFilters[K]) => {
      setFilters((prev) => ({
        ...prev,
        [key]: value,
        page: key === "page" ? (value as number) : 1,
      }));
    },
    []
  );

  const resetFilters = useCallback(() => {
    setFilters(INITIAL_FILTERS);
  }, []);

  const handleInspectItem = useCallback(
    async (item: ForeclosureListItem) => {
      if (isMaskedTeaser(item) || !hasSubscriberAccess) {
        setOnboardingTargetTier("pro");
        setOnboardingOpen(true);
        return;
      }
      try {
        const full = await apiClient.getForeclosureDetail(item.id, session);
        setSelectedDetail(full);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Detailabruf fehlgeschlagen";
        setBannerMessage({ type: "error", text: message });
      }
    },
    [hasSubscriberAccess, session]
  );

  const toggleFavorite = useCallback(
    async (foreclosureId: string, archivePdfs: boolean) => {
      if (!hasSubscriberAccess) {
        setOnboardingOpen(true);
        return;
      }
      const existing = favorites.find((f) => f.foreclosure_id === foreclosureId);
      try {
        if (existing) {
          await apiClient.removeFavorite(foreclosureId, session);
          setFavorites((prev) => prev.filter((f) => f.foreclosure_id !== foreclosureId));
        } else {
          const created = await apiClient.addFavorite(foreclosureId, archivePdfs, session);
          setFavorites((prev) => [created, ...prev]);
        }
      } catch (err) {
        const message = err instanceof Error ? err.message : "Favorit konnte nicht gespeichert werden";
        setBannerMessage({ type: "error", text: message });
      }
    },
    [favorites, hasSubscriberAccess, session]
  );

  const activateSandboxSubscription = useCallback((tier: UserTier) => {
    setSession({ tier, role: "user" });
    setOnboardingOpen(false);
    setBannerMessage({
      type: "success",
      text: `30-Tage-Testzugang (${tier === "investor_plus" ? "Investor+ KI" : "Pro"}) im Sandbox-Modus aktiviert.`,
    });
  }, []);

  const cancelSandboxSubscription = useCallback(() => {
    setSession({ tier: "guest", role: "user" });
    setSelectedDetail(null);
    setBannerMessage({
      type: "info",
      text: "Abonnement gemäß § 312k BGB mit 1 Klick beendet — Ansicht auf Gast-Vorschau zurückgesetzt.",
    });
  }, []);

  const triggerLiveScrape = useCallback(async () => {
    if (session.role !== "global_admin") return;
    setScraping(true);
    try {
      const res = await apiClient.triggerAdminScrape(session);
      setBannerMessage({ type: "success", text: res.message });
      await Promise.all([loadForeclosures(), loadReferenceData(), loadAdminExtras()]);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Live-Abruf fehlgeschlagen";
      setBannerMessage({ type: "error", text: message });
    } finally {
      setScraping(false);
    }
  }, [loadAdminExtras, loadForeclosures, loadReferenceData, session]);

  const saveAdminSettings = useCallback(
    async (
      updates: Partial<
        Pick<
          SystemSettings,
          "selected_bundeslaender" | "cron_schedule" | "email_notifications_enabled" | "notification_email"
        >
      >
    ) => {
      try {
        const saved = await apiClient.updateAdminSettings(updates, session);
        setAdminSettings(saved);
        setBannerMessage({ type: "success", text: "Systemeinstellungen & Zeitplan gespeichert." });
      } catch (err) {
        const message = err instanceof Error ? err.message : "Speichern fehlgeschlagen";
        setBannerMessage({ type: "error", text: message });
      }
    },
    [session]
  );

  const openLegalPage = useCallback((topic: LegalTopic) => {
    setActiveLegalTopic(topic);
    setActiveSection("legal");
  }, []);

  return {
    session,
    setSession,
    hasSubscriberAccess,
    activeSection,
    setActiveSection,
    activeLegalTopic,
    openLegalPage,
    filters,
    updateFilter,
    resetFilters,
    items,
    total,
    totalPages,
    statistics,
    bundeslaender,
    objektTypen,
    rules,
    plans,
    favorites,
    adminSettings,
    notifications,
    loading,
    scraping,
    bannerMessage,
    clearBanner: () => setBannerMessage(null),
    selectedDetail,
    closeDetail: () => setSelectedDetail(null),
    handleInspectItem,
    toggleFavorite,
    downloadIcs: (id: string) => apiClient.downloadSingleIcs(id, session),
    onboardingOpen,
    setOnboardingOpen,
    onboardingTargetTier,
    setOnboardingTargetTier,
    activateSandboxSubscription,
    cancelSandboxSubscription,
    triggerLiveScrape,
    saveAdminSettings,
  };
}
