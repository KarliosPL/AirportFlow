#!/usr/bin/env bash
# Procedura kopii zapasowej wolumenu Oracle Free (NFR-15, R-06)
set -euo pipefail

BACKUP_DIR="${1:-./backups}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
CONTAINER="airportflow-oracle-db"
ARCHIVE_NAME="oracle_data_${TIMESTAMP}.tar.gz"

mkdir -p "${BACKUP_DIR}"
echo "[BACKUP] Tworzenie eksportu schematow Data Pump w ${CONTAINER}..."
docker exec "${CONTAINER}" bash -lc 'mkdir -p /opt/oracle/admin/FREE/dpdump && expdp system/${ORACLE_PASSWORD:-AirportFlowSys2026!}@FREEPDB1 schemas=AF_IDENTITY,AF_FLIGHT,AF_INFRASTRUCTURE,AF_ALLOCATION,AF_TASK,AF_PERSONNEL,AF_RESOURCE,AF_REPORTING directory=DATA_PUMP_DIR dumpfile=airportflow_'"${TIMESTAMP}"'.dmp logfile=airportflow_'"${TIMESTAMP}"'.log reuse_dumpfiles=YES'

echo "[BACKUP] Archiwizacja wolumenu oracle_data_vol -> ${BACKUP_DIR}/${ARCHIVE_NAME}"
docker run --rm \
  -v airportflow_oracle_data_vol:/data:ro \
  -v "$(cd "${BACKUP_DIR}" && pwd)":/backup \
  alpine tar -czf "/backup/${ARCHIVE_NAME}" -C /data .

echo "[BACKUP] Gotowe: ${BACKUP_DIR}/${ARCHIVE_NAME}"
