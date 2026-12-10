"""Lecture de ``config.yaml`` : noms des nœuds et affichage des grandeurs.

Les grandeurs sont découvertes dans les messages ; ce fichier ne fait qu'en
régler l'affichage. Ce qui n'y figure pas reçoit des valeurs par défaut.
"""

from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

#: Couleurs des grandeurs absentes de config.yaml.
FALLBACK_COLORS = ("#7048e8", "#0ca678", "#d6336c", "#1098ad", "#f76707", "#74b816")


@dataclass
class MetricInfo:
    """Affichage d'une grandeur (les champs reprennent ceux de config.yaml)."""

    key: str  # clé dans le decoded_payload, ex. « temperature »
    label: str
    unit: str = ""
    icon: str = "activity"  # nom d'icône Lucide
    color: str = "#868e96"
    normal: list[float] | None = None  # plage normale [min, max]
    alert_above: float | None = None
    alert_below: float | None = None
    decimals: int = 1
    kind: str = "number"  # « number » ou « state » (booléen stocké en 0/1)
    states: list[str] | None = None  # libellés de 0 et 1 pour un état
    known: bool = True  # False : absente de config.yaml

    def is_alert(self, value: float) -> bool:
        too_high = self.alert_above is not None and value > self.alert_above
        too_low = self.alert_below is not None and value < self.alert_below
        return too_high or too_low

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DisplayConfig:
    """Contenu de config.yaml : ``devices`` et ``metrics``."""

    devices: dict[str, dict] = field(default_factory=dict)
    metrics: dict[str, dict] = field(default_factory=dict)

    def device_name(self, device_id: str) -> str:
        """Nom lisible du nœud, sinon son identifiant TTN."""
        options = self.devices.get(device_id) or {}
        return options.get("name") or device_id

    def metric(self, key: str) -> MetricInfo:
        options = self.metrics.get(key)
        if options is None:
            return _default_metric(key)
        is_state = options.get("kind") == "state"
        return MetricInfo(
            key=key,
            label=str(options.get("label", key)),
            unit=str(options.get("unit", "")),
            icon=str(options.get("icon", "activity")),
            color=str(options.get("color", "#868e96")),
            normal=options.get("normal"),
            alert_above=options.get("alert_above"),
            alert_below=options.get("alert_below"),
            decimals=int(options.get("decimals", 1)),
            kind="state" if is_state else "number",
            states=_state_labels(options.get("states")) if is_state else None,
        )


def load_display_config(path: Path) -> DisplayConfig:
    """Charge config.yaml (absent ou vide : configuration vide)."""
    if not path.exists():
        return DisplayConfig()
    # safe_load et non load : refuse les balises YAML capables d'exécuter du code.
    content = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return DisplayConfig(
        devices=content.get("devices") or {},
        metrics=content.get("metrics") or {},
    )


def _state_labels(labels: object) -> list[str]:
    if isinstance(labels, list) and len(labels) == 2:
        return [str(label) for label in labels]
    return ["Non", "Oui"]


def _default_metric(key: str) -> MetricInfo:
    """Grandeur inconnue : « soil_moisture » → « Soil moisture », couleur stable."""
    label = key.replace("_", " ").replace(".", " › ").capitalize()
    color = FALLBACK_COLORS[sum(map(ord, key)) % len(FALLBACK_COLORS)]
    return MetricInfo(key=key, label=label, color=color, known=False)
