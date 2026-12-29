"""Streng geschützte Global-Admin-Endpunkte für Scraper-Steuerung, Cron-Zeitplan, Regeln & Settings."""

import logging
import re
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import AppSettings, get_settings
from app.core.security import Principal, require_global_admin
from app.dependencies import get_repository, get_scraper_service
from app.domain.models import (
    AppNotification,
    ClassificationRule,
    ClassificationRuleUpsert,
    FetchStatusResponse,
    SystemSettings,
    SystemSettingsUpdate,
    UserProfileRecord,
)
from app.repositories.base import DataRepository
from app.services.zvg_scraper import ZvgScraperService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["global-admin"])

CRON_EXPRESSION_RE = re.compile(r"^(\S+\s+){4}\S+$")


def _try_sync_cloud_scheduler(cron_schedule: str, settings: AppSettings) -> None:
    """Aktualisiert in der Produktionsumgebung den Cloud-Scheduler-Job auf das neue Intervall."""
    if settings.app_env != "production":
        return
    try:
        from google.cloud import scheduler_v1

        client = scheduler_v1.CloudSchedulerClient()
        job_path = client.job_path(
            settings.gcp_project_id,
            settings.gcp_location,
            settings.cloud_scheduler_job_name,
        )
        job = client.get_job(name=job_path)
        job.schedule = cron_schedule
        client.update_job(job=job, update_mask={"paths": ["schedule"]})
        logger.info("Cloud Scheduler Job %s auf '%s' aktualisiert.", job_path, cron_schedule)
    except Exception as exc:
        logger.warning("Cloud-Scheduler-Update konnte nicht angewendet werden: %s", exc)


@router.post("/fetch", response_model=FetchStatusResponse)
async def trigger_manual_scrape(
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
    scraper: ZvgScraperService = Depends(get_scraper_service),
) -> FetchStatusResponse:
    """Startet einen parallelen Live-Abruf für alle aktivierten Bundesländer (nur Global-Admin)."""
    _ = principal
    sys_settings = await repo.get_settings()
    rules = await repo.list_classification_rules()

    fetched = await scraper.fetch_multiple_states(sys_settings.selected_bundeslaender, rules)
    new_count, updated_count = await repo.upsert_foreclosures_batch(fetched)

    if new_count > 0 or updated_count > 0:
        await repo.add_notification(
            AppNotification(
                message=(
                    f"ZVG-Abruf abgeschlossen: {new_count} neue Termine, "
                    f"{updated_count} aktualisierte Termine ({len(fetched)} geprüft)."
                ),
                type="success",
            )
        )

    return FetchStatusResponse(
        status="success",
        message=f"Abruf abgeschlossen: {new_count} neu, {updated_count} aktualisiert.",
        new_count=new_count,
        updated_count=updated_count,
        total_processed=len(fetched),
    )


@router.delete("/foreclosures")
async def delete_all_foreclosures(
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, object]:
    """Löscht alle gespeicherten Termine (strikt geschützt durch Global-Admin-RBAC)."""
    _ = principal
    deleted_count = await repo.clear_all_foreclosures()
    return {"status": "success", "deleted_count": deleted_count}


@router.get("/settings", response_model=SystemSettings)
async def get_admin_settings(
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> SystemSettings:
    """Liest die globalen Systemeinstellungen inkl. Cron-Ausdruck."""
    _ = principal
    return await repo.get_settings()


@router.put("/settings", response_model=SystemSettings)
async def update_admin_settings(
    payload: SystemSettingsUpdate,
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
    app_settings: AppSettings = Depends(get_settings),
) -> SystemSettings:
    """Aktualisiert Bundesländer-Auswahl, Cron-Intervall und globale Benachrichtigungsoptionen."""
    _ = principal
    current = await repo.get_settings()
    updates = payload.model_dump(exclude_none=True)

    if "cron_schedule" in updates:
        cron_val = str(updates["cron_schedule"]).strip()
        if not CRON_EXPRESSION_RE.match(cron_val):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Ungültiger 5-Feld-Cron-Ausdruck (Beispiel: '0 6 * * *').",
            )
        updates["cron_schedule"] = cron_val
        _try_sync_cloud_scheduler(cron_val, app_settings)

    merged = SystemSettings.model_validate({**current.model_dump(), **updates})
    return await repo.update_settings(merged)


@router.post(
    "/classification-rules",
    response_model=ClassificationRule,
    status_code=status.HTTP_201_CREATED,
)
async def create_rule(
    payload: ClassificationRuleUpsert,
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> ClassificationRule:
    """Erstellt eine neue Klassifizierungsregel (nur Global-Admin)."""
    _ = principal
    rule = ClassificationRule(**payload.model_dump())
    return await repo.save_classification_rule(rule)


@router.put("/classification-rules/{rule_id}", response_model=ClassificationRule)
async def update_rule(
    rule_id: str,
    payload: ClassificationRuleUpsert,
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> ClassificationRule:
    """Aktualisiert eine bestehende Klassifizierungsregel (nur Global-Admin)."""
    _ = principal
    existing = await repo.list_classification_rules()
    if not any(r.id == rule_id for r in existing):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Klassifizierungsregel wurde nicht gefunden.",
        )
    updated = ClassificationRule(id=rule_id, **payload.model_dump())
    return await repo.save_classification_rule(updated)


@router.delete("/classification-rules/{rule_id}")
async def delete_rule(
    rule_id: str,
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, str]:
    """Löscht eine Klassifizierungsregel (nur Global-Admin)."""
    _ = principal
    deleted = await repo.delete_classification_rule(rule_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Klassifizierungsregel wurde nicht gefunden.",
        )
    return {"status": "success"}


@router.get("/notifications", response_model=list[AppNotification])
async def list_admin_notifications(
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> list[AppNotification]:
    """Liefert die Systembenachrichtigungen für das Admin-Dashboard."""
    _ = principal
    return await repo.list_notifications()


@router.put("/notifications/read-all")
async def mark_all_read(
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, object]:
    """Markiert alle Systembenachrichtigungen als gelesen."""
    _ = principal
    count = await repo.mark_all_notifications_read()
    return {"status": "success", "updated_count": count}


@router.delete("/notifications")
async def clear_all_notifications(
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, object]:
    """Löscht alle Systembenachrichtigungen."""
    _ = principal
    count = await repo.clear_notifications()
    return {"status": "success", "deleted_count": count}


@router.get("/users", response_model=list[UserProfileRecord])
async def list_registered_users(
    principal: Principal = Depends(require_global_admin),
    repo: DataRepository = Depends(get_repository),
) -> list[UserProfileRecord]:
    """Liefert dem Global Admin eine Übersicht aller registrierten Nutzer und Abo-Stufen."""
    _ = principal
    return await repo.list_users()
