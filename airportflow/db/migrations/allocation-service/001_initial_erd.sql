-- Migration 001: initial 1:1 ERD schema for allocation-service (SCHEMA_ALLOCATION)
CREATE TABLE IF NOT EXISTS przydzialy_infrastruktury (
    id_przydzialu    BIGINT PRIMARY KEY,
    id_lotu          BIGINT      NOT NULL,
    typ_operacji     VARCHAR(20) NOT NULL,
    id_pasa          INT         NULL,
    id_stanowiska    INT         NULL,
    id_bramki        INT         NULL,
    czas_od          TIMESTAMP   NOT NULL,
    czas_do          TIMESTAMP   NOT NULL,
    status           VARCHAR(20) NOT NULL,
    CHECK (czas_do > czas_od),
    CHECK (id_pasa IS NOT NULL OR id_stanowiska IS NOT NULL OR id_bramki IS NOT NULL)
);
