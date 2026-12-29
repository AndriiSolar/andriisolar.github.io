/**
 * DSGVO- & §-312k-BGB-Pflichtseiten-Templates (Impressum, Datenschutz, AGB, Widerruf & Kündigung).
 */

import { useLanguage } from "../../i18n/LanguageContext";
import type { LegalTopic } from "../../types/api";

interface LegalPagesSectionProps {
  topic: LegalTopic;
  onSelectTopic: (topic: LegalTopic) => void;
  onCancelSubscription: () => void;
}

export function LegalPagesSection({
  topic,
  onSelectTopic,
  onCancelSubscription,
}: LegalPagesSectionProps) {
  const { t } = useLanguage();

  return (
    <section className="mx-auto max-w-3xl space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-4">
        <TabBtn active={topic === "impressum"} onClick={() => onSelectTopic("impressum")} label={t.footerImpressum} />
        <TabBtn active={topic === "privacy"} onClick={() => onSelectTopic("privacy")} label={t.footerPrivacy} />
        <TabBtn active={topic === "terms"} onClick={() => onSelectTopic("terms")} label={t.footerTerms} />
        <TabBtn active={topic === "cancellation"} onClick={() => onSelectTopic("cancellation")} label={t.footerCancellation} />
      </div>

      {topic === "impressum" && (
        <article className="space-y-3 text-sm text-slate-700">
          <h1 className="text-xl font-bold text-slate-900">Impressum (§ 5 DDG)</h1>
          <p>
            <strong>Anbieterkennzeichnung (Vorlage vor Live-Gang vervollständigen):</strong>
            <br />
            ZVG Portal SaaS • Betreiberdaten, ladungsfähige Anschrift, E-Mail, Handelsregister & USt-IdNr.
          </p>
          <p>
            <strong>Haftungshinweis zu amtlichen Versteigerungsdaten:</strong> Alle angezeigten Termine stammen aus öffentlichen Bekanntmachungen der deutschen Amtsgerichte (zvg-portal.de). Maßgeblich sind ausschließlich die amtlichen Originalunterlagen des jeweiligen Vollstreckungsgerichts.
          </p>
        </article>
      )}

      {topic === "privacy" && (
        <article className="space-y-3 text-sm text-slate-700">
          <h1 className="text-xl font-bold text-slate-900">Datenschutzerklärung (DSGVO)</h1>
          <p>
            <strong>Verarbeitung in der EU (`europe-west3` Frankfurt):</strong> Anwendungsserver (Google Cloud Run), Datenbank (Cloud Firestore) und Dokumentenarchiv (Cloud Storage) werden ausschließlich im Rechenzentrum Frankfurt betrieben.
          </p>
          <p>
            <strong>Zahlungsabwicklung (PCI-DSS):</strong> Zahlungsdaten werden niemals auf unseren Servern gespeichert, sondern direkt über Stripe Payments Europe Ltd. mittels 3D-Secure verarbeitet.
          </p>
        </article>
      )}

      {topic === "terms" && (
        <article className="space-y-3 text-sm text-slate-700">
          <h1 className="text-xl font-bold text-slate-900">Allgemeine Geschäftsbedingungen (AGB)</h1>
          <p>
            <strong>30-Tage-Testzeitraum (0,00 €):</strong> Pro Nutzer und Zahlungsmittel wird einmalig ein kostenfreier 30-tägiger Testzeitraum gewährt. Wird das Abonnement vor Ablauf des Testzeitraums gekündigt, erfolgt keinerlei Abbuchung.
          </p>
          <p>
            <strong>Keine Rechts- oder Anlageberatung:</strong> Auch automatisierte KI-Zusammenfassungen im Tarif Investor+ stellen keine Rechts-, Steuer- oder Immobilienanlageberatung dar.
          </p>
        </article>
      )}

      {topic === "cancellation" && (
        <article className="space-y-4 text-sm text-slate-700">
          <h1 className="text-xl font-bold text-slate-900">
            Widerrufsbelehrung & Online-Kündigung (§ 312k BGB)
          </h1>
          <p>
            Verbraucher haben ein vierzehntägiges Widerrufsrecht. Darüber hinaus können Sie Ihr laufendes Test- oder Monatsabonnement jederzeit ohne Angabe von Gründen direkt hier elektronisch kündigen:
          </p>
          <button
            type="button"
            onClick={onCancelSubscription}
            className="rounded-lg bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-700"
          >
            {t.oneClickCancelBtn}
          </button>
        </article>
      )}
    </section>
  );
}

function TabBtn({
  active,
  onClick,
  label,
}: {
  active: boolean;
  onClick: () => void;
  label: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
        active ? "bg-brand text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
      }`}
    >
      {label}
    </button>
  );
}
