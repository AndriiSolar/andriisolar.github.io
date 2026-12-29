/**
 * Gesetzlich konformer Footer mit Impressum, DSGVO, AGB, Widerruf & § 312k BGB 1-Klick-Kündigungsbutton.
 */

import { useLanguage } from "../i18n/LanguageContext";
import type { LegalTopic } from "../types/api";

interface FooterBarProps {
  hasSubscriberAccess: boolean;
  onOpenLegal: (topic: LegalTopic) => void;
  onCancelSubscription: () => void;
}

export function FooterBar({
  hasSubscriberAccess,
  onOpenLegal,
  onCancelSubscription,
}: FooterBarProps) {
  const { t } = useLanguage();

  return (
    <footer className="mt-12 border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 py-6 text-xs text-slate-500 sm:flex-row sm:px-6">
        <div>
          © {new Date().getFullYear()} ZVG Portal SaaS (andsolar.dev) • Google Cloud Frankfurt (europe-west3)
        </div>
        <nav aria-label="Rechtliche Informationen" className="flex flex-wrap items-center gap-4">
          <button
            type="button"
            onClick={() => onOpenLegal("impressum")}
            className="hover:text-slate-900 hover:underline"
          >
            {t.footerImpressum}
          </button>
          <button
            type="button"
            onClick={() => onOpenLegal("privacy")}
            className="hover:text-slate-900 hover:underline"
          >
            {t.footerPrivacy}
          </button>
          <button
            type="button"
            onClick={() => onOpenLegal("terms")}
            className="hover:text-slate-900 hover:underline"
          >
            {t.footerTerms}
          </button>
          <button
            type="button"
            onClick={() => onOpenLegal("cancellation")}
            className="hover:text-slate-900 hover:underline"
          >
            {t.footerCancellation}
          </button>
          {hasSubscriberAccess ? (
            <button
              type="button"
              onClick={onCancelSubscription}
              className="rounded border border-rose-200 bg-rose-50 px-2.5 py-1 font-semibold text-rose-700 hover:bg-rose-100"
            >
              {t.footerCancelSubscription}
            </button>
          ) : (
            <button
              type="button"
              onClick={() => onOpenLegal("cancellation")}
              className="font-medium text-slate-700 hover:text-slate-900 hover:underline"
            >
              {t.footerCancelSubscription}
            </button>
          )}
        </nav>
      </div>
    </footer>
  );
}
