/**
 * Zweisprachige Lokalisierung (Ukrainisch als Standard + Deutsch mit deutschen Rechtsbegriffen).
 */

import type { LanguageCode } from "../types/api";

export interface TranslationDictionary {
  appTitle: string;
  appSubtitle: string;
  navDashboard: string;
  navForeclosures: string;
  navFavorites: string;
  navPricing: string;
  navAdmin: string;
  ctaFreeTrial: string;
  tierBadgeGuest: string;
  tierBadgePro: string;
  tierBadgeInvestor: string;
  tierBadgeAdmin: string;
  previewModeLabel: string;

  // Dashboard
  kpiTotal: string;
  kpiScheduled: string;
  kpiCancelled: string;
  kpiHouses: string;
  kpiApartments: string;
  kpiLand: string;
  byBundesland: string;
  upcomingHeading: string;
  guestBannerTitle: string;
  guestBannerText: string;

  // Filter & Tabelle
  filterHeading: string;
  searchPlaceholder: string;
  searchGuestLocked: string;
  allStates: string;
  allCategories: string;
  allObjectTypes: string;
  dateFrom: string;
  dateTo: string;
  sortTerminAsc: string;
  sortTerminDesc: string;
  sortPriceAsc: string;
  sortPriceDesc: string;
  resetFilters: string;
  colCaseNumber: string;
  colDate: string;
  colLocationCourt: string;
  colCategory: string;
  colMarketValue: string;
  colDocuments: string;
  colAction: string;
  statusScheduled: string;
  statusCancelled: string;
  unlockDetailsBtn: string;
  viewDetailsBtn: string;
  maskedHint: string;
  pageLabel: string;
  prevPage: string;
  nextPage: string;
  noResultsTitle: string;
  noResultsText: string;

  // Detail-Modal
  detailHeading: string;
  verifiedSourceBadge: string;
  courtLabel: string;
  addressLabel: string;
  grundbuchLabel: string;
  areaLabel: string;
  auctionRoomLabel: string;
  documentsHeading: string;
  noDocumentsAvailable: string;
  downloadIcsBtn: string;
  saveFavoriteBtn: string;
  removeFavoriteBtn: string;
  archivePdfCheckbox: string;
  aiAnalysisHeading: string;
  aiUpgradeHint: string;
  closeBtn: string;

  // Preise & Onboarding
  pricingHeading: string;
  pricingSubheading: string;
  trialMonthFree: string;
  perMonthAfterTrial: string;
  startTrialBtn: string;
  onboardingTitle: string;
  onboardingDesc: string;
  emailField: string;
  phoneField: string;
  telegramVerifyHint: string;
  cardVaultHint: string;
  activateSandboxTrialBtn: string;
  oneClickCancelBtn: string;

  // Admin
  adminHeading: string;
  triggerScrapeBtn: string;
  scrapingActive: string;
  cronScheduleLabel: string;
  saveSettingsBtn: string;

  // Rechtliches (DSGVO / § 312k BGB)
  footerImpressum: string;
  footerPrivacy: string;
  footerTerms: string;
  footerCancellation: string;
  footerCancelSubscription: string;

  states: Record<string, string>;
  categories: Record<string, string>;
  priceRanges: Record<string, string>;
}

