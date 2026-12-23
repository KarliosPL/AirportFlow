-- Migration 001: initial 1:1 ERD schema for identity-service (SCHEMA_IDENTITY)
CREATE TABLE IF NOT EXISTS role (
    id_roli          INT PRIMARY KEY,
    nazwa_roli       VARCHAR(40)  NOT NULL UNIQUE,
    poziom_uprawnien INT          NOT NULL,
    opis             VARCHAR(200) NULL
);

CREATE TABLE IF NOT EXISTS uzytkownicy (
    id_uzytkownika   INT PRIMARY KEY,
    id_roli          INT          NOT NULL REFERENCES role(id_roli),
    id_lotniska      INT          NULL,
    email            VARCHAR(120) NOT NULL UNIQUE,
    haslo_hash       VARCHAR(255) NOT NULL,
    imie             VARCHAR(50)  NOT NULL,
    nazwisko         VARCHAR(60)  NOT NULL,
    stanowisko       VARCHAR(60)  NULL,
    aktywny          BOOLEAN      NOT NULL
);
