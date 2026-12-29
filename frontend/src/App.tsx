/**
 * Wurzelkomponente des ZVG Portal Multi-User-SaaS Frontends (andsolar.dev).
 */

import { Star, X } from "lucide-react";
import { FooterBar } from "./components/FooterBar";
import { HeaderBar } from "./components/HeaderBar";
import { AdminSection } from "./features/admin/AdminSection";
import { PricingSection, TrialOnboardingDialog } from "./features/billing/PricingAndTrialSection";
import { DashboardSection } from "./features/foreclosures/DashboardSection";
import { ForeclosureDetailDialog } from "./features/foreclosures/ForeclosureDetailDialog";
import { ForeclosuresTableSection } from "./features/foreclosures/ForeclosuresTableSection";
import { LegalPagesSection } from "./features/legal/LegalPagesSection";
import { useForeclosuresApp } from "./hooks/useForeclosuresApp";
import { LanguageProvider, useLanguage } from "./i18n/LanguageContext";

function AppShell() {
  const { t } = useLanguage();
  const app = useForeclosuresApp();

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <HeaderBar
        activeSection={app.activeSection}
        onSelectSection={app.setActiveSection}
        session={app.session}
        onChangeSession={app.setSession}
        hasSubscriberAccess={app.hasSubscriberAccess}
        favoritesCount={app.favorites.length}
        onOpenTrialModal={() => {
          app.setOnboardingTargetTier("pro");
          app.setOnboardingOpen(true);
        }}
        onLogout={() => void app.handleLogout()}
      />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        {app.bannerMessage && (
          <div
            role="status"
            className={`mb-5 flex items-center justify-between rounded-xl border px-4 py-3 text-sm font-medium ${
              app.bannerMessage.type === "error"
                ? "border-rose-200 bg-rose-50 text-rose-900"
                : app.bannerMessage.type === "success"
                  ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                  : "border-blue-200 bg-blue-50 text-blue-900"
            }`}
          >
            <span>{app.bannerMessage.text}</span>
            <button
              type="button"
              onClick={app.clearBanner}
              aria-label={t.closeBtn}
              className="rounded p-1 hover:bg-black/5"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {app.activeSection === "dashboard" && (
          <DashboardSection
            statistics={app.statistics}
            items={app.items}
            loading={app.loading}
            hasSubscriberAccess={app.hasSubscriberAccess}
            onInspectItem={(item) => void app.handleInspectItem(item)}
            onOpenTrial={() => {
              app.setOnboardingTargetTier("pro");
              app.setOnboardingOpen(true);
            }}
            onNavigateToAll={() => app.setActiveSection("foreclosures")}
          />
        )}

        {app.activeSection === "foreclosures" && (
          <ForeclosuresTableSection
            items={app.items}
            total={app.total}
            totalPages={app.totalPages}
            loading={app.loading}
            filters={app.filters}
            hasSubscriberAccess={app.hasSubscriberAccess}
            objektTypen={app.objektTypen}
            rules={app.rules}
            onUpdateFilter={app.updateFilter}
            onResetFilters={app.resetFilters}
            onInspectItem={(item) => void app.handleInspectItem(item)}
          />
        )}

        {app.activeSection === "favorites" && (
          <section className="space-y-4" aria-label={t.navFavorites}>
            <h1 className="flex items-center gap-2 text-xl font-bold text-slate-900">
              <Star className="h-5 w-5 text-amber-500" />
              {t.navFavorites} ({app.favorites.length})
            </h1>
            {app.favorites.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
                Noch keine Favoriten gespeichert.
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {app.favorites.map((fav) => (
                  <div
                    key={fav.id}
                    className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4"
                  >
                    <div>
                      <div className="font-mono text-sm font-bold text-slate-900">
                        {fav.foreclosure_id}
                      </div>
                      <div className="text-xs text-slate-500">
                        GCS-Archiv: {fav.archived_gcs_paths.length} PDF(s)
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => void app.toggleFavorite(fav.foreclosure_id, fav.archive_pdfs)}
                      className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50"
                    >
                      Entfernen
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {app.activeSection === "pricing" && (
          <PricingSection
            plans={app.plans}
            currentTier={app.session.tier}
            hasSubscriberAccess={app.hasSubscriberAccess}
            onSelectTierForTrial={(tier) => {
              app.setOnboardingTargetTier(tier);
              app.setOnboardingOpen(true);
            }}
            onCancelSubscription={() => void app.cancelOrOpenBillingPortal()}
          />
        )}

        {app.activeSection === "admin" && app.session.role === "global_admin" && (
          <AdminSection
            settings={app.adminSettings}
            notifications={app.notifications}
            users={app.adminUsers}
            scraping={app.scraping}
            onTriggerScrape={() => void app.triggerLiveScrape()}
            onSaveSettings={(updates) => void app.saveAdminSettings(updates)}
          />
        )}

        {app.activeSection === "legal" && (
          <LegalPagesSection
            topic={app.activeLegalTopic}
            onSelectTopic={app.openLegalPage}
            onCancelSubscription={() => void app.cancelOrOpenBillingPortal()}
          />
        )}
      </main>

      <FooterBar
        hasSubscriberAccess={app.hasSubscriberAccess}
        onOpenLegal={app.openLegalPage}
        onCancelSubscription={() => void app.cancelOrOpenBillingPortal()}
      />

      <ForeclosureDetailDialog
        record={app.selectedDetail}
        session={app.session}
        favorites={app.favorites}
        onClose={app.closeDetail}
        onOpenPdf={(id, fileId) => void app.openPdfDocument(id, fileId)}
        onToggleFavorite={(id, archive) => void app.toggleFavorite(id, archive)}
        onDownloadIcs={(id) => void app.downloadIcs(id)}
        onUpgradeInvestorPlus={() => {
          app.closeDetail();
          app.setOnboardingTargetTier("investor_plus");
          app.setOnboardingOpen(true);
        }}
      />

      <TrialOnboardingDialog
        open={app.onboardingOpen}
        targetTier={app.onboardingTargetTier}
        authenticated={app.session.authenticated}
        userProfile={app.userProfile}
        telegramVerification={app.telegramVerification}
        onClose={() => app.setOnboardingOpen(false)}
        onSavePhoneAndInitTelegram={app.savePhoneAndInitTelegram}
        onConfirmTelegramSandbox={app.confirmTelegramInSandbox}
        onStartCheckout={app.startTrialOrUpgradeCheckout}
      />
    </div>
  );
}

export default function App() {
  return (
    <LanguageProvider>
      <AppShell />
    </LanguageProvider>
  );
}
