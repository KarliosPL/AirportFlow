-- =============================================================================
-- AirportFlow - Oracle SQL Free 23c
-- 04_seed_data.sql: Kompletne dane syntetyczne / demonstracyjne dla 16 tabel ERD
-- Uwaga: Brak danych osobowych rzeczywistych osob (C-03).
-- Konta demo (haslo):
--   admin@airportflow.pl      / Admin123!
--   kierownik@airportflow.pl  / Manager123!
--   operator@airportflow.pl   / Operator123!
--   planista@airportflow.pl   / Planner123!
--   pracownik@airportflow.pl  / Worker123!
--   pracownik2@airportflow.pl / Worker123!
-- =============================================================================
ALTER SESSION SET CONTAINER = FREEPDB1;

-- 1. SCHEMA_IDENTITY.role
INSERT INTO SCHEMA_IDENTITY.role (id_roli, nazwa_roli, poziom_uprawnien, opis)
VALUES (1, 'ADMIN', 100, 'Administrator systemu, kont, rol i konfiguracji');
INSERT INTO SCHEMA_IDENTITY.role (id_roli, nazwa_roli, poziom_uprawnien, opis)
VALUES (2, 'MANAGER', 80, 'Kierownik operacyjny lotniska');
INSERT INTO SCHEMA_IDENTITY.role (id_roli, nazwa_roli, poziom_uprawnien, opis)
VALUES (3, 'OPERATOR', 60, 'Operator / dyspozytor operacji lotniczych');
INSERT INTO SCHEMA_IDENTITY.role (id_roli, nazwa_roli, poziom_uprawnien, opis)
VALUES (4, 'PLANNER', 50, 'Planista zmian personelu i zasobow naziemnych');
INSERT INTO SCHEMA_IDENTITY.role (id_roli, nazwa_roli, poziom_uprawnien, opis)
VALUES (5, 'WORKER', 20, 'Pracownik operacyjny / obsluga naziemna');

