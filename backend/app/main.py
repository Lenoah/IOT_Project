"""Point d'entrée : assemble FastAPI et lance la réception des messages TTN (``make run``)."""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from .api.routes import router
from .core.display_config import load_display_config
from .core.logging_setup import setup_logging
from .core.settings import PROJECT_ROOT, get_settings
from .services.ingestion import AppContext
from .services.realtime import ConnectionStatus
from .sources.mqtt_collector import run_mqtt_collector
from .sources.storage_integration import catch_up_from_storage
from .storage.database import Database

log = logging.getLogger("main")

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",  # pas de devinette du type de fichier
    "X-Frame-Options": "DENY",  # pas d'affichage dans un cadre (clickjacking)
    "Referrer-Policy": "no-referrer",
    # Seules les ressources du site lui-même sont autorisées.
    "Content-Security-Policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "connect-src 'self'; font-src 'self'; frame-ancestors 'none'"
    ),
}


# ── Démarrage et arrêt ───────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Démarrage : paramètres, base, réception TTN. Arrêt : tâches annulées, base fermée."""
    settings = get_settings()
    setup_logging(secrets=[settings.api_key_value()])

    database = Database(settings.database_path)
    if updated := database.refresh_measures():
        log.info("Mesures recalculées pour %d message(s) déjà enregistré(s)", updated)
    context = AppContext(
        settings=settings,
        config=load_display_config(settings.config_path),
        database=database,
        status=ConnectionStatus(last_message_at=database.last_received_at()),
    )
    app.state.context = context

    reception = asyncio.create_task(_receive_from_ttn(context))
    yield
    reception.cancel()
    await asyncio.gather(reception, return_exceptions=True)
    database.close()


async def _receive_from_ttn(context: AppContext) -> None:
    """Rattrapage Storage (si activé), puis MQTT en continu."""
    settings = context.settings
    log.info("Application %s sur %s", settings.ttn_app_id, settings.ttn_host)
    if settings.storage_integration:
        last = context.database.last_received_at()
        await catch_up_from_storage(settings, last, context.ingest)
    await run_mqtt_collector(settings, context.status, context.ingest)


# ── Application web ──────────────────────────────────────────────────────────

app = FastAPI(
    title="Visualisation LoRaWAN – iot-sensor-project",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)
app.include_router(router)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Ajoute les en-têtes de sécurité (pas de CSP sur /api/docs : scripts externes)."""
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        if name == "Content-Security-Policy" and request.url.path.startswith("/api/docs"):
            continue
        response.headers.setdefault(name, value)
    return response


# Frontend compilé servi à la racine : API et interface sur la même adresse.
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
