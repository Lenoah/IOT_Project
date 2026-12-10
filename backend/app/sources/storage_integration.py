"""Storage Integration : rattrape au démarrage les messages émis application éteinte.

TTN Sandbox ne conserve que 24 h. Même droit que MQTT : « Read application traffic ».
"""

import json
import logging
from collections.abc import Callable
from datetime import timedelta

import httpx

from ..core.settings import Settings
from ..domain.timeutils import now_utc, to_iso

log = logging.getLogger("storage")

MAX_MESSAGES = 1000
REQUEST_TIMEOUT_S = 30

HTTP_ERRORS = {
    401: "Clé API refusée (droit Read application traffic ?)",
    403: "Clé API refusée (droit Read application traffic ?)",
    404: "Storage Integration non activée dans la console TTN",
}


async def catch_up_from_storage(
    settings: Settings,
    last_received_at: str | None,
    ingest: Callable[[dict, str], bool],
) -> int:
    """Ingère les uplinks reçus après ``last_received_at`` ; renvoie le nombre de nouveaux."""
    api_key = settings.api_key_value()
    if not api_key:
        return 0

    url = (
        f"https://{settings.ttn_host}/api/v3/as/applications/"
        f"{settings.ttn_app_id}/packages/storage/uplink_message"
    )
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "text/event-stream"}
    # Sans historique local, on demande tout ce que TTN conserve (24 h).
    after = last_received_at or to_iso(now_utc() - timedelta(hours=24))
    params = {"after": after, "limit": str(MAX_MESSAGES)}

    try:
        # httpx vérifie le certificat HTTPS par défaut.
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_S) as client:
            response = await client.get(url, headers=headers, params=params)
    except httpx.HTTPError as error:
        return _fail(f"TTN injoignable ({type(error).__name__})")

    if response.status_code != 200:
        reason = HTTP_ERRORS.get(
            response.status_code, f"Réponse inattendue (HTTP {response.status_code})"
        )
        return _fail(reason)

    new_messages = sum(1 for message in _read_messages(response.text) if ingest(message, "storage"))
    log.info("Storage Integration : %s message(s) nouveau(x)", new_messages)
    return new_messages


def _read_messages(body: str):
    """Un message JSON par ligne, éventuellement préfixé par « data: »."""
    for line in body.splitlines():
        line = line.strip().removeprefix("data:").strip()
        if not line.startswith("{"):
            continue
        try:
            yield json.loads(line)
        except ValueError:
            continue


def _fail(reason: str) -> int:
    """Journalise l'échec ; la réception MQTT démarre quand même."""
    log.warning("Storage Integration : %s", reason)
    return 0
