-- =============================================================================
-- AirportFlow - Oracle SQL Free 23c
-- 03_constraints_indexes.sql: Ograniczenia CHECK i indeksy wydajnosciowe (NFR-08)
-- =============================================================================
ALTER SESSION SET CONTAINER = FREEPDB1;

-- CHECK: statusy i czasy lotow
ALTER TABLE SCHEMA_FLIGHT.loty
    ADD CONSTRAINT chk_lot_czasy CHECK (planowany_przylot > planowany_wylot);
ALTER TABLE SCHEMA_FLIGHT.loty
    ADD CONSTRAINT chk_lot_status CHECK (status IN ('ZAPLANOWANY','ODPRAWA','BOARDING','OPOZNIONY','W_LOCIE','WYLADOWAL','ZAKONCZONY','ODWOLANY'));

-- CHECK: przydzialy infrastruktury
ALTER TABLE SCHEMA_ALLOCATION.przydzialy_infrastruktury
    ADD CONSTRAINT chk_alloc_czasy CHECK (czas_do > czas_od);
ALTER TABLE SCHEMA_ALLOCATION.przydzialy_infrastruktury
    ADD CONSTRAINT chk_alloc_zasob CHECK (id_pasa IS NOT NULL OR id_stanowiska IS NOT NULL OR id_bramki IS NOT NULL);
ALTER TABLE SCHEMA_ALLOCATION.przydzialy_infrastruktury
    ADD CONSTRAINT chk_alloc_status CHECK (status IN ('AKTYWNY','PLANOWANY','ZAPLANOWANY','ZAKONCZONY','ANULOWANY'));

-- CHECK: zadania operacyjne
ALTER TABLE SCHEMA_TASK.zadania_operacyjne
    ADD CONSTRAINT chk_task_czasy CHECK (planowany_koniec > planowany_start);
ALTER TABLE SCHEMA_TASK.zadania_operacyjne
    ADD CONSTRAINT chk_task_priorytet CHECK (priorytet BETWEEN 1 AND 4);
ALTER TABLE SCHEMA_TASK.zadania_operacyjne
    ADD CONSTRAINT chk_task_status CHECK (status IN ('NOWE','PRZYPISANE','W_TRAKCIE','ZAKONCZONE','WSTRZYMANE','ANULOWANE'));

-- CHECK: zmiany personelu i rezerwacje zasobow
ALTER TABLE SCHEMA_PERSONNEL.zmiany
    ADD CONSTRAINT chk_zmiana_czasy CHECK (czas_zakonczenia > czas_rozpoczecia);
ALTER TABLE SCHEMA_PERSONNEL.zmiany
    ADD CONSTRAINT chk_zmiana_status CHECK (status IN ('ZAPLANOWANA','AKTYWNA','ZAKONCZONA','ANULOWANA'));
ALTER TABLE SCHEMA_RESOURCE.rezerwacje_zasobow
    ADD CONSTRAINT chk_rez_czasy CHECK (czas_do > czas_od);
ALTER TABLE SCHEMA_RESOURCE.rezerwacje_zasobow
    ADD CONSTRAINT chk_rez_status CHECK (status IN ('POTWIERDZONA','OCZEKUJACA','W_TRAKCIE','ZAKONCZONA','ANULOWANA'));

-- CHECK: statusy infrastruktury i zasobow
ALTER TABLE SCHEMA_INFRA.lotniska
    ADD CONSTRAINT chk_lotnisko_status CHECK (status IN ('AKTYWNE','KONSERWACJA','TYMCZASOWO_ZAMKNIETE','OGRANICZONE','ZAMKNIETE','WYLACZONE'));
ALTER TABLE SCHEMA_INFRA.pasy_startowe
    ADD CONSTRAINT chk_pas_status CHECK (status IN ('AKTYWNY','ZAJETY','KONSERWACJA','REMONT','ZAMKNIETY','WYLACZONY'));
ALTER TABLE SCHEMA_INFRA.stanowiska_postojowe
    ADD CONSTRAINT chk_stanowisko_status CHECK (status IN ('WOLNE','ZAJETE','KONSERWACJA','REMONT','NIEDOSTEPNE','WYLACZONE'));
ALTER TABLE SCHEMA_INFRA.bramki
    ADD CONSTRAINT chk_bramka_status CHECK (status IN ('AKTYWNA','BOARDING','KONSERWACJA','REMONT','ZAMKNIETA','WYLACZONA'));
ALTER TABLE SCHEMA_RESOURCE.zasoby_naziemne
    ADD CONSTRAINT chk_zasob_status CHECK (status IN ('DOSTEPNY','ZAREZERWOWANY','W_UZYCIU','SERWIS','AWARIA','WYLACZONY','WYCOFANY'));

-- Indeksy wydajnosciowe pod operacje lotnicze i raportowanie (NFR-01, NFR-02)
CREATE INDEX idx_loty_status_czas   ON SCHEMA_FLIGHT.loty (status, planowany_wylot);
CREATE INDEX idx_loty_numer         ON SCHEMA_FLIGHT.loty (numer_lotu);
CREATE INDEX idx_hist_lotu_id       ON SCHEMA_FLIGHT.historia_zdarzen_lotu (id_lotu, czas_zdarzenia);
CREATE INDEX idx_pasy_lotnisko      ON SCHEMA_INFRA.pasy_startowe (id_lotniska, status);
CREATE INDEX idx_stanowiska_lotn    ON SCHEMA_INFRA.stanowiska_postojowe (id_lotniska, status);
CREATE INDEX idx_bramki_lotn        ON SCHEMA_INFRA.bramki (id_lotniska, status);
CREATE INDEX idx_alloc_czas         ON SCHEMA_ALLOCATION.przydzialy_infrastruktury (status, czas_od, czas_do);
CREATE INDEX idx_alloc_lot          ON SCHEMA_ALLOCATION.przydzialy_infrastruktury (id_lotu);
CREATE INDEX idx_task_status_prio   ON SCHEMA_TASK.zadania_operacyjne (status, priorytet);
CREATE INDEX idx_task_lot           ON SCHEMA_TASK.zadania_operacyjne (id_lotu);
CREATE INDEX idx_zmiany_user_czas   ON SCHEMA_PERSONNEL.zmiany (id_uzytkownika, czas_rozpoczecia, czas_zakonczenia);
CREATE INDEX idx_przydz_user        ON SCHEMA_PERSONNEL.przydzial_zadan_personel (id_uzytkownika);
CREATE INDEX idx_rez_zasob_czas     ON SCHEMA_RESOURCE.rezerwacje_zasobow (id_zasobu, status, czas_od, czas_do);
