-- =============================================================================
-- AirportFlow - Oracle SQL Free 23c
-- 03_constraints_indexes.sql: Ograniczenia CHECK i indeksy wydajnosciowe (NFR-08)
-- =============================================================================
ALTER SESSION SET CONTAINER = FREEPDB1;

-- CHECK: aktywnosc uzytkownikow i zakres uprawnien
ALTER TABLE AF_IDENTITY.Uzytkownicy
    ADD CONSTRAINT chk_user_aktywny CHECK (aktywny IN (0, 1));

-- CHECK: statusy i czasy lotow
ALTER TABLE AF_FLIGHT.Loty
    ADD CONSTRAINT chk_lot_czasy CHECK (planowany_przylot > planowany_wylot);
ALTER TABLE AF_FLIGHT.Loty
    ADD CONSTRAINT chk_lot_status CHECK (status IN ('ZAPLANOWANY','ODPRAWA','BOARDING','OPOZNIONY','W_LOCIE','WYLADOWAL','ZAKONCZONY','ODWOLANY'));

-- CHECK: przydzialy infrastruktury
ALTER TABLE AF_ALLOCATION.Przydzialy_Infrastruktury
    ADD CONSTRAINT chk_alloc_czasy CHECK (czas_do > czas_od);
ALTER TABLE AF_ALLOCATION.Przydzialy_Infrastruktury
    ADD CONSTRAINT chk_alloc_zasob CHECK (id_pasa IS NOT NULL OR id_stanowiska IS NOT NULL OR id_bramki IS NOT NULL);

-- CHECK: zadania operacyjne
ALTER TABLE AF_TASK.Zadania_Operacyjne
    ADD CONSTRAINT chk_task_czasy CHECK (planowane_zakonczenie > planowane_rozpoczecie);
ALTER TABLE AF_TASK.Zadania_Operacyjne
    ADD CONSTRAINT chk_task_priorytet CHECK (priorytet IN ('NISKI','SREDNI','WYSOKI','KRYTYCZNY'));
ALTER TABLE AF_TASK.Zadania_Operacyjne
    ADD CONSTRAINT chk_task_status CHECK (status IN ('NOWE','PRZYPISANE','W_TRAKCIE','ZAKONCZONE','WSTRZYMANE','ANULOWANE'));

-- CHECK: zmiany personelu i rezerwacje zasobow
ALTER TABLE AF_PERSONNEL.Zmiany
    ADD CONSTRAINT chk_zmiana_czasy CHECK (zakonczenie > rozpoczecie);
ALTER TABLE AF_RESOURCE.Rezerwacje_Zasobow
    ADD CONSTRAINT chk_rez_czasy CHECK (czas_do > czas_od);

-- Indeksy pod wyszukiwanie operacyjne i raportowanie (NFR-01, NFR-02)
CREATE INDEX idx_loty_status_czas   ON AF_FLIGHT.Loty (status, planowany_wylot);
CREATE INDEX idx_loty_numer         ON AF_FLIGHT.Loty (numer_lotu);
CREATE INDEX idx_hist_lotu_id       ON AF_FLIGHT.Historia_Zdarzen_Lotu (id_lotu, utworzono_at);
CREATE INDEX idx_alloc_czas         ON AF_ALLOCATION.Przydzialy_Infrastruktury (status, czas_od, czas_do);
CREATE INDEX idx_alloc_lot          ON AF_ALLOCATION.Przydzialy_Infrastruktury (id_lotu);
CREATE INDEX idx_task_status_prio   ON AF_TASK.Zadania_Operacyjne (status, priorytet);
CREATE INDEX idx_task_lot           ON AF_TASK.Zadania_Operacyjne (id_lotu);
CREATE INDEX idx_zmiany_user_czas   ON AF_PERSONNEL.Zmiany (id_uzytkownika, rozpoczecie, zakonczenie);
CREATE INDEX idx_rez_zasob_czas     ON AF_RESOURCE.Rezerwacje_Zasobow (id_zasobu, status, czas_od, czas_do);
CREATE INDEX idx_audit_czas_serwis  ON AF_REPORTING.Zdarzenia_Audytowe (utworzono_at, zrodlo_serwisu);
