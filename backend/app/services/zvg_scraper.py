"""
ZVG-Portal Scraper Engine v2.

Behebt alle identifizierten Parsing- und Performance-Schwachstellen des Alt-Systems:
- Exaktes Euro-Cent-Parsing (`746.000,--` -> `74600000` Cent, `250.000,50 €` -> `25000050` Cent).
- Chronologisches ISO-Datums-Parsing (`termin_iso`) + Erkennung aufgehobener Termine.
- Saubere Bereinigung von Amtsgerichtsnamen für alle 16 Bundesländer (z. B. `"in Bremen"` -> `"Amtsgericht Bremen"`).
- Extraktion echter Dokumentanhänge mit `file_id` und Kategorien statt halluzinierter `anhession`-Links.
- Kontrollierte Async-Parallelität über `asyncio.Semaphore`.
"""

import asyncio
import logging
import re
from typing import Optional
from bs4 import BeautifulSoup
import httpx

from app.core.constants import (
    BUNDESLAENDER,
    GERMAN_MONTHS,
    OBJEKT_TYPEN,
    OBJEKT_TYP_KEYWORDS,
)
from app.domain.models import (
    AttachmentCategory,
    ClassificationRule,
    ForeclosureParsedDetails,
    ForeclosureRecord,
    ForeclosureStatus,
    ZvgAttachment,
)

logger = logging.getLogger(__name__)

WHITESPACE_RE = re.compile(r"[\s\xa0]+")
GERMAN_AMOUNT_RE = re.compile(
    r"(?<!\d)(\d{1,3}(?:\.\d{3})+|\d{4,9})(?:,(\d{1,2}|--|–|-))?(?!\d)"
)
DATE_LONG_RE = re.compile(r"(\d{1,2})\.\s*([A-Za-zÄÖÜäöüß]+)\s*(\d{4})")
DATE_SHORT_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
TIME_RE = re.compile(r"(\d{1,2}:\d{2})\s*Uhr", re.IGNORECASE)
PORTAL_UPDATED_RE = re.compile(r"letzte\s+Aktualisierung\s+([0-9.\-:\s]+)", re.IGNORECASE)


def normalize_text(raw: str) -> str:
    """Ersetzt geschützte Leerzeichen (`\\xa0`) und mehrfache Whitespaces durch einfache Leerzeichen."""
    return WHITESPACE_RE.sub(" ", raw).strip()


def parse_verkehrswert_cents(raw_text: str) -> tuple[Optional[int], Optional[str]]:
    """
    Parst deutsche Verkehrswert-Angaben fehlerfrei in Euro-Cent und formatierten Anzeigetext.

    Beispiele:
    - `"746.000,--"` -> `(74600000, "746.000 €")`
    - `"250.000,50 €"` -> `(25000050, "250.000,50 €")`
    - `"1.250.000,00 EUR"` -> `(125000000, "1.250.000 €")`
    """
    cleaned = normalize_text(raw_text)
    if not cleaned:
        return None, None

    matches = list(GERMAN_AMOUNT_RE.finditer(cleaned))
    if not matches:
        return None, None

    # Bei zusammengesetzten Texten (z. B. Einzelwerte + Gesamtwert) den höchsten Betrag wählen
    best_cents: Optional[int] = None
    for match in matches:
        euros_part = match.group(1).replace(".", "")
        cents_part = match.group(2)
        try:
            euros = int(euros_part)
        except ValueError:
            continue

        if euros <= 0:
            continue

        cents = 0
        if cents_part and cents_part.isdigit():
            cents = int(cents_part.ljust(2, "0")[:2])

        total_cents = euros * 100 + cents
        if best_cents is None or total_cents > best_cents:
            best_cents = total_cents

    if best_cents is None:
        return None, None

    whole_eur = best_cents // 100
    rem_cents = best_cents % 100
    formatted_eur = f"{whole_eur:,}".replace(",", ".")
    if rem_cents == 0:
        display = f"{formatted_eur} €"
    else:
        display = f"{formatted_eur},{rem_cents:02d} €"

    return best_cents, display


