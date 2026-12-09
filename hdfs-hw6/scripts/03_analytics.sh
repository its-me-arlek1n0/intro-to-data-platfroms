#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh

"${PSQL[@]}" -f sql/02_analytics.sql | tee reports/analytics.txt
"${PSQL[@]}" -f sql/03_daily.sql | tee reports/daily.txt
