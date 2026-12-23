#!/usr/bin/env bash
# Procedura kopii zapasowej Oracle Free oraz wolumenu audytu (NFR-15, R-06)
set -euo pipefail

BACKUP_DIR="${1:-./backups}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
CONTAINER="airportflow-oracle-db"
ORACLE_VOL="airportflow_oracle_data_vol"
AUDIT_VOL="airportflow_reporting_audit_vol"
ARCHIVE_NAME="oracle_data_${TIMESTAMP}.tar.gz"
AUDIT_ARCHIVE_NAME="reporting_audit_${TIMESTAMP}.tar.gz"
DUMP_FILE="airportflow_${TIMESTAMP}.dmp"
LOG_FILE="airportflow_${TIMESTAMP}.log"
SCHEMAS="SCHEMA_IDENTITY,SCHEMA_FLIGHT,SCHEMA_INFRA,SCHEMA_ALLOCATION,SCHEMA_TASK,SCHEMA_PERSONNEL,SCHEMA_RESOURCE"
STOPPED_ORACLE=0

cleanup() {
  if [[ "${STOPPED_ORACLE}" -eq 1 ]]; then
    echo "[BACKUP] Uruchamianie kontenera ${CONTAINER}..."
    docker start "${CONTAINER}" >/dev/null || true
  fi
}
trap cleanup EXIT

mkdir -p "${BACKUP_DIR}"
ABS_BACKUP_DIR="$(cd "${BACKUP_DIR}" && pwd)"

echo "[BACKUP] Tworzenie eksportu schematow Data Pump w ${CONTAINER}..."
docker exec "${CONTAINER}" bash -lc \
  "mkdir -p /opt/oracle/admin/FREE/dpdump && expdp system/\${ORACLE_PASSWORD:-AirportFlowSys2026!}@FREEPDB1 schemas=${SCHEMAS} directory=DATA_PUMP_DIR dumpfile=${DUMP_FILE} logfile=${LOG_FILE} reuse_dumpfiles=YES"

echo "[BACKUP] Kopiowanie plikow Data Pump do ${ABS_BACKUP_DIR}..."
docker cp "${CONTAINER}:/opt/oracle/admin/FREE/dpdump/${DUMP_FILE}" "${ABS_BACKUP_DIR}/${DUMP_FILE}"
docker cp "${CONTAINER}:/opt/oracle/admin/FREE/dpdump/${LOG_FILE}" "${ABS_BACKUP_DIR}/${LOG_FILE}"

echo "[BACKUP] Zatrzymywanie ${CONTAINER} przed spojnym snapshotem wolumenu..."
docker stop "${CONTAINER}" >/dev/null
STOPPED_ORACLE=1

echo "[BACKUP] Archiwizacja wolumenu ${ORACLE_VOL} -> ${ABS_BACKUP_DIR}/${ARCHIVE_NAME}"
docker run --rm \
  -v "${ORACLE_VOL}:/data:ro" \
  -v "${ABS_BACKUP_DIR}:/backup" \
  alpine tar -czf "/backup/${ARCHIVE_NAME}" -C /data .

if docker volume inspect "${AUDIT_VOL}" >/dev/null 2>&1; then
  echo "[BACKUP] Archiwizacja wolumenu audytu ${AUDIT_VOL} -> ${ABS_BACKUP_DIR}/${AUDIT_ARCHIVE_NAME}"
  docker run --rm \
    -v "${AUDIT_VOL}:/data:ro" \
    -v "${ABS_BACKUP_DIR}:/backup" \
    alpine tar -czf "/backup/${AUDIT_ARCHIVE_NAME}" -C /data .
fi

echo "[BACKUP] Gotowe: ${ABS_BACKUP_DIR}/${ARCHIVE_NAME}, ${ABS_BACKUP_DIR}/${DUMP_FILE}"
