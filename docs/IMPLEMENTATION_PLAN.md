# Implementierungs- & GCP-Migrationsplan: ZVG-Portal Multi-User-SaaS

> **Status:** Freigegeben – Phase 1 & Phase 2 auf Google Cloud (`europe-west3`) und `andsolar.dev` bereitgestellt am 29.12.2026  
> **Primäre Custom Domain (Cloud Domains / Cloud DNS):** https://andsolar.dev  
> **Firebase Hosting Fallback-URL:** https://zvg-portal-saas.web.app  
> **Cloud Run API-Service (`europe-west3`):** https://zvg-api-1095112282539.europe-west3.run.app  
> **GCP-Projekt:** `zvg-portal-saas` (Projektnummer `1095112282539`, Region `europe-west3`)
> **Git-Workflow:** Eigener Feature-Branch pro Implementierungsphase (`feat/phase-1-core-and-gcp`, `feat/phase-2-auth-stripe-andsolar-domain`) mit `--no-ff`-Merge in `main`

---

## 1. Zielbild & 3-Phasen-Rollout

Überführung des Prototypen in ein sicheres, DSGVO- und §-312k-BGB-konformes **Multi-User-SaaS** auf **Google Cloud (`europe-west3`, Frankfurt)**:

### Phase 1 – Security-Remediation, Backend/Scraper-Core v2 & Vite/TypeScript-UI (Abgeschlossen – bereit für GCP-Provisionierung)
- [x] **Repo- & Security-Bereinigung**:
  - Entfernen getrackter `.env`-Dateien (`backend/.env`, `frontend/.env`) sowie Altlasten (`.emergent/`, `commit.patch`, `.gitconfig`, `render.yaml`).
  - Härtung von `.gitignore`, Anlage von `.gcloudignore`, `firebase.json`, `firestore.indexes.json` und `backend/.env.example`.
- [x] **Modulares FastAPI-Backend (`backend/app/`)**:
  - Saubere Schichttrennung (`core`, `domain`, `repositories`, `services`, `api/v1`, `jobs`), PEP 8, durchgehende `type hints`, deutsche Docstrings.
  - Abstrakte Repository-Schicht (`base.py`) mit **Cloud Firestore Adapter** (`firestore_repo.py`) sowie lokalem **In-Memory-Repository** (`memory_repo.py`) für deterministische lokale Entwicklung & Tests bei `0 €` Fixkosten.
  - Serverseitiger TTL-Memory-Cache + Token-Suchindex (`< 5 ms` Filterantwortzeit).
  - Rollen- & Tier-Modell (`guest`, `trial_pro`, `pro`, `investor_plus`, `global_admin`) mit strikter DTO-Trennung (`ForeclosurePublicTeaser` maskiert vs. `ForeclosureDetail` voll).
- [x] **ZVG-Scraper Engine v2 & Sicherer PDF-Streaming-Proxy**:
  - Korrigierter HTML-Parser für `zvg-portal.de`: echte `zvg_id`, `land_abk`, `letzte Aktualisierung`, bereinigtes Aktenzeichen (`\xa0`-frei), saubere Amtsgerichtsnamen (Entfernung führender `"in "`-Präfixe für alle 16 Bundesländer).
  - Fehlerfreies Euro-Cent-Parsing (`verkehrswert_cents`, z. B. `746.000,--` -> `74600000` Cent) ohne 100x-Inflationsfehler.
  - Chronologische Datumssortierung (`termin_dt` ISO-Timestamp) + echter Datumsbereichsfilter (`date_from`, `date_to`) + Server-Side Pagination.
  - Extraktion echter Anhänge (`file_id` + Titel wie *Amtliche Bekanntmachung*, *Gutachten*, *Exposé*, *Fotos*) statt halluzinierter `anhession`-Parameter.
  - Detailseiten-Parser (`showZvg`) zur Erkennung echter Objektmerkmale und Terminaufhebungen (*"Termin wurde aufgehoben"*).
  - Serverseitiger Streaming-Proxy (`GET /api/v1/foreclosures/{id}/documents/{file_id}`) mit strikter Parameter-Validierung (kein XSS/SSRF) und serverseitiger `httpx`-Session (`Referer`-Handling).
  - `.ics`-Kalenderexport für Einzeltermine und gefilterte Listen.
  - Cloud-Run-Job-Entrypoint (`python -m app.jobs.run_scraper`) + Global-Admin-Endpunkt zur Anpassung des Scraping-Zeitplans.
