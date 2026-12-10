#!/usr/bin/env bash
# Produit les captures d'écran des vues principales (pour le rapport) avec Chrome
# en mode « headless » (sans fenêtre). Le serveur doit tourner (make run).
#   Usage : ./scripts/screenshots.sh [http://127.0.0.1:8000]
set -euo pipefail
URL="${1:-http://127.0.0.1:8000}"
OUT="$(cd "$(dirname "$0")/.." && pwd)/docs/screenshots"
CHROME="$(command -v google-chrome || command -v chromium || command -v chromium-browser)"
mkdir -p "$OUT"
PROFILE="$(mktemp -d)"
trap 'rm -rf "$PROFILE"' EXIT

shot() {  # shot <nom> <route> <hauteur>
  timeout 40 "$CHROME" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$PROFILE" \
    --window-size=1440,"$3" --virtual-time-budget=6000 \
    --screenshot="$OUT/$1.png" "$URL/?capture#/$2" >/dev/null 2>&1
  echo "  $OUT/$1.png"
}

echo "Captures dans $OUT :"
shot 01-maintenant maintenant 900
shot 02-historique historique 900
