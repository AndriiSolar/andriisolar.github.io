/**
 * 3-Stufen-Preisseite & 0-€-Trial-Onboarding-Modal (Stripe SetupIntent + Telegram-Mobilverifizierung).
 */

import { useState, type FormEvent } from "react";
import { Check, CreditCard, MessageCircle, ShieldCheck } from "lucide-react";
import { NativeModalDialog } from "../../components/NativeModalDialog";
import { useLanguage } from "../../i18n/LanguageContext";
import type { SubscriptionPlanInfo, UserTier } from "../../types/api";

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
          const isCurrent = currentTier === plan.tier_id;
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
  onClose: () => void;
  onActivateSandbox: (tier: UserTier) => void;
}

export function TrialOnboardingDialog({
  open,
  targetTier,
  onClose,
  onActivateSandbox,
}: TrialOnboardingDialogProps) {
  const { t } = useLanguage();
  const [email, setEmail] = useState<string>("");
  const [phone, setPhone] = useState<string>("");

  const handleSubmit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    onActivateSandbox(targetTier === "investor_plus" ? "investor_plus" : "pro");
  };

  return (
    <NativeModalDialog
      open={open}
      title={t.onboardingTitle}
      closeLabel={t.closeBtn}
      onClose={onClose}
      maxWidthClass="max-w-lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <p className="text-sm text-slate-600">{t.onboardingDesc}</p>

        <div>
          <label className="block text-xs font-semibold text-slate-700" htmlFor="trial-email">
            {t.emailField}
          </label>
          <input
            id="trial-email"
            type="email"
            required
            autoFocus
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="name@domain.de"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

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
            placeholder="+49 170 0000000"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <p className="mt-1 flex items-center gap-1.5 text-xs text-sky-700">
            <MessageCircle className="h-3.5 w-3.5" />
            {t.telegramVerifyHint}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
          <div className="flex items-center gap-2 font-semibold text-slate-900">
            <CreditCard className="h-4 w-4 text-brand" />
            Stripe SetupIntent • 0,00 € (30 Tage Trial)
          </div>
          <p className="mt-1 flex items-center gap-1.5 text-slate-600">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            {t.cardVaultHint}
          </p>
        </div>

        <button
          type="submit"
          className="w-full rounded-lg bg-brand py-2.5 text-sm font-semibold text-white hover:bg-brand-hover"
        >
          {t.activateSandboxTrialBtn}
        </button>
      </form>
    </NativeModalDialog>
  );
}
