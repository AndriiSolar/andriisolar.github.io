"""Endpunkte für Terminsuche (Gast-Maskierung vs. Vollzugriff), PDF-Streaming, ICS-Export & Favoriten."""

from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse

from app.core.config import AppSettings, get_settings
from app.core.security import Principal, get_current_principal, require_subscriber
from app.dependencies import get_repository
from app.domain.models import (
    FavoriteCreateRequest,
    FavoriteItem,
    ForeclosureFilterParams,
    ForeclosureRecord,
    ForeclosureStatus,
    PaginatedForeclosuresResponse,
    mask_foreclosure_for_guest,
)
from app.repositories.base import DataRepository
from app.services.ics_export import generate_ics_for_foreclosures
from app.services.zvg_proxy import (
    build_pdf_streaming_response,
    fetch_zvg_attachment_bytes,
)

router = APIRouter(tags=["foreclosures"])


@router.get("/foreclosures", response_model=PaginatedForeclosuresResponse)
async def list_foreclosures(
    bundesland: Optional[str] = Query(default=None, max_length=4),
    objekt_typ: Optional[str] = Query(default=None, max_length=4),
    klassifizierung: Optional[str] = Query(default=None, max_length=60),
    status_filter: Optional[ForeclosureStatus] = Query(default=None, alias="status"),
    date_from: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    date_to: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    price_min: Optional[int] = Query(default=None, ge=0),
    price_max: Optional[int] = Query(default=None, ge=0),
    search: Optional[str] = Query(default=None, max_length=80),
    sort_by: Literal["termin_asc", "termin_desc", "price_asc", "price_desc"] = Query(
        default="termin_asc"
    ),
    page: int = Query(default=1, ge=1, le=500),
    page_size: int = Query(default=25, ge=1, le=100),
    principal: Principal = Depends(get_current_principal),
    repo: DataRepository = Depends(get_repository),
) -> PaginatedForeclosuresResponse:
    """
    Liefert gefilterte und paginierte Zwangsversteigerungstermine.

    - Unregistrierte Gäste (`guest`) erhalten datensparsam maskierte `ForeclosurePublicTeaser`.
    - Aktive Subscriber (`trial_pro`, `pro`, `investor_plus`) und `global_admin` erhalten Volldaten.
    """
    # Für Gäste ist die Freitextsuche auf Orts-/Typ-Ebene beschränkt und Seitengröße limitiert
    effective_search = search if principal.has_subscriber_access else None

    filter_params = ForeclosureFilterParams(
        bundesland=bundesland,
        objekt_typ=objekt_typ,
        klassifizierung=klassifizierung,
        status=status_filter,
        date_from=date_from,
        date_to=date_to,
        price_min_eur=price_min,
        price_max_eur=price_max,
        search=effective_search,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )

    records, total, total_pages = await repo.list_foreclosures(filter_params)

    if principal.has_subscriber_access:
        items_out = list(records)
    else:
        items_out = [mask_foreclosure_for_guest(r) for r in records]

    return PaginatedForeclosuresResponse(
        items=items_out,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        viewer_tier=principal.tier,
        viewer_role=principal.role,
    )


