# Visualisation des données LoRaWAN : `iot-sensor-project`

Application web qui affiche en temps réel les mesures envoyées par nos nœuds LoRaWAN via **The Things Network** (TTN, cluster `eu1`).

```
Capteurs → Arduino MKR WAN 1300 → LoRa → passerelle école → TTN (eu1) → cette application
```

| Vue | Contenu |
|---|---|
| **Maintenant** | Dernière valeur de chaque grandeur, nœud par nœud, avec tendance et mini-courbe 24 h. Nœuds en ligne, silencieux ou en attente de données. |
| **Historique** | Courbes par grandeur (1 h, 24 h, 7 j ou période personnalisée), comparaison entre nœuds, plage normale, seuils d'alerte, export CSV/JSON. |

L'interface est volontairement limitée aux **données des capteurs**. La sécurité (LoRaWAN et application) est expliquée dans le rapport, pas dans l'interface : c'est une propriété du système, pas une information utile à la lecture des mesures.

---

## 1. Installation et lancement (moins de 5 minutes)

Prérequis : **Python 3.11+**, **Node.js 20+**, `make`.

```bash
git clone <ce dépôt> && cd iot_sensor_project
make install        # crée .venv, installe Python + Node, copie .env.example en .env
```

### Lancement

1. Créez une clé API (section 2) et collez-la dans `.env` : `TTN_API_KEY=NNSXS....`
2. Lancez :

```bash
make run            # http://127.0.0.1:8000
```

Le bandeau en haut indique « TTN connecté ». Les nouveaux nœuds apparaissent automatiquement à leur premier message. Pour leur donner un nom lisible, ajoutez une ligne dans `config.yaml` :

```yaml
devices:
  mkr-wan-alex:
    name: "Nœud 1 – Alex"
  mkr-wan-francis:        # identifiant TTN, visible dans la console
    name: "Nœud 2 – Francis"
```

Les grandeurs se décrivent dans le même fichier (`metrics:`). Un booléen du `decoded_payload` se déclare comme un **état** : il s'affiche par son libellé plutôt que par 0 ou 1.

```yaml
metrics:
  vibration_detected:
    label: "Vibration"
    kind: state                     # booléen, stocké en 1 (true) / 0 (false)
    states: ["Aucune", "Détectée"]  # libellés de false puis de true
    icon: vibrate
    alert_above: 0                  # alerte dès que l'état vaut 1
```

### Autres commandes

| Commande | Effet |
|---|---|
| `make dev` | Développement : backend avec rechargement automatique + frontend Vite sur http://localhost:5173 |
| `make test` | Tests automatiques du backend (34 tests) |
| `make lint` | Vérifie le style du code, sans rien modifier |
| `make format` | Met en forme automatiquement tout le code |
| `make screenshots` | Captures des vues dans `docs/screenshots/` (serveur lancé, Chrome installé) |
| `make backup` | Copie l'historique réel (`data/ttn.db`) dans `data/backups/`, même serveur lancé |
| `make clean` | Supprime le frontend compilé ; **l'historique (`data/ttn.db`) est conservé** |

### Conservation de l'historique

Tous les messages reçus sont gardés dans `data/ttn.db`, sans limite de durée, d'un lancement à l'autre. Un nouveau nœud est ajouté automatiquement et son historique s'accumule dès son premier message. Trois points à connaître :

- **L'application doit tourner pour recevoir.** MQTT ne livre que les messages émis pendant la connexion. La Storage Integration (`STORAGE_INTEGRATION=true`) rattrape au démarrage les 24 dernières heures au maximum. Pour un historique sans trou sur plusieurs jours, il faut faire tourner l'application en continu (par exemple sur un Raspberry Pi), ou la relancer au moins une fois par 24 h avec la Storage Integration active.
- **L'historique est rattaché au `device_id` TTN.** Renommer un nœud dans `config.yaml` ne perd rien. En revanche, supprimer et recréer le nœud dans TTN sous un autre identifiant démarre un nouvel historique.
- **Sauvegarde :** `make backup` copie la base dans `data/backups/` (dossier exclu de Git).

---

## 2. Créer la clé API TTN (lecture seule)

