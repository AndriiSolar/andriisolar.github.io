/**
 * Verifiziertes Detail-Modal für Subscriber:
 * Zeigt ausschließlich echte Portalfelder (keinerlei Zufallsdaten!), echte PDF-Streams,
 * Favoriten-Speicherung inkl. GCS-Archiv-Option, ICS-Kalenderexport und Investor+-KI-Bereich.
 */

import { useState } from "react";
import {
  CalendarPlus,
  CheckCircle2,
  ExternalLink,
  FileDown,
  Sparkles,
  Star,
} from "lucide-react";
import { apiClient } from "../../api/client";
import { NativeModalDialog } from "../../components/NativeModalDialog";
import { useLanguage } from "../../i18n/LanguageContext";
import type { DemoSessionContext, FavoriteItem, ForeclosureRecord } from "../../types/api";

interface ForeclosureDetailDialogProps {
  record: ForeclosureRecord | null;
  session: DemoSessionContext;
  favorites: FavoriteItem[];
  onClose: () => void;
  onToggleFavorite: (foreclosureId: string, archivePdfs: boolean) => void;
  onDownloadIcs: (foreclosureId: string) => void;
  onUpgradeInvestorPlus: () => void;
}

export function ForeclosureDetailDialog({
  record,
  session,
  favorites,
  onClose,
  onToggleFavorite,
  onDownloadIcs,
  onUpgradeInvestorPlus,
}: ForeclosureDetailDialogProps) {
  const { t } = useLanguage();
  const [archivePdfs, setArchivePdfs] = useState<boolean>(true);

  if (!record) {
    return null;
  }

  const isFavorited = favorites.some((f) => f.foreclosure_id === record.id);
  const hasInvestorPlus =
    session.role === "global_admin" || session.tier === "investor_plus";

  return (
    <NativeModalDialog
      open={Boolean(record)}
      title={`${t.detailHeading} • ${record.aktenzeichen}`}
      closeLabel={t.closeBtn}
      onClose={onClose}
      maxWidthClass="max-w-3xl"
    >
      <div className="space-y-5">
        {/* Verifikations-Badge & Verkehrswert */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-slate-900 p-5 text-white">
          <div className="space-y-1">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
              <CheckCircle2 className="h-3.5 w-3.5" />
              {t.verifiedSourceBadge}
            </span>
            <div className="text-sm text-slate-300">
              {record.objekt_typ} • {t.states[record.bundesland_code] ?? record.bundesland}
            </div>
          </div>
          <div className="text-right">
            <div className="text-xs uppercase tracking-wider text-slate-400">
              {t.colMarketValue}
            </div>
            <div className="font-mono text-2xl font-bold text-white">
              {record.verkehrswert ?? "—"}
            </div>
          </div>
        </div>

        {/* Kerndaten */}
        <div className="grid grid-cols-1 gap-4 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-2">
          <DetailField
            label={t.colDate}
            value={`${record.termin_datum} ${record.termin_zeit ?? ""}`.trim()}
            mono
          />
          <DetailField label={t.courtLabel} value={record.gericht} />
          {record.adresse && <DetailField label={t.addressLabel} value={record.adresse} />}
          {record.details.flaeche_text && (
            <DetailField label={t.areaLabel} value={record.details.flaeche_text} mono />
          )}
          {record.details.grundbuch && (
            <DetailField label={t.grundbuchLabel} value={record.details.grundbuch} />
          )}
          {record.details.versteigerungsort && (
            <DetailField label={t.auctionRoomLabel} value={record.details.versteigerungsort} />
          )}
        </div>

        {record.details.termin_hinweis && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-800">
            {record.details.termin_hinweis}
          </div>
        )}

        {record.details.beschreibung_lang && (
          <div className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700">
            {record.details.beschreibung_lang}
          </div>
        )}

        {/* Echte PDF-Dokumente über den sicheren Backend-Streaming-Proxy */}
        <div className="space-y-2.5 rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="text-sm font-semibold text-slate-900">{t.documentsHeading}</h2>
          {record.attachments.length === 0 ? (
            <p className="text-sm text-slate-500">{t.noDocumentsAvailable}</p>
          ) : (
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {record.attachments.map((att) => (
                <a
                  key={att.file_id}
                  href={apiClient.getDocumentStreamUrl(record.id, att.file_id)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm font-medium text-slate-900 transition-colors hover:border-brand hover:bg-blue-50"
                >
                  <span className="flex items-center gap-2 truncate">
                    <FileDown className="h-4 w-4 shrink-0 text-rose-600" />
                    <span className="truncate">{att.label}</span>
                  </span>
                  {att.size_hint && (
                    <span className="ml-2 shrink-0 font-mono text-xs text-slate-500">
                      {att.size_hint}
                    </span>
                  )}
                </a>
              ))}
            </div>
          )}
        </div>

        {/* Favoriten & GCS-Archivierung */}
        <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-center sm:justify-between">
          <label className="flex items-center gap-2 text-xs text-slate-700">
            <input
              type="checkbox"
              checked={archivePdfs}
              onChange={(e) => setArchivePdfs(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-brand"
            />
            <span>{t.archivePdfCheckbox}</span>
          </label>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => onToggleFavorite(record.id, archivePdfs)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                isFavorited
                  ? "bg-amber-100 text-amber-900 hover:bg-amber-200"
                  : "border border-slate-300 bg-white text-slate-800 hover:bg-slate-100"
              }`}
            >
              <Star className="h-4 w-4" />
              {isFavorited ? t.removeFavoriteBtn : t.saveFavoriteBtn}
            </button>

            <button
              type="button"
              onClick={() => onDownloadIcs(record.id)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-hover"
            >
              <CalendarPlus className="h-4 w-4" />
              {t.downloadIcsBtn}
            </button>

            <a
              href={`https://www.zvg-portal.de/index.php?button=Termine%20suchen`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              ZVG-Portal <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>

        {/* Investor+ Gemini-KI-Gutachtenanalyse */}
        <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-sm font-bold text-indigo-950">
              <Sparkles className="h-4 w-4 text-indigo-600" />
              {t.aiAnalysisHeading}
            </div>
            {!hasInvestorPlus && (
              <button
                type="button"
                onClick={onUpgradeInvestorPlus}
                className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                Investor+ Upgrade
              </button>
            )}
          </div>
          {record.ai_analysis ? (
            <div className="mt-2 space-y-2 text-sm text-indigo-950">
              <p>{record.ai_analysis.zusammenfassung}</p>
              <p className="text-xs text-indigo-700">{record.ai_analysis.disclaimer}</p>
            </div>
          ) : (
            <p className="mt-1.5 text-xs text-indigo-900">{t.aiUpgradeHint}</p>
          )}
        </div>
      </div>
    </NativeModalDialog>
  );
}

function DetailField({
  label,
  value,
  mono = false,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div>
      <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
        {label}
      </div>
      <div className={`mt-0.5 text-sm font-medium text-slate-900 ${mono ? "font-mono" : ""}`}>
        {value}
      </div>
    </div>
  );
}
