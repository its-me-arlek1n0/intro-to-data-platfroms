#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh

"${PSQL[@]}" -v gpfdist_url="$GPFDIST_URL" -f sql/01_load.sql | tee reports/load.txt

expected=$(python3 -c 'import csv,os; print(sum(1 for _ in csv.DictReader(open(os.environ["CSV_SOURCE"]))))')
external=$("${PSQL[@]}" -Atc 'SELECT COUNT(*) FROM team11.team11_ext')
internal=$("${PSQL[@]}" -Atc 'SELECT COUNT(*) FROM team11.team11_taxi')
printf 'CSV: %s; внешняя таблица: %s; внутренняя таблица: %s\n' "$expected" "$external" "$internal" | tee reports/counts.txt
test "$expected" = "$external"
test "$expected" = "$internal"