-- 2. SCHEMA_INFRA.lotniska
INSERT INTO SCHEMA_INFRA.lotniska (id_lotniska, kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES (1, 'WAW', 'EPWA', 'Lotnisko Chopina w Warszawie', 'Warszawa', 'Polska', 'Europe/Warsaw', 'AKTYWNE');
INSERT INTO SCHEMA_INFRA.lotniska (id_lotniska, kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES (2, 'KRK', 'EPKK', 'Port Lotniczy Krakow-Balice', 'Krakow', 'Polska', 'Europe/Warsaw', 'AKTYWNE');
INSERT INTO SCHEMA_INFRA.lotniska (id_lotniska, kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES (3, 'GDN', 'EPGD', 'Port Lotniczy Gdansk im. Lecha Walesy', 'Gdansk', 'Polska', 'Europe/Warsaw', 'AKTYWNE');
INSERT INTO SCHEMA_INFRA.lotniska (id_lotniska, kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES (4, 'FRA', 'EDDF', 'Frankfurt Airport', 'Frankfurt', 'Niemcy', 'Europe/Berlin', 'AKTYWNE');
INSERT INTO SCHEMA_INFRA.lotniska (id_lotniska, kod_iata, kod_icao, nazwa, miasto, kraj, strefa_czasowa, status)
VALUES (5, 'LHR', 'EGLL', 'London Heathrow', 'Londyn', 'Wielka Brytania', 'Europe/London', 'AKTYWNE');

-- 3. SCHEMA_INFRA.pasy_startowe
INSERT INTO SCHEMA_INFRA.pasy_startowe (id_pasa, id_lotniska, oznaczenie, dlugosc_m, status)
VALUES (1, 1, '11/29', 2800, 'AKTYWNY');
INSERT INTO SCHEMA_INFRA.pasy_startowe (id_pasa, id_lotniska, oznaczenie, dlugosc_m, status)
VALUES (2, 1, '15/33', 3690, 'AKTYWNY');
INSERT INTO SCHEMA_INFRA.pasy_startowe (id_pasa, id_lotniska, oznaczenie, dlugosc_m, status)
VALUES (3, 2, '07/25', 2550, 'AKTYWNY');

-- 4. SCHEMA_INFRA.stanowiska_postojowe
INSERT INTO SCHEMA_INFRA.stanowiska_postojowe (id_stanowiska, id_lotniska, numer_stanowiska, max_kategoria_icao, czy_rekaw, status)
VALUES (1, 1, 'A1', 'C', TRUE, 'WOLNE');
INSERT INTO SCHEMA_INFRA.stanowiska_postojowe (id_stanowiska, id_lotniska, numer_stanowiska, max_kategoria_icao, czy_rekaw, status)
VALUES (2, 1, 'A2', 'C', TRUE, 'WOLNE');
INSERT INTO SCHEMA_INFRA.stanowiska_postojowe (id_stanowiska, id_lotniska, numer_stanowiska, max_kategoria_icao, czy_rekaw, status)
VALUES (3, 1, 'B1', 'E', TRUE, 'WOLNE');
INSERT INTO SCHEMA_INFRA.stanowiska_postojowe (id_stanowiska, id_lotniska, numer_stanowiska, max_kategoria_icao, czy_rekaw, status)
VALUES (4, 1, 'R10', 'C', FALSE, 'WOLNE');

-- 5. SCHEMA_INFRA.bramki
INSERT INTO SCHEMA_INFRA.bramki (id_bramki, id_lotniska, id_stanowiska, terminal, numer_bramki, status)
VALUES (1, 1, 1, 'T1', 'G12', 'AKTYWNA');
INSERT INTO SCHEMA_INFRA.bramki (id_bramki, id_lotniska, id_stanowiska, terminal, numer_bramki, status)
VALUES (2, 1, 2, 'T1', 'G14', 'AKTYWNA');
INSERT INTO SCHEMA_INFRA.bramki (id_bramki, id_lotniska, id_stanowiska, terminal, numer_bramki, status)
VALUES (3, 1, 3, 'T2', 'G21', 'AKTYWNA');
INSERT INTO SCHEMA_INFRA.bramki (id_bramki, id_lotniska, id_stanowiska, terminal, numer_bramki, status)
VALUES (4, 1, 4, 'T2', 'G30', 'AKTYWNA');

-- 6. SCHEMA_IDENTITY.uzytkownicy
INSERT INTO SCHEMA_IDENTITY.uzytkownicy (id_uzytkownika, id_roli, id_lotniska, email, haslo_hash, imie, nazwisko, stanowisko, aktywny)
VALUES (1, 1, 1, 'admin@airportflow.pl', 'pbkdf2_sha256$120000$afseed0000000001$560f60ff7e3f68d9099f7c7a865c2e56d90b4a9cc804e3c3fabb60917b7de401', 'Marek', 'Kowalski', 'Administrator IT', TRUE);
INSERT INTO SCHEMA_IDENTITY.uzytkownicy (id_uzytkownika, id_roli, id_lotniska, email, haslo_hash, imie, nazwisko, stanowisko, aktywny)
VALUES (2, 2, 1, 'kierownik@airportflow.pl', 'pbkdf2_sha256$120000$afseed0000000002$865507b741520a12cc4cc5f65eac300d0c9f6f9b5fd93e544ac7b6b9f541a9e8', 'Anna', 'Nowak', 'Kierownik Operacyjny', TRUE);
INSERT INTO SCHEMA_IDENTITY.uzytkownicy (id_uzytkownika, id_roli, id_lotniska, email, haslo_hash, imie, nazwisko, stanowisko, aktywny)
VALUES (3, 3, 1, 'operator@airportflow.pl', 'pbkdf2_sha256$120000$afseed0000000003$4305f331fea64230caa2ca01ad6d2ccfa7ac195bf6875e8b9f78ea80c820222a', 'Piotr', 'Wisniewski', 'Starszy Dyspozytor', TRUE);
INSERT INTO SCHEMA_IDENTITY.uzytkownicy (id_uzytkownika, id_roli, id_lotniska, email, haslo_hash, imie, nazwisko, stanowisko, aktywny)
VALUES (4, 4, 1, 'planista@airportflow.pl', 'pbkdf2_sha256$120000$afseed0000000004$2e068391a7cd1cc675685efc98ca457cf719c3420b69ed1fd945d3858e8d7248', 'Katarzyna', 'Zielinska', 'Planista Zasobow GSE', TRUE);
INSERT INTO SCHEMA_IDENTITY.uzytkownicy (id_uzytkownika, id_roli, id_lotniska, email, haslo_hash, imie, nazwisko, stanowisko, aktywny)
VALUES (5, 5, 1, 'pracownik@airportflow.pl', 'pbkdf2_sha256$120000$afseed0000000005$6f4184e9344ff557c96e5ea0560b4989d383662a301dfc1cb3c4956ee580e2d4', 'Tomasz', 'Lewandowski', 'Technik Obslugi Naziemnej', TRUE);
INSERT INTO SCHEMA_IDENTITY.uzytkownicy (id_uzytkownika, id_roli, id_lotniska, email, haslo_hash, imie, nazwisko, stanowisko, aktywny)
VALUES (6, 5, 1, 'pracownik2@airportflow.pl', 'pbkdf2_sha256$120000$afseed0000000006$8c81cf27c605adb56ac6e1fdda327c48ce195215b8fb66c0c72b9dbe8ca00d56', 'Jakub', 'Kaminski', 'Operator Ciagnika Pushback', TRUE);

-- 7. SCHEMA_FLIGHT.linie_lotnicze
INSERT INTO SCHEMA_FLIGHT.linie_lotnicze (id_linii, kod_iata, nazwa, kraj) VALUES (1, 'LO', 'PLL LOT', 'Polska');
INSERT INTO SCHEMA_FLIGHT.linie_lotnicze (id_linii, kod_iata, nazwa, kraj) VALUES (2, 'LH', 'Lufthansa', 'Niemcy');
INSERT INTO SCHEMA_FLIGHT.linie_lotnicze (id_linii, kod_iata, nazwa, kraj) VALUES (3, 'FR', 'Ryanair', 'Irlandia');
INSERT INTO SCHEMA_FLIGHT.linie_lotnicze (id_linii, kod_iata, nazwa, kraj) VALUES (4, 'W6', 'Wizz Air', 'Wegry');
INSERT INTO SCHEMA_FLIGHT.linie_lotnicze (id_linii, kod_iata, nazwa, kraj) VALUES (5, 'BA', 'British Airways', 'Wielka Brytania');

-- 8. SCHEMA_FLIGHT.samoloty
INSERT INTO SCHEMA_FLIGHT.samoloty (id_samolotu, id_linii, nr_rejestracyjny, model, kategoria_icao, liczba_miejsc, status)
VALUES (1, 1, 'SP-LWA', 'Boeing 737-800', 'C', 186, 'AKTYWNY');
INSERT INTO SCHEMA_FLIGHT.samoloty (id_samolotu, id_linii, nr_rejestracyjny, model, kategoria_icao, liczba_miejsc, status)
VALUES (2, 1, 'SP-LRF', 'Boeing 787-8', 'E', 252, 'AKTYWNY');
INSERT INTO SCHEMA_FLIGHT.samoloty (id_samolotu, id_linii, nr_rejestracyjny, model, kategoria_icao, liczba_miejsc, status)
VALUES (3, 2, 'D-AINB', 'Airbus A320neo', 'C', 180, 'AKTYWNY');
INSERT INTO SCHEMA_FLIGHT.samoloty (id_samolotu, id_linii, nr_rejestracyjny, model, kategoria_icao, liczba_miejsc, status)
VALUES (4, 5, 'G-EUUP', 'Airbus A320', 'C', 177, 'AKTYWNY');

-- 9. SCHEMA_FLIGHT.loty
INSERT INTO SCHEMA_FLIGHT.loty (id_lotu, numer_lotu, id_linii, id_samolotu, id_lotniska_wylotu, id_lotniska_przylotu, planowany_wylot, rzeczywisty_wylot, planowany_przylot, rzeczywisty_przylot, status, kod_opoznienia)
VALUES (1, 'LO381', 1, 1, 1, 4, TIMESTAMP '2026-06-15 08:30:00', NULL, TIMESTAMP '2026-06-15 10:15:00', NULL, 'ODPRAWA', NULL);
INSERT INTO SCHEMA_FLIGHT.loty (id_lotu, numer_lotu, id_linii, id_samolotu, id_lotniska_wylotu, id_lotniska_przylotu, planowany_wylot, rzeczywisty_wylot, planowany_przylot, rzeczywisty_przylot, status, kod_opoznienia)
VALUES (2, 'LH1349', 2, 3, 4, 1, TIMESTAMP '2026-06-15 09:00:00', NULL, TIMESTAMP '2026-06-15 10:40:00', NULL, 'ZAPLANOWANY', NULL);
INSERT INTO SCHEMA_FLIGHT.loty (id_lotu, numer_lotu, id_linii, id_samolotu, id_lotniska_wylotu, id_lotniska_przylotu, planowany_wylot, rzeczywisty_wylot, planowany_przylot, rzeczywisty_przylot, status, kod_opoznienia)
VALUES (3, 'LO279', 1, 2, 1, 5, TIMESTAMP '2026-06-15 11:20:00', NULL, TIMESTAMP '2026-06-15 14:00:00', NULL, 'ZAPLANOWANY', NULL);
INSERT INTO SCHEMA_FLIGHT.loty (id_lotu, numer_lotu, id_linii, id_samolotu, id_lotniska_wylotu, id_lotniska_przylotu, planowany_wylot, rzeczywisty_wylot, planowany_przylot, rzeczywisty_przylot, status, kod_opoznienia)
VALUES (4, 'BA846', 5, 4, 5, 1, TIMESTAMP '2026-06-15 12:10:00', NULL, TIMESTAMP '2026-06-15 14:45:00', NULL, 'OPOZNIONY', 'ATFM');

-- 10. SCHEMA_FLIGHT.historia_zdarzen_lotu
INSERT INTO SCHEMA_FLIGHT.historia_zdarzen_lotu (id_zdarzenia, id_lotu, id_uzytkownika, typ_zdarzenia, stara_wartosc, nowa_wartosc, powod, czas_zdarzenia)
VALUES (1, 1, 3, 'ZMIANA_STATUSU', 'ZAPLANOWANY', 'ODPRAWA', 'Otwarcie stanowisk odprawy w Terminalu T1', TIMESTAMP '2026-06-15 06:30:00');
INSERT INTO SCHEMA_FLIGHT.historia_zdarzen_lotu (id_zdarzenia, id_lotu, id_uzytkownika, typ_zdarzenia, stara_wartosc, nowa_wartosc, powod, czas_zdarzenia)
VALUES (2, 4, 3, 'OPOZNIENIE', 'ZAPLANOWANY', 'OPOZNIONY', 'Restrykcje slotowe ATFM nad Niemcami', TIMESTAMP '2026-06-15 10:05:00');

-- 11. SCHEMA_ALLOCATION.przydzialy_infrastruktury
INSERT INTO SCHEMA_ALLOCATION.przydzialy_infrastruktury (id_przydzialu, id_lotu, typ_operacji, id_pasa, id_stanowiska, id_bramki, czas_od, czas_do, status)
VALUES (1, 1, 'ODLOT', 1, 1, 1, TIMESTAMP '2026-06-15 07:30:00', TIMESTAMP '2026-06-15 08:45:00', 'AKTYWNY');
INSERT INTO SCHEMA_ALLOCATION.przydzialy_infrastruktury (id_przydzialu, id_lotu, typ_operacji, id_pasa, id_stanowiska, id_bramki, czas_od, czas_do, status)
VALUES (2, 2, 'PRZYLOT', 2, 2, 2, TIMESTAMP '2026-06-15 10:30:00', TIMESTAMP '2026-06-15 11:45:00', 'ZAPLANOWANY');
INSERT INTO SCHEMA_ALLOCATION.przydzialy_infrastruktury (id_przydzialu, id_lotu, typ_operacji, id_pasa, id_stanowiska, id_bramki, czas_od, czas_do, status)
VALUES (3, 3, 'ODLOT', 2, 3, 3, TIMESTAMP '2026-06-15 10:00:00', TIMESTAMP '2026-06-15 11:35:00', 'ZAPLANOWANY');

-- 12. SCHEMA_TASK.zadania_operacyjne
INSERT INTO SCHEMA_TASK.zadania_operacyjne (id_zadania, id_lotu, id_lotniska, typ_zadania, priorytet, planowany_start, planowany_koniec, rzeczywisty_start, rzeczywisty_koniec, status)
VALUES (1, 1, 1, 'TANKOWANIE', 3, TIMESTAMP '2026-06-15 07:35:00', TIMESTAMP '2026-06-15 08:05:00', NULL, NULL, 'PRZYPISANE');
INSERT INTO SCHEMA_TASK.zadania_operacyjne (id_zadania, id_lotu, id_lotniska, typ_zadania, priorytet, planowany_start, planowany_koniec, rzeczywisty_start, rzeczywisty_koniec, status)
VALUES (2, 1, 1, 'PUSHBACK', 4, TIMESTAMP '2026-06-15 08:20:00', TIMESTAMP '2026-06-15 08:35:00', NULL, NULL, 'NOWE');
INSERT INTO SCHEMA_TASK.zadania_operacyjne (id_zadania, id_lotu, id_lotniska, typ_zadania, priorytet, planowany_start, planowany_koniec, rzeczywisty_start, rzeczywisty_koniec, status)
VALUES (3, 3, 1, 'SPRZATANIE', 2, TIMESTAMP '2026-06-15 10:05:00', TIMESTAMP '2026-06-15 10:40:00', NULL, NULL, 'NOWE');

-- 13. SCHEMA_PERSONNEL.zmiany
INSERT INTO SCHEMA_PERSONNEL.zmiany (id_zmiany, id_lotniska, id_uzytkownika, czas_rozpoczecia, czas_zakonczenia, status)
VALUES (1, 1, 5, TIMESTAMP '2026-06-15 06:00:00', TIMESTAMP '2026-06-15 14:00:00', 'AKTYWNA');
INSERT INTO SCHEMA_PERSONNEL.zmiany (id_zmiany, id_lotniska, id_uzytkownika, czas_rozpoczecia, czas_zakonczenia, status)
VALUES (2, 1, 6, TIMESTAMP '2026-06-15 06:00:00', TIMESTAMP '2026-06-15 14:00:00', 'AKTYWNA');
INSERT INTO SCHEMA_PERSONNEL.zmiany (id_zmiany, id_lotniska, id_uzytkownika, czas_rozpoczecia, czas_zakonczenia, status)
VALUES (3, 1, 3, TIMESTAMP '2026-06-15 06:00:00', TIMESTAMP '2026-06-15 14:00:00', 'AKTYWNA');

-- 14. SCHEMA_PERSONNEL.przydzial_zadan_personel
INSERT INTO SCHEMA_PERSONNEL.przydzial_zadan_personel (id_zadania, id_uzytkownika, rola_w_zadaniu, czas_przydzialu)
VALUES (1, 5, 'Technik tankowania', TIMESTAMP '2026-06-15 06:15:00');
INSERT INTO SCHEMA_PERSONNEL.przydzial_zadan_personel (id_zadania, id_uzytkownika, rola_w_zadaniu, czas_przydzialu)
VALUES (2, 6, 'Operator pushback', TIMESTAMP '2026-06-15 06:20:00');

-- 15. SCHEMA_RESOURCE.zasoby_naziemne
INSERT INTO SCHEMA_RESOURCE.zasoby_naziemne (id_zasobu, id_lotniska, typ_zasobu, nr_inwentarzowy, status, ostatni_przeglad)
VALUES (1, 1, 'CYSTERNA', 'GSE-CYS-001', 'ZAREZERWOWANY', DATE '2026-05-01');
INSERT INTO SCHEMA_RESOURCE.zasoby_naziemne (id_zasobu, id_lotniska, typ_zasobu, nr_inwentarzowy, status, ostatni_przeglad)
VALUES (2, 1, 'PUSHBACK', 'GSE-PSH-001', 'DOSTEPNY', DATE '2026-05-12');
INSERT INTO SCHEMA_RESOURCE.zasoby_naziemne (id_zasobu, id_lotniska, typ_zasobu, nr_inwentarzowy, status, ostatni_przeglad)
VALUES (3, 1, 'SCHODY', 'GSE-SCH-001', 'DOSTEPNY', DATE '2026-04-20');
INSERT INTO SCHEMA_RESOURCE.zasoby_naziemne (id_zasobu, id_lotniska, typ_zasobu, nr_inwentarzowy, status, ostatni_przeglad)
VALUES (4, 1, 'TAŚMOCIAG', 'GSE-TSM-001', 'SERWIS', DATE '2026-03-10');

-- 16. SCHEMA_RESOURCE.rezerwacje_zasobow
INSERT INTO SCHEMA_RESOURCE.rezerwacje_zasobow (id_rezerwacji, id_zasobu, id_zadania, czas_od, czas_do, status)
VALUES (1, 1, 1, TIMESTAMP '2026-06-15 07:35:00', TIMESTAMP '2026-06-15 08:05:00', 'POTWIERDZONA');
INSERT INTO SCHEMA_RESOURCE.rezerwacje_zasobow (id_rezerwacji, id_zasobu, id_zadania, czas_od, czas_do, status)
VALUES (2, 2, 2, TIMESTAMP '2026-06-15 08:20:00', TIMESTAMP '2026-06-15 08:35:00', 'POTWIERDZONA');

COMMIT;
