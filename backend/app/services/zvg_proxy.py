"""
Sicherer Backend-Streaming-Proxy für echte ZVG-Dokumentanhänge (PDFs).

Verhindert Reflected XSS / SSRF durch strikte Parameter-Validierung und löst das
Third-Party-Cookie-/Referer-Problem des ZVG-Portals durch eine serverseitige httpx-Session.
"""

import re
from fastapi import HTTPException, status
from fastapi.responses import StreamingResponse
import httpx

from app.core.constants import BUNDESLAENDER

DIGITS_ONLY_RE = re.compile(r"^\d{1,12}$")


def validate_zvg_identifiers(land_abk: str, zvg_id: str, file_id: str = "0") -> tuple[str, str, str]:
    """Prüft `land_abk`, `zvg_id` und `file_id` strikt gegen Whitelist und Ziffernformat."""
    clean_land = land_abk.strip().lower()
    clean_zvg = zvg_id.strip()
    clean_file = file_id.strip()

    if clean_land not in BUNDESLAENDER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ungültiger Bundesland-Code.",
        )
    if not DIGITS_ONLY_RE.match(clean_zvg):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ungültige ZVG-ID (nur Ziffern erlaubt).",
        )
    if not DIGITS_ONLY_RE.match(clean_file):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ungültige Datei-ID (nur Ziffern erlaubt).",
        )
    return clean_land, clean_zvg, clean_file


async def fetch_zvg_attachment_bytes(
    base_url: str,
    land_abk: str,
    zvg_id: str,
    file_id: str,
) -> tuple[bytes, str, str]:
    """
    Baut serverseitig die erforderliche ZVG-Such-/Detail-Kontextsession auf und lädt den Anhang.
    Gibt `(content_bytes, media_type, suggested_filename)` zurück.
    """
    clean_land, clean_zvg, clean_file = validate_zvg_identifiers(land_abk, zvg_id, file_id)
    portal = base_url.rstrip("/")
    search_url = f"{portal}/index.php?button=Suchen"
    detail_url = f"{portal}/index.php?button=showZvg&zvg_id={clean_zvg}&land_abk={clean_land}"
    file_url = (
        f"{portal}/index.php?button=showAnhang"
        f"&land_abk={clean_land}&file_id={clean_file}&zvg_id={clean_zvg}"
    )

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Referer": f"{portal}/index.php?button=Termine%20suchen",
    }

    async with httpx.AsyncClient(timeout=45.0, follow_redirects=True) as client:
        await client.post(
            search_url,
            data={"land_abk": clean_land, "ger_id": "0", "order_by": "2"},
            headers={**headers, "Content-Type": "application/x-www-form-urlencoded"},
        )
        await client.get(detail_url, headers={**headers, "Referer": search_url})
        doc_resp = await client.get(file_url, headers={**headers, "Referer": detail_url})

    if doc_resp.status_code != 200 or not doc_resp.content:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Dokument konnte vom ZVG-Portal nicht geladen werden.",
        )

    content_type = doc_resp.headers.get("content-type", "application/pdf").split(";")[0].strip()
    if "text/html" in content_type.lower() and not doc_resp.content.startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Das angeforderte Dokument ist im ZVG-Portal nicht mehr hinterlegt.",
        )

    filename = f"zvg_{clean_land}_{clean_zvg}_{clean_file}.pdf"
    return doc_resp.content, "application/pdf", filename


def build_pdf_streaming_response(content: bytes, filename: str) -> StreamingResponse:
    """Erzeugt eine sichere PDF-StreamingResponse mit gehärteten Security-Headern."""
    return StreamingResponse(
        iter([content]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=3600",
        },
    )
