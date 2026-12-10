"""Calculs affichés par les vues, à partir de la base (sans HTTP : testables directement)."""

import json
import statistics
from datetime import datetime, timedelta
from itertools import pairwise

from ..core.display_config import DisplayConfig
from ..domain.timeutils import parse_iso, to_iso
from ..storage.database import Database

MAX_CHART_POINTS = 1500  # au-delà, les points d'une courbe sont moyennés
SPARKLINE_POINTS = 48  # points d'une mini-courbe
RECENT_UPLINKS_PER_DEVICE = 400  # messages examinés pour résumer un nœud
SILENCE_FACTOR = 3  # silencieux après 3 intervalles habituels sans message


# ── Vue « Maintenant » ───────────────────────────────────────────────────────


def summarize_devices(
    database: Database, config: DisplayConfig, now: datetime, silent_after_minutes: int
) -> list[dict]:
    """Un résumé par nœud : état, dernières valeurs, infos radio du dernier message."""
    day_ago = to_iso(now - timedelta(hours=24))
    summaries = []
    for stats in database.device_statistics(since=day_ago):
        device_id = stats["device_id"]
        recent = database.latest_uplinks(device_id, RECENT_UPLINKS_PER_DEVICE)
        last = recent[0]

        interval = typical_interval([parse_iso(row["received_at"]) for row in recent[:21]])
        silent_after = max(silent_after_minutes * 60, SILENCE_FACTOR * (interval or 0))
        seconds_since_last = (now - parse_iso(last["received_at"])).total_seconds()

        summaries.append(
            {
                "device_id": device_id,
                "name": config.device_name(device_id),
                "last_seen": stats["last_seen"],
                "last_24h": stats["recent"],
                "status": "online" if seconds_since_last <= silent_after else "silent",
                "interval_s": round(interval) if interval else None,
                "measures": _latest_measures(recent, config, since=day_ago),
                "last": _last_uplink_details(last),
            }
        )
    return summaries


def typical_interval(times: list[datetime]) -> float | None:
    """Médiane des écarts entre messages (dates décroissantes), en secondes.

    La médiane, contrairement à la moyenne, ignore un long silence isolé.
    """
    gaps = [(newer - older).total_seconds() for newer, older in pairwise(times)]
    gaps = [gap for gap in gaps if gap > 0]
    return statistics.median(gaps) if gaps else None


def trend(values: list[float]) -> str:
    """« up », « down » ou « flat » : dernière valeur contre la moyenne des 5 précédentes.

    Un écart sous 5 % de l'amplitude de la série compte comme stable.
    """
    if len(values) < 2:
        return "flat"
    previous = values[-6:-1]
    reference = sum(previous) / len(previous)
    amplitude = (max(values) - min(values)) or 1.0
    delta = values[-1] - reference
    if abs(delta) < 0.05 * amplitude:
        return "flat"
    return "up" if delta > 0 else "down"


def _latest_measures(recent: list, config: DisplayConfig, since: str) -> list[dict]:
    """Par grandeur : dernière valeur, tendance, mini-courbe depuis ``since``."""
    latest: dict[str, dict] = {}
    history: dict[str, list] = {}
    for row in recent:
        for key, value in json.loads(row["measures_json"]).items():
            # Lignes triées du plus récent au plus ancien : la première valeur est la dernière.
            latest.setdefault(key, {"value": value, "at": row["received_at"]})
            if row["received_at"] >= since:
                history.setdefault(key, []).append([row["received_at"], value])

    measures = []
    for key, last in latest.items():
        meta = config.metric(key)
        points = list(reversed(history.get(key, [])))  # ordre chronologique
        measures.append(
            {
                "key": key,
                "value": last["value"],
                "at": last["at"],
                "meta": meta.to_dict(),
                "trend": trend([value for _, value in points]),
                "alert": meta.is_alert(last["value"]),
                "spark": downsample(points, SPARKLINE_POINTS),
            }
        )
    # Grandeurs décrites dans config.yaml d'abord, puis ordre alphabétique.
    measures.sort(key=lambda measure: (not measure["meta"]["known"], measure["meta"]["label"]))
    return measures


def _last_uplink_details(row) -> dict:
    """Infos du dernier uplink : pied de carte, et octets bruts s'il n'est pas décodé."""
    return {
        "f_cnt": row["f_cnt"],
        "sf": row["spreading_factor"],
        "rssi": row["best_rssi"],
        "payload_hex": row["payload_hex"],
        "payload_text": row["payload_text"],
    }


# ── Vue « Historique » ───────────────────────────────────────────────────────


def list_metrics(database: Database, config: DisplayConfig) -> list[dict]:
    """Grandeurs découvertes dans les messages, avec les nœuds qui les mesurent."""
    devices_by_metric: dict[str, list[str]] = {}
    for row in database.metric_keys():
        devices_by_metric.setdefault(row["key"], []).append(row["device_id"])

    metrics = [
        {**config.metric(key).to_dict(), "devices": devices}
        for key, devices in devices_by_metric.items()
    ]
    metrics.sort(key=lambda metric: (not metric["known"], metric["label"]))
    return metrics


def measure_series(
    database: Database,
    config: DisplayConfig,
    metric: str,
    device_ids: list[str],
    start: str,
    end: str,
) -> dict:
    """Courbe d'une grandeur : une série par nœud, plus les statistiques."""
    points_by_device: dict[str, list] = {device_id: [] for device_id in device_ids}
    for row in database.measure_series(metric, device_ids, start, end):
        points_by_device[row["device_id"]].append([row["received_at"], row["value"]])

    series = [
        {
            "device_id": device_id,
            "name": config.device_name(device_id),
            "count": len(points),
            "points": downsample(points, MAX_CHART_POINTS),
        }
        for device_id, points in points_by_device.items()
        if points
    ]
    all_values = [value for points in points_by_device.values() for _, value in points]
    return {
        "metric": config.metric(metric).to_dict(),
        "start": start,
        "end": end,
        "series": series,
        "stats": _statistics(all_values),
    }


def downsample(points: list[list], max_points: int) -> list[list]:
    """Ramène une série à ``max_points`` en moyennant des paquets de points voisins."""
    if len(points) <= max_points:
        return points
    chunk_size = len(points) / max_points
    reduced = []
    for index in range(max_points):
        chunk = points[int(index * chunk_size) : int((index + 1) * chunk_size)]
        if chunk:
            middle_date = chunk[len(chunk) // 2][0]
            mean_value = sum(value for _, value in chunk) / len(chunk)
            reduced.append([middle_date, round(mean_value, 3)])
    return reduced


def _statistics(values: list[float]) -> dict | None:
    """min, max, moyenne et nombre (None si vide)."""
    if not values:
        return None
    return {
        "min": min(values),
        "max": max(values),
        "avg": round(sum(values) / len(values), 3),
        "count": len(values),
    }
