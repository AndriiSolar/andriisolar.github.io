/**
 * 3-Stufen-Preisseite & echtes Firebase-Auth- + Telegram- + Stripe-Onboarding-Modal.
 */

import { useState, type FormEvent } from "react";
import {
  Check,
  CheckCircle2,
  CreditCard,
  ExternalLink,
  LogIn,
  MessageCircle,
  ShieldCheck,
} from "lucide-react";
import { NativeModalDialog } from "../../components/NativeModalDialog";
import { useLanguage } from "../../i18n/LanguageContext";
import {
  registerEmailPassword,
  signInEmailPassword,
  signInWithGooglePopup,
} from "../../lib/firebase";
import type {
  SubscriptionPlanInfo,
  TelegramVerificationInitResponse,
  UserProfileRecord,
  UserTier,
} from "../../types/api";

interface PricingSectionProps {
  plans: SubscriptionPlanInfo[];
  currentTier: UserTier;
  hasSubscriberAccess: boolean;
  onSelectTierForTrial: (tier: UserTier) => void;
  onCancelSubscription: () => void;
}

export function PricingSection({
  plans,
  currentTier,
  hasSubscriberAccess,
  onSelectTierForTrial,
  onCancelSubscription,
}: PricingSectionProps) {
  const { language, t } = useLanguage();

  return (
    <section className="space-y-8" aria-label={t.navPricing}>
      <div className="mx-auto max-w-2xl text-center">
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">{t.pricingHeading}</h1>
        <p className="mt-2 text-sm text-slate-600">{t.pricingSubheading}</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {plans.map((plan) => {
          const isPro = plan.tier_id === "pro";
          const isCurrent =
            currentTier === plan.tier_id ||
            (currentTier === "trial_pro" && plan.tier_id === "pro");
          const title = language === "uk" ? plan.title_uk : plan.title_de;
          const highlights = language === "uk" ? plan.highlights_uk : plan.highlights_de;

          return (
            <div
              key={plan.tier_id}
              className={`flex flex-col justify-between rounded-2xl border bg-white p-6 shadow-sm ${
                isPro ? "border-2 border-brand ring-4 ring-blue-50" : "border-slate-200"
              }`}
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold text-slate-900">{title}</h2>
                  {plan.trial_days > 0 && (
                    <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                      {plan.trial_days}d 0 €
                    </span>
                  )}
                </div>

                <div>
                  {plan.monthly_price_eur === 0 ? (
                    <div className="font-mono text-3xl font-bold text-slate-900">0 €</div>
                  ) : (
                    <div>
                      <div className="text-xs font-medium text-emerald-700">
                        {t.trialMonthFree}
                      </div>
                      <div className="font-mono text-3xl font-bold text-slate-900">
                        {plan.monthly_price_eur} €
                        <span className="text-sm font-normal text-slate-500">
                          {" "}
                          {t.perMonthAfterTrial}
                        </span>
                      </div>
                    </div>
                  )}
                </div>

                <ul className="space-y-2.5 text-sm text-slate-700">
                  {highlights.map((feat) => (
                    <li key={feat} className="flex items-start gap-2">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="mt-6 pt-4">
                {plan.tier_id === "guest" ? (
                  <div className="rounded-lg bg-slate-100 py-2.5 text-center text-xs font-semibold text-slate-600">
                    {t.tierBadgeGuest}
                  </div>
                ) : (
                  <button
                    type="button"
                    disabled={isCurrent}
                    onClick={() => onSelectTierForTrial(plan.tier_id)}
                    className={`w-full rounded-lg py-2.5 text-sm font-semibold transition-colors ${
                      isPro
                        ? "bg-brand text-white hover:bg-brand-hover"
                        : "bg-slate-900 text-white hover:bg-slate-800"
                    } disabled:opacity-50`}
                  >
                    {t.startTrialBtn}
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {hasSubscriberAccess && (
        <div className="flex justify-center">
          <button
            type="button"
            onClick={onCancelSubscription}
            className="rounded-lg border border-rose-300 bg-rose-50 px-4 py-2 text-xs font-semibold text-rose-800 hover:bg-rose-100"
          >
            {t.oneClickCancelBtn}
          </button>
        </div>
      )}
    </section>
  );
}

interface TrialOnboardingDialogProps {
  open: boolean;
  targetTier: UserTier;
  authenticated: boolean;
  userProfile: UserProfileRecord | null;
  telegramVerification: TelegramVerificationInitResponse | null;
  onClose: () => void;
  onSavePhoneAndInitTelegram: (phone: string) => Promise<TelegramVerificationInitResponse>;
  onConfirmTelegramSandbox: () => Promise<void>;
  onStartCheckout: (tier: "pro" | "investor_plus") => Promise<void>;
}

export function TrialOnboardingDialog({
  open,
  targetTier,
  authenticated,
  userProfile,
  telegramVerification,
  onClose,
  onSavePhoneAndInitTelegram,
  onConfirmTelegramSandbox,
  onStartCheckout,
}: TrialOnboardingDialogProps) {
  const { language, t } = useLanguage();
  const [authMode, setAuthMode] = useState<"login" | "register">("register");
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [phone, setPhone] = useState<string>(userProfile?.phone_number ?? "");
  const [busy, setBusy] = useState<boolean>(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const effectiveCheckoutTier: "pro" | "investor_plus" =
    targetTier === "investor_plus" ? "investor_plus" : "pro";

  const handleGoogleSignIn = async (): Promise<void> => {
    setBusy(true);
    setLocalError(null);
    try {
      await signInWithGooglePopup();
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : "Google-Anmeldung fehlgeschlagen");
    } finally {
      setBusy(false);
    }
  };

  const handleEmailAuth = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    setLocalError(null);
    try {
      if (authMode === "register") {
        await registerEmailPassword(email.trim(), password);
      } else {
        await signInEmailPassword(email.trim(), password);
      }
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : "Anmeldung fehlgeschlagen");
    } finally {
      setBusy(false);
    }
  };

  const handlePhoneSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setBusy(true);
    setLocalError(null);
    try {
      await onSavePhoneAndInitTelegram(phone.trim());
    } catch (err) {
      setLocalError(err instanceof Error ? err.message : "Rufnummer ungültig");
    } finally {
      setBusy(false);
    }
  };

  return (
    <NativeModalDialog
      open={open}
      title={t.onboardingTitle}
      closeLabel={t.closeBtn}
      onClose={onClose}
      maxWidthClass="max-w-lg"
    >
      <div className="space-y-5">
        <p className="text-sm text-slate-600">{t.onboardingDesc}</p>

        {localError && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800">
            {localError}
          </div>
        )}

        {/* Schritt 1: Firebase Authentication (Google oder E-Mail/Passwort) */}
        {!authenticated ? (
          <div className="space-y-4">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleGoogleSignIn()}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white py-2.5 text-sm font-semibold text-slate-900 shadow-sm hover:bg-slate-50 disabled:opacity-50"
            >
              <LogIn className="h-4 w-4 text-brand" />
              {language === "uk" ? "Увійти через Google" : "Mit Google anmelden"}
            </button>

            <div className="relative flex items-center py-1">
              <div className="flex-grow border-t border-slate-200" />
              <span className="mx-3 text-xs text-slate-400">
                {language === "uk" ? "або через Email" : "oder mit E-Mail"}
              </span>
              <div className="flex-grow border-t border-slate-200" />
            </div>

            <form onSubmit={(e) => void handleEmailAuth(e)} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700" htmlFor="auth-email">
                  {t.emailField}
                </label>
                <input
                  id="auth-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@andsolar.dev"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700" htmlFor="auth-pw">
                  {language === "uk" ? "Пароль (мін. 6 символів)" : "Passwort (min. 6 Zeichen)"}
                </label>
                <input
                  id="auth-pw"
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full rounded-lg bg-brand py-2.5 text-sm font-semibold text-white hover:bg-brand-hover disabled:opacity-50"
              >
                {authMode === "register"
                  ? language === "uk"
                    ? "Створити акаунт"
                    : "Konto erstellen"
                  : language === "uk"
                    ? "Увійти"
                    : "Anmelden"}
              </button>
            </form>

            <button
              type="button"
              onClick={() => setAuthMode((m) => (m === "register" ? "login" : "register"))}
              className="w-full text-center text-xs font-medium text-brand hover:underline"
            >
              {authMode === "register"
                ? language === "uk"
                  ? "Вже є акаунт? Увійти"
                  : "Bereits registriert? Hier anmelden"
                : language === "uk"
                  ? "Ще немає акаунту? Зареєструватися"
                  : "Noch kein Konto? Jetzt registrieren"}
            </button>
          </div>
        ) : userProfile?.role === "global_admin" ? (
          /* Global Admin hat sofort vollen Zugriff ohne Bezahlschranke */
          <div className="space-y-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
            <div className="flex items-center gap-2 font-bold">
              <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              Global Admin ({userProfile.email})
            </div>
            <p className="text-xs">
              {language === "uk"
                ? "Повний доступ Global Admin та Investor+ активовано автоматично."
                : "Voller Global-Admin- und Investor+-Zugriff wurde automatisch freigeschaltet."}
            </p>
            <button
              type="button"
              onClick={onClose}
              className="w-full rounded-lg bg-emerald-700 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
            >
              {t.closeBtn}
            </button>
          </div>
        ) : !userProfile?.phone_verified ? (
          /* Schritt 2: Mobilfunknummer & Kostenlose Telegram-Verifizierung */
          <div className="space-y-4">
            <div className="rounded-lg bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-800">
              ✓ {userProfile?.email}
            </div>

            <form onSubmit={(e) => void handlePhoneSubmit(e)} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700" htmlFor="trial-phone">
                  {t.phoneField}
                </label>
                <input
                  id="trial-phone"
                  type="tel"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+49 170 1234567"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
                <p className="mt-1 flex items-center gap-1.5 text-xs text-sky-700">
                  <MessageCircle className="h-3.5 w-3.5" />
                  {t.telegramVerifyHint}
                </p>
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full rounded-lg bg-sky-600 py-2.5 text-sm font-semibold text-white hover:bg-sky-700 disabled:opacity-50"
              >
                {language === "uk"
                  ? "Зберегти номер та отримати Telegram-код"
                  : "Rufnummer speichern & Telegram-Link erzeugen"}
              </button>
            </form>

            {telegramVerification && (
              <div className="space-y-2.5 rounded-xl border border-sky-200 bg-sky-50 p-3.5 text-xs">
                <a
                  href={telegramVerification.deep_link_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center justify-center gap-1.5 rounded-lg bg-sky-700 py-2 font-semibold text-white hover:bg-sky-800"
                >
                  Telegram @{telegramVerification.bot_username} öffnen
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
                {telegramVerification.sandbox_available && (
                  <button
                    type="button"
                    onClick={() => void onConfirmTelegramSandbox()}
                    className="w-full rounded-lg border border-sky-300 bg-white py-2 font-semibold text-sky-900 hover:bg-sky-100"
                  >
                    {language === "uk"
                      ? "Підтвердити номер у Sandbox-режимі"
                      : "Rufnummer im Sandbox-Modus bestätigen"}
                  </button>
                )}
              </div>
            )}
          </div>
        ) : (
          /* Schritt 3: 30-Tage-0,00-€-Trial freischalten (Stripe / Sandbox) */
          <div className="space-y-4">
            <div className="space-y-1 rounded-lg bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-800">
              <div>✓ {userProfile.email}</div>
              <div>✓ {userProfile.phone_number} (Telegram verifiziert)</div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
              <div className="flex items-center gap-2 font-semibold text-slate-900">
                <CreditCard className="h-4 w-4 text-brand" />
                Stripe SetupIntent • 0,00 € (30 Tage Trial – {effectiveCheckoutTier.toUpperCase()})
              </div>
              <p className="mt-1 flex items-center gap-1.5 text-slate-600">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                {t.cardVaultHint}
              </p>
            </div>

            <button
              type="button"
              disabled={busy}
              onClick={() => void onStartCheckout(effectiveCheckoutTier)}
              className="w-full rounded-lg bg-brand py-2.5 text-sm font-semibold text-white hover:bg-brand-hover disabled:opacity-50"
            >
              {t.activateSandboxTrialBtn}
            </button>
          </div>
        )}
      </div>
    </NativeModalDialog>
  );
}
