-- Migration 001: initial 1:1 ERD schema for personnel-service (SCHEMA_PERSONNEL)
CREATE TABLE IF NOT EXISTS zmiany (
    id_zmiany        BIGINT PRIMARY KEY,
    id_lotniska      INT         NOT NULL,
    id_uzytkownika   INT         NOT NULL,
    czas_rozpoczecia TIMESTAMP   NOT NULL,
    czas_zakonczenia TIMESTAMP   NOT NULL,
    status           VARCHAR(20) NOT NULL,
    CHECK (czas_zakonczenia > czas_rozpoczecia)
);

CREATE TABLE IF NOT EXISTS przydzial_zadan_personel (
    id_zadania       BIGINT      NOT NULL,
    id_uzytkownika   INT         NOT NULL,
    rola_w_zadaniu   VARCHAR(40) NOT NULL,
    czas_przydzialu  TIMESTAMP   NOT NULL,
    PRIMARY KEY (id_zadania, id_uzytkownika)
);
