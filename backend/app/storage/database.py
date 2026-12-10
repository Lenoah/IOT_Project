"""Base SQLite : une ligne par uplink.

Les mesures sont en JSON (``measures_json``) : une nouvelle grandeur ne change
pas le schéma. Toutes les valeurs passent par des paramètres « ? », jamais
concaténées dans le SQL.
"""

import json
import sqlite3
import threading
from pathlib import Path

from ..domain.parsing import extract_measures
from ..domain.uplink import Uplink

SCHEMA = """
CREATE TABLE IF NOT EXISTS uplinks (
    id                INTEGER PRIMARY KEY,
    device_id         TEXT    NOT NULL,
    received_at       TEXT    NOT NULL,          -- ISO 8601 UTC
    f_cnt             INTEGER,
    f_port            INTEGER,
    payload_hex       TEXT,
    payload_text      TEXT,
    payload_size      INTEGER NOT NULL DEFAULT 0,
    decoded_json      TEXT,                      -- decoded_payload brut, NULL si absent
    measures_json     TEXT    NOT NULL DEFAULT '{}',  -- grandeurs extraites de decoded_json
    best_rssi         REAL,
    best_snr          REAL,
    best_gateway      TEXT,
    gateway_count     INTEGER NOT NULL DEFAULT 0,
    spreading_factor  INTEGER,
    source            TEXT    NOT NULL,          -- mqtt | storage
    UNIQUE (device_id, f_cnt, received_at)       -- élimine les doublons MQTT / Storage
);
CREATE INDEX IF NOT EXISTS idx_uplinks_device_time ON uplinks (device_id, received_at);
CREATE INDEX IF NOT EXISTS idx_uplinks_time        ON uplinks (received_at);
"""

#: Colonnes « radio » de l'export.
RADIO_COLUMNS = (
    "id, device_id, received_at, f_cnt, f_port, payload_size, best_rssi, best_snr, "
    "best_gateway, gateway_count, spreading_factor"
)


class Database:
    """Une seule connexion partagée, protégée par un verrou (suffisant à notre échelle)."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            # WAL : lire ne bloque pas l'écriture d'un nouveau message.
            self._connection.execute("PRAGMA journal_mode=WAL")
            self._connection.executescript(SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    # ── Écriture ─────────────────────────────────────────────────────────────

    def insert_uplink(self, uplink: Uplink, source: str) -> int | None:
        """Enregistre l'uplink ; renvoie son id, ou None si c'est un doublon."""
        decoded_json = json.dumps(uplink.decoded) if uplink.decoded is not None else None
        values = (
            uplink.device_id, uplink.received_at, uplink.f_cnt, uplink.f_port,
            uplink.payload_hex, uplink.payload_text, uplink.payload_size,
            decoded_json, json.dumps(uplink.measures),
            uplink.best_rssi, uplink.best_snr, uplink.best_gateway, len(uplink.gateways),
            uplink.spreading_factor, source,
        )  # fmt: skip
        with self._lock, self._connection:
            cursor = self._connection.execute(
                """
                INSERT OR IGNORE INTO uplinks (
                    device_id, received_at, f_cnt, f_port,
                    payload_hex, payload_text, payload_size,
                    decoded_json, measures_json,
                    best_rssi, best_snr, best_gateway, gateway_count,
                    spreading_factor, source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                values,
            )
            return cursor.lastrowid if cursor.rowcount else None

    def refresh_measures(self) -> int:
        """Recalcule les mesures depuis ``decoded_json`` ; renvoie le nombre de lignes changées.

        Appelé au démarrage : si ``extract_measures`` évolue, l'ancien historique suit.
        """
        with self._lock:
            rows = self._connection.execute(
                "SELECT id, decoded_json, measures_json FROM uplinks WHERE decoded_json IS NOT NULL"
            ).fetchall()

        updates = []
        for row in rows:
            measures = extract_measures(json.loads(row["decoded_json"]))
            if measures != json.loads(row["measures_json"]):
                updates.append((json.dumps(measures), row["id"]))

        if updates:
            with self._lock, self._connection:
                self._connection.executemany(
                    "UPDATE uplinks SET measures_json = ? WHERE id = ?", updates
                )
        return len(updates)

    # ── Lecture ──────────────────────────────────────────────────────────────

    def count_uplinks(self) -> int:
        return self._query("SELECT COUNT(*) FROM uplinks")[0][0]

    def last_received_at(self) -> str | None:
        return self._query("SELECT MAX(received_at) FROM uplinks")[0][0]

    def device_ids(self) -> list[str]:
        rows = self._query("SELECT DISTINCT device_id FROM uplinks ORDER BY device_id")
        return [row[0] for row in rows]

    def device_statistics(self, since: str) -> list[sqlite3.Row]:
        """Par nœud : date du dernier message et nombre de messages depuis ``since``."""
        return self._query(
            """
            SELECT device_id,
                   MAX(received_at)                                  AS last_seen,
                   SUM(CASE WHEN received_at >= ? THEN 1 ELSE 0 END) AS recent
            FROM uplinks
            GROUP BY device_id
            ORDER BY device_id
            """,
            (since,),
        )

    def latest_uplinks(self, device_id: str, limit: int) -> list[sqlite3.Row]:
        return self._query(
            "SELECT * FROM uplinks WHERE device_id = ? ORDER BY received_at DESC LIMIT ?",
            (device_id, limit),
        )

    def metric_keys(self) -> list[sqlite3.Row]:
        """Couples (grandeur, nœud) présents en base, découverts par ``json_each``."""
        return self._query(
            """
            SELECT measure.key AS key, uplink.device_id AS device_id
            FROM uplinks AS uplink, json_each(uplink.measures_json) AS measure
            GROUP BY measure.key, uplink.device_id
            ORDER BY measure.key
            """
        )

    def measure_series(
        self, metric: str, device_ids: list[str], start: str, end: str
    ) -> list[sqlite3.Row]:
        """Valeurs d'une grandeur, triées par date (``metric`` est validé en amont)."""
        json_path = f'$."{metric}"'
        placeholders = ", ".join("?" * len(device_ids))
        return self._query(
            f"""
            SELECT device_id, received_at, json_extract(measures_json, ?) AS value
            FROM uplinks
            WHERE device_id IN ({placeholders})
              AND received_at BETWEEN ? AND ?
              AND json_extract(measures_json, ?) IS NOT NULL
            ORDER BY received_at
            """,
            (json_path, *device_ids, start, end, json_path),
        )

    def export_rows(
        self, start: str, end: str, device_ids: list[str] | None = None
    ) -> list[sqlite3.Row]:
        sql = f"""
            SELECT {RADIO_COLUMNS}, payload_hex, payload_text, decoded_json, source
            FROM uplinks WHERE received_at BETWEEN ? AND ?
        """
        sql, params = _filter_devices(sql, [start, end], device_ids, column="device_id")
        return self._query(sql + " ORDER BY received_at", params)

    def _query(self, sql: str, params: tuple | list = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._connection.execute(sql, params).fetchall()


def _filter_devices(
    sql: str, params: list, device_ids: list[str] | None, column: str
) -> tuple[str, list]:
    """Ajoute « AND column IN (?, …) » si des nœuds sont demandés (column : constante du code)."""
    if not device_ids:
        return sql, params
    placeholders = ", ".join("?" * len(device_ids))
    return f"{sql} AND {column} IN ({placeholders})", [*params, *device_ids]