1. Ouvrir la console : https://eu1.cloud.thethings.network/console
2. **Applications → iot-sensor-project → API keys → + Add API key**.
3. Nom : `visualisation` (par exemple). Droits : **Grant individual rights**, puis cocher **uniquement** *Read application traffic (uplink and downlink)*.
4. Créer, puis **copier la clé immédiatement** : TTN ne l'affiche qu'une fois. Elle commence par `NNSXS.`.
5. La coller dans `.env` (jamais dans le code, jamais dans Git) :

```dotenv
TTN_API_KEY=NNSXS.XXXXXXXXXXXXXXXX.YYYYYYYYYYYYYYYYYYYYYYYY
```

Ce droit unique suffit pour MQTT et pour la Storage Integration. La clé ne permet ni de modifier les nœuds, ni d'envoyer des downlinks.

### (Optionnel) Activer la Storage Integration

Elle permet de rattraper au démarrage les messages reçus pendant que l'application était éteinte.

1. Console : **Applications → iot-sensor-project → Integrations → Storage Integration → Activate Storage Integration**.
2. Dans `.env` : `STORAGE_INTEGRATION=true`.

Au démarrage, l'application demande à TTN les uplinks postérieurs au dernier message déjà en base. Les doublons sont ignorés grâce à la clé unique `(device_id, f_cnt, received_at)`. **Limite :** sur la TTN Sandbox (gratuite), la Storage Integration ne conserve que **24 heures** de données.

---

## 3. Architecture

```
                        ┌──────────────────── Backend Python (un seul processus) ─────────────────────┐
  TTN eu1               │  sources/            domain/            storage/          api/              │
  ─ MQTT / TLS 8883 ──► │  mqtt_collector ─┐                                                          │
   (clé lecture seule)  │                  ├─► parsing ──► Uplink ──► database ◄── routes ── /api ────┼─► Navigateur
  Storage Integration   │  storage_        │   (JSON TTN)              (SQLite)    │                   │   (Svelte)
  ─ HTTPS au démarrage ►│  integration ────┘        services/ingestion ─► services/realtime ─► SSE ──┼─► temps réel
                        └─────────────────────────────────────────────────────────────────────────────┘
```

**Un seul chemin pour les données.** Les deux sources (MQTT et Storage Integration) fournissent le même JSON au format TTN, qui passe toujours par `domain/parsing.py`.

### Stack et justification

| Couche | Choix | Pourquoi |
|---|---|---|
| Backend | FastAPI + aiomqtt | Tout est asynchrone dans un seul processus : client MQTT, API et flux temps réel partagent la même boucle, sans threads. Validation automatique des paramètres. |
| Stockage | SQLite | Un fichier, aucun serveur à installer. La fonction `json_each` découvre les grandeurs sans changer le schéma. |
| Temps réel | Server-Sent Events | Les données vont dans un seul sens (serveur → navigateur). C'est du HTTP simple, et le navigateur se reconnecte seul. |
| Frontend | Svelte 5 + Vite + Tailwind + ECharts | Une interface nettement plus soignée et réactive que Streamlit (qui recharge tout le script à chaque interaction). Svelte reste lisible (HTML/CSS/JS presque standard), et ECharts couvre courbes, barres empilées et infobulles. |

### Arborescence

Le backend est découpé en couches : chaque dossier a un rôle, et une couche ne dépend que des couches situées au-dessous d'elle (`api` → `services` → `storage` / `domain` → `core`).