- [x] **Vite 6 + React 19 + TypeScript (`strict`, kein `any`) Frontend (`frontend/`)**:
  - Ablösung von CRA/CRACO und des 1.894-Zeilen-Monolithen `App.js`, Bereinigung ungenutzter Abhängigkeiten & doppelter Font-Imports.
  - Vollständige Entfernung aller `Math.random()`-Fake-Objektdetails und unsicheren `blob:`-Iframe-Redirects.
  - Zweisprachige Oberfläche (**Ukrainisch** als Standard + **Deutsch**, mit Erhalt deutscher Rechtsbegriffe wie *Aktenzeichen* / *Amtsgericht*).
  - Öffentliche Gast-Ansicht (Statistik-Dashboard + maskierte Terminvorschau mit Upgrade-Banner *"1. Monat für 0 € testen"*) vs. freigeschaltete Subscriber-/Admin-Ansicht.
  - DSGVO- & §-312k-BGB-Pflichtseiten-Struktur (`/impressum`, `/datenschutz`, `/agb`, `/widerruf`, 1-Klick-Kündigungszugang).
- [x] **Lokale Test-Suite**:
  - `pytest`-Suite für Scraper-HTML-Fixtures, Euro-/Datums-Parser, Security/XSS-Schutz, Gast-Maskierung, Pagination, `.ics`-Export und API-Endpunkte.
  - Frontend `tsc --noEmit` (strikte Typprüfung), Komponenten-/Unit-Tests (`vitest`) und Produktions-Build (`vite build`).

### Phase 2 – Multi-User-Auth, Custom Domain `andsolar.dev` & 3-Stufen-Stripe-Monetarisierung (Abgeschlossen)
- [x] Custom Domain **`andsolar.dev`** in Firebase Hosting registriert und in Cloud DNS (`zone=andsolar-dev`, Projekt `project-34763e91-8157-45f7-8ba`) mit `A`-, Ownership-`TXT`- und ACME-`TXT`-Records konfiguriert.
- [x] Firebase Authentication (E-Mail/Passwort & Google Sign-In + `andsolar.dev` in Authorized Domains) live aktiviert; `andsolarfclub@gmail.com` als automatischer `global_admin` hinterlegt.
- [x] Persistente Firestore-Nutzerprofile (`users`) + kostenlose Mobilnummer-Verifizierung per Telegram-Bot (`/start <token>` Webhook + Sandbox-Bestätigung).
- [x] Stripe Billing Integration (Dual-Mode Sandbox -> Live): 30 Tage `0,00 €` Trial, `card.fingerprint`-Sperre gegen Mehrfach-Trials (`used_card_fingerprints`) und §-312k-BGB-1-Klick-Kündigung.
- [x] 3 Tiers live geschaltet: **Gast** -> **Pro** -> **Investor+**.

### Phase 3 – Smart Alerts, GCS-Favoriten-Archiv & Gemini-KI-Gutachtenanalyse
- [ ] Asynchroner Alert-Dispatcher (Resend E-Mail + Telegram Bot API: Sofort-Alerts & Daily Digest).
- [ ] Dauerhafte PDF-Archivierung im privaten GCS-Bucket (`gs://zvg-portal-saas-favorites`) ausschließlich bei Favoriten-Speicherung durch Subscriber.
- [ ] Strukturierte PDF-Gutachtenextraktion via Vertex AI / Gemini (`gemini-2.5-flash`) für `Investor+`, gecacht in Firestore inkl. Rechts-Disclaimer.

