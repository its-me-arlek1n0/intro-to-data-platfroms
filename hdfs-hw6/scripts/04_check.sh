#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source ./env.sh

"${PSQL[@]}" -f sql/04_check.sql | tee reports/check.txt
python3 app/check_result.py | tee reports/verification.txt
