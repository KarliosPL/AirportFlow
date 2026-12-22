-- =============================================================================
-- AirportFlow - Oracle SQL Free 23c
-- 04_seed_data.sql: Dane syntetyczne / demonstracyjne (bez danych osobowych, C-03)
-- Uwaga: W srodowisku mikroserwisowym kazdy serwis posiada rowniez idempotentny
--        seeder w Pythonie (seed.py), ktory wypelnia wlasny schemat przy starcie.
-- =============================================================================
ALTER SESSION SET CONTAINER = FREEPDB1;

INSERT INTO AF_IDENTITY.Role (nazwa, poziom_uprawnien, opis) VALUES ('ADMIN', 100, 'Administrator systemu, kont, rol i konfiguracji');
INSERT INTO AF_IDENTITY.Role (nazwa, poziom_uprawnien, opis) VALUES ('MANAGER', 80, 'Kierownik operacyjny lotniska');
INSERT INTO AF_IDENTITY.Role (nazwa, poziom_uprawnien, opis) VALUES ('OPERATOR', 60, 'Operator / dyspozytor operacji lotniczych');
INSERT INTO AF_IDENTITY.Role (nazwa, poziom_uprawnien, opis) VALUES ('PLANNER', 50, 'Planista zmian personelu i zasobow naziemnych');
INSERT INTO AF_IDENTITY.Role (nazwa, poziom_uprawnien, opis) VALUES ('WORKER', 20, 'Pracownik operacyjny / obsluga naziemna');

INSERT INTO AF_INFRASTRUCTURE.Lotniska (kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES ('WAW', 'EPWA', 'Lotnisko Chopina w Warszawie', 'Warszawa', 'Polska', 'Europe/Warsaw', 'AKTYWNE');
INSERT INTO AF_INFRASTRUCTURE.Lotniska (kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES ('KRK', 'EPKK', 'Port Lotniczy Krakow-Balice', 'Krakow', 'Polska', 'Europe/Warsaw', 'AKTYWNE');
INSERT INTO AF_INFRASTRUCTURE.Lotniska (kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES ('GDN', 'EPGD', 'Port Lotniczy Gdansk im. Lecha Walesy', 'Gdansk', 'Polska', 'Europe/Warsaw', 'AKTYWNE');
INSERT INTO AF_INFRASTRUCTURE.Lotniska (kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES ('FRA', 'EDDF', 'Frankfurt Airport', 'Frankfurt', 'Niemcy', 'Europe/Berlin', 'AKTYWNE');
INSERT INTO AF_INFRASTRUCTURE.Lotniska (kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES ('LHR', 'EGLL', 'London Heathrow', 'Londyn', 'Wielka Brytania', 'Europe/London', 'AKTYWNE');

INSERT INTO AF_FLIGHT.Linie_Lotnicze (kod_iata, nazwa, kraj) VALUES ('LO', 'PLL LOT', 'Polska');
INSERT INTO AF_FLIGHT.Linie_Lotnicze (kod_iata, nazwa, kraj) VALUES ('LH', 'Lufthansa', 'Niemcy');
INSERT INTO AF_FLIGHT.Linie_Lotnicze (kod_iata, nazwa, kraj) VALUES ('FR', 'Ryanair', 'Irlandia');
INSERT INTO AF_FLIGHT.Linie_Lotnicze (kod_iata, nazwa, kraj) VALUES ('W6', 'Wizz Air', 'Wegry');
INSERT INTO AF_FLIGHT.Linie_Lotnicze (kod_iata, nazwa, kraj) VALUES ('BA', 'British Airways', 'Wielka Brytania');

COMMIT;
