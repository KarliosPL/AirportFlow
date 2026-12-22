# Mapowanie architektury na strukturę projektu (Raport 2 — rozdziały 6 i 8)

Dokument opisuje **przejście od architektury trójpoziomowej (TOGAF/ArchiMate) z Raportu 1 do konkretnej struktury pakietów, klas i kontenerów w repozytorium AirportFlow**.

## 1. Architektura na trzech poziomach

```mermaid
flowchart TB
    subgraph BIZ["Poziom 1: Procesy biznesowe"]
        P1["Rejestracja i aktualizacja lotu"]
        P2["Przydzial infrastruktury do lotu"]
        P3["Utworzenie i realizacja zadania"]
        P4["Rezerwacja zasobu naziemnego GSE"]
        P5["Raportowanie KPI, audyt i prognozy"]
    end

    subgraph APP["Poziom 2: Aplikacja (Mikroserwisy + Gateway + Web UI)"]
        UI["airportflow-web-ui (:8080)"]
        GW["airportflow-api-gateway (:8000)"]
        ID["identity-service (:8001)"]
        FL["flight-service (:8002)"]
        IN["infrastructure-service (:8003)"]
        AL["allocation-service (:8004)"]
        TK["task-service (:8005)"]
        PE["personnel-service (:8006)"]
        RS["resource-service (:8007)"]
        RP["reporting-audit-service (:8008)"]
    end

    subgraph TECH["Poziom 3: Technologia i infrastruktura"]
        DC["Docker + Docker Compose (airportflow-net)"]
        PY["Python 3.11-slim / FastAPI / SQLAlchemy 2.0 / Pydantic v2"]
        DB["Oracle Free 23c (8 schematow logicznych) / SQLite-per-service"]
        CI["GitHub Actions CI (ruff, pytest, docker build)"]
    end

    P1 --> UI
    P2 --> UI
    P3 --> UI
    P4 --> UI
    P5 --> UI
    UI --> GW
    GW --> ID & FL & IN & AL & TK & PE & RS & RP
    AL -. "REST walidacja" .-> FL & IN
    PE -. "REST walidacja" .-> TK & ID
    TK -. "REST walidacja" .-> FL
    FL & IN & AL & TK & PE & RS & ID -. "Zdarzenia audytowe" .-> RP
    APP --> DC
    APP --> PY
    ID & FL & IN & AL & TK & PE & RS & RP --> DB
    DC --> CI
```

## 2. Przejście od modułów architektonicznych do pakietów kodu

