#!/usr/bin/env bash
source /usr/cloudberry-db/cloudberry-env.sh

export PGHOST="team-05-nn"
export PGUSER="team11"
export PGDATABASE="idp"
export HW6_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CSV_SOURCE="/srv/gpfdist/taxi_small.csv"
export CSV_FILE="/srv/gpfdist/team11/taxi_small.csv"
export GPFDIST_URL="gpfdist://team-05-en:8081/team11/taxi_small.csv"

PSQL=(psql -X -v ON_ERROR_STOP=1)
