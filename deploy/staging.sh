#!/usr/bin/env bash
# Only intended for a fresh, GitHub-hosted CI runner. No SSH or production credentials.
set -euo pipefail

if [[ "${GITHUB_ACTIONS:-}" != "true" || "${RUNNER_ENVIRONMENT:-}" != "github-hosted" ]]; then
  echo "This script must run on a GitHub-hosted runner, not on the VPS." >&2
  exit 1
fi
[[ "${GITHUB_RUN_ID:-}" =~ ^[0-9]+$ ]]
[[ "${GITHUB_RUN_ATTEMPT:-}" =~ ^[0-9]+$ ]]
cd "$(dirname "$0")/.."
project="careermap-ci-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
compose=(docker compose --project-name "$project" -f docker-compose.yml -f docker-compose.staging.yml)

if [[ -e .env || -L .env ]]; then
  echo "Refusing to overwrite an existing .env" >&2
  exit 1
fi
umask 077
python3 - <<'PY'
import secrets
from pathlib import Path
password = secrets.token_hex(24)
values = {
    "ENVIRONMENT": "staging",
    "POSTGRES_PASSWORD": password,
    "DATABASE_URL": f"postgresql+psycopg://kk:{password}@db:5432/kk",
    "REDIS_URL": "redis://redis:6379/0",
    "MINIO_ENDPOINT": "minio:9000",
    "MINIO_ACCESS_KEY": secrets.token_hex(10),
    "MINIO_SECRET_KEY": secrets.token_hex(24),
    "MINIO_BUCKET_RESUMES": "resumes",
    "LLM_PROVIDER": "fake",
    "SECRET_KEY": secrets.token_hex(48),
}
with Path(".env").open("x", encoding="utf-8") as file:
    for key, value in values.items():
        print(f"{key}={value}", file=file)
PY

cleanup() {
  local status=$?
  trap - EXIT
  if (( status != 0 )); then
    "${compose[@]}" ps -a || true
    "${compose[@]}" logs --tail=80 || true
  fi
  "${compose[@]}" down -v --remove-orphans || true
  rm -f .env
  exit "$status"
}
trap cleanup EXIT

start=$(date +%s)
echo "Deployment started: $(date -u +%FT%TZ)"
docker compose version
"${compose[@]}" config -q
"${compose[@]}" up -d --build --wait --wait-timeout 240

url=http://127.0.0.1:8080
curl -fsS --retry 10 --retry-connrefused --retry-delay 2 --max-time 10 "$url/" > /dev/null
curl -fsS --max-time 10 "$url/api/health" |
  python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["status"]=="ok" and d["database"] is True and d["redis"] is True and d["environment"]=="staging", d; print(d)'

# Check the fresh database and the correction, not just HTTP status.
revision=$("${compose[@]}" exec -T db psql -U kk -d kk -Atqc 'SELECT version_num FROM alembic_version')
[[ "$revision" == 0007_profiles_compat ]]
columns=$("${compose[@]}" exec -T db psql -U kk -d kk -Atqc "SELECT count(*) FROM information_schema.columns WHERE table_schema='public' AND ((table_name='users' AND column_name='resume' AND data_type='text') OR (table_name='applications' AND column_name='candidate' AND data_type='jsonb'))")
[[ "$columns" == 2 ]]

# A clearly labelled synthetic test review is inserted only in the temporary database.
curl -fsS --max-time 10 -H 'Content-Type: application/json' \
  -d '{"rating":5,"ease":"yes","useful":"yes","kind":"review","comment":"CI smoke test only"}' \
  "$url/api/feedback" |
  python3 -c 'import json,sys; assert json.load(sys.stdin)["status"]=="ok"'
count=$("${compose[@]}" exec -T db psql -U kk -d kk -Atqc "SELECT count(*) FROM feedback WHERE comment='CI smoke test only'")
[[ "$count" == 1 ]]

# Model the existing production schema (columns present, revision still 0006)
# using ONLY this disposable staging database. No downgrade or column deletion.
"${compose[@]}" exec -T api alembic stamp 0006_feedback
"${compose[@]}" exec -T api alembic upgrade head
revision=$("${compose[@]}" exec -T db psql -U kk -d kk -Atqc 'SELECT version_num FROM alembic_version')
[[ "$revision" == 0007_profiles_compat ]]
count=$("${compose[@]}" exec -T db psql -U kk -d kk -Atqc "SELECT count(*) FROM feedback WHERE comment='CI smoke test only'")
[[ "$count" == 1 ]]
elapsed=$(( $(date +%s) - start ))
echo "Deployment verified: $(date -u +%FT%TZ); deployment duration: ${elapsed}s"
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  {
    echo '### Isolated CD smoke test'
    echo "- Commit: ${GITHUB_SHA:-unknown}"
    echo "- Deployment duration: ${elapsed} seconds (not full TTM)"
    echo "- Web, health, PostgreSQL, Redis, both migration scenarios and feedback: PASS"
    echo "- Production was NOT contacted."
  } >> "$GITHUB_STEP_SUMMARY"
fi