| Moduł z Raportu 1 | Pakiet w repozytorium | Główne pliki / klasy | Wzorzec / Rola |
| :--- | :--- | :--- | :--- |
| Wspólne mechanizmy przekrojowe | `shared/airportflow_common/` | `config.py` (`Settings`), `database.py` (`create_service_engine`), `security.py` (JWT/PBKDF2/RBAC), `conflicts.py` (`intervals_overlap`), `http_client.py` (`ResilientServiceClient`, `CircuitBreaker`), `logging_utils.py` (`JsonLogFormatter`, `mask_sensitive`), `audit_publisher.py` (`AuditPublisher`) | Shared Kernel (brak logiki domenowej, wyłącznie infrastruktura) |
| Web UI (Frontend) | `services/web-ui/app/` | `main.py`, `templates/index.html`, `static/css/app.css`, `static/js/api.js`, `static/js/charts.js`, `static/js/app.js` | Single-Page Control Center komunikujący się wyłącznie przez API Gateway |
| API Gateway | `services/api-gateway/app/` | `main.py` (`ROUTE_MAP`, `_check_rate_limit`, `proxy_request`, `cluster_health`) | API Gateway + Rate Limiter + Circuit Breaker |
| M01. Identity & Access | `services/identity-service/app/` | `models.py` (`Role`, `Uzytkownik`), `schemas.py`, `seed.py`, `main.py` | Layered Service (ORM + Pydantic DTO + FastAPI Controller) |
| M02/M03. Flight Operations & Fleet | `services/flight-service/app/` | `models.py` (`LiniaLotnicza`, `Samolot`, `Lot`, `HistoriaZdarzenLotu`), `schemas.py`, `seed.py`, `main.py` | Event-history tracking per lot + REST endpoints |
| M04. Airport Infrastructure | `services/infrastructure-service/app/` | `models.py` (`Lotnisko`, `PasStartowy`, `StanowiskoPostojowe`, `Bramka`), `schemas.py`, `seed.py`, `main.py` | Rejestr zasobów stałych lotniska |
| M05. Allocation | `services/allocation-service/app/` | `models.py` (`PrzydzialInfrastruktury`), `clients.py` (`FlightClient`, `InfraClient`), `validator.py` (`validate_no_conflicts`, `validate_stand_icao_compatibility`), `main.py` | Cross-service REST validation + Conflict Validator (R-03) |
| M06. Task Management | `services/task-service/app/` | `models.py` (`ZadanieOperacyjne`), `schemas.py`, `seed.py`, `main.py` | Obsługa cyklu życia zadań operacyjnych (FR-11, FR-13) |
| M07. Personnel | `services/personnel-service/app/` | `models.py` (`Zmiana`, `PrzydzialZadanPersonel`), `schemas.py`, `seed.py`, `main.py` | Kontrola kolizji zmian + relacja N:M zadanie–pracownik |
| M08. Ground Resources | `services/resource-service/app/` | `models.py` (`ZasobNaziemny`, `RezerwacjaZasobu`), `validator.py` (`validate_reservation`), `main.py` | Walidacja dostępności, serwisu i konfliktów rezerwacji GSE |
| M09/M15. Reporting, Analytics & Audit | `services/reporting-audit-service/app/` | `models.py` (`ZdarzenieAudytowe`), `analytics.py` (`compute_airline_activity`, `forecast_passenger_traffic`), `main.py` | Centralny Audit Sink + Dashboard Aggregator + Analytics |
| Schematy Oracle SQL | `db/oracle/` | `01_create_schemas.sql`, `02_ddl_tables.sql`, `03_constraints_indexes.sql`, `04_seed_data.sql` | Izolacja logiczna 8 schematów bazy danych (NFR-16) |
| Automatyzacja i ops | `scripts/`, `.github/workflows/` | `backup_oracle.sh`, `restore_oracle.sh`, `backup_sqlite.py`, `ci.yml` | Backup/Restore (NFR-15) oraz CI pipeline |

## 3. Realizacja wymagań niefunkcjonalnych i ograniczanie ryzyka w kodzie

| Wymaganie / Ryzyko | Miejsce realizacji w kodzie |
| :--- | :--- |
| **NFR-03** (odrzucanie żądań anonimowych) | `services/api-gateway/app/main.py` + `make_auth_dependency()` w każdym mikroserwisie |
| **NFR-04** (RBAC po stronie mikroserwisów) | `require_roles()` w `shared/airportflow_common/security.py` |
| **NFR-05** (bezpieczne hashowanie haseł) | `hash_password()` / `verify_password()` — PBKDF2-SHA256, 120 000 iteracji + losowa sól |
| **NFR-06 / FR-19** (kompletny audyt zmian) | `HistoriaZdarzenLotu` + `AuditPublisher.publish()` -> `reporting-audit-service` |
| **NFR-08** (integralność bazy) | Klucze obce, `UNIQUE`, `CHECK` w `db/oracle/03_constraints_indexes.sql` + `PRAGMA foreign_keys=ON` |
| **NFR-12 / R-12** (logowanie i maskowanie) | `JsonLogFormatter` + `mask_sensitive()` + `mask_email()` |
| **NFR-15 / R-06** (trwałość i backup) | Wolumen `oracle_data_vol`, `scripts/backup_oracle.sh`, `scripts/restore_oracle.sh`, `scripts/backup_sqlite.py` |
| **NFR-16** (izolacja danych usług) | Dedykowany schemat Oracle `AF_*` lub plik SQLite per mikroserwis; komunikacja wyłącznie przez REST |
| **R-03** (konflikty przydziałów/rezerwacji) | `shared/airportflow_common/conflicts.py` + `validator.py` w `allocation-service` i `resource-service` |
| **R-07** (odporność na błędy sieci/kontraktów) | `CircuitBreaker` + retry w `http_client.py` + testy kontraktowe OpenAPI |
| **R-09** (zużycie RAM/CPU kontenerów) | Lekki obraz bazowy `python:3.11-slim` + współdzielona instancja Oracle Free z 8 schematami |
