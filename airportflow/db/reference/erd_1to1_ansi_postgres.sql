-- =============================================================================
-- AirportFlow - Reference 1:1 ERD DDL (ANSI SQL / PostgreSQL)
-- Dokladnie 16 tabel z pelnymi relacjami FOREIGN KEY miedzy domenami.
-- Plik referencyjny do dokumentacji i weryfikacji spojnosci modelu ERD.
-- =============================================================================

CREATE TABLE role (
    id_roli              INT PRIMARY KEY,
    nazwa_roli           VARCHAR(40)  NOT NULL UNIQUE,
    poziom_uprawnien     INT          NOT NULL,
    opis                 VARCHAR(200) NULL
);

CREATE TABLE lotniska (
    id_lotniska          INT PRIMARY KEY,
    kod_iata             CHAR(3)      NOT NULL UNIQUE,
    kod_icao             CHAR(4)      NOT NULL UNIQUE,
    nazwa                VARCHAR(120) NOT NULL,
    miasto               VARCHAR(80)  NOT NULL,
    kraj                 VARCHAR(60)  NOT NULL,
    strefa_czasowa       VARCHAR(40)  NOT NULL,
    status               VARCHAR(20)  NOT NULL
);

CREATE TABLE uzytkownicy (
    id_uzytkownika       INT PRIMARY KEY,
    id_roli              INT          NOT NULL REFERENCES role(id_roli),
    id_lotniska          INT          NULL REFERENCES lotniska(id_lotniska),
    email                VARCHAR(120) NOT NULL UNIQUE,
    haslo_hash           VARCHAR(255) NOT NULL,
    imie                 VARCHAR(50)  NOT NULL,
    nazwisko             VARCHAR(60)  NOT NULL,
    stanowisko           VARCHAR(60)  NULL,
    aktywny              BOOLEAN      NOT NULL
);

CREATE TABLE pasy_startowe (
    id_pasa              INT PRIMARY KEY,
    id_lotniska          INT          NOT NULL REFERENCES lotniska(id_lotniska),
    oznaczenie           VARCHAR(10)  NOT NULL,
    dlugosc_m            INT          NOT NULL,
    status               VARCHAR(20)  NOT NULL
);

CREATE TABLE stanowiska_postojowe (
    id_stanowiska        INT PRIMARY KEY,
    id_lotniska          INT          NOT NULL REFERENCES lotniska(id_lotniska),
    numer_stanowiska     VARCHAR(15)  NOT NULL,
    max_kategoria_icao   CHAR(1)      NOT NULL,
    czy_rekaw            BOOLEAN      NOT NULL,
    status               VARCHAR(20)  NOT NULL
);

CREATE TABLE bramki (
    id_bramki            INT PRIMARY KEY,
    id_lotniska          INT          NOT NULL REFERENCES lotniska(id_lotniska),
    id_stanowiska        INT          NULL REFERENCES stanowiska_postojowe(id_stanowiska),
    terminal             VARCHAR(20)  NOT NULL,
    numer_bramki         VARCHAR(10)  NOT NULL,
    status               VARCHAR(20)  NOT NULL
);

CREATE TABLE linie_lotnicze (
    id_linii             INT PRIMARY KEY,
    kod_iata             VARCHAR(3)   NOT NULL UNIQUE,
    nazwa                VARCHAR(100) NOT NULL,
    kraj                 VARCHAR(60)  NOT NULL
);

CREATE TABLE samoloty (
    id_samolotu          INT PRIMARY KEY,
    id_linii             INT          NOT NULL REFERENCES linie_lotnicze(id_linii),
    nr_rejestracyjny     VARCHAR(15)  NOT NULL UNIQUE,
    model                VARCHAR(50)  NOT NULL,
    kategoria_icao       CHAR(1)      NOT NULL,
    liczba_miejsc        INT          NOT NULL,
    status               VARCHAR(20)  NOT NULL
);

CREATE TABLE loty (
    id_lotu              BIGINT PRIMARY KEY,
    numer_lotu           VARCHAR(10)  NOT NULL,
    id_linii             INT          NOT NULL REFERENCES linie_lotnicze(id_linii),
    id_samolotu          INT          NOT NULL REFERENCES samoloty(id_samolotu),
    id_lotniska_wylotu   INT          NOT NULL REFERENCES lotniska(id_lotniska),
    id_lotniska_przylotu INT          NOT NULL REFERENCES lotniska(id_lotniska),
    planowany_wylot      TIMESTAMP    NOT NULL,
    rzeczywisty_wylot    TIMESTAMP    NULL,
    planowany_przylot    TIMESTAMP    NOT NULL,
    rzeczywisty_przylot  TIMESTAMP    NULL,
    status               VARCHAR(20)  NOT NULL,
    kod_opoznienia       VARCHAR(10)  NULL,
    CHECK (planowany_przylot > planowany_wylot)
);

