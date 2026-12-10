"""Paramètres lus dans ``.env``.

La clé API est un ``SecretStr`` : elle s'affiche « ********** » partout
(print, journaux, erreurs) et ne se lit en clair qu'avec ``api_key_value()``.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # TTN (TLS uniquement)
    ttn_host: str = "eu1.cloud.thethings.network"
    ttn_port: int = 8883
    ttn_app_id: str = Field(default="iot-sensor-project", pattern=r"^[a-z0-9](?:-?[a-z0-9]){2,}$")
    ttn_tenant: str = "ttn"
    ttn_api_key: SecretStr | None = None
    storage_integration: bool = False  # rattrapage des messages manqués au démarrage

    # Délai minimal sans message avant qu'un nœud soit « silencieux »
    silent_after_minutes: int = Field(default=5, ge=1, le=1440)

    config_path: Path = PROJECT_ROOT / "config.yaml"
    data_dir: Path = PROJECT_ROOT / "data"

    @property
    def database_path(self) -> Path:
        return self.data_dir / "ttn.db"

    @property
    def mqtt_username(self) -> str:
        return f"{self.ttn_app_id}@{self.ttn_tenant}"

    @property
    def mqtt_topic(self) -> str:
        """Uplinks de tous les nœuds : ``+`` remplace l'identifiant du nœud."""
        return f"v3/{self.ttn_app_id}@{self.ttn_tenant}/devices/+/up"

    def api_key_value(self) -> str:
        """Clé API en clair, ou "" si absente."""
        return self.ttn_api_key.get_secret_value().strip() if self.ttn_api_key else ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
