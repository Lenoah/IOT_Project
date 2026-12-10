"""Visualisation des données LoRaWAN reçues de The Things Network.

- ``core``     : configuration (.env, config.yaml) et journalisation ;
- ``domain``   : notions LoRaWAN pures (uplink, parsing des messages TTN, calculs radio) ;
- ``storage``  : persistance des uplinks dans SQLite ;
- ``sources``  : provenance des messages (MQTT, Storage Integration) ;
- ``services`` : logique applicative (ingestion, temps réel, analyses) ;
- ``api``      : routes HTTP exposées au frontend ;
- ``main``     : assemblage et démarrage de l'application.
"""