CREATE TABLE historia_zdarzen_lotu (
    id_zdarzenia         BIGINT PRIMARY KEY,
    id_lotu              BIGINT       NOT NULL REFERENCES loty(id_lotu) ON DELETE CASCADE,
    id_uzytkownika       INT          NULL REFERENCES uzytkownicy(id_uzytkownika),
    typ_zdarzenia        VARCHAR(30)  NOT NULL,
    stara_wartosc        VARCHAR(100) NULL,
    nowa_wartosc         VARCHAR(100) NULL,
    powod                TEXT         NULL,
    czas_zdarzenia       TIMESTAMP    NOT NULL
);

CREATE TABLE przydzialy_infrastruktury (
    id_przydzialu        BIGINT PRIMARY KEY,
    id_lotu              BIGINT       NOT NULL REFERENCES loty(id_lotu),
    typ_operacji         VARCHAR(20)  NOT NULL,
    id_pasa              INT          NULL REFERENCES pasy_startowe(id_pasa),
    id_stanowiska        INT          NULL REFERENCES stanowiska_postojowe(id_stanowiska),
    id_bramki            INT          NULL REFERENCES bramki(id_bramki),
    czas_od              TIMESTAMP    NOT NULL,
    czas_do              TIMESTAMP    NOT NULL,
    status               VARCHAR(20)  NOT NULL,
    CHECK (czas_do > czas_od),
    CHECK (id_pasa IS NOT NULL OR id_stanowiska IS NOT NULL OR id_bramki IS NOT NULL)
);

CREATE TABLE zadania_operacyjne (
    id_zadania           BIGINT PRIMARY KEY,
    id_lotu              BIGINT       NULL REFERENCES loty(id_lotu),
    id_lotniska          INT          NOT NULL REFERENCES lotniska(id_lotniska),
    typ_zadania          VARCHAR(40)  NOT NULL,
    priorytet            SMALLINT     NOT NULL CHECK (priorytet BETWEEN 1 AND 4),
    planowany_start      TIMESTAMP    NOT NULL,
    planowany_koniec     TIMESTAMP    NOT NULL,
    rzeczywisty_start    TIMESTAMP    NULL,
    rzeczywisty_koniec   TIMESTAMP    NULL,
    status               VARCHAR(20)  NOT NULL,
    CHECK (planowany_koniec > planowany_start)
);

CREATE TABLE zmiany (
    id_zmiany            BIGINT PRIMARY KEY,
    id_lotniska          INT          NOT NULL REFERENCES lotniska(id_lotniska),
    id_uzytkownika       INT          NOT NULL REFERENCES uzytkownicy(id_uzytkownika),
    czas_rozpoczecia     TIMESTAMP    NOT NULL,
    czas_zakonczenia     TIMESTAMP    NOT NULL,
    status               VARCHAR(20)  NOT NULL,
    CHECK (czas_zakonczenia > czas_rozpoczecia)
);

CREATE TABLE przydzial_zadan_personel (
    id_zadania           BIGINT       NOT NULL REFERENCES zadania_operacyjne(id_zadania),
    id_uzytkownika       INT          NOT NULL REFERENCES uzytkownicy(id_uzytkownika),
    rola_w_zadaniu       VARCHAR(40)  NOT NULL,
    czas_przydzialu      TIMESTAMP    NOT NULL,
    PRIMARY KEY (id_zadania, id_uzytkownika)
);

CREATE TABLE zasoby_naziemne (
    id_zasobu            INT PRIMARY KEY,
    id_lotniska          INT          NOT NULL REFERENCES lotniska(id_lotniska),
    typ_zasobu           VARCHAR(40)  NOT NULL,
    nr_inwentarzowy      VARCHAR(30)  NOT NULL UNIQUE,
    status               VARCHAR(20)  NOT NULL,
    ostatni_przeglad     DATE         NULL
);

CREATE TABLE rezerwacje_zasobow (
    id_rezerwacji        BIGINT PRIMARY KEY,
    id_zasobu            INT          NOT NULL REFERENCES zasoby_naziemne(id_zasobu),
    id_zadania           BIGINT       NOT NULL REFERENCES zadania_operacyjne(id_zadania),
    czas_od              TIMESTAMP    NOT NULL,
    czas_do              TIMESTAMP    NOT NULL,
    status               VARCHAR(20)  NOT NULL,
    CHECK (czas_do > czas_od)
);
