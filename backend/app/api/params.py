"""Validation des paramètres de l'API : toute valeur refusée donne une erreur 422."""

from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import HTTPException

from ..domain.parsing import DEVICE_ID_PATTERN
from ..domain.timeutils import now_utc, to_iso

Period = Literal["1h", "6h", "24h", "7d", "30d"]
PERIOD_DURATIONS: dict[str, timedelta] = {
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}
DEFAULT_PERIOD = "24h"

MAX_CUSTOM_RANGE = timedelta(days=31)
MAX_DEVICES_PER_REQUEST = 50

#: Nom de grandeur : jusqu'à 5 niveaux séparés par des points, ex. « env.co2 ».
METRIC_PATTERN = r"^[A-Za-z0-9_]{1,64}(\.[A-Za-z0-9_]{1,64}){0,4}$"


def resolve_range(
    period: Period | None, start: datetime | None, end: datetime | None
) -> tuple[str, str]:
    """(début, fin) au format stocké : période prédéfinie, ou personnalisée si ``start``."""
    if start is None:
        end_time = now_utc()
        return to_iso(end_time - PERIOD_DURATIONS[period or DEFAULT_PERIOD]), to_iso(end_time)

    start = _assume_utc(start)
    end = _assume_utc(end) if end is not None else now_utc()
    if end <= start:
        raise HTTPException(422, "La fin de la période doit être postérieure à son début")
    if end - start > MAX_CUSTOM_RANGE:
        raise HTTPException(422, "Une période personnalisée est limitée à 31 jours")
    return to_iso(start), to_iso(end)


def parse_device_list(devices: str | None) -> list[str] | None:
    """« nœud-a,nœud-b » → liste d'identifiants vérifiés (None si vide)."""
    if not devices:
        return None
    device_ids = [device.strip() for device in devices.split(",") if device.strip()]
    if len(device_ids) > MAX_DEVICES_PER_REQUEST:
        raise HTTPException(422, "Trop de nœuds demandés")
    if any(not DEVICE_ID_PATTERN.match(device_id) for device_id in device_ids):
        raise HTTPException(422, "Identifiant de nœud invalide")
    return device_ids


def _assume_utc(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)
