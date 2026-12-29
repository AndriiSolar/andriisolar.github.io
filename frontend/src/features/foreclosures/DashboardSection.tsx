/**
 * Dashboard-Ansicht mit öffentlichen Marktkennzahlen, Gast-Teaser-Banner und Terminvorschau.
 */

import { Building2, CalendarCheck2, FileWarning, Gavel, Home, Lock, MapPin, Sparkles } from "lucide-react";
import { useLanguage } from "../../i18n/LanguageContext";
import type { ForeclosureListItem, StatisticsResponse } from "../../types/api";
import { isMaskedTeaser } from "../../types/api";

interface DashboardSectionProps {
  statistics: StatisticsResponse | null;
  items: ForeclosureListItem[];
  loading: boolean;
  hasSubscriberAccess: boolean;
  onInspectItem: (item: ForeclosureListItem) => void;
  onOpenTrial: () => void;
  onNavigateToAll: () => void;
}

export function DashboardSection({
  statistics,
  items,
  loading,
  hasSubscriberAccess,
  onInspectItem,
  onOpenTrial,
  onNavigateToAll,
}: DashboardSectionProps) {
  const { t } = useLanguage();

  return (
    <section className="space-y-6" aria-label={t.navDashboard}>
      {/* Gast-Upgrade-Banner falls unregistriert */}
      {!hasSubscriberAccess && (
        <div className="flex flex-col justify-between gap-4 rounded-xl border border-blue-200 bg-gradient-to-r from-blue-50 to-indigo-50 p-5 sm:flex-row sm:items-center">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-sm font-bold text-blue-900">
              <Lock className="h-4 w-4 text-brand" />
              {t.guestBannerTitle}
            </div>
            <p className="text-sm text-slate-700">{t.guestBannerText}</p>
          </div>
          <button
            type="button"
            onClick={onOpenTrial}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-brand px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-hover"
          >
            <Sparkles className="h-4 w-4" />
            {t.startTrialBtn}
          </button>
        </div>
      )}

      {/* KPI-Karten */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <KpiCard
          icon={<Gavel className="h-5 w-5 text-brand" />}
          label={t.kpiTotal}
          value={statistics?.total ?? 0}
        />
        <KpiCard
          icon={<CalendarCheck2 className="h-5 w-5 text-emerald-600" />}
          label={t.kpiScheduled}
          value={statistics?.scheduled_count ?? 0}
        />
        <KpiCard
          icon={<FileWarning className="h-5 w-5 text-rose-600" />}
          label={t.kpiCancelled}
          value={statistics?.cancelled_count ?? 0}
        />
        <KpiCard
          icon={<Home className="h-5 w-5 text-blue-600" />}
          label={t.kpiHouses}
          value={statistics?.by_classification?.["Wohnhäuser"] ?? 0}
        />
        <KpiCard
          icon={<Building2 className="h-5 w-5 text-violet-600" />}
          label={t.kpiApartments}
          value={statistics?.by_classification?.["Wohnungen"] ?? 0}
        />
        <KpiCard
          icon={<MapPin className="h-5 w-5 text-teal-600" />}
          label={t.kpiLand}
          value={statistics?.by_classification?.["Grundstücke"] ?? 0}
        />
      </div>

      {/* Bundesländer-Verteilung */}
      {statistics && Object.keys(statistics.by_state).length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            {t.byBundesland}
          </h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {Object.entries(statistics.by_state).map(([stateName, count]) => (
              <div
                key={stateName}
                className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2.5 text-center"
              >
                <div className="font-mono text-xl font-bold text-slate-900">{count}</div>
                <div className="truncate text-xs text-slate-600">{stateName}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Nächste anstehende Termine */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 id="dashboard-upcoming-caption" className="text-lg font-semibold text-slate-900">
            {t.upcomingHeading}
          </h2>
          <button
            type="button"
            onClick={onNavigateToAll}
            className="text-sm font-semibold text-brand hover:underline"
          >
            {t.navForeclosures} →
          </button>
        </div>

        <div
          tabIndex={0}
          role="region"
          aria-labelledby="dashboard-upcoming-caption"
          className="zvg-table-region"
        >
          <table className="zvg-data-table">
            <thead>
              <tr>
                <th scope="col">{t.colCaseNumber}</th>
                <th scope="col">{t.colDate}</th>
                <th scope="col">{t.colLocationCourt}</th>
                <th scope="col">{t.colCategory}</th>
                <th scope="col">{t.colMarketValue}</th>
                <th scope="col">{t.colAction}</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-500">
                    ...
                  </td>
                </tr>
              ) : (
                items.slice(0, 8).map((item) => {
                  const masked = isMaskedTeaser(item);
                  return (
                    <tr key={item.id}>
                      <th scope="row" className="font-mono text-xs">
                        {masked ? (
                          <span className="inline-flex items-center gap-1.5 text-slate-500">
                            <Lock className="h-3.5 w-3.5 text-amber-600" />
                            {item.aktenzeichen_masked}
                          </span>
                        ) : (
                          item.aktenzeichen
                        )}
                      </th>
                      <td data-label={t.colDate} className="font-mono text-xs">
                        {masked ? item.termin_month : `${item.termin_datum} ${item.termin_zeit ?? ""}`}
                      </td>
                      <td data-label={t.colLocationCourt}>
                        {masked
                          ? `${item.plz_region ?? ""} ${item.ort ?? item.bundesland}`
                          : `${item.ort ?? ""} • ${item.gericht}`}
                      </td>
                      <td data-label={t.colCategory}>
                        <span className="inline-flex rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-800">
                          {t.categories[item.klassifizierung] ?? item.klassifizierung}
                        </span>
                      </td>
                      <td data-label={t.colMarketValue} className="font-mono font-semibold">
                        {item.verkehrswert ?? "—"}
                      </td>
                      <td data-label={t.colAction}>
                        <button
                          type="button"
                          onClick={() => onInspectItem(item)}
                          className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                            masked
                              ? "bg-amber-50 text-amber-800 hover:bg-amber-100"
                              : "bg-brand-muted text-brand hover:bg-blue-200"
                          }`}
                        >
                          {masked ? t.unlockDetailsBtn : t.viewDetailsBtn}
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function KpiCard({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: number;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center gap-2.5">
        <span className="rounded-lg bg-slate-50 p-2">{icon}</span>
        <div>
          <div className="text-xs font-medium text-slate-500">{label}</div>
          <div className="font-mono text-2xl font-bold text-slate-900">{value}</div>
        </div>
      </div>
    </div>
  );
}
