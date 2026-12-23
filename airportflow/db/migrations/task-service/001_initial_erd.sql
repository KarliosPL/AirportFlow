-- Migration 001: initial 1:1 ERD schema for task-service (SCHEMA_TASK)
CREATE TABLE IF NOT EXISTS zadania_operacyjne (
    id_zadania         BIGINT PRIMARY KEY,
    id_lotu            BIGINT      NULL,
    id_lotniska        INT         NOT NULL,
    typ_zadania        VARCHAR(40) NOT NULL,
    priorytet          SMALLINT    NOT NULL CHECK (priorytet BETWEEN 1 AND 4),
    planowany_start    TIMESTAMP   NOT NULL,
    planowany_koniec   TIMESTAMP   NOT NULL,
    rzeczywisty_start  TIMESTAMP   NULL,
    rzeczywisty_koniec TIMESTAMP   NULL,
    status             VARCHAR(20) NOT NULL,
    CHECK (planowany_koniec > planowany_start)
);