export const TRANSLATIONS: Record<LanguageCode, TranslationDictionary> = {
  uk: {
    appTitle: "ZVG Екстрактор термінів",
    appSubtitle: "Примусові аукціони нерухомості Німеччини (ZVG-Portal)",
    navDashboard: "Панель огляду",
    navForeclosures: "Усі терміни",
    navFavorites: "Обране",
    navPricing: "Тарифи та Trial",
    navAdmin: "Адмін",
    ctaFreeTrial: "1-й місяць 0 €",
    tierBadgeGuest: "Гість (Прев'ю)",
    tierBadgePro: "Pro Підписник",
    tierBadgeInvestor: "Investor+ ШІ",
    tierBadgeAdmin: "Global Admin",
    previewModeLabel: "Тест ролі:",

    kpiTotal: "Усього термінів",
    kpiScheduled: "Активні",
    kpiCancelled: "Скасовані",
    kpiHouses: "Будинки",
    kpiApartments: "Квартири",
    kpiLand: "Ділянки",
    byBundesland: "Розподіл за федеральними землями",
    upcomingHeading: "Найближчі терміни аукціонів",
    guestBannerTitle: "Публічний гостьовий режим (маскований перегляд)",
    guestBannerText:
      "Точні адреси, номери справ (Aktenzeichen), суди (Amtsgericht), офіційні PDF-експертизи та сповіщення доступні після реєстрації — перший місяць 0,00 €.",

    filterHeading: "Фільтри та сортування",
    searchPlaceholder: "Пошук за Aktenzeichen, містом, судом...",
    searchGuestLocked: "Повнотекстовий пошук доступний у тарифі Pro (1-й міс. 0 €)",
    allStates: "Усі 16 федеральних земель",
    allCategories: "Усі категорії",
    allObjectTypes: "Усі типи об'єктів",
    dateFrom: "Дата від",
    dateTo: "Дата до",
    sortTerminAsc: "Дата: спочатку найближчі",
    sortTerminDesc: "Дата: спочатку пізніші",
    sortPriceAsc: "Ціна: за зростанням",
    sortPriceDesc: "Ціна: за спаданням",
    resetFilters: "Скинути",
    colCaseNumber: "Справа (Aktenzeichen)",
    colDate: "Дата терміну",
    colLocationCourt: "Місце / Amtsgericht",
    colCategory: "Категорія / Тип",
    colMarketValue: "Ринкова вартість (Verkehrswert)",
    colDocuments: "PDF",
    colAction: "Дія",
    statusScheduled: "Призначено",
    statusCancelled: "Скасовано",
    unlockDetailsBtn: "Відкрити за 0 €",
    viewDetailsBtn: "Деталі",
    maskedHint: "Приховано для гостей",
    pageLabel: "Сторінка",
    prevPage: "Назад",
    nextPage: "Далі",
    noResultsTitle: "Термінів за обраними критеріями не знайдено",
    noResultsText: "Змініть параметри фільтрації або скиньте обмеження.",

    detailHeading: "Перевірені дані об'єкта з ZVG-Portal",
    verifiedSourceBadge: "Тільки офіційні дані порталу (без генерації)",
    courtLabel: "Суд (Amtsgericht)",
    addressLabel: "Адреса об'єкта",
    grundbuchLabel: "Поземельна книга (Grundbuch)",
    areaLabel: "Зазначена площа",
    auctionRoomLabel: "Місце проведення",
    documentsHeading: "Офіційні PDF-документи суду",
    noDocumentsAvailable: "Для цього терміну PDF-додатки на порталі наразі відсутні.",
    downloadIcsBtn: "Додати в календар (.ics)",
    saveFavoriteBtn: "В обране",
    removeFavoriteBtn: "В обраному",
    archivePdfCheckbox: "Назавжди зберегти PDF-експертизи в особистому хмарному архіві (GCS)",
    aiAnalysisHeading: "ШІ-аналіз експертизи Gemini (Investor+)",
    aiUpgradeHint:
      "Автоматичне вилучення площ, року побудови, обтяжень Abteilung II та ризиків із PDF доступне в тарифі Investor+.",
    closeBtn: "Закрити",

    pricingHeading: "Прозора багатоступенева підписка",
    pricingSubheading:
      "Перший місяць 0,00 € з підтвердженням картки (3D-Secure). Скасування в 1 клік у будь-який момент.",
    trialMonthFree: "1-й місяць 0,00 €, далі",
    perMonthAfterTrial: "/ міс.",
    startTrialBtn: "Почати 30 днів за 0 €",
    onboardingTitle: "Активація 30-денного доступу за 0,00 €",
    onboardingDesc:
      "Вкажіть Email, мобільний номер (безкоштовна верифікація через Telegram-бот) та платіжну картку через Stripe (0 € списання сьогодні).",
    emailField: "Email-адреса",
    phoneField: "Мобільний номер (+49 / +380)",
    telegramVerifyHint: "Миттєва безкоштовна верифікація номера та сповіщень через @zvg_portal_bot",
    cardVaultHint: "Захист Stripe PCI-DSS Level 1 • 3D-Secure • Захист від повторних тріалів",
    activateSandboxTrialBtn: "Активувати тестовий доступ (Sandbox)",
    oneClickCancelBtn: "Скасувати підписку в 1 клік (§ 312k BGB)",

    adminHeading: "Керування платформою (Global Admin)",
    triggerScrapeBtn: "Запустити Live-збір із ZVG-Portal",
    scrapingActive: "Завантаження з ZVG-Portal...",
    cronScheduleLabel: "Розклад Cloud Scheduler (5-польовий Cron, Europe/Berlin)",
    saveSettingsBtn: "Зберегти налаштування",

    footerImpressum: "Імпресум (Impressum)",
    footerPrivacy: "Конфіденційність (DSGVO)",
    footerTerms: "Умови (AGB)",
    footerCancellation: "Відмова (Widerruf)",
    footerCancelSubscription: "Скасувати договір онлайн (§ 312k BGB)",

    states: {
      bw: "Баден-Вюртемберг",
      by: "Баварія",
      be: "Берлін",
      br: "Бранденбург",
      hb: "Бремен",
      hh: "Гамбург",
      he: "Гессен",
      mv: "Мекленбург-Передня Померанія",
      ni: "Нижня Саксонія",
      nw: "Північний Рейн-Вестфалія",
      rp: "Рейнланд-Пфальц",
      sl: "Саар",
      sn: "Саксонія",
      st: "Саксонія-Ангальт",
      sh: "Шлезвіг-Гольштейн",
      th: "Тюрінгія",
    },
    categories: {
      Wohnhäuser: "Будинки (Wohnhäuser)",
      Wohnungen: "Квартири (Wohnungen)",
      Gewerbe: "Комерція (Gewerbe)",
      Grundstücke: "Ділянки (Grundstücke)",
      Stellplätze: "Паркомісця (Stellplätze)",
      Sonstiges: "Інше (Sonstiges)",
    },
    priceRanges: {
      all: "Усі ціни",
      up_to_100k: "до 100.000 €",
      "100k_250k": "100.000 – 250.000 €",
      "250k_500k": "250.000 – 500.000 €",
      "500k_1m": "500.000 – 1.000.000 €",
      over_1m: "понад 1.000.000 €",
    },
  },
  de: {
    appTitle: "ZVG Termin-Extraktor",
    appSubtitle: "Zwangsversteigerungen aus allen 16 Bundesländern (ZVG-Portal)",
    navDashboard: "Dashboard",
    navForeclosures: "Alle Termine",
    navFavorites: "Favoriten",
    navPricing: "Preise & Trial",
    navAdmin: "Admin",
    ctaFreeTrial: "1. Monat 0 €",
    tierBadgeGuest: "Gast (Vorschau)",
    tierBadgePro: "Pro Subscriber",
    tierBadgeInvestor: "Investor+ KI",
    tierBadgeAdmin: "Global Admin",
    previewModeLabel: "Rollen-Test:",

    kpiTotal: "Termine gesamt",
    kpiScheduled: "Geplant",
    kpiCancelled: "Aufgehoben",
    kpiHouses: "Wohnhäuser",
    kpiApartments: "Wohnungen",
    kpiLand: "Grundstücke",
    byBundesland: "Verteilung nach Bundesländern",
    upcomingHeading: "Nächste Versteigerungstermine",
    guestBannerTitle: "Öffentliche Gast-Vorschau (maskierte Ansicht)",
    guestBannerText:
      "Vollständige Adressen, Aktenzeichen, Amtsgerichte, amtliche PDF-Gutachten und Alerts stehen nach Registrierung bereit — 1. Monat für 0,00 €.",

    filterHeading: "Filter & Sortierung",
    searchPlaceholder: "Suche nach Aktenzeichen, Ort, Amtsgericht...",
    searchGuestLocked: "Volltextsuche ab Pro-Trial (1. Monat 0 €) freigeschaltet",
    allStates: "Alle 16 Bundesländer",
    allCategories: "Alle Kategorien",
    allObjectTypes: "Alle Objekttypen",
    dateFrom: "Termin ab",
    dateTo: "Termin bis",
    sortTerminAsc: "Termin: nächste zuerst",
    sortTerminDesc: "Termin: späteste zuerst",
    sortPriceAsc: "Verkehrswert: aufsteigend",
    sortPriceDesc: "Verkehrswert: absteigend",
    resetFilters: "Zurücksetzen",
    colCaseNumber: "Aktenzeichen",
    colDate: "Termin",
    colLocationCourt: "Ort / Amtsgericht",
    colCategory: "Kategorie / Objekttyp",
    colMarketValue: "Verkehrswert",
    colDocuments: "PDF",
    colAction: "Aktion",
    statusScheduled: "Geplant",
    statusCancelled: "Aufgehoben",
    unlockDetailsBtn: "Für 0 € freischalten",
    viewDetailsBtn: "Details",
    maskedHint: "Für Gäste maskiert",
    pageLabel: "Seite",
    prevPage: "Zurück",
    nextPage: "Weiter",
    noResultsTitle: "Keine Zwangsversteigerungstermine gefunden",
    noResultsText: "Bitte passen Sie die Filter an oder setzen Sie die Auswahl zurück.",

    detailHeading: "Verifizierte Objektdaten aus dem ZVG-Portal",
    verifiedSourceBadge: "Ausschließlich echte Portalfelder (keine Zufallswerte)",
    courtLabel: "Amtsgericht",
    addressLabel: "Objektadresse",
    grundbuchLabel: "Grundbuch",
    areaLabel: "Erfasste Fläche",
    auctionRoomLabel: "Versteigerungsort",
    documentsHeading: "Amtliche PDF-Dokumente",
    noDocumentsAvailable: "Für diesen Termin liegen im ZVG-Portal aktuell keine PDF-Anhänge vor.",
    downloadIcsBtn: "Kalenderexport (.ics)",
    saveFavoriteBtn: "Merken",
    removeFavoriteBtn: "Gemerkt",
    archivePdfCheckbox: "PDF-Dokumente dauerhaft im persönlichen Cloud-Archiv (GCS) sichern",
    aiAnalysisHeading: "Gemini KI-Gutachtenanalyse (Investor+)",
    aiUpgradeHint:
      "Die automatisierte Extraktion von Flächen, Baujahr, Rechten in Abteilung II und Risiken aus PDF-Gutachten ist im Tarif Investor+ enthalten.",
    closeBtn: "Schließen",

    pricingHeading: "Mehrstufiges Abo-Modell nach Best Practice",
    pricingSubheading:
      "1. Monat 0,00 € bei Hinterlegung einer Zahlungsmethode (3D-Secure). Jederzeit mit 1 Klick kündbar.",
    trialMonthFree: "1. Monat 0,00 €, danach",
    perMonthAfterTrial: "/ Monat",
    startTrialBtn: "30 Tage für 0 € starten",
    onboardingTitle: "30-Tage-Vollzugang für 0,00 € aktivieren",
    onboardingDesc:
      "Hinterlegen Sie E-Mail, Mobilfunknummer (kostenlose Telegram-Verifizierung) und Karte via Stripe (heute 0,00 € Abbuchung).",
    emailField: "E-Mail-Adresse",
    phoneField: "Mobilfunknummer (+49 / +380)",
    telegramVerifyHint: "Kostenlose Rufnummern- & Alert-Verknüpfung über @zvg_portal_bot",
    cardVaultHint: "Stripe PCI-DSS Level 1 • 3D-Secure (SCA) • Schutz vor Mehrfach-Trials",
    activateSandboxTrialBtn: "Test-Zugang aktivieren (Sandbox)",
    oneClickCancelBtn: "Vertrag hier mit 1 Klick kündigen (§ 312k BGB)",

    adminHeading: "Plattform-Steuerung (Global Admin)",
    triggerScrapeBtn: "Live-Abruf vom ZVG-Portal starten",
    scrapingActive: "ZVG-Portal wird abgefragt...",
    cronScheduleLabel: "Cloud Scheduler Intervall (5-Feld-Cron, Europe/Berlin)",
    saveSettingsBtn: "Einstellungen speichern",

    footerImpressum: "Impressum",
    footerPrivacy: "Datenschutz (DSGVO)",
    footerTerms: "AGB",
    footerCancellation: "Widerrufsbelehrung",
    footerCancelSubscription: "Verträge hier kündigen (§ 312k BGB)",

    states: {
      bw: "Baden-Württemberg",
      by: "Bayern",
      be: "Berlin",
      br: "Brandenburg",
      hb: "Bremen",
      hh: "Hamburg",
      he: "Hessen",
      mv: "Mecklenburg-Vorpommern",
      ni: "Niedersachsen",
      nw: "Nordrhein-Westfalen",
      rp: "Rheinland-Pfalz",
      sl: "Saarland",
      sn: "Sachsen",
      st: "Sachsen-Anhalt",
      sh: "Schleswig-Holstein",
      th: "Thüringen",
    },
    categories: {
      Wohnhäuser: "Wohnhäuser",
      Wohnungen: "Wohnungen",
      Gewerbe: "Gewerbe",
      Grundstücke: "Grundstücke",
      Stellplätze: "Stellplätze",
      Sonstiges: "Sonstiges",
    },
    priceRanges: {
      all: "Alle Verkehrswerte",
      up_to_100k: "bis 100.000 €",
      "100k_250k": "100.000 – 250.000 €",
      "250k_500k": "250.000 – 500.000 €",
      "500k_1m": "500.000 – 1.000.000 €",
      over_1m: "über 1.000.000 €",
    },
  },
};
