/**
 * Haupttabelle aller Zwangsversteigerungstermine mit Datums-/Preis-/Bundeslandfiltern und Pagination.
 */

import { FileText, Filter, Lock, RotateCcw, Search } from "lucide-react";
import { PRICE_RANGES } from "../../api/client";
import { useLanguage } from "../../i18n/LanguageContext";
import type {
  ClassificationRule,
  ForeclosureFilters,
  ForeclosureListItem,
  ObjektTypOption,
  SortOption,
} from "../../types/api";
import { isMaskedTeaser } from "../../types/api";

interface ForeclosuresTableSectionProps {
  items: ForeclosureListItem[];
  total: number;
  totalPages: number;
  loading: boolean;
  filters: ForeclosureFilters;
  hasSubscriberAccess: boolean;
  objektTypen: ObjektTypOption[];
  rules: ClassificationRule[];
  onUpdateFilter: <K extends keyof ForeclosureFilters>(
    key: K,
    value: ForeclosureFilters[K]
  ) => void;
  onResetFilters: () => void;
  onInspectItem: (item: ForeclosureListItem) => void;
}

export function ForeclosuresTableSection({
  items,
  total,
  totalPages,
  loading,
  filters,
  hasSubscriberAccess,
  objektTypen,
  rules,
  onUpdateFilter,
  onResetFilters,
  onInspectItem,
}: ForeclosuresTableSectionProps) {
  const { t } = useLanguage();

  return (
    <section className="space-y-5" aria-label={t.navForeclosures}>
      {/* Filterpanel */}
      <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <Filter className="h-4 w-4 text-brand" />
            <span>{t.filterHeading}</span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-xs text-slate-700">
              {total}
            </span>
          </div>

          <button
            type="button"
            onClick={onResetFilters}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            {t.resetFilters}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {/* Volltextsuche (ab Pro freigeschaltet) */}
          <div className="relative sm:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={filters.search}
              disabled={!hasSubscriberAccess}
              onChange={(e) => onUpdateFilter("search", e.target.value)}
              placeholder={hasSubscriberAccess ? t.searchPlaceholder : t.searchGuestLocked}
              aria-label={t.searchPlaceholder}
              className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-sm text-slate-900 disabled:cursor-not-allowed disabled:opacity-70"
            />
          </div>

          {/* Bundesland */}
          <select
            aria-label={t.allStates}
            value={filters.bundesland}
            onChange={(e) => onUpdateFilter("bundesland", e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
          >
            <option value="all">{t.allStates}</option>
            {Object.entries(t.states).map(([code, stateLabel]) => (
              <option key={code} value={code}>
                {stateLabel}
              </option>
            ))}
          </select>

          {/* Kategorie */}
          <select
            aria-label={t.allCategories}
            value={filters.klassifizierung}
            onChange={(e) => onUpdateFilter("klassifizierung", e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
          >
            <option value="all">{t.allCategories}</option>
            {rules.map((rule) => (
              <option key={rule.id} value={rule.name}>
                {t.categories[rule.name] ?? rule.name}
              </option>
            ))}
          </select>

          {/* Objekttyp */}
          <select
            aria-label={t.allObjectTypes}
            value={filters.objektTyp}
            onChange={(e) => onUpdateFilter("objektTyp", e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
          >
            <option value="all">{t.allObjectTypes}</option>
            {objektTypen.map((typ) => (
              <option key={typ.id} value={typ.id}>
                {typ.name}
              </option>
            ))}
          </select>

          {/* Preisbereich */}
          <select
            aria-label={t.colMarketValue}
            value={filters.priceRangeKey}
            onChange={(e) => onUpdateFilter("priceRangeKey", e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
          >
            {PRICE_RANGES.map((range) => (
              <option key={range.key} value={range.key}>
                {t.priceRanges[range.key] ?? range.key}
              </option>
            ))}
          </select>

          {/* Datumsbereich Von / Bis */}
          <div className="flex items-center gap-2">
            <input
              type="date"
              aria-label={t.dateFrom}
              value={filters.dateFrom}
              onChange={(e) => onUpdateFilter("dateFrom", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs text-slate-800"
            />
            <span className="text-slate-400">–</span>
            <input
              type="date"
              aria-label={t.dateTo}
              value={filters.dateTo}
              onChange={(e) => onUpdateFilter("dateTo", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs text-slate-800"
            />
          </div>

          {/* Sortierung */}
          <select
            aria-label="Sortierung"
            value={filters.sortBy}
            onChange={(e) => onUpdateFilter("sortBy", e.target.value as SortOption)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
          >
            <option value="termin_asc">{t.sortTerminAsc}</option>
            <option value="termin_desc">{t.sortTerminDesc}</option>
            <option value="price_asc">{t.sortPriceAsc}</option>
            <option value="price_desc">{t.sortPriceDesc}</option>
          </select>
        </div>
      </div>

      {/* Responsive Datentabelle */}
      <h2 id="all-foreclosures-caption" className="sr-only">
        {t.navForeclosures}
      </h2>
      <div
        tabIndex={0}
        role="region"
        aria-labelledby="all-foreclosures-caption"
        className="zvg-table-region"
      >
        {items.length === 0 && !loading ? (
          <div className="px-6 py-14 text-center">
            <h3 className="text-base font-semibold text-slate-900">{t.noResultsTitle}</h3>
            <p className="mt-1 text-sm text-slate-500">{t.noResultsText}</p>
          </div>
        ) : (
          <table className="zvg-data-table">
            <thead>
              <tr>
                <th scope="col">{t.colCaseNumber}</th>
                <th scope="col">{t.colDate}</th>
                <th scope="col">{t.colLocationCourt}</th>
                <th scope="col">{t.colCategory}</th>
                <th scope="col">{t.colMarketValue}</th>
                <th scope="col">{t.colDocuments}</th>
                <th scope="col">{t.colAction}</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => {
                const masked = isMaskedTeaser(item);
                const docCount = masked ? item.attachment_count : item.attachments.length;
                return (
                  <tr key={item.id}>
                    <th scope="row" className="font-mono text-xs">
                      <div className="flex flex-col gap-1">
                        <span className="inline-flex items-center gap-1.5">
                          {masked && <Lock className="h-3.5 w-3.5 text-amber-600" />}
                          {masked ? item.aktenzeichen_masked : item.aktenzeichen}
                        </span>
                        <span
                          className={`inline-flex w-fit rounded px-1.5 py-0.5 text-[11px] font-medium ${
                            item.status === "cancelled"
                              ? "bg-rose-100 text-rose-800"
                              : "bg-emerald-50 text-emerald-700"
                          }`}
                        >
                          {item.status === "cancelled" ? t.statusCancelled : t.statusScheduled}
                        </span>
                      </div>
                    </th>
                    <td data-label={t.colDate} className="font-mono text-xs">
                      {masked ? item.termin_month : `${item.termin_datum} ${item.termin_zeit ?? ""}`}
                    </td>
                    <td data-label={t.colLocationCourt}>
                      <div className="font-medium text-slate-900">
                        {masked
                          ? `${item.plz_region ?? ""} ${item.ort ?? ""}`
                          : `${item.plz ?? ""} ${item.ort ?? ""}`}
                      </div>
                      <div className="text-xs text-slate-500">
                        {masked
                          ? t.states[item.bundesland_code] ?? item.bundesland
                          : item.gericht}
                      </div>
                    </td>
                    <td data-label={t.colCategory}>
                      <div className="inline-flex rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-800">
                        {t.categories[item.klassifizierung] ?? item.klassifizierung}
                      </div>
                      <div className="mt-0.5 text-xs text-slate-500">{item.objekt_typ}</div>
                    </td>
                    <td data-label={t.colMarketValue} className="font-mono font-semibold text-slate-900">
                      {item.verkehrswert ?? "—"}
                    </td>
                    <td data-label={t.colDocuments}>
                      {docCount > 0 ? (
                        <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-700">
                          <FileText className="h-3.5 w-3.5 text-rose-600" />
                          {docCount}
                        </span>
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                    <td data-label={t.colAction}>
                      <button
                        type="button"
                        onClick={() => onInspectItem(item)}
                        className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                          masked
                            ? "bg-amber-50 text-amber-800 hover:bg-amber-100"
                            : "bg-brand text-white hover:bg-brand-hover"
                        }`}
                      >
                        {masked ? t.unlockDetailsBtn : t.viewDetailsBtn}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm">
          <span className="text-slate-600">
            {t.pageLabel} <strong>{filters.page}</strong> / {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={filters.page <= 1}
              onClick={() => onUpdateFilter("page", filters.page - 1)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
            >
              {t.prevPage}
            </button>
            <button
              type="button"
              disabled={filters.page >= totalPages}
              onClick={() => onUpdateFilter("page", filters.page + 1)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
            >
              {t.nextPage}
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
