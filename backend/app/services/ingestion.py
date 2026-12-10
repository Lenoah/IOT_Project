"""Ingestion : message TTN ──parse_uplink──► Uplink ──► SQLite ──► navigateurs (SSE)."""

import logging
from dataclasses import dataclass, field

from ..core.display_config import DisplayConfig
from ..core.settings import Settings
from ..domain.parsing import ParseError, parse_uplink
from ..domain.uplink import Uplink
from ..storage.database import Database
from .realtime import Broadcaster, ConnectionStatus

log = logging.getLogger("ingestion")


@dataclass
class AppContext:
    """Objets partagés par toute l'application, créés au démarrage."""

    settings: Settings
    config: DisplayConfig
    database: Database
    status: ConnectionStatus
    broadcaster: Broadcaster = field(default_factory=Broadcaster)

    def ingest(self, message: dict, source: str) -> bool:
        """Lit, enregistre et diffuse un message ; True s'il était nouveau."""
        try:
            uplink = parse_uplink(message)
        except ParseError as error:
            log.debug("Message ignoré : %s", error)
            return False

        if self.database.insert_uplink(uplink, source) is None:
            return False  # doublon (reçu par MQTT puis par la Storage Integration)

        self.status.last_message_at = uplink.received_at
        self.broadcaster.publish(_uplink_event(uplink))
        return True


def _uplink_event(uplink: Uplink) -> dict:
    """Événement SSE : les vues s'en servent pour savoir quoi recharger."""
    return {
        "device_id": uplink.device_id,
        "at": uplink.received_at,
        "measures": uplink.measures,
    }
