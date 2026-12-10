"""Uplink (message montant d'un nœud) une fois extrait du JSON de TTN."""

from dataclasses import dataclass, field


@dataclass
class GatewayReception:
    """Réception d'un uplink par une passerelle (une entrée de ``rx_metadata``)."""

    gateway_id: str
    rssi: float | None  # dBm
    snr: float | None  # dB


@dataclass
class Uplink:
    """Uplink normalisé, construit par ``parsing.parse_uplink``."""

    device_id: str
    received_at: str  # ISO 8601 UTC
    f_cnt: int | None
    f_port: int | None
    payload_hex: str | None  # « 0A 8D 00 0D »
    payload_text: str | None  # seulement si les octets sont du texte imprimable
    payload_size: int
    decoded: dict | None  # decoded_payload du formatter TTN
    measures: dict[str, float] = field(default_factory=dict)
    gateways: list[GatewayReception] = field(default_factory=list)
    spreading_factor: int | None = None

    @property
    def best_rssi(self) -> float | None:
        values = [gateway.rssi for gateway in self.gateways if gateway.rssi is not None]
        return max(values) if values else None

    @property
    def best_snr(self) -> float | None:
        values = [gateway.snr for gateway in self.gateways if gateway.snr is not None]
        return max(values) if values else None

    @property
    def best_gateway(self) -> str | None:
        """Passerelle au meilleur RSSI (la première si aucune n'a de RSSI)."""
        with_rssi = [gateway for gateway in self.gateways if gateway.rssi is not None]
        if with_rssi:
            return max(with_rssi, key=lambda gateway: gateway.rssi).gateway_id
        return self.gateways[0].gateway_id if self.gateways else None
