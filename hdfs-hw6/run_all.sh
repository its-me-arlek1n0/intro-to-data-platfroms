#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != "--cleanup" ]; }; then
  echo "Использование: bash run_all.sh [--cleanup]"
  exit 1
fi

bash scripts/01_prepare.sh
bash scripts/02_load.sh
bash scripts/03_analytics.sh
bash scripts/04_check.sh

if [ "${1:-}" = "--cleanup" ]; then
  bash scripts/05_cleanup.sh --confirm
else
  echo "Проверки завершены. Для обязательной уборки: bash scripts/05_cleanup.sh --confirm"
fi
