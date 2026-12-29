"""Öffentliche Metadaten-, Tarif- und Statistik-Endpunkte (Lead-Magnet ohne Login)."""

from fastapi import APIRouter, Depends

from app.core.config import AppSettings, get_settings
from app.core.constants import BUNDESLAENDER, OBJEKT_TYPEN
from app.core.security import Principal, get_current_principal
from app.dependencies import get_repository
from app.domain.models import (
    ClassificationRule,
    StatisticsResponse,
    SubscriptionPlanInfo,
)
from app.repositories.base import DataRepository

router = APIRouter(tags=["public-meta"])


@router.get("/health")
async def get_health(settings: AppSettings = Depends(get_settings)) -> dict[str, str]:
    """Liveness- und Readiness-Endpunkt für Cloud Run Startup-/Liveness-Probes."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "repository": settings.repository_backend,
    }


@router.get("/auth/session")
async def get_session_info(
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Gibt die aktuell erkannte Rolle und Abo-Stufe des Nutzers zurück."""
    return principal


@router.get("/meta/bundeslaender")
async def list_bundeslaender() -> list[dict[str, str]]:
    """Liefert alle 16 deutschen Bundesländer mit offiziellem ZVG-Kürzel."""
    return [{"code": code, "name": name} for code, name in BUNDESLAENDER.items()]


@router.get("/meta/objekt-typen")
async def list_objekt_typen() -> list[dict[str, str]]:
    """Liefert alle offiziellen ZVG-Objekttypen."""
    return [{"id": obj_id, "name": name} for obj_id, name in OBJEKT_TYPEN.items()]


@router.get("/meta/plans", response_model=list[SubscriptionPlanInfo])
async def list_subscription_plans() -> list[SubscriptionPlanInfo]:
    """Liefert die 3 Monetarisierungs-Stufen (Gast, Pro inkl. 30d 0-€-Trial, Investor+)."""
    return [
        SubscriptionPlanInfo(
            tier_id="guest",
            title_de="Gast-Vorschau",
            title_uk="Гостьовий перегляд",
            monthly_price_eur=0.0,
            trial_days=0,
            requires_card=False,
            highlights_de=[
                "Bundesweite Marktstatistik & Kategorien",
                "Terminvorschau nach Bundesland, PLZ-Region & Monat",
                "Verkehrswert-Übersicht ohne Registrierung",
            ],
            highlights_uk=[
                "Загальна статистика ринку та категорії",
                "Попередній перегляд за землею, регіоном індексу та місяцем",
                "Огляд ринкової вартості без реєстрації",
            ],
        ),
        SubscriptionPlanInfo(
            tier_id="pro",
            title_de="Pro Subscriber",
            title_uk="Pro Підписка",
            monthly_price_eur=29.0,
            trial_days=30,
            requires_card=True,
            highlights_de=[
                "1. Monat 0,00 € (Kartenhinterlegung mit 3D-Secure, jederzeit 1-Klick kündbar)",
                "Volle Adressen, Aktenzeichen, Amtsgerichte & genaue Uhrzeiten",
                "Direktes PDF-Streaming amtlicher Bekanntmachungen & Gutachten",
                "Persönliche Favoriten inkl. dauerhafter PDF-Archivierung",
                "Sofort-Alerts per E-Mail & Telegram + .ics Kalenderexport",
            ],
            highlights_uk=[
                "1-й місяць 0,00 € (підтвердження картки 3D-Secure, скасування в 1 клік)",
                "Повні адреси, номери справ (Aktenzeichen), суди та точний час",
                "Прямий перегляд PDF офіційних оголошень та експертиз",
                "Обране з постійним архівуванням PDF-документів",
                "Миттєві сповіщення на Email і Telegram + експорт .ics",
            ],
        ),
        SubscriptionPlanInfo(
            tier_id="investor_plus",
            title_de="Investor+ KI",
            title_uk="Investor+ ШІ",
            monthly_price_eur=79.0,
            trial_days=30,
            requires_card=True,
            highlights_de=[
                "Alle Vorteile aus Pro inklusive",
                "Automatisierte Gemini-KI-Tiefenanalyse von PDF-Gutachten (Flächen, Altlasten, Abt. II)",
                "Täglicher E-Mail-Digest (Daily Digest) & historische Preisstatistiken",
                "Priorisierte Merklisten & Preisalarme",
            ],
            highlights_uk=[
                "Усі переваги тарифу Pro включено",
                "Автоматичний ШІ-аналіз PDF-експертиз Gemini (площі, обтяження Abt. II, ризики)",
                "Щоденний дайджест на Email та історична статистика цін",
                "Пріоритетні списки спостереження та цінові сигнали",
            ],
        ),
    ]


@router.get("/statistics", response_model=StatisticsResponse)
async def get_statistics(
    repo: DataRepository = Depends(get_repository),
) -> StatisticsResponse:
    """Öffentliche Aggregationsstatistik für das Dashboard."""
    return await repo.get_statistics()


@router.get("/classification-rules", response_model=list[ClassificationRule])
async def get_public_classification_rules(
    repo: DataRepository = Depends(get_repository),
) -> list[ClassificationRule]:
    """Öffentlicher Lesezugriff auf aktive Klassifizierungsregeln für die Filterauswahl."""
    return await repo.list_classification_rules()