def clean_amtsgericht(raw_court: str, bundesland_code: str) -> str:
    """
    Bereinigt Gerichtsnamen aus dem ZVG-Portal über alle 16 Bundesländer hinweg.

    Beispiele:
    - `"in Bremen"` -> `"Amtsgericht Bremen"`
    - `"Frankfurt am Main in Hessen"` -> `"Amtsgericht Frankfurt am Main"`
    """
    text = normalize_text(raw_court)
    for state_name in BUNDESLAENDER.values():
        suffix = f"in {state_name}"
        if text.lower() == suffix.lower():
            text = state_name
            break
        if text.lower().endswith(f" {suffix.lower()}"):
            text = text[: -(len(suffix) + 1)].strip()
            break

    if text.lower().startswith("in "):
        text = text[3:].strip()

    if not text:
        fallback_state = BUNDESLAENDER.get(bundesland_code, bundesland_code.upper())
        return f"Amtsgericht {fallback_state}"

    if not text.lower().startswith(("amtsgericht", "ag ")):
        return f"Amtsgericht {text}"
    return text


def parse_german_termin(
    raw_termin: str,
) -> tuple[str, Optional[str], Optional[str], ForeclosureStatus]:
    """
    Extrahiert Datum (`DD.MM.YYYY`), Uhrzeit, sortierbaren ISO-Zeitstempel (`YYYY-MM-DDTHH:MM:00`)
    und Terminstatus (`scheduled` vs. `cancelled`).
    """
    cleaned = normalize_text(raw_termin)
    lower = cleaned.lower()
    status: ForeclosureStatus = (
        "cancelled"
        if any(word in lower for word in ("aufgehoben", "entfällt", "abgesagt"))
        else "scheduled"
    )

    day: Optional[int] = None
    month: Optional[int] = None
    year: Optional[int] = None

    long_match = DATE_LONG_RE.search(cleaned)
    if long_match:
        day = int(long_match.group(1))
        month = GERMAN_MONTHS.get(long_match.group(2).lower())
        year = int(long_match.group(3))
    else:
        short_match = DATE_SHORT_RE.search(cleaned)
        if short_match:
            day = int(short_match.group(1))
            month = int(short_match.group(2))
            year = int(short_match.group(3))

    time_match = TIME_RE.search(cleaned)
    time_hhmm = time_match.group(1) if time_match else None
    if time_hhmm and len(time_hhmm.split(":")[0]) == 1:
        time_hhmm = f"0{time_hhmm}"

    termin_zeit = f"{time_hhmm} Uhr" if time_hhmm else None

    if day and month and year and 1 <= month <= 12 and 1 <= day <= 31:
        termin_datum = f"{day:02d}.{month:02d}.{year:04d}"
        iso_time = f"{time_hhmm}:00" if time_hhmm else "00:00:00"
        termin_iso = f"{year:04d}-{month:02d}-{day:02d}T{iso_time}"
        return termin_datum, termin_zeit, termin_iso, status

    return "", termin_zeit, None, status