---

## 2. Zielarchitektur (`europe-west3`)

```mermaid
flowchart TD
    Visitor["Gast / Subscriber (Browser)"] -->|"HTTPS (Same-Origin)"| FH["Firebase Hosting (Vite + TS SPA)"]
    GH["andriisolar.github.io"] -->|"Automatische Weiterleitung"| FH
    FH -->|"Rewrite /api/**"| CR["Cloud Run Service: zvg-api (FastAPI)"]

    Visitor -->|"Login / JWT"| FAuth["Firebase Authentication"]
    CR -->|"RBAC & Tier-Check"| FAuth
    CR -->|"30d 0-EUR Trial, Webhook & 1-Klick-Kündigung"| Stripe["Stripe Billing (Sandbox -> Live)"]

    CS["Cloud Scheduler (06:00 Europe/Berlin, via Admin änderbar)"] -->|"OIDC Trigger"| CRJ["Cloud Run Job: zvg-scraper-job"]
    CR -->|"Global Admin: Cron-Update / Run"| CS

    CRJ -->|"Async Scraper (Semaphore=4)"| ZVG["zvg-portal.de"]
    CR -->|"PDF-Streaming-Proxy (Server-Session)"| ZVG

    CR -->|"Repository-Layer + Memory-Cache"| FS[("Cloud Firestore (europe-west3)")]
    CRJ -->|"WriteBatch Upsert"| FS

    CR -->|"PDF-Backup nur bei Favorit"| GCS[("Cloud Storage Bucket (Privat)")]
    CR -->|"Investor+ PDF-Dossier (gecacht)"| Gemini["Vertex AI / Gemini"]
    CRJ -->|"Neue Treffer"| Alerts["Alerts (Telegram Bot + Resend)"]
    SM["GCP Secret Manager"] -.->|"API Keys"| CR
    SM -.->|"API Keys"| CRJ
```

---

## 3. Verbindlicher 4-Stufen-`gcloud`-Bereitstellungsplan (Abgeschlossen am 29.12.2026)

Alle Infrastruktur-Ressourcen wurden in `europe-west3` (Frankfurt) bereitgestellt und live verifiziert:

1. **[x] Projekt & Billing**:
   - `zvg-portal-saas` (`1095112282539`) erstellt und mit `019CB9-7B42CD-B85B10` (*AndSolar-org-Rechnungskonto*) verknüpft (`cs-poc-uu2orwl48ufqy2d23qx5cou` entkoppelt).
2. **[x] APIs aktiviert**:
   - Cloud Run, Cloud Build, Artifact Registry, Firestore, Cloud Scheduler, Secret Manager, Cloud Storage, Identity Toolkit, Vertex AI, Firebase & Firebase Hosting.
3. **[x] Dedizierte Service Accounts & Least-Privilege IAM**:
   - `zvg-api-sa`, `zvg-scraper-sa`, `zvg-scheduler-sa` angelegt und minimal berechtigt.
4. **[x] Datenhaltung (`europe-west3`)**:
   - Firestore Native `(default)` in `europe-west3` (`freeTier: true`, Löschschutz aktiv, Composite-Indizes deployed).
   - Privater GCS-Bucket `gs://zvg-portal-saas-favorites` (`uniform-bucket-level-access`, `public-access-prevention`).
5. **[x] Compute, Scheduling & Edge-Hosting (`europe-west3`)**:
   - Cloud Run Service `zvg-api` (`https://zvg-api-1095112282539.europe-west3.run.app`)
   - Cloud Run Job `zvg-scraper-job` (erster Lauf `zvg-scraper-job-k4brq` erfolgreich: 120 Live-Termine in Firestore)
   - Cloud Scheduler HTTP-Job `zvg-daily-scrape` (`0 6 * * *`, `Europe/Berlin`, `ENABLED`)
   - Firebase Hosting (`https://zvg-portal-saas.web.app` mit Same-Origin Rewrite `/api/**` -> `zvg-api`)