```
iot_sensor_project/
├── Makefile, README.md, .env.example, .gitignore
├── config.yaml                    # noms des nœuds + table des grandeurs (unité, icône, seuils)
├── backend/
│   ├── requirements.txt           # dépendances de l'application
│   ├── requirements-dev.txt       # + outils de tests et de qualité
│   ├── pyproject.toml             # réglages de ruff et pytest
│   ├── app/
│   │   ├── main.py                # assemblage : démarrage, arrêt, en-têtes de sécurité
│   │   ├── core/                  # configuration
│   │   │   ├── settings.py        #   paramètres de .env (clé API en SecretStr)
│   │   │   ├── display_config.py  #   config.yaml : noms des nœuds, description des grandeurs
│   │   │   └── logging_setup.py   #   journaux avec masquage des secrets
│   │   ├── domain/                # notions LoRaWAN, sans dépendance technique
│   │   │   ├── uplink.py          #   structure d'un uplink normalisé
│   │   │   ├── parsing.py         #   message JSON de TTN → Uplink
│   │   │   └── timeutils.py       #   format unique des dates
│   │   ├── storage/
│   │   │   └── database.py        # schéma et requêtes SQLite
│   │   ├── sources/               # d'où viennent les messages
│   │   │   ├── mqtt_collector.py  #   temps réel (MQTT sur TLS, reconnexion)
│   │   │   └── storage_integration.py  # rattrapage au démarrage
│   │   ├── services/              # logique applicative
│   │   │   ├── ingestion.py       #   message → base → navigateurs
│   │   │   ├── realtime.py        #   diffusion SSE et état de connexion
│   │   │   ├── analytics.py       #   calculs affichés par chaque vue
│   │   │   └── export.py          #   export CSV / JSON
│   │   └── api/
│   │       ├── params.py          #   validation des paramètres reçus
│   │       └── routes.py          #   routes /api (fines : valider, appeler, renvoyer)
│   └── tests/                     # 34 tests pytest + messages TTN d'exemple (samples/)
├── frontend/src/
│   ├── App.svelte                 # composant racine : mise en page + page courante
│   ├── layout/                    # barre latérale, bandeau, navigation mobile, liste des pages
│   ├── views/                     # une vue par page : Now, History
│   ├── components/
│   │   ├── ui/                    #   briques génériques (graphique, section, infobulle…)
│   │   └── nodes/                 #   carte de nœud, tuile de grandeur, pied de carte radio
│   └── lib/                       # logique sans affichage
│       ├── api.js                 #   appels au backend
│       ├── live.svelte.js         #   flux temps réel (SSE)
│       ├── charts/                #   configuration ECharts + une fonction par graphique
│       └── format.js, colors.js, connection.js, ui.svelte.js
├── scripts/screenshots.sh         # captures d'écran automatiques
├── docs/                          # cours en PDF et captures pour le rapport
└── data/                          # bases SQLite et sauvegardes (non versionnées)
```

### Conventions de code

- **Commentaires en français.** Chaque fichier commence par un en-tête qui explique son rôle ; chaque fonction a une docstring (Python) ou un commentaire JSDoc (JavaScript) : ce qu'elle fait, ses paramètres, ce qu'elle renvoie. Les commentaires dans le code expliquent le *pourquoi*, pas le *quoi*.
- **Pas de nombres magiques.** Les valeurs importantes sont des constantes nommées en tête de fichier (`SILENCE_FACTOR`, `MAX_CHART_POINTS`…).
- **Logique hors de l'affichage.** Les composants Svelte affichent ; les calculs sont dans `lib/` (frontend) ou `services/` (backend).
- **Style vérifié automatiquement :** `make lint` (ruff pour Python, prettier pour le frontend), `make format` pour corriger.

### Modèle de données

- **`uplinks`** : un enregistrement par uplink. Métadonnées radio en colonnes (`best_rssi`, `best_snr`, `spreading_factor`…), `decoded_payload` brut en JSON, et ses mesures (nombres, booléens en 0/1) aplaties dans `measures_json`. Au démarrage, `measures_json` est recalculé depuis `decoded_json` si la règle d'extraction a changé : l'historique déjà reçu reste cohérent avec les nouveaux messages. Index sur `(device_id, received_at)`, unicité sur `(device_id, f_cnt, received_at)`.

### Logique métier

- **Découverte des grandeurs** : toute clé numérique ou booléenne du `decoded_payload` devient une série, sans modifier le code (`{"env": {"co2": 450}}` donne `env.co2` ; `{"vibration_detected": false}` donne `0`). Les textes sont ignorés. `config.yaml` ne fait qu'enrichir l'affichage ; une clé inconnue reçoit un nom et une couleur par défaut.
- **États** (`kind: state`) : courbe en escalier, axe gradué par les libellés, et dans les statistiques la part des mesures à l'état « vrai » au lieu du minimum et du maximum.
- **Nœud sans donnée utile** : un message sans `decoded_payload` (texte de test, formatter absent) est conservé. Le nœud s'affiche « en attente de données » avec le payload en hexadécimal et en texte.
- **En ligne ou silencieux** : silencieux si aucun message depuis 3 fois l'intervalle habituel du nœud (médiane des derniers écarts), avec un minimum réglable (`SILENT_AFTER_MINUTES`, 5 min par défaut). Le seuil s'adapte ainsi au rythme d'envoi réel.

