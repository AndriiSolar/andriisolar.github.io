/**
 * Frontend-Integrationstests: Zweisprachigkeit (UK/DE), Gast-Maskierung & 0-€-Trial-Modal.
 */

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

beforeEach(() => {
  window.localStorage.clear();

  vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL) => {
    const url = String(input);

    if (url.includes("/statistics")) {
      return new Response(
        JSON.stringify({
          total: 2,
          scheduled_count: 2,
          cancelled_count: 0,
          by_classification: { Wohnhäuser: 1, Wohnungen: 1 },
          by_state: { Bremen: 1, Bayern: 1 },
          last_scrape_at: "2026-12-29T06:00:00Z",
        }),
        { status: 200 }
      );
    }

    if (url.includes("/meta/bundeslaender")) {
      return new Response(
        JSON.stringify([
          { code: "hb", name: "Bremen" },
          { code: "by", name: "Bayern" },
        ]),
        { status: 200 }
      );
    }

    if (url.includes("/meta/objekt-typen")) {
      return new Response(
        JSON.stringify([{ id: "4", name: "Mehrfamilienhaus" }]),
        { status: 200 }
      );
    }

    if (url.includes("/classification-rules")) {
      return new Response(
        JSON.stringify([{ id: "1", name: "Wohnhäuser", objekt_typ_ids: ["4"], active: true }]),
        { status: 200 }
      );
    }

    if (url.includes("/meta/plans")) {
      return new Response(
        JSON.stringify([
          {
            tier_id: "guest",
            title_de: "Gast-Vorschau",
            title_uk: "Гостьовий перегляд",
            monthly_price_eur: 0,
            trial_days: 0,
            requires_card: false,
            highlights_de: ["Vorschau"],
            highlights_uk: ["Прев'ю"],
          },
          {
            tier_id: "pro",
            title_de: "Pro Subscriber",
            title_uk: "Pro Підписка",
            monthly_price_eur: 29,
            trial_days: 30,
            requires_card: true,
            highlights_de: ["Volldaten"],
            highlights_uk: ["Повні дані"],
          },
        ]),
        { status: 200 }
      );
    }

    if (url.includes("/foreclosures")) {
      return new Response(
        JSON.stringify({
          items: [
            {
              id: "hb_4832",
              bundesland: "Bremen",
              bundesland_code: "hb",
              ort: "Bremen",
              plz_region: "28***",
              aktenzeichen_masked: "*** K ****/2024",
              termin_month: "01.2027",
              status: "scheduled",
              objekt_typ: "Mehrfamilienhaus",
              objekt_typ_id: "4",
              klassifizierung: "Wohnhäuser",
              verkehrswert: "746.000 €",
              verkehrswert_cents: 74600000,
              attachment_count: 1,
              has_gutachten: false,
              is_masked: true,
            },
          ],
          total: 1,
          page: 1,
          page_size: 25,
          total_pages: 1,
          viewer_tier: "guest",
          viewer_role: "user",
        }),
        { status: 200 }
      );
    }

    return new Response(JSON.stringify([]), { status: 200 });
  });
});

describe("ZVG Portal SaaS Frontend", () => {
  it("rendert standardmäßig auf Ukrainisch mit maskierter Gast-Vorschau und schaltet sauber auf Deutsch um", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("*** K ****/2024")).toBeInTheDocument();
    });

    // Standard Ukrainisch aktiv
    expect(screen.getByText("ZVG Екстрактор термінів")).toBeInTheDocument();
    expect(screen.getByText("746.000 €")).toBeInTheDocument();

    // Umschalten auf Deutsch
    fireEvent.click(screen.getByRole("button", { name: "DEU" }));
    expect(screen.getByText("ZVG Termin-Extraktor")).toBeInTheDocument();
    expect(document.documentElement.lang).toBe("de");

    // Klick auf gesperrten Gast-Termin öffnet das 30-Tage-0-€-Onboarding-Dialogfenster
    fireEvent.click(screen.getByRole("button", { name: "Für 0 € freischalten" }));
    expect(
      screen.getByText("30-Tage-Vollzugang für 0,00 € aktivieren")
    ).toBeInTheDocument();
  });
});
