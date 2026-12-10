"""Tests des protections : validation des paramètres, export, masquage des secrets."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException

from app.api.params import parse_device_list, resolve_range
from app.core.logging_setup import RedactSecretsFilter
from app.services.export import safe_cell


@pytest.mark.parametrize("devices", ["../etc", "noeud-a,Pas Valide", "a;drop table"])
def test_identifiants_de_noeuds_refuses(devices):
    with pytest.raises(HTTPException) as error:
        parse_device_list(devices)
    assert error.value.status_code == 422


def test_identifiants_de_noeuds_acceptes():
    assert parse_device_list("mkr-wan-alex, mkr-wan-francis") == ["mkr-wan-alex", "mkr-wan-francis"]
    assert parse_device_list("") is None


def test_periode_personnalisee_bornee():
    start = datetime(2026, 1, 1, tzinfo=UTC)
    with pytest.raises(HTTPException):
        resolve_range(None, start, start + timedelta(days=40))  # plus de 31 jours
    with pytest.raises(HTTPException):
        resolve_range(None, start, start - timedelta(hours=1))  # fin avant le début


@pytest.mark.parametrize(
    "value, expected",
    [('=HYPERLINK("x")', '\'=HYPERLINK("x")'), ("-2+3", "'-2+3"), ("hello", "hello"), (None, "")],
)
def test_neutralisation_des_formules_csv(value, expected):
    assert safe_cell(value) == expected


def test_masquage_des_cles_ttn():
    redactor = RedactSecretsFilter(secrets=["mon-secret-perso"])
    text = "clé NNSXS.ABCDEF123.XYZ987SECRET et mon-secret-perso"
    assert redactor.redact(text) == "clé NNSXS.*** et ***"
