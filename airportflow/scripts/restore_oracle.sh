#!/usr/bin/env bash
# Procedura odtworzenia wolumenu Oracle Free z kopii zapasowej (NFR-15, R-06)
set -euo pipefail

ARCHIVE_PATH="${1:?Podaj sciezke do pliku tar.gz z kopia zapasowa}"
if [[ ! -f "${ARCHIVE_PATH}" ]]; then
  echo "Blad: nie znaleziono archiwum ${ARCHIVE_PATH}" >&2
  exit 1
fi

ARCHIVE_DIR="$(cd "$(dirname "${ARCHIVE_PATH}")" && pwd)"
ARCHIVE_FILE="$(basename "${ARCHIVE_PATH}")"

echo "[RESTORE] Zatrzymywanie kontenera Oracle..."
docker compose stop airportflow-oracle-db

echo "[RESTORE] Odtwarzanie wolumenu airportflow_oracle_data_vol z ${ARCHIVE_FILE}..."
docker run --rm \
  -v airportflow_oracle_data_vol:/data \
  -v "${ARCHIVE_DIR}":/backup:ro \
  alpine sh -c "rm -rf /data/* && tar -xzf /backup/${ARCHIVE_FILE} -C /data"

echo "[RESTORE] Ponowne uruchamianie kontenera Oracle..."
docker compose start airportflow-oracle-db
echo "[RESTORE] Odtworzenie zakonczone. Zweryfikuj endpoint /api/v1/health/cluster."
