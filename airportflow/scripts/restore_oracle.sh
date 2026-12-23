#!/usr/bin/env bash
# Procedura odtworzenia wolumenu Oracle Free oraz opcjonalnie wolumenu audytu (NFR-15, R-06)
set -euo pipefail

ARCHIVE_PATH="${1:?Podaj sciezke do pliku tar.gz z kopia zapasowa Oracle}"
AUDIT_ARCHIVE_PATH="${2:-}"

if [[ ! -f "${ARCHIVE_PATH}" ]]; then
  echo "Blad: nie znaleziono archiwum Oracle ${ARCHIVE_PATH}" >&2
  exit 1
fi

ARCHIVE_DIR="$(cd "$(dirname "${ARCHIVE_PATH}")" && pwd)"
ARCHIVE_FILE="$(basename "${ARCHIVE_PATH}")"

echo "[RESTORE] Zatrzymywanie kontenera Oracle..."
docker compose stop airportflow-oracle-db

echo "[RESTORE] Odtwarzanie wolumenu airportflow_oracle_data_vol z ${ARCHIVE_FILE}..."
docker run --rm \
  -v airportflow_oracle_data_vol:/data \
  -v "${ARCHIVE_DIR}:/backup:ro" \
  alpine sh -c "rm -rf /data/* && tar -xzf /backup/${ARCHIVE_FILE} -C /data"

if [[ -n "${AUDIT_ARCHIVE_PATH}" ]]; then
  if [[ ! -f "${AUDIT_ARCHIVE_PATH}" ]]; then
    echo "Blad: nie znaleziono archiwum audytu ${AUDIT_ARCHIVE_PATH}" >&2
    exit 1
  fi
  AUDIT_DIR="$(cd "$(dirname "${AUDIT_ARCHIVE_PATH}")" && pwd)"
  AUDIT_FILE="$(basename "${AUDIT_ARCHIVE_PATH}")"
  echo "[RESTORE] Odtwarzanie wolumenu airportflow_reporting_audit_vol z ${AUDIT_FILE}..."
  docker run --rm \
    -v airportflow_reporting_audit_vol:/data \
    -v "${AUDIT_DIR}:/backup:ro" \
    alpine sh -c "rm -rf /data/* && tar -xzf /backup/${AUDIT_FILE} -C /data"
fi

echo "[RESTORE] Ponowne uruchamianie kontenera Oracle..."
docker compose start airportflow-oracle-db
echo "[RESTORE] Odtworzenie zakonczone. Zweryfikuj endpoint /api/v1/health/cluster."
