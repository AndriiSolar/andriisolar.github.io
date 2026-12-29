/**
 * Kopfzeile mit Hauptnavigation, Sprachumschalter (UK/DE) und Tier-Vorschau-Steuerung.
 */

import { Gavel, Lock, ShieldCheck, Sparkles, Star } from "lucide-react";
import { useLanguage } from "../i18n/LanguageContext";
import type { ActiveSection, DemoSessionContext } from "../types/api";

interface HeaderBarProps {
  activeSection: ActiveSection;
  onSelectSection: (section: ActiveSection) => void;
  session: DemoSessionContext;
  onChangeSession: (next: DemoSessionContext) => void;
  hasSubscriberAccess: boolean;
  favoritesCount: number;
  onOpenTrialModal: () => void;
}

export function HeaderBar({
  activeSection,
  onSelectSection,
  session,
  onChangeSession,
  hasSubscriberAccess,
  favoritesCount,
  onOpenTrialModal,
}: HeaderBarProps) {
  const { language, setLanguage, t } = useLanguage();

  const handlePresetChange = (value: string): void => {
    if (value === "global_admin") {
      onChangeSession({ tier: "investor_plus", role: "global_admin" });
    } else if (value === "investor_plus") {
      onChangeSession({ tier: "investor_plus", role: "user" });
    } else if (value === "pro") {
      onChangeSession({ tier: "pro", role: "user" });
    } else {
      onChangeSession({ tier: "guest", role: "user" });
    }
  };

  const currentPresetValue =
    session.role === "global_admin" ? "global_admin" : session.tier === "trial_pro" ? "pro" : session.tier;

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        {/* Markenlogo & Titel */}
        <button
          type="button"
          onClick={() => onSelectSection("dashboard")}
          className="flex items-center gap-2.5 text-left"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand text-white shadow-sm">
            <Gavel className="h-5 w-5" />
          </span>
          <span>
            <span className="block text-base font-bold leading-tight text-slate-900">
              {t.appTitle}
            </span>
            <span className="hidden text-xs text-slate-500 sm:block">{t.appSubtitle}</span>
          </span>
        </button>

        {/* Hauptnavigation */}
        <nav aria-label="Hauptnavigation" className="flex flex-wrap items-center gap-1">
          <NavButton
            active={activeSection === "dashboard"}
            onClick={() => onSelectSection("dashboard")}
            label={t.navDashboard}
          />
          <NavButton
            active={activeSection === "foreclosures"}
            onClick={() => onSelectSection("foreclosures")}
            label={t.navForeclosures}
          />
          <NavButton
            active={activeSection === "favorites"}
            onClick={() =>
              hasSubscriberAccess ? onSelectSection("favorites") : onOpenTrialModal()
            }
            label={`${t.navFavorites}${favoritesCount > 0 ? ` (${favoritesCount})` : ""}`}
            icon={
              hasSubscriberAccess ? (
                <Star className="h-3.5 w-3.5 text-amber-500" />
              ) : (
                <Lock className="h-3.5 w-3.5 text-slate-400" />
              )
            }
          />
          <NavButton
            active={activeSection === "pricing"}
            onClick={() => onSelectSection("pricing")}
            label={t.navPricing}
          />
          {session.role === "global_admin" && (
            <NavButton
              active={activeSection === "admin"}
              onClick={() => onSelectSection("admin")}
              label={t.navAdmin}
              icon={<ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />}
            />
          )}
        </nav>

        {/* Sprachwahl, Rollen-Simulation (Dev) & Trial-CTA */}
        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="Sprachauswahl"
            className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs font-semibold"
          >
            <button
              type="button"
              onClick={() => setLanguage("uk")}
              aria-pressed={language === "uk"}
              className={`rounded-md px-2.5 py-1 transition-colors ${
                language === "uk" ? "bg-white text-brand shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              УКР
            </button>
            <button
              type="button"
              onClick={() => setLanguage("de")}
              aria-pressed={language === "de"}
              className={`rounded-md px-2.5 py-1 transition-colors ${
                language === "de" ? "bg-white text-brand shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              DEU
            </button>
          </div>

          {import.meta.env.DEV ? (
            <label className="flex items-center gap-1.5 text-xs text-slate-600">
              <span className="hidden md:inline">{t.previewModeLabel}</span>
              <select
                aria-label={t.previewModeLabel}
                value={currentPresetValue}
                onChange={(e) => handlePresetChange(e.target.value)}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1.5 text-xs font-medium text-slate-800"
              >
                <option value="guest">{t.tierBadgeGuest}</option>
                <option value="pro">{t.tierBadgePro}</option>
                <option value="investor_plus">{t.tierBadgeInvestor}</option>
                <option value="global_admin">{t.tierBadgeAdmin}</option>
              </select>
            </label>
          ) : (
            <span className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700">
              {t.tierBadgeGuest}
            </span>
          )}

          {!hasSubscriberAccess && (
            <button
              type="button"
              onClick={onOpenTrialModal}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm transition-colors hover:bg-brand-hover"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {t.ctaFreeTrial}
            </button>
          )}
        </div>
      </div>
    </header>
  );
}

interface NavButtonProps {
  active: boolean;
  onClick: () => void;
  label: string;
  icon?: React.ReactNode;
}

function NavButton({ active, onClick, label, icon }: NavButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-current={active ? "page" : undefined}
      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
        active
          ? "bg-brand-muted text-brand"
          : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
      }`}
    >
      {icon}
      <span>{label}</span>
    </button>
  );
}
