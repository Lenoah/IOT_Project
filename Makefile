# ─────────────────────────────────────────────────────────────
# Commandes du projet. Lancer `make` seul affiche l'aide.
# ─────────────────────────────────────────────────────────────
PY      := .venv/bin/python
UVICORN := .venv/bin/uvicorn

.DEFAULT_GOAL := help
.PHONY: help install dev run test lint format build screenshots backup clean

help:  ## Affiche cette aide
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

install:  ## Installe les dépendances (Python dans .venv, Node dans frontend/)
	python3 -m venv .venv
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -r backend/requirements-dev.txt
	cd frontend && npm install
	@test -f .env || (cp .env.example .env && echo "→ .env créé à partir de .env.example : complétez TTN_API_KEY")

build:  ## Compile le frontend (servi ensuite par le backend sur le port 8000)
	cd frontend && npm run build

run: build  ## Lance l'application (données réelles TTN) sur http://127.0.0.1:8000
	cd backend && ../$(UVICORN) app.main:app --host 127.0.0.1 --port 8000

dev:  ## Développement : backend (rechargement auto) + frontend Vite sur http://localhost:5173
	@echo "Backend sur :8000, frontend sur http://localhost:5173 (Ctrl+C pour tout arrêter)"
	@trap 'kill 0' INT TERM; \
	(cd backend && ../$(UVICORN) app.main:app --reload --host 127.0.0.1 --port 8000) & \
	(cd frontend && npm run dev) & \
	wait

test:  ## Lance les tests automatiques du backend
	cd backend && ../$(PY) -m pytest -v

lint:  ## Vérifie le style du code (Python : ruff, frontend : prettier), sans rien modifier
	cd backend && ../.venv/bin/ruff check . && ../.venv/bin/ruff format --check .
	cd frontend && npm run lint

format:  ## Met en forme automatiquement tout le code
	cd backend && ../.venv/bin/ruff check --fix . && ../.venv/bin/ruff format .
	cd frontend && npm run format

screenshots:  ## Captures d'écran des vues (le serveur doit tourner : make run)
	./scripts/screenshots.sh

backup:  ## Sauvegarde l'historique réel (data/ttn.db) dans data/backups/, même serveur lancé
	@mkdir -p data/backups
	@$(PY) -c "import sqlite3, datetime; d = datetime.datetime.now().strftime('%Y%m%d-%H%M'); src = sqlite3.connect('data/ttn.db'); dst = sqlite3.connect(f'data/backups/ttn-{d}.db'); src.backup(dst); print(f'Sauvegarde : data/backups/ttn-{d}.db')"

clean:  ## Supprime le frontend compilé (l'historique ttn.db est conservé)
	rm -rf frontend/dist
