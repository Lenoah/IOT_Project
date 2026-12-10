"""Tests du stockage SQLite (app/storage/database.py)."""

import json

from app.domain.parsing import parse_uplink


def test_recalcul_des_mesures_deja_stockees(database, load_sample):
    """Un message enregistré avant un changement de règle est mis à jour au démarrage."""
    message = load_sample("uplink_complet.json")
    message["uplink_message"]["decoded_payload"] = {
        "humidity_signal_percent": 1.29,
        "vibration_detected": False,
    }
    uplink_id = database.insert_uplink(parse_uplink(message), source="mqtt")

    # Simule une ligne écrite par l'ancienne version, qui ignorait les booléens.
    with database._connection:
        database._connection.execute(
            "UPDATE uplinks SET measures_json = ? WHERE id = ?",
            (json.dumps({"humidity_signal_percent": 1.29}), uplink_id),
        )

    assert database.refresh_measures() == 1
    assert database.refresh_measures() == 0  # rien à refaire au démarrage suivant
    keys = {row["key"] for row in database.metric_keys()}
    assert keys == {"humidity_signal_percent", "vibration_detected"}
