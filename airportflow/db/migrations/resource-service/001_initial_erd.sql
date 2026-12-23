-- Migration 001: initial 1:1 ERD schema for resource-service (SCHEMA_RESOURCE)
CREATE TABLE IF NOT EXISTS zasoby_naziemne (
    id_zasobu        INT PRIMARY KEY,
    id_lotniska      INT         NOT NULL,
    typ_zasobu       VARCHAR(40) NOT NULL,
    nr_inwentarzowy  VARCHAR(30) NOT NULL UNIQUE,
    status           VARCHAR(20) NOT NULL,
    ostatni_przeglad DATE        NULL
);

CREATE TABLE IF NOT EXISTS rezerwacje_zasobow (
    id_rezerwacji    BIGINT PRIMARY KEY,
    id_zasobu        INT         NOT NULL REFERENCES zasoby_naziemne(id_zasobu),
    id_zadania       BIGINT      NOT NULL,
    czas_od          TIMESTAMP   NOT NULL,
    czas_do          TIMESTAMP   NOT NULL,
    status           VARCHAR(20) NOT NULL,
    CHECK (czas_do > czas_od)
);
