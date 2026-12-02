#!/usr/bin/env bash
# Щотижневий знімок переглядів оголошень для обох магазинів. Docker не потрібен, лише інтернет.
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
set -a; source .env; set +a

for shop in a b; do
  SHOP=$shop python -m src.extract.extract_listings
  SHOP=$shop python -m src.extract.snapshot_views
done