---

## 4. Choix de l'API TTN : MQTT, Webhooks ou Storage Integration

*(Paragraphes réutilisables dans le rapport.)*

The Things Stack propose trois manières de récupérer les messages d'une application. Toutes livrent le même document JSON par uplink ; elles diffèrent par le sens de la connexion, le temps réel et l'historique.

**MQTT (retenu).** TTN embarque un broker MQTT 3.1.1. L'application s'y connecte en TLS (port 8883), s'authentifie avec le nom `iot-sensor-project@ttn` et une clé API, puis s'abonne au topic `v3/iot-sensor-project@ttn/devices/+/up`. Chaque uplink est reçu immédiatement. La connexion est **sortante** : l'application n'a pas besoin d'adresse publique, ce qui convient à un laptop d'étudiant derrière un NAT ou le Wi-Fi de l'école. Limites : TTN ne garantit que la QoS 0, et les messages émis pendant que l'application est déconnectée sont perdus.

**Webhooks.** TTN envoie chaque message par une requête HTTP vers une URL que l'on fournit. C'est la solution naturelle pour un serveur hébergé. Elle impose en revanche une adresse joignable depuis Internet : sur un laptop, il faudrait ouvrir un port ou passer par un tunnel, ce qui ajoute de la surface d'attaque et une dépendance. Il faut aussi authentifier les requêtes entrantes.

**Storage Integration.** TTN conserve lui-même les uplinks, que l'on récupère à la demande par une requête HTTPS (`GET /api/v3/as/applications/{app}/packages/storage/uplink_message`). C'est un historique, pas du temps réel : la documentation déconseille de l'interroger en continu. Sur la Sandbox, la rétention est limitée à 24 heures.

**Notre choix** combine MQTT pour le temps réel et, en option, la Storage Integration au démarrage pour combler les coupures. La même clé en lecture seule (*Read application traffic*) sert aux deux. Le dédoublonnage sur `(device_id, f_cnt, received_at)` garantit qu'un message reçu par les deux voies n'est compté qu'une fois.

---

## 5. Sécurité

| Exigence | Mise en œuvre |
|---|---|
| La clé ne sort pas du serveur | Lue depuis `.env` (`SecretStr`, masquée dans tout affichage). Aucune route ne la renvoie. Un filtre masque toute chaîne `NNSXS.…` dans les journaux. |
| Moindre privilège | Clé limitée au droit *Read application traffic*. |
| Chiffrement | MQTT sur TLS (8883) et HTTPS, certificats vérifiés. Pas d'option sans TLS. |
| Entrées validées | Types, plages et expressions régulières sur chaque paramètre d'API (identifiants TTN, grandeurs, période ≤ 31 jours) ; requêtes SQL paramétrées. |
| Surface réduite | Écoute sur `127.0.0.1` ; pas de CORS (le frontend est servi par le backend, ou relayé par Vite en dev). En-têtes `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`. |
| Export | Les cellules CSV qui commencent par `= + - @` sont neutralisées (injection de formules Excel). |
| Git | `.env` et `data/*.db` dans `.gitignore` ; `.env.example` fourni sans secret. |

---

## 6. Tests

```bash
make test
```

| Fichier | Ce qui est testé |
|---|---|
| `test_parsing.py` | Lecture des messages TTN : message complet (deux passerelles, nanosecondes), message texte non décodé, champs manquants, booléens convertis en 0/1 (message réel du nœud de Francis), enveloppe de la Storage Integration, messages inexploitables, valeurs aberrantes |
| `test_storage.py` | Recalcul des mesures déjà stockées après un changement de règle (booléens) |
| `test_analytics.py` | Intervalle habituel, tendance, réduction des séries, passage en ligne → silencieux, dédoublonnage en base |
| `test_security.py` | Rejet des identifiants et périodes invalides, neutralisation des formules CSV, masquage des clés dans les journaux |

Les messages d'exemple sont dans `backend/tests/samples/`.

---

## 7. Captures d'écran

Les captures des vues principales sont dans `docs/screenshots/`. Pour les régénérer (par exemple avec les vraies données) :

```bash
make run             # dans un premier terminal
make screenshots     # dans un second terminal
```
