"""Fixtures pytest communes (objets prêts à l'emploi, recréés pour chaque test)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.storage.database import Database

SAMPLES_DIR = Path(__file__).parent / "samples"


@pytest.fixture
def load_sample():
    """Charge un message TTN d'exemple depuis ``tests/samples/``."""

    def _load(name: str) -> dict:
        return json.loads((SAMPLES_DIR / name).read_text(encoding="utf-8"))

    return _load


@pytest.fixture
def database(tmp_path):
    """Base SQLite vide, créée dans un dossier temporaire puis supprimée."""
    db = Database(tmp_path / "test.db")
    yield db
    db.close()
