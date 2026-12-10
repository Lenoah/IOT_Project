"""Message JSON de TTN → ``Uplink``. Point d'entrée unique des données (MQTT et Storage).

Lecture tolérante : aucun champ n'est supposé présent, et un message sans
``decoded_payload`` est gardé avec ses octets bruts.
"""

import base64
import binascii
import math
import re

from .timeutils import normalize_timestamp
from .uplink import GatewayReception, Uplink

#: Identifiant TTN : minuscules, chiffres, tirets isolés.
DEVICE_ID_PATTERN = re.compile(r"^[a-z0-9](?:-?[a-z0-9]){1,35}$")

#: Noms de grandeurs acceptés (sûrs dans les chemins JSON de SQLite).
MEASURE_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_]{1,64}$")


class ParseError(ValueError):
    """Message inexploitable : pas un uplink (join, downlink…) ou nœud invalide."""


def parse_uplink(message: object) -> Uplink:
    """Construit un Uplink depuis un message TTN. Lève ParseError."""
    if not isinstance(message, dict):
        raise ParseError("le message n'est pas un objet JSON")
    # La Storage Integration enveloppe chaque message dans {"result": {...}}.
    if isinstance(message.get("result"), dict):
        message = message["result"]

    device_id = _get(message, "end_device_ids", "device_id")
    if not isinstance(device_id, str) or not DEVICE_ID_PATTERN.match(device_id):
        raise ParseError("identifiant de nœud absent ou invalide")

    uplink_message = _get(message, "uplink_message")
    if not isinstance(uplink_message, dict):
        raise ParseError("pas de uplink_message (join, downlink… ignoré)")

    raw_bytes, payload_hex, payload_text = decode_frm_payload(uplink_message.get("frm_payload"))
    payload_size = len(raw_bytes) if raw_bytes is not None else 0
    decoded = _read_decoded_payload(uplink_message)

    return Uplink(
        device_id=device_id,
        received_at=normalize_timestamp(
            message.get("received_at") or uplink_message.get("received_at")
        ),
        # TTN omet les champs nuls : pas de f_cnt signifie f_cnt = 0.
        f_cnt=_to_int(uplink_message.get("f_cnt", 0)),
        f_port=_to_int(uplink_message.get("f_port")),
        payload_hex=payload_hex,
        payload_text=payload_text,
        payload_size=payload_size,
        decoded=decoded,
        measures=extract_measures(decoded),
        gateways=_read_gateways(uplink_message),
        spreading_factor=_to_int(
            _get(uplink_message, "settings", "data_rate", "lora", "spreading_factor")
        ),
    )


# ── Parties du message ───────────────────────────────────────────────────────


def decode_frm_payload(encoded: object) -> tuple[bytes | None, str | None, str | None]:
    """``frm_payload`` (base64) → (octets, hexadécimal, texte si imprimable)."""
    if not isinstance(encoded, str) or not encoded:
        return None, None, None
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        return None, None, None

    hex_text = " ".join(f"{byte:02X}" for byte in raw)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = None
    if text is not None and not (text and text.isprintable()):
        text = None
    return raw, hex_text, text


def extract_measures(decoded: object, prefix: str = "") -> dict[str, float]:
    """Grandeurs d'un ``decoded_payload`` : nombres, booléens (1/0), objets aplatis.

    ``{"temperature": 27.01, "env": {"co2": 450}, "vibration": false, "status": "ok"}``
    → ``{"temperature": 27.01, "env.co2": 450.0, "vibration": 0.0}``
    """
    measures: dict[str, float] = {}
    if not isinstance(decoded, dict):
        return measures

    for key, value in decoded.items():
        if not MEASURE_KEY_PATTERN.match(str(key)):
            continue
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            measures.update(extract_measures(value, prefix=f"{name}."))
        elif isinstance(value, bool):  # avant int : en Python, True est un int
            measures[name] = 1.0 if value else 0.0
        elif isinstance(value, (int, float)):
            number = _to_float(value)
            if number is not None:
                measures[name] = number
    return measures


def _read_decoded_payload(uplink_message: dict) -> dict | None:
    decoded = uplink_message.get("decoded_payload")
    return decoded if isinstance(decoded, dict) and decoded else None


def _read_gateways(uplink_message: dict) -> list[GatewayReception]:
    receptions = []
    for metadata in uplink_message.get("rx_metadata") or []:
        if not isinstance(metadata, dict):
            continue
        receptions.append(
            GatewayReception(
                gateway_id=str(_get(metadata, "gateway_ids", "gateway_id", default="inconnue")),
                rssi=_to_float(metadata.get("rssi", metadata.get("channel_rssi"))),
                snr=_to_float(metadata.get("snr")),
            )
        )
    return receptions


# ── Lecture tolérante ────────────────────────────────────────────────────────


def _get(data: object, *path: str, default: object = None) -> object:
    """``_get(m, "a", "b")`` = ``m["a"]["b"]``, ou ``default`` si un niveau manque."""
    for key in path:
        if not isinstance(data, dict) or key not in data:
            return default
        data = data[key]
    return data


def _to_float(value: object) -> float | None:
    """Nombre réel fini, ou None."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _to_int(value: object) -> int | None:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
