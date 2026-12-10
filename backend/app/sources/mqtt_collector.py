"""Réception temps réel des uplinks : abonnement MQTT au broker de TTN, sur TLS.

La connexion est sortante (aucune adresse publique nécessaire) ; la clé API
sert de mot de passe.
"""

import asyncio
import json
import logging
import ssl
from collections.abc import Callable

import aiomqtt

from ..core.settings import Settings
from ..services.realtime import ConnectionStatus

log = logging.getLogger("mqtt")

FIRST_RETRY_DELAY_S = 2
MAX_RETRY_DELAY_S = 60

IngestFunction = Callable[[dict, str], bool]


async def run_mqtt_collector(
    settings: Settings, status: ConnectionStatus, ingest: IngestFunction
) -> None:
    """Reçoit les uplinks sans fin ; après une coupure, attend 2, 4, 8… 60 s et recommence."""
    api_key = settings.api_key_value()
    if not api_key:
        status.state = "misconfigured"
        log.error("Aucune clé API TTN configurée : réception MQTT désactivée")
        return

    tls_context = ssl.create_default_context()  # vérifie le certificat et le nom du serveur
    retry_delay = FIRST_RETRY_DELAY_S

    while True:
        status.state = "connecting"
        try:
            async with aiomqtt.Client(
                hostname=settings.ttn_host,
                port=settings.ttn_port,
                username=settings.mqtt_username,
                password=api_key,
                tls_context=tls_context,
                keepalive=60,
            ) as client:
                await client.subscribe(settings.mqtt_topic, qos=0)  # TTN ne propose que QoS 0
                status.state = "connected"
                log.info("Connecté à TTN, abonné à %s", settings.mqtt_topic)
                retry_delay = FIRST_RETRY_DELAY_S

                async for message in client.messages:
                    _handle_message(message.payload, ingest)

        except aiomqtt.MqttError as error:
            reason = _describe_error(error)
            status.state = "disconnected"
            log.warning("MQTT : %s (%s), nouvelle tentative dans %s s",
                        reason, type(error).__name__, retry_delay)  # fmt: skip

        await asyncio.sleep(retry_delay)
        retry_delay = min(retry_delay * 2, MAX_RETRY_DELAY_S)


def _handle_message(payload: bytes | bytearray | str, ingest: IngestFunction) -> None:
    """Transmet le message à l'ingestion ; un message illisible n'arrête jamais la réception."""
    try:
        message = json.loads(payload)
    except (TypeError, ValueError):
        log.warning("Message MQTT ignoré : JSON invalide")
        return
    try:
        ingest(message, "mqtt")
    except Exception:
        log.exception("Erreur pendant le traitement d'un message MQTT")


def _describe_error(error: aiomqtt.MqttError) -> str:
    text = str(error).lower()
    if "authori" in text or "password" in text or "code:5" in text.replace(" ", ""):
        return "Authentification refusée : vérifiez TTN_API_KEY et ses droits"
    return "Connexion perdue"
