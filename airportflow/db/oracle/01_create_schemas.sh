#!/usr/bin/env bash
# =============================================================================
# AirportFlow - Oracle SQL Free 23c
# 01_create_schemas.sh: Izolacja logiczna schematow per mikroserwis (NFR-16)
# =============================================================================
set -euo pipefail

APP_PASSWORD="${ORACLE_APP_PASSWORD:-AirportFlowSvc2026!}"
SERVICE_NAME="${ORACLE_SERVICE:-FREEPDB1}"

sqlplus -s / as sysdba <<SQL
WHENEVER SQLERROR EXIT FAILURE;
ALTER SESSION SET CONTAINER = ${SERVICE_NAME};

DECLARE
    TYPE t_users IS TABLE OF VARCHAR2(40);
    v_users t_users := t_users(
        'SCHEMA_IDENTITY',
        'SCHEMA_FLIGHT',
        'SCHEMA_INFRA',
        'SCHEMA_ALLOCATION',
        'SCHEMA_TASK',
        'SCHEMA_PERSONNEL',
        'SCHEMA_RESOURCE',
        'SCHEMA_REPORTING'
    );
    v_cnt NUMBER;
BEGIN
    FOR i IN 1 .. v_users.COUNT LOOP
        SELECT COUNT(*) INTO v_cnt FROM dba_users WHERE username = v_users(i);
        IF v_cnt = 0 THEN
            EXECUTE IMMEDIATE
                'CREATE USER ' || v_users(i) ||
                ' IDENTIFIED BY "${APP_PASSWORD}" ' ||
                'DEFAULT TABLESPACE USERS TEMPORARY TABLESPACE TEMP ' ||
                'QUOTA UNLIMITED ON USERS';
            EXECUTE IMMEDIATE
                'GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE SEQUENCE, CREATE INDEX TO ' ||
                v_users(i);
        END IF;
    END LOOP;
END;
/
EXIT;
SQL
