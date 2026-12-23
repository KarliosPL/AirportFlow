-- Migration 001: initial 1:1 ERD schema for flight-service (SCHEMA_FLIGHT)
CREATE TABLE IF NOT EXISTS linie_lotnicze (
    id_linii         INT PRIMARY KEY,
    kod_iata         VARCHAR(3)   NOT NULL UNIQUE,
    nazwa            VARCHAR(100) NOT NULL,
    kraj             VARCHAR(60)  NOT NULL
);

CREATE TABLE IF NOT EXISTS samoloty (
    id_samolotu      INT PRIMARY KEY,
    id_linii         INT          NOT NULL REFERENCES linie_lotnicze(id_linii),
    nr_rejestracyjny VARCHAR(15)  NOT NULL UNIQUE,
    model            VARCHAR(50)  NOT NULL,
    kategoria_icao   CHAR(1)      NOT NULL,
    liczba_miejsc    INT          NOT NULL,
    status           VARCHAR(20)  NOT NULL
);

CREATE TABLE IF NOT EXISTS loty (
    id_lotu              BIGINT PRIMARY KEY,
    numer_lotu           VARCHAR(10) NOT NULL,
    id_linii             INT         NOT NULL REFERENCES linie_lotnicze(id_linii),
    id_samolotu          INT         NOT NULL REFERENCES samoloty(id_samolotu),
    id_lotniska_wylotu   INT         NOT NULL,
    id_lotniska_przylotu INT         NOT NULL,
    planowany_wylot      TIMESTAMP   NOT NULL,
    rzeczywisty_wylot    TIMESTAMP   NULL,
    planowany_przylot    TIMESTAMP   NOT NULL,
    rzeczywisty_przylot  TIMESTAMP   NULL,
    status               VARCHAR(20) NOT NULL,
    kod_opoznienia       VARCHAR(10) NULL,
    CHECK (planowany_przylot > planowany_wylot)
);

CREATE TABLE IF NOT EXISTS historia_zdarzen_lotu (
    id_zdarzenia     BIGINT PRIMARY KEY,
    id_lotu          BIGINT       NOT NULL REFERENCES loty(id_lotu) ON DELETE CASCADE,
    id_uzytkownika   INT          NULL,
    typ_zdarzenia    VARCHAR(30)  NOT NULL,
    stara_wartosc    VARCHAR(100) NULL,
    nowa_wartosc     VARCHAR(100) NULL,
    powod            TEXT         NULL,
    czas_zdarzenia   TIMESTAMP    NOT NULL
);
