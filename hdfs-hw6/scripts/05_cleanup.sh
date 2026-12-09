#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh

if [ "${1:-}" != "--confirm" ] || [ "$#" -ne 1 ]; then
  echo "Для удаления только внешней таблицы и временного CSV: bash scripts/05_cleanup.sh --confirm"
  exit 1
fi

# Удаляются только временные объекты этой работы.
"${PSQL[@]}" -f sql/05_cleanup.sql | tee reports/cleanup.txt
rm -f -- "$CSV_FILE"

remaining=$("${PSQL[@]}" -Atc "SELECT COUNT(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='team11' AND c.relname='team11_ext'")
test "$remaining" = "0"
test ! -e "$CSV_FILE"
{
  echo "Внешняя таблица team11.team11_ext удалена"
  echo "Временный CSV $CSV_FILE удалён"
  "${PSQL[@]}" -c 'SELECT COUNT(*) AS taxi_rows FROM team11.team11_taxi;' -c 'SELECT * FROM team11.team11_daily ORDER BY pickup_day;'
} | tee -a reports/cleanup.txt
