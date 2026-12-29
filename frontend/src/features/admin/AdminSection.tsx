/**
 * Global-Admin-Steuerung für Live-Scraping, Cron-Intervall, Bundesländer & registrierte Nutzer.
 */

import { useEffect, useState } from "react";
import { Play, Save, Users } from "lucide-react";
import { useLanguage } from "../../i18n/LanguageContext";
import type { AppNotification, SystemSettings, UserProfileRecord } from "../../types/api";

interface AdminSectionProps {
  settings: SystemSettings | null;
  notifications: AppNotification[];
  users: UserProfileRecord[];
  scraping: boolean;
  onTriggerScrape: () => void;
  onSaveSettings: (
    updates: Partial<
      Pick<
        SystemSettings,
        "selected_bundeslaender" | "cron_schedule" | "email_notifications_enabled" | "notification_email"
      >
    >
  ) => void;
}

export function AdminSection({
  settings,
  notifications,
  users,
  scraping,
  onTriggerScrape,
  onSaveSettings,
}: AdminSectionProps) {
  const { t } = useLanguage();
  const [cronSchedule, setCronSchedule] = useState<string>("0 6 * * *");
  const [selectedStates, setSelectedStates] = useState<string[]>([]);

  useEffect(() => {
    if (settings) {
      setCronSchedule(settings.cron_schedule);
      setSelectedStates(settings.selected_bundeslaender);
    }
  }, [settings]);

  const toggleState = (code: string): void => {
    setSelectedStates((prev) =>
      prev.includes(code)
        ? prev.length > 1
          ? prev.filter((c) => c !== code)
          : prev
        : [...prev, code]
    );
  };

  return (
    <section className="space-y-6" aria-label={t.adminHeading}>
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5">
        <div>
          <h1 className="text-xl font-bold text-slate-900">{t.adminHeading}</h1>
          <p className="text-xs text-slate-500">
            andsolar.dev • Google Cloud Run Job + Cloud Scheduler (`europe-west3`)
          </p>
        </div>

        <button
          type="button"
          disabled={scraping}
          onClick={onTriggerScrape}
          className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
        >
          <Play className="h-4 w-4" />
          {scraping ? t.scrapingActive : t.triggerScrapeBtn}
        </button>
      </div>

      {/* Registrierte Nutzer & Abonnenten */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Users className="h-4 w-4 text-brand" />
          Registrierte Nutzer & Abonnenten ({users.length})
        </h2>
        {users.length === 0 ? (
          <p className="text-xs text-slate-500">Noch keine Nutzerprofile erfasst.</p>
        ) : (
          <div className="zvg-table-region">
            <table className="zvg-data-table">
              <thead>
                <tr>
                  <th scope="col">E-Mail</th>
                  <th scope="col">Rolle</th>
                  <th scope="col">Tarif</th>
                  <th scope="col">Mobil / Telegram</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.uid}>
                    <th scope="row" className="text-xs">
                      {u.email ?? u.uid}
                    </th>
                    <td className="text-xs">{u.role}</td>
                    <td className="font-mono text-xs font-semibold">{u.tier}</td>
                    <td className="text-xs">
                      {u.phone_number ?? "—"}{" "}
                      {u.phone_verified ? "✓" : ""}
                    </td>
                    <td className="text-xs">{u.subscription_status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Cron-Zeitplan & Bundesländer */}
      <div className="space-y-5 rounded-xl border border-slate-200 bg-white p-5">
        <div className="max-w-md">
          <label htmlFor="admin-cron" className="block text-sm font-semibold text-slate-800">
            {t.cronScheduleLabel}
          </label>
          <input
            id="admin-cron"
            type="text"
            value={cronSchedule}
            onChange={(e) => setCronSchedule(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm"
          />
        </div>

        <div>
          <div className="mb-2 text-sm font-semibold text-slate-800">{t.allStates}</div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {Object.entries(t.states).map(([code, label]) => (
              <label
                key={code}
                className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs"
              >
                <input
                  type="checkbox"
                  checked={selectedStates.includes(code)}
                  onChange={() => toggleState(code)}
                  className="h-4 w-4 rounded border-slate-300 text-brand"
                />
                <span>{label}</span>
              </label>
            ))}
          </div>
        </div>

        <button
          type="button"
          onClick={() =>
            onSaveSettings({
              cron_schedule: cronSchedule,
              selected_bundeslaender: selectedStates,
            })
          }
          className="inline-flex items-center gap-2 rounded-lg bg-brand px-4 py-2 text-sm font-semibold text-white hover:bg-brand-hover"
        >
          <Save className="h-4 w-4" />
          {t.saveSettingsBtn}
        </button>
      </div>

      {notifications.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">System-Protokoll</h2>
          <ul className="space-y-2 text-xs text-slate-700">
            {notifications.map((n) => (
              <li key={n.id} className="rounded-lg bg-slate-50 px-3 py-2">
                <span className="font-medium">{n.message}</span>{" "}
                <span className="text-slate-400">({n.created_at})</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
