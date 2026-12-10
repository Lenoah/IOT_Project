"""Dates : un seul format stocké, ISO 8601 UTC avec microsecondes.

Ce format constant permet à SQLite de trier et comparer les dates comme du texte.
"""

import re
from datetime import UTC, datetime

# TTN envoie parfois des nanosecondes (9 chiffres) ; Python n'en lit que 6.
_EXTRA_DIGITS = re.compile(r"(\.\d{6})\d+")


def now_utc() -> datetime:
    return datetime.now(UTC)


def to_iso(moment: datetime) -> str:
    """Date → texte au format stocké (une date sans fuseau est supposée UTC)."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat(timespec="microseconds")


def parse_iso(text: str) -> datetime:
    """Texte ISO 8601 (avec « Z » ou nanosecondes) → date UTC. Lève ValueError."""
    cleaned = _EXTRA_DIGITS.sub(r"\1", text.strip().replace("Z", "+00:00"))
    moment = datetime.fromisoformat(cleaned)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


def normalize_timestamp(value: object) -> str:
    """Horodatage TTN → format stocké ; illisible, il est remplacé par maintenant.

    Un message n'est jamais rejeté pour une simple date défectueuse.
    """
    if isinstance(value, str) and value:
        try:
            return to_iso(parse_iso(value))
        except ValueError:
            pass
    return to_iso(now_utc())