def detect_objekt_typ_and_address(
    objekt_lage: str,
) -> tuple[str, str, Optional[str], Optional[str], Optional[str]]:
    """Extrahiert Objekttyp, Objekttyp-ID, Adresse, PLZ und Ort aus dem Feld `Objekt/Lage`."""
    cleaned = normalize_text(objekt_lage)
    if not cleaned:
        return "Sonstiges", "18", None, None, None

    parts = cleaned.split(":", 1)
    type_segment = parts[0].strip()
    address_segment = parts[1].strip() if len(parts) == 2 else cleaned

    objekt_typ_id = "18"
    lower_type = type_segment.lower()

    # Spezifische Wohnungsgröße erkennen, falls Zimmeranzahl genannt ist
    if "wohnung" in lower_type:
        rooms_match = re.search(r"(\d+)\s*(?:-\s*(\d+))?\s*zimmer", lower_type)
        if rooms_match:
            rooms = int(rooms_match.group(2) or rooms_match.group(1))
            if rooms <= 2:
                objekt_typ_id = "5"
            elif rooms <= 4:
                objekt_typ_id = "6"
            else:
                objekt_typ_id = "7"
        else:
            objekt_typ_id = "6"
    else:
        for keyword, candidate_id in OBJEKT_TYP_KEYWORDS:
            if keyword in lower_type:
                objekt_typ_id = candidate_id
                break

    objekt_typ = OBJEKT_TYPEN.get(objekt_typ_id, "Sonstiges")

    plz: Optional[str] = None
    ort: Optional[str] = None
    plz_match = re.search(r"\b(\d{5})\s+([^,;/]+)", address_segment)
    if plz_match:
        plz = plz_match.group(1)
        ort = normalize_text(plz_match.group(2))

    return objekt_typ, objekt_typ_id, address_segment or None, plz, ort


def categorize_attachment(label: str, href: str) -> AttachmentCategory:
    """Ordnet einen echten ZVG-Anhang anhand seines Titels einer Dokumentkategorie zu."""
    combined = f"{label} {href}".lower()
    if "bekanntmachung" in combined:
        return "bekanntmachung"
    if "gutachten" in combined or "verkehrswert" in combined:
        return "gutachten"
    if "expos" in combined:
        return "expose"
    if "foto" in combined or "bild" in combined or "showzvgfotos" in combined:
        return "fotos"
    return "sonstiges"


def classify_objekt_typ(objekt_typ_id: str, rules: list[ClassificationRule]) -> str:
    """Wendet aktive Klassifizierungsregeln auf eine Objekttyp-ID an."""
    for rule in rules:
        if rule.active and objekt_typ_id in rule.objekt_typ_ids:
            return rule.name
    return "Sonstiges"


