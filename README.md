# ZVG Portal Multi-User-SaaS

Plattform zur Extraktion, Klassifizierung, Dokumenten-Archivierung und Analyse amtlicher Immobilien-Zwangsversteigerungstermine aus allen 16 deutschen Bundesländern (`zvg-portal.de`).

Der vollständige Architektur- und Rollout-Plan ist unter [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) hinterlegt.

## Architektur (Phase 1 abgeschlossen)

- **Backend (`backend/`)**: Python 3.11/3.12, FastAPI, Pydantic v2, Cloud Firestore Adapter (`0 €` Fixkosten / Scale-to-Zero) + In-Memory-Adapter, ZVG-Scraper Engine v2, sicherer PDF-Streaming-Proxy, RFC-5545 `.ics`-Export, RBAC für 3 Monetarisierungs-Stufen (`guest`, `pro` inkl. 30d `0 €` Trial, `investor_plus`) + `global_admin`.
- **Frontend (`frontend/`)**: Vite 6, React 19, TypeScript (`strict: true`), Tailwind CSS, zweisprachiges UI (**Ukrainisch** / **Deutsch**), DSGVO- & §-312k-BGB-Pflichtseiten.
- **Ziel-Infrastruktur (`europe-west3`, Frankfurt)**: Firebase Hosting (Same-Origin Rewrite `/api/**`) + Cloud Run Service (`zvg-api`) + Cloud Run Job (`zvg-scraper-job`) + Cloud Scheduler + Cloud Firestore + Cloud Storage + Secret Manager.

## Lokale Entwicklung & Tests

### Backend starten & testen
```powershell
cd backend
uv venv .venv
uv pip install -r requirements.txt --python .venv\Scripts\python.exe
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### Frontend starten & verifizieren
```powershell
cd frontend
npm install
npm run typecheck
npm run test
npm run build
npm run dev
```
