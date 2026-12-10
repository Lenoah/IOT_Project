"""Tests de la lecture des messages TTN (app/domain/parsing.py)."""

import pytest

from app.domain.parsing import ParseError, extract_measures, parse_uplink
from app.domain.timeutils import normalize_timestamp


class TestMessageComplet:
    """Message réaliste avec deux passerelles et un horodatage en nanosecondes."""

    @pytest.fixture
    def uplink(self, load_sample):
        return parse_uplink(load_sample("uplink_complet.json"))

    def test_identite_et_compteurs(self, uplink):
        assert uplink.device_id == "mkr-wan-alex"
        assert uplink.f_cnt == 1284
        assert uplink.f_port == 4

    def test_horodatage_tronque_aux_microsecondes(self, uplink):
        assert uplink.received_at == "2026-11-26T14:02:11.482917+00:00"

    def test_payload_brut_et_mesures(self, uplink):
        assert uplink.payload_hex == "0A 8D 00 0D"
        assert uplink.payload_size == 4
        assert uplink.measures == {"temperature": 27.01, "luminosity": 13.0}

    def test_plusieurs_passerelles(self, uplink):
        assert [gw.gateway_id for gw in uplink.gateways] == ["loraton-laveur", "ttn-gw-voisine"]
        assert uplink.best_rssi == -87
        assert uplink.best_snr == 9.25
        assert uplink.best_gateway == "loraton-laveur"

    def test_spreading_factor(self, uplink):
        assert uplink.spreading_factor == 7


def test_message_texte_non_decode(load_sample):
    """Un message de test « hello » sans formatter est conservé, sans mesure."""
    uplink = parse_uplink(load_sample("uplink_non_decode.json"))
    assert uplink.decoded is None
    assert uplink.measures == {}
    assert uplink.payload_hex == "68 65 6C 6C 6F"
    assert uplink.payload_text == "hello"


def test_message_avec_champs_manquants(load_sample):
    """Champs absents : aucune exception, valeurs None."""
    uplink = parse_uplink(load_sample("uplink_champs_manquants.json"))
    assert uplink.f_cnt == 0  # TTN omet f_cnt quand il vaut 0
    assert uplink.best_rssi is None and uplink.best_snr is None
    assert uplink.best_gateway == "loraton-laveur"
    # Texte ignoré, booléen converti en 1/0, objet imbriqué aplati
    assert uplink.measures == {"temperature": 27.01, "env.co2": 512.0, "alarm": 1.0}


def test_enveloppe_de_la_storage_integration(load_sample):
    """La Storage Integration renvoie {"result": {...}} : même résultat qu'en MQTT."""
    assert parse_uplink({"result": load_sample("uplink_complet.json")}).f_cnt == 1284


@pytest.mark.parametrize(
    "message",
    [
        {},
        {"end_device_ids": {"device_id": "mkr-wan-alex"}},  # pas un uplink (join…)
        {"end_device_ids": {"device_id": "Pas Valide!"}, "uplink_message": {}},
        "pas un objet",
    ],
    ids=["vide", "sans-uplink", "identifiant-invalide", "pas-un-objet"],
)
def test_messages_inexploitables(message):
    with pytest.raises(ParseError):
        parse_uplink(message)


def test_valeurs_aberrantes_sans_exception(load_sample):
    message = load_sample("uplink_complet.json")
    uplink_message = message["uplink_message"]
    uplink_message["frm_payload"] = "%%%pas-du-base64%%%"
    uplink_message["rx_metadata"] = [None, {"rssi": "n/a"}, 42]
    uplink_message["settings"] = "cassé"
    uplink_message["f_cnt"] = "douze"

    uplink = parse_uplink(message)

    assert uplink.payload_hex is None and uplink.payload_size == 0
    assert len(uplink.gateways) == 1 and uplink.gateways[0].rssi is None
    assert uplink.spreading_factor is None
    assert uplink.f_cnt is None


def test_extraction_des_mesures():
    decoded = {"a": float("nan"), "b": 1, "c d": 2, "x": {"y": {"z": 3}}, "ok": True}
    assert extract_measures(decoded) == {"b": 1.0, "x.y.z": 3.0, "ok": 1.0}


def test_etat_booleen_du_noeud_de_francis():
    """Message réel de mkr-wan-francis : le booléen devient une mesure 0/1."""
    decoded = {"humidity_signal_percent": 1.29, "vibration_detected": False}
    assert extract_measures(decoded) == {
        "humidity_signal_percent": 1.29,
        "vibration_detected": 0.0,
    }


def test_horodatage_illisible_remplace_par_maintenant():
    assert normalize_timestamp("n'importe quoi").endswith("+00:00")
