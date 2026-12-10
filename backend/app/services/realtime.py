"""Diffusion temps réel aux navigateurs, et état de la connexion à TTN."""

import asyncio
import contextlib
from dataclasses import asdict, dataclass

MAX_QUEUE_SIZE = 100  # événements en attente par navigateur


class Broadcaster:
    """Une file par navigateur abonné ; chaque événement est copié dans toutes."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue] = set()

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=MAX_QUEUE_SIZE)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)

    def publish(self, event: dict) -> None:
        for queue in list(self._subscribers):
            # File pleine : ce navigateur trop lent perd l'événement, la réception continue.
            with contextlib.suppress(asyncio.QueueFull):
                queue.put_nowait(event)


@dataclass
class ConnectionStatus:
    """Ce qu'affiche le bandeau : état de la connexion à TTN et dernier message."""

    state: str = "starting"  # connecting, connected, disconnected, misconfigured
    last_message_at: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)
