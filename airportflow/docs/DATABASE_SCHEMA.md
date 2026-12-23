# Model danych i schemat bazy danych (Raport 2 — rozdział 8)

Schemat w **100% (1:1)** odwzorowuje diagram ERD z **Raportu 1 (rozdział 17)** — system posiada **dokładnie 16 tabel SQL**. Tabela `Zdarzenia_Audytowe` **nie istnieje jako tabela SQL**: centralny rejestr audytowy jest przechowywany w pliku JSONL przez `AuditLogStore` na wolumenie `reporting_audit_vol`.

Każdy mikroserwis zarządza wyłącznie własnym schematem `SCHEMA_*` w Oracle Free 23c (zgodnie z Rysunkiem 1 Raportu 1) lub własnym plikiem `.db` w trybie SQLite — żaden serwis nie wykonuje zapytań `JOIN` do tabel innego serwisu (**Database per Service**, NFR-16).

## 1. Diagram ERD (16 tabel SQL — obraz logiczny całego systemu)

```mermaid
erDiagram
    role ||--o{ uzytkownicy : "przypisuje"
    lotniska ||--o{ pasy_startowe : "posiada"
    lotniska ||--o{ stanowiska_postojowe : "posiada"
    lotniska ||--o{ bramki : "posiada"
    stanowiska_postojowe ||--o{ bramki : "obsluguje (NULL)"
    linie_lotnicze ||--o{ samoloty : "posiada"
    linie_lotnicze ||--o{ loty : "realizuje"
    samoloty ||--o{ loty : "wykonuje"
    loty ||--o{ historia_zdarzen_lotu : "loguje"
    loty ||--o{ przydzialy_infrastruktury : "ma przydzial"
    loty ||--o{ zadania_operacyjne : "generuje (NULL)"
    zadania_operacyjne ||--o{ przydzial_zadan_personel : "N:M"
    uzytkownicy ||--o{ przydzial_zadan_personel : "N:M"
    uzytkownicy ||--o{ zmiany : "pracuje"
    zasoby_naziemne ||--o{ rezerwacje_zasobow : "jest rezerwowany"
    zadania_operacyjne ||--o{ rezerwacje_zasobow : "wymaga"
```

## 2. Izolacja schematów w Oracle Free 23c (`SCHEMA_*`)

| Schemat Oracle | Właściciel (Mikroserwis) | Tabele SQL (razem 16) |
| :--- | :--- | :--- |
| `SCHEMA_IDENTITY` | `identity-service` | `role`, `uzytkownicy` |
| `SCHEMA_FLIGHT` | `flight-service` | `linie_lotnicze`, `samoloty`, `loty`, `historia_zdarzen_lotu` |
| `SCHEMA_INFRA` | `infrastructure-service` | `lotniska`, `pasy_startowe`, `stanowiska_postojowe`, `bramki` |
| `SCHEMA_ALLOCATION` | `allocation-service` | `przydzialy_infrastruktury` |
| `SCHEMA_TASK` | `task-service` | `zadania_operacyjne` |
| `SCHEMA_PERSONNEL` | `personnel-service` | `zmiany`, `przydzial_zadan_personel` |
| `SCHEMA_RESOURCE` | `resource-service` | `zasoby_naziemne`, `rezerwacje_zasobow` |
| `SCHEMA_REPORTING` | `reporting-audit-service` | *(0 tabel SQL — plik JSONL `audit_events.jsonl` na `reporting_audit_vol`)* |

## 3. Kluczowe szczegóły odwzorowania 1:1 ERD
- **Nazwy tabel i kolumn** są w pełni małe (`lowercase`) na poziomie ORM SQLAlchemy i DDL Oracle, co eliminuje błędy `ORA-00942`.
- **Usunięto kolumny nadmiarowe względem ERD**: m.in. `telefon` i `utworzono_at` z `uzytkownicy`, `szerokosc_m` z `pasy_startowe`, `typ_operacji`/`minuty_opoznienia`/`liczba_pasazerow` z `loty`, `id_lotniska`/`uwagi` z `przydzialy_infrastruktury`, `tytul`/`opis` z `zadania_operacyjne`, `nazwa_zmiany` z `zmiany`, `nazwa`/`uwagi` z `zasoby_naziemne`.
- **Priorytet zadań (`zadania_operacyjne.priorytet`)** ma typ `SMALLINT` o wartościach `1..4` (`1=NISKI`, `2=SREDNI`, `3=WYSOKI`, `4=KRYTYCZNY`).
- **Kierunek operacji i opóźnienie lotu** są wyliczane dynamicznie w DTO `FlightOut` na podstawie `MAIN_AIRPORT_ID` oraz różnicy między `rzeczywisty_*` i `planowany_*`.
- **Migracje bez dodatkowych tabel SQL**: [`scripts/migrate_schemas.py`](../scripts/migrate_schemas.py) zapisuje stan zastosowanych plików `db/migrations/<service>/001_initial_erd.sql` w plikach JSON per serwis.

## 4. Pliki DDL i referencyjne
- **Oracle Free 23c**: [`db/oracle/01_create_schemas.sh`](../db/oracle/01_create_schemas.sh), [`02_ddl_tables.sql`](../db/oracle/02_ddl_tables.sql), [`03_constraints_indexes.sql`](../db/oracle/03_constraints_indexes.sql), [`04_seed_data.sql`](../db/oracle/04_seed_data.sql).
- **Referencyjny DDL ANSI/PostgreSQL (16 tabel + wszystkie cross-table FK)**: [`db/reference/erd_1to1_ansi_postgres.sql`](../db/reference/erd_1to1_ansi_postgres.sql).
- **Walidacja między schematami** w architekturze rozproszonej odbywa się przez REST (`FlightClient`, `InfraClient`, `TaskClient`, `IdentityClient`) z obsługą flagi `STRICT_CROSS_SERVICE_VALIDATION`.
