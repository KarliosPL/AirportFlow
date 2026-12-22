-- =============================================================================
-- AirportFlow - Oracle SQL Free 23c
-- 01_create_schemas.sql: Izolacja logiczna schematow per mikroserwis (NFR-16)
-- =============================================================================
ALTER SESSION SET CONTAINER = FREEPDB1;

DECLARE
    TYPE t_users IS TABLE OF VARCHAR2(40);
    v_users t_users := t_users(
        'AF_IDENTITY',
        'AF_FLIGHT',
        'AF_INFRASTRUCTURE',
        'AF_ALLOCATION',
        'AF_TASK',
        'AF_PERSONNEL',
        'AF_RESOURCE',
        'AF_REPORTING'
    );
    v_cnt NUMBER;
BEGIN
    FOR i IN 1 .. v_users.COUNT LOOP
        SELECT COUNT(*) INTO v_cnt FROM dba_users WHERE username = v_users(i);
        IF v_cnt = 0 THEN
            EXECUTE IMMEDIATE
                'CREATE USER ' || v_users(i) ||
                ' IDENTIFIED BY "AirportFlowSvc2026!" ' ||
                'DEFAULT TABLESPACE USERS TEMPORARY TABLESPACE TEMP ' ||
                'QUOTA UNLIMITED ON USERS';
            EXECUTE IMMEDIATE 'GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE SEQUENCE, CREATE INDEX TO ' || v_users(i);
        END IF;
    END LOOP;
END;
/
