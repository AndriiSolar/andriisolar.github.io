"""RFC-5545-konformer iCalendar (`.ics`) Export für Zwangsversteigerungstermine."""

from datetime import datetime, timedelta, timezone
from app.domain.models import ForeclosureRecord


def _escape_ics_text(value: str) -> str:
    """Maskiert Sonderzeichen gemäß RFC 5545 Abschnitt 3.3.11."""
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def generate_ics_for_foreclosures(records: list[ForeclosureRecord]) -> str:
    """Erzeugt eine vollständige `.ics`-Kalenderdatei für einen oder mehrere ZVG-Termine."""
    now_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines: list[str] = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ZVG Portal SaaS//Termin-Extraktor//DE",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]

    for record in records:
        if not record.termin_iso or len(record.termin_iso) < 10:
            continue
        try:
            dt_start = datetime.fromisoformat(record.termin_iso)
        except ValueError:
            continue

        dt_end = dt_start + timedelta(hours=1, minutes=30)
        summary = f"ZVG: {record.objekt_typ} ({record.aktenzeichen})"
        if record.status == "cancelled":
            summary = f"[AUFGEHOBEN] {summary}"

        location_parts = [p for p in [record.gericht, record.adresse, record.ort] if p]
        location = ", ".join(location_parts)

        desc_parts = [
            f"Aktenzeichen: {record.aktenzeichen}",
            f"Amtsgericht: {record.gericht}",
            f"Objekttyp: {record.objekt_typ} ({record.klassifizierung})",
        ]
        if record.verkehrswert:
            desc_parts.append(f"Verkehrswert: {record.verkehrswert}")
        if record.adresse:
            desc_parts.append(f"Objektlage: {record.adresse}")

        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:zvg-{record.land_abk}-{record.zvg_id}@zvg-portal-saas",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART:{dt_start.strftime('%Y%m%dT%H%M%S')}",
                f"DTEND:{dt_end.strftime('%Y%m%dT%H%M%S')}",
                f"SUMMARY:{_escape_ics_text(summary)}",
                f"LOCATION:{_escape_ics_text(location)}",
                f"DESCRIPTION:{_escape_ics_text(chr(10).join(desc_parts))}",
                f"STATUS:{'CANCELLED' if record.status == 'cancelled' else 'CONFIRMED'}",
                "END:VEVENT",
            ]
        )

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
