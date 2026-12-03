#!/usr/bin/env bash
# Оновлює дані магазинів з Etsy і створює HTML-звіти.
#   ./scripts/make_reports.sh                  повне оновлення: Etsy -> файли -> база -> звіти
#   ./scripts/make_reports.sh --reports-only   лише звіти з уже завантаженої бази (швидко)
# Назви магазинів задай локально в .env: TITLE_A="..." і TITLE_B="..."
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
set -a; source .env; set +a

case "${1:-full}" in
  full|--reports-only) MODE="${1:-full}" ;;
  *) echo "Невідомий параметр: $1 (є лише --reports-only)"; exit 1 ;;
esac

echo "== База даних"
docker compose up -d
for i in $(seq 1 30); do
  python -c "from src.load.load_real_data import get_engine; get_engine().connect().close()" 2>/dev/null && break
  if [ "$i" = 30 ]; then echo "База не відповідає: перевір, що Docker Desktop запущено"; exit 1; fi
  sleep 2
done

run_shop () {
  local shop="$1" title="$2"
  export SHOP="$shop" SHOP_TITLE="$title"
  echo; echo "== Магазин ${shop^^}"
  if [ "$MODE" = "full" ]; then
    python -m src.extract.extract_listings
    python -m src.extract.snapshot_views || echo "(знімок переглядів за сьогодні вже є)"
    python -m src.extract.extract_receipts
    python -m src.extract.extract_ledger
    python -m src.load.load_real_data
    local costs
    costs="$(python -c "from src.shop import RAW; print(RAW / 'costs.xlsx')")"
    if [ -f "$costs" ]; then
      python -m src.load.load_costs
    else
      echo "(собівартість не внесена: пропускаю)"
    fi
  fi
  python src/analysis/owner_report.py
}

run_shop a "${TITLE_A:-}"
run_shop b "${TITLE_B:-}"

echo; echo "Готово. Найновіші файли в reports/:"
ls -t reports | head -n 2