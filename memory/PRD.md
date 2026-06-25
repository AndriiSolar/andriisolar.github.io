# ZVG Portal Termin-Extraktor - PRD

## Original Problem Statement
Ich will ein Prozess der mir täglich von der Seite zvg-Portal.de neue Termine abfragt. Die Informationen daraus extrahiert klassifiziert und Termine erstellt.

### User Requirements
- Zwangsversteigerungen in allen 16 deutschen Bundesländern
- Anpassbare Klassifizierungskriterien (Standard: Immobilientyp)
- E-Mail Benachrichtigungen via Resend
- Regelbasierte Klassifizierung
- Benachrichtigungen in der App anzeigen
- Manuell per Button auslösen
- **UI mehrsprachig (Ukrainisch/Deutsch)**
- **Dokumenten-Links (PDF) für jeden Termin**
- **Ausführliche Objekt-Informationen im Detail-Panel**
- **Filter nach Preis, Typ, Bundesland, Suche**
- **Guter Kontrast im Detail-Panel**
- **Mobile responsive Design**

## Architecture

### Backend (FastAPI)
- **server.py**: Main API with endpoints for foreclosures, settings, notifications, classification rules
- **Web Scraper**: Fetches data from zvg-portal.de (falls back to demo data)
- **MongoDB**: Stores foreclosures, settings, notifications, classification rules
- **Resend Integration**: Email notifications for new foreclosures
- **ZVG Proxy Endpoints**: `/api/zvg-redirect` and `/api/zvg-document` for session-based portal access

### Frontend (React) - Bilingual UI (Ukrainian/German)
- **Dashboard View**: Statistics cards, recent foreclosures table
- **Termine View**: Full foreclosure list with extended filters (state, category, type, price, search)
  - Desktop: Table layout
  - Mobile: Card layout for better readability
- **Klassifizierung View**: Manage classification rules
- **Settings Dialog**: Configure states (all 16), email notifications, and **language selection**
- **Detail Sheet**: Slide-over panel with:
  - Basic foreclosure info (date, court, state, type) - improved contrast
  - **Market value in blue highlighted block**
  - Extended object details (accordion)
  - **PDF Document links** (Expert report, Exposé, Photos, Court documents)
  - Portal link
- **Mobile Features**:
  - Bottom navigation bar for mobile devices
  - Hidden sidebar on mobile (< 768px)
  - Responsive filter grid (2 columns on mobile)
  - Full-width detail sheet on mobile

### API Endpoints
- `GET /api/foreclosures` - List with filters (bundesland, objekt_typ, klassifizierung, price_min, price_max, search)
- `POST /api/fetch` - Trigger manual data fetch
- `GET /api/statistics` - Dashboard statistics
- `GET/PUT /api/settings` - Application settings
- `GET /api/notifications` - In-app notifications
- `GET/POST/PUT/DELETE /api/classification-rules` - Manage rules
- `GET /api/bundeslaender` - All 16 German states
- `GET /api/zvg-redirect` - Proxy for ZVG portal with session handling
- `GET /api/zvg-document` - Proxy for ZVG documents (PDF, photos)

## All 16 German States Supported
Baden-Württemberg, Bayern, Hessen, Rheinland-Pfalz, Thüringen, Sachsen, Nordrhein-Westfalen, Niedersachsen, Sachsen-Anhalt, Brandenburg, Berlin, Schleswig-Holstein, Mecklenburg-Vorpommern, Bremen, Hamburg, Saarland

## What's Been Implemented (December 2025)
- [x] Dashboard with statistics (total, by classification, by state)
- [x] Manual data fetch button
- [x] **Extended filtering** (state, category, type, price range, text search)
- [x] Detail sheet with **improved contrast** and **PDF document links**
- [x] Classification rules management
- [x] Settings for **all 16 states** selection
- [x] In-app notifications system
- [x] E-Mail configuration (Resend integration ready)
- [x] Demo data generation when live data unavailable
- [x] **Bilingual UI** (Ukrainian and German with language switcher)
- [x] **PDF Document links** (Gutachten, Exposé, Fotos, Gerichtsdokumente)
- [x] **Extended object details** (Wohnfläche, Grundstück, Zimmer, Baujahr, etc.)
- [x] **Price filter** with predefined ranges
- [x] **Search filter** (case number, court, city)
- [x] **ZVG Portal Proxy** for session-based link access (8-10 sec timeout)
- [x] **Mobile Responsive Design**:
  - Mobile bottom navigation
  - Card layout for foreclosures on mobile
  - Responsive filters (2-column grid)
  - Full-width detail sheet on mobile
- [x] **Language Selection** (Globe icon in header + Settings dialog)
- [x] **localStorage persistence** for language preference

## Technical Notes
- **MOCK DATA for Object Details**: ForeclosureDetail component generates randomized mock property metadata (rooms, year built, condition, etc.) - this is display-only and not from real data
- **Resend API**: Requires RESEND_API_KEY in backend/.env for email functionality
- **Document links**: Generated based on zvg_id extracted from foreclosure link - PDF format
- **ZVG Proxy**: Uses iframe technique with 4-6 second delay to establish session cookies before redirect
- **Language Storage**: Saved in localStorage as 'zvg-language' ('uk' or 'de')

## Prioritized Backlog

### P0 (Critical)
- None - MVP complete with mobile responsiveness and language support

### P1 (High Priority)
- Scheduled/automatic daily fetch (cron job)
- Export to ICS calendar file
- Date range filter

### P2 (Medium Priority)
- Google Calendar integration
- Saved filter presets
- PDF export of listings
- Refactor App.js into smaller components

### P3 (Nice to Have)
- Price alerts for specific ranges
- Watchlist for specific properties
- Historical price trends

## Next Tasks
1. Add Resend API key for email functionality
2. Implement scheduled automatic fetch (APScheduler)
3. Add ICS calendar export feature
4. Consider refactoring App.js (1900+ lines) into smaller component files
