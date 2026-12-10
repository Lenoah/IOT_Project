"""Routes ``/api`` : valider les paramètres, appeler ``analytics``, renvoyer du JSON."""

import asyncio
import json
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response, StreamingResponse

from ..domain.timeutils import now_utc
from ..services import analytics, export
from ..services.ingestion import AppContext
from .params import METRIC_PATTERN, Period, parse_device_list, resolve_range

router = APIRouter(prefix="/api")

SSE_KEEPALIVE_S = 15  # message vide régulier pour garder le flux ouvert
SSE_RETRY_MS = 3000  # délai de reconnexion conseillé au navigateur


def get_context(request: Request) -> AppContext:
    return request.app.state.context


# ── État et vue « Maintenant » ───────────────────────────────────────────────


@router.get("/status")
def read_status(request: Request) -> dict:
    """État de la connexion à TTN et nombre de messages (bandeau)."""
    context = get_context(request)
    return {
        **context.status.to_dict(),
        "uplink_count": context.database.count_uplinks(),
    }


@router.get("/devices")
def read_devices(request: Request) -> dict:
    """Résumé de chaque nœud (vue Maintenant)."""
    context = get_context(request)
    now = now_utc()
    devices = analytics.summarize_devices(
        context.database, context.config, now, context.settings.silent_after_minutes
    )
    return {"devices": devices}


# ── Vue « Historique » ───────────────────────────────────────────────────────


@router.get("/metrics")
def read_metrics(request: Request) -> dict:
    """Grandeurs découvertes dans les messages, enrichies par config.yaml."""
    context = get_context(request)
    return {"metrics": analytics.list_metrics(context.database, context.config)}


@router.get("/series")
def read_series(
    request: Request,
    metric: str = Query(..., pattern=METRIC_PATTERN),
    devices: str | None = Query(None, max_length=1000),
    period: Period | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict:
    """Courbe d'une grandeur sur une période, une série par nœud."""
    context = get_context(request)
    range_start, range_end = resolve_range(period, start, end)
    device_ids = parse_device_list(devices) or context.database.device_ids()
    return analytics.measure_series(
        context.database, context.config, metric, device_ids, range_start, range_end
    )


@router.get("/export")
def export_uplinks(
    request: Request,
    format: Literal["csv", "json"] = "csv",
    period: Period | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    devices: str | None = Query(None, max_length=1000),
) -> Response:
    """Téléchargement des uplinks d'une période, en CSV ou en JSON."""
    context = get_context(request)
    range_start, range_end = resolve_range(period, start, end)
    rows = context.database.export_rows(range_start, range_end, parse_device_list(devices))
    records = export.build_records(rows)

    filename = f"uplinks-{now_utc():%Y%m%d-%H%M}.{format}"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    if format == "json":
        body = export.to_json(records, range_start, range_end)
        return Response(body, media_type="application/json", headers=headers)
    return Response(export.to_csv(records), media_type="text/csv; charset=utf-8", headers=headers)


# ── Temps réel ───────────────────────────────────────────────────────────────


@router.get("/stream")
async def stream_events(request: Request) -> StreamingResponse:
    """Flux SSE : chaque nouvel uplink est poussé au navigateur."""
    context = get_context(request)
    queue = context.broadcaster.subscribe()

    async def events():
        try:
            yield f"retry: {SSE_RETRY_MS}\n\n"
            while not await request.is_disconnected():
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=SSE_KEEPALIVE_S)
                except TimeoutError:
                    yield ": maintien de la connexion\n\n"
                    continue
                yield _sse_event("uplink", event)
        finally:
            context.broadcaster.unsubscribe(queue)

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(events(), media_type="text/event-stream", headers=headers)


def _sse_event(event_type: str, data: dict) -> str:
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