@router.get("/foreclosures/export/ics")
async def export_filtered_ics(
    bundesland: Optional[str] = Query(default=None, max_length=4),
    klassifizierung: Optional[str] = Query(default=None, max_length=60),
    principal: Principal = Depends(require_subscriber),
    repo: DataRepository = Depends(get_repository),
) -> Response:
    """Exportiert bis zu 100 aktive Termine als RFC-5545 `.ics`-Kalenderdatei (nur Subscriber)."""
    _ = principal
    params = ForeclosureFilterParams(
        bundesland=bundesland,
        klassifizierung=klassifizierung,
        status="scheduled",
        page=1,
        page_size=100,
    )
    records, _, _ = await repo.list_foreclosures(params)
    ics_text = generate_ics_for_foreclosures(records)
    return Response(
        content=ics_text,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="zvg-termine.ics"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/foreclosures/{foreclosure_id}", response_model=ForeclosureRecord)
async def get_foreclosure_detail(
    foreclosure_id: str,
    principal: Principal = Depends(require_subscriber),
    repo: DataRepository = Depends(get_repository),
) -> ForeclosureRecord:
    """Liefert den vollständigen Datensatz inkl. Adresse, Aktenzeichen und echten Anhängen."""
    _ = principal
    record = await repo.get_foreclosure_by_id(foreclosure_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zwangsversteigerungstermin wurde nicht gefunden.",
        )
    return record


@router.get("/foreclosures/{foreclosure_id}/ics")
async def export_single_foreclosure_ics(
    foreclosure_id: str,
    principal: Principal = Depends(require_subscriber),
    repo: DataRepository = Depends(get_repository),
) -> Response:
    """Exportiert einen einzelnen ZVG-Termin als `.ics`-Kalendereintrag (nur Subscriber)."""
    _ = principal
    record = await repo.get_foreclosure_by_id(foreclosure_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zwangsversteigerungstermin wurde nicht gefunden.",
        )
    ics_text = generate_ics_for_foreclosures([record])
    safe_filename = f"zvg-termin-{record.land_abk}-{record.zvg_id}.ics"
    return Response(
        content=ics_text,
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/foreclosures/{foreclosure_id}/documents/{file_id}")
async def stream_foreclosure_document(
    foreclosure_id: str,
    file_id: str,
    principal: Principal = Depends(require_subscriber),
    repo: DataRepository = Depends(get_repository),
    settings: AppSettings = Depends(get_settings),
) -> StreamingResponse:
    """
    Sicherer PDF-Streaming-Proxy für echte ZVG-Anhänge (nur Subscriber).

    Prüft vorab, dass `file_id` tatsächlich zu diesem Termin gehört (kein Blind-Proxy / kein XSS).
    """
    _ = principal
    record = await repo.get_foreclosure_by_id(foreclosure_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zwangsversteigerungstermin wurde nicht gefunden.",
        )

    matching_attachment = next((a for a in record.attachments if a.file_id == file_id), None)
    if matching_attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dieser Dokumentanhang ist dem gewählten Termin nicht zugeordnet.",
        )

    pdf_bytes, _, filename = await fetch_zvg_attachment_bytes(
        base_url=settings.zvg_base_url,
        land_abk=record.land_abk,
        zvg_id=record.zvg_id,
        file_id=matching_attachment.file_id,
    )
    return build_pdf_streaming_response(pdf_bytes, filename)


@router.get("/favorites", response_model=list[FavoriteItem])
async def list_user_favorites(
    principal: Principal = Depends(require_subscriber),
    repo: DataRepository = Depends(get_repository),
) -> list[FavoriteItem]:
    """Liefert alle gespeicherten Favoriten des angemeldeten Subscribers."""
    uid = principal.uid or "anonymous-subscriber"
    return await repo.list_favorites(uid)


@router.post("/favorites", response_model=FavoriteItem, status_code=status.HTTP_201_CREATED)
async def add_user_favorite(
    payload: FavoriteCreateRequest,
    principal: Principal = Depends(require_subscriber),
    repo: DataRepository = Depends(get_repository),
) -> FavoriteItem:
    """Speichert einen Termin in den Favoriten und markiert optional PDFs für das GCS-Archiv."""
    record = await repo.get_foreclosure_by_id(payload.foreclosure_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Zwangsversteigerungstermin wurde nicht gefunden.",
        )

    uid = principal.uid or "anonymous-subscriber"
    planned_paths: list[str] = []
    if payload.archive_pdfs:
        planned_paths = [
            f"zvg/{record.land_abk}/{record.zvg_id}/{att.file_id}.pdf"
            for att in record.attachments
        ]

    favorite = FavoriteItem(
        user_uid=uid,
        foreclosure_id=record.id,
        archive_pdfs=payload.archive_pdfs,
        archived_gcs_paths=planned_paths,
        note=payload.note,
    )
    return await repo.add_favorite(favorite)


@router.delete("/favorites/{foreclosure_id}")
async def remove_user_favorite(
    foreclosure_id: str,
    principal: Principal = Depends(require_subscriber),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, str]:
    """Entfernt einen Termin aus den persönlichen Favoriten."""
    uid = principal.uid or "anonymous-subscriber"
    deleted = await repo.remove_favorite(uid, foreclosure_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Favorit wurde nicht gefunden.",
        )
    return {"status": "success"}
