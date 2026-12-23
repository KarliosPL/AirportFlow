-- Migration 001: initial 1:1 ERD schema for infrastructure-service (SCHEMA_INFRA)
CREATE TABLE IF NOT EXISTS lotniska (
    id_lotniska      INT PRIMARY KEY,
    kod_iata         CHAR(3)      NOT NULL UNIQUE,
    kod_icao         CHAR(4)      NOT NULL UNIQUE,
    nazwa            VARCHAR(120) NOT NULL,
    miasto           VARCHAR(80)  NOT NULL,
    kraj             VARCHAR(60)  NOT NULL,
    strefa_czasowa   VARCHAR(40)  NOT NULL,
    status           VARCHAR(20)  NOT NULL
);

CREATE TABLE IF NOT EXISTS pasy_startowe (
    id_pasa          INT PRIMARY KEY,
    id_lotniska      INT          NOT NULL REFERENCES lotniska(id_lotniska),
    oznaczenie       VARCHAR(10)  NOT NULL,
    dlugosc_m        INT          NOT NULL,
    status           VARCHAR(20)  NOT NULL
);

CREATE TABLE IF NOT EXISTS stanowiska_postojowe (
    id_stanowiska      INT PRIMARY KEY,
    id_lotniska        INT         NOT NULL REFERENCES lotniska(id_lotniska),
    numer_stanowiska   VARCHAR(15) NOT NULL,
    max_kategoria_icao CHAR(1)     NOT NULL,
    czy_rekaw          BOOLEAN     NOT NULL,
    status             VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS bramki (
    id_bramki        INT PRIMARY KEY,
    id_lotniska      INT          NOT NULL REFERENCES lotniska(id_lotniska),
    id_stanowiska    INT          NULL REFERENCES stanowiska_postojowe(id_stanowiska),
    terminal         VARCHAR(20)  NOT NULL,
    numer_bramki     VARCHAR(10)  NOT NULL,
    status           VARCHAR(20)  NOT NULL
);
