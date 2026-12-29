"""CLI-Entrypoint für den geplanten Google Cloud Run Job (`python -m app.jobs.run_scraper`)."""

import asyncio
import logging
import sys

from app.core.config import get_settings
from app.dependencies import build_repository
from app.domain.models import AppNotification
from app.services.zvg_scraper import ZvgScraperService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def execute_scheduled_scrape() -> int:
    """Führt einen vollständigen Hintergrund-Abruf aller konfigurierten Bundesländer durch."""
    settings = get_settings()
    repo = build_repository(settings)
    scraper = ZvgScraperService(
        base_url=settings.zvg_base_url,
        max_concurrency=settings.scraper_max_concurrency,
    )

    sys_settings = await repo.get_settings()
    rules = await repo.list_classification_rules()

    logger.info(
        "Starte geplanten ZVG-Abruf für %d Bundesländer...",
        len(sys_settings.selected_bundeslaender),
    )
    records = await scraper.fetch_multiple_states(sys_settings.selected_bundeslaender, rules)
    new_count, updated_count = await repo.upsert_foreclosures_batch(records)

    logger.info(
        "ZVG-Job erfolgreich beendet: %d geprüft, %d neu, %d aktualisiert.",
        len(records),
        new_count,
        updated_count,
    )

    if new_count > 0 or updated_count > 0:
        await repo.add_notification(
            AppNotification(
                message=(
                    f"Automatischer ZVG-Job: {new_count} neue Termine, "
                    f"{updated_count} aktualisiert ({len(records)} geprüft)."
                ),
                type="success",
            )
        )
    return 0


def main() -> None:
    """Synchroner Startpunkt für Cloud Run Jobs."""
    exit_code = asyncio.run(execute_scheduled_scrape())
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
