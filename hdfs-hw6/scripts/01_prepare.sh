#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh

mkdir -p reports
identity=$("${PSQL[@]}" -Atc "SELECT current_user || '|' || current_database()")
if [ "$identity" != "team11|idp" ]; then
  echo "Неверное подключение: $identity"
  exit 1
fi

existing=$("${PSQL[@]}" -Atc "SELECT COUNT(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='team11' AND c.relname IN ('team11_ext','team11_taxi','team11_daily')")
if [ "$existing" != "0" ] || [ -e "$CSV_FILE" ]; then
  echo "Таблицы задания или временный CSV уже существуют. Проверьте их перед повторным запуском."
  exit 1
fi

cp -n "$CSV_SOURCE" "$CSV_FILE"
cmp "$CSV_SOURCE" "$CSV_FILE"
{
  "${PSQL[@]}" -c 'SELECT current_user, current_database(), current_schema();'
  wc -l -c "$CSV_FILE"
  sha256sum "$CSV_SOURCE" "$CSV_FILE"
  head -n 5 "$CSV_FILE"
} | tee reports/prepare.txt