def parse_search_results_html(
    html: str,
    bundesland_code: str,
    rules: list[ClassificationRule],
) -> list[ForeclosureRecord]:
    """
    Parst die HTML-Suchergebnisseite (`index.php?button=Suchen`) eines Bundeslandes.
    """
    code = bundesland_code.strip().lower()
    if code not in BUNDESLAENDER:
        return []

    soup = BeautifulSoup(html, "lxml")
    records: list[ForeclosureRecord] = []
    seen_zvg_ids: set[str] = set()

    detail_links = soup.find_all(
        "a",
        href=lambda h: bool(h and "showZvg" in str(h) and "zvg_id=" in str(h)),
    )

    for link in detail_links:
        href = normalize_text(str(link.get("href", "")))
        zvg_match = re.search(r"zvg_id=(\d+)", href)
        if not zvg_match:
            continue

        zvg_id = zvg_match.group(1)
        if zvg_id in seen_zvg_ids:
            continue
        seen_zvg_ids.add(zvg_id)

        raw_az = normalize_text(link.get_text(" ", strip=True))
        aktenzeichen = normalize_text(raw_az.replace("(Detailansicht)", ""))
        if not aktenzeichen:
            continue

        parent_row = link.find_parent("tr")
        if parent_row is None:
            continue

        row_text = normalize_text(parent_row.get_text(" ", strip=True))
        upd_match = PORTAL_UPDATED_RE.search(row_text)
        portal_updated_at = normalize_text(upd_match.group(1)) if upd_match else None

        gericht_raw = ""
        objekt_lage = ""
        verkehrswert_raw = ""
        termin_raw = ""
        attachments: list[ZvgAttachment] = []
        seen_file_ids: set[str] = set()

        current = parent_row
        while True:
            current = current.find_next_sibling("tr")
            if current is None or current.find("hr") is not None:
                break
            if current.find("a", href=lambda h: bool(h and "showZvg" in str(h) and "zvg_id=" in str(h))):
                break

            tds = current.find_all("td")
            if len(tds) >= 2:
                label = normalize_text(tds[0].get_text(" ", strip=True)).lower()
                value = normalize_text(tds[1].get_text(" ", strip=True))

                if "amtsgericht" in label:
                    gericht_raw = value
                elif "objekt" in label or "lage" in label:
                    objekt_lage = value
                elif "verkehrswert" in label:
                    verkehrswert_raw = value
                elif "termin" in label:
                    termin_raw = value

            for anchor in current.find_all("a", href=True):
                a_href = normalize_text(str(anchor.get("href", "")))
                if "showAnhang" not in a_href:
                    continue
                file_match = re.search(r"file_id=(\d+)", a_href)
                if not file_match:
                    continue
                file_id = file_match.group(1)
                if file_id in seen_file_ids:
                    continue
                seen_file_ids.add(file_id)

                a_label = normalize_text(anchor.get_text(" ", strip=True)) or f"Dokument {file_id}"
                size_match = re.search(r"\(([^)]*(?:KB|MB)[^)]*)\)", normalize_text(current.get_text(" ", strip=True)), re.IGNORECASE)
                attachments.append(
                    ZvgAttachment(
                        file_id=file_id,
                        label=a_label,
                        category=categorize_attachment(a_label, a_href),
                        size_hint=size_match.group(1) if size_match else None,
                    )
                )

        gericht = clean_amtsgericht(gericht_raw, code)
        termin_datum, termin_zeit, termin_iso, status = parse_german_termin(termin_raw)
        vw_cents, vw_display = parse_verkehrswert_cents(verkehrswert_raw)
        objekt_typ, objekt_typ_id, adresse, plz, ort = detect_objekt_typ_and_address(objekt_lage)
        klassifizierung = classify_objekt_typ(objekt_typ_id, rules)

        flaeche_match = re.search(r"(\d[\d.,]*\s*(?:m²|qm|ha))", objekt_lage, re.IGNORECASE)
        parsed_details = ForeclosureParsedDetails(
            flaeche_text=flaeche_match.group(1) if flaeche_match else None,
            beschreibung_lang=objekt_lage or None,
            termin_hinweis=termin_raw if status == "cancelled" else None,
        )

        records.append(
            ForeclosureRecord(
                id=f"{code}_{zvg_id}",
                zvg_id=zvg_id,
                land_abk=code,
                bundesland=BUNDESLAENDER[code],
                bundesland_code=code,
                aktenzeichen=aktenzeichen,
                gericht=gericht,
                status=status,
                termin_datum=termin_datum,
                termin_zeit=termin_zeit,
                termin_iso=termin_iso,
                adresse=adresse,
                plz=plz,
                ort=ort,
                objekt_typ=objekt_typ,
                objekt_typ_id=objekt_typ_id,
                klassifizierung=klassifizierung,
                verkehrswert=vw_display,
                verkehrswert_cents=vw_cents,
                beschreibung=objekt_lage or None,
                portal_updated_at=portal_updated_at,
                attachments=attachments,
                details=parsed_details,
            )
        )

    return records


