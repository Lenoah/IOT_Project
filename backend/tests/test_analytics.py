"""Tests des analyses affichées par l'interface (app/services/analytics.py)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.display_config import DisplayConfig
from app.domain.parsing import parse_uplink
from app.services import analytics

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)


def make_message(device_id: str, minutes_ago: float, f_cnt: int, temperature: float) -> dict:
    """Message TTN minimal pour remplir la base de test."""
    moment = NOW - timedelta(minutes=minutes_ago)
    return {
        "end_device_ids": {"device_id": device_id},
        "received_at": moment.isoformat(),
        "uplink_message": {
            "f_cnt": f_cnt,
            "frm_payload": "Co0ADQ==",
            "decoded_payload": {"temperature": temperature},
            "settings": {"data_rate": {"lora": {"spreading_factor": 7, "bandwidth": 125000}}},
        },
    }


def test_intervalle_habituel_par_la_mediane():
    times = [NOW - timedelta(minutes=m) for m in (0, 10, 20, 30, 90)]  # un long silence isolé
    assert analytics.typical_interval(times) == pytest.approx(600)  # 10 min, pas la moyenne


@pytest.mark.parametrize(
    "values, expected",
    [
        ([20, 20, 20, 20, 20, 25], "up"),
        ([20, 20, 20, 20, 20, 15], "down"),
        ([20, 22, 20, 22, 21], "flat"),  # la dernière valeur égale la moyenne des précédentes
    ],
)
def test_tendance(values, expected):
    assert analytics.trend(values) == expected


def test_reduction_des_series_longues():
    points = [[f"t{i}", float(i)] for i in range(100)]
    reduced = analytics.downsample(points, 10)
    assert len(reduced) == 10
    assert reduced[0][1] == pytest.approx(4.5)  # moyenne de 0 à 9


def test_nœud_en_ligne_puis_silencieux(database):
    for index, minutes_ago in enumerate((40, 30, 20, 10)):
        database.insert_uplink(
            parse_uplink(make_message("noeud-a", minutes_ago, index, 21)), "test"
        )

    online = analytics.summarize_devices(database, DisplayConfig(), NOW, silent_after_minutes=5)
    later = NOW + timedelta(hours=2)
    silent = analytics.summarize_devices(database, DisplayConfig(), later, silent_after_minutes=5)

    assert online[0]["status"] == "online"
    assert online[0]["interval_s"] == 600
    assert silent[0]["status"] == "silent"  # plus de 3 × 10 min sans message


def test_doublon_ignore_par_la_base(database):
    message = make_message("noeud-a", 5, 1, 21)
    assert database.insert_uplink(parse_uplink(message), "mqtt") is not None
    assert database.insert_uplink(parse_uplink(message), "storage") is None
    assert database.count_uplinks() == 1