def enrich_record_from_detail_html(record: ForeclosureRecord, detail_html: str) -> ForeclosureRecord:
    """Ergänzt echte Detailfelder (Grundbuch, Versteigerungsort, weitere PDFs) aus `showZvg`."""
    soup = BeautifulSoup(detail_html, "lxml")
    grundbuch: Optional[str] = record.details.grundbuch
    versteigerungsort: Optional[str] = record.details.versteigerungsort
    beschreibung_lang: Optional[str] = record.details.beschreibung_lang
    flaeche_text: Optional[str] = record.details.flaeche_text
    termin_hinweis: Optional[str] = record.details.termin_hinweis
    status: ForeclosureStatus = record.status

    attachments_by_id: dict[str, ZvgAttachment] = {a.file_id: a for a in record.attachments}

    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) >= 2:
            label = normalize_text(tds[0].get_text(" ", strip=True)).lower()
            val = normalize_text(tds[1].get_text(" ", strip=True))
            if "grundbuch" in label and val:
                grundbuch = val
            elif ("ort der versteigerung" in label or "versteigerungsort" in label or "saal" in label) and val:
                versteigerungsort = val
            elif "beschreibung" in label and val:
                beschreibung_lang = val
                area_match = re.search(r"(\d[\d.,]*\s*(?:m²|qm|ha))", val, re.IGNORECASE)
                if area_match and not flaeche_text:
                    flaeche_text = area_match.group(1)
            elif "termin" in label and any(w in val.lower() for w in ("aufgehoben", "entfällt")):
                status = "cancelled"
                termin_hinweis = val

    for anchor in soup.find_all("a", href=True):
        a_href = normalize_text(str(anchor.get("href", "")))
        if "showAnhang" not in a_href:
            continue
        file_match = re.search(r"file_id=(\d+)", a_href)
        if not file_match:
            continue
        file_id = file_match.group(1)
        if file_id not in attachments_by_id:
            a_label = normalize_text(anchor.get_text(" ", strip=True)) or f"Dokument {file_id}"
            attachments_by_id[file_id] = ZvgAttachment(
                file_id=file_id,
                label=a_label,
                category=categorize_attachment(a_label, a_href),
            )

    return record.model_copy(
        update={
            "status": status,
            "attachments": list(attachments_by_id.values()),
            "details": ForeclosureParsedDetails(
                grundbuch=grundbuch,
                flaeche_text=flaeche_text,
                versteigerungsort=versteigerungsort,
                beschreibung_lang=beschreibung_lang,
                termin_hinweis=termin_hinweis,
            ),
        }
    )


class ZvgScraperService:
    """Asynchroner Scraper-Service mit Semaphore-Drosselung für alle gewählten Bundesländer."""

    def __init__(self, base_url: str = "https://www.zvg-portal.de", max_concurrency: int = 4) -> None:
        self._base_url = base_url.rstrip("/")
        self._semaphore = asyncio.Semaphore(max_concurrency)

    async def fetch_state(
        self,
        bundesland_code: str,
        rules: list[ClassificationRule],
        http_client: httpx.AsyncClient,
    ) -> list[ForeclosureRecord]:
        """Ruft die Terminliste eines einzelnen Bundeslandes kontrolliert ab."""
        code = bundesland_code.strip().lower()
        if code not in BUNDESLAENDER:
            return []

        async with self._semaphore:
            try:
                response = await http_client.post(
                    f"{self._base_url}/index.php?button=Suchen",
                    data={"land_abk": code, "ger_id": "0", "order_by": "2"},
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                        "Referer": f"{self._base_url}/index.php?button=Termine%20suchen",
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                )
                if response.status_code != 200:
                    logger.warning("ZVG-Portal antwortete mit HTTP %s für %s", response.status_code, code)
                    return []
                return parse_search_results_html(response.text, code, rules)
            except Exception as exc:
                logger.error("Fehler beim Scraping von %s: %s", code, exc)
                return []

    async def fetch_multiple_states(
        self,
        state_codes: list[str],
        rules: list[ClassificationRule],
    ) -> list[ForeclosureRecord]:
        """Scraped mehrere Bundesländer parallelisiert über einen gemeinsamen Connection-Pool."""
        valid_codes = [c.strip().lower() for c in state_codes if c.strip().lower() in BUNDESLAENDER]
        if not valid_codes:
            return []

        async with httpx.AsyncClient(timeout=45.0, follow_redirects=True) as http_client:
            tasks = [self.fetch_state(code, rules, http_client) for code in valid_codes]
            batches = await asyncio.gather(*tasks)

        combined: list[ForeclosureRecord] = []
        for batch in batches:
            combined.extend(batch)
        return combined
