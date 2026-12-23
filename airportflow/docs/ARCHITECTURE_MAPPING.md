# Mapowanie architektury na strukturę projektu (Raport 2 — rozdziały 6 i 8)

Dokument opisuje **przejście od architektury trójpoziomowej (TOGAF/ArchiMate) z Raportu 1 do konkretnej struktury pakietów, klas i kontenerów w repozytorium AirportFlow** przy zachowaniu **ścisłego modelu 1:1 ERD (16 tabel SQL)** oraz nazewnictwa schematów `SCHEMA_*` z Rysunku 1 Raportu 1.

## 1. Architektura na trzech poziomach

```mermaid
flowchart TB
    subgraph BIZ["Poziom 1: Procesy biznesowe"]
        P1["Rejestracja i aktualizacja lotu"]
        P2["Przydzial infrastruktury do lotu"]
        P3["Utworzenie i realizacja zadania (FR-13)"]
        P4["Rezerwacja zasobu naziemnego GSE"]
        P5["Raportowanie KPI MVP i audyt JSONL"]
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
        DB["Oracle Free 23c (SCHEMA_*, 16 tabel SQL) / SQLite-per-service"]
        VL["Wolumen reporting_audit_vol (audit_events.jsonl)"]
        CI["GitHub Actions CI (ruff, pytest-cov >= 60%, 10 obrazow Docker)"]
    end

    P1 --> UI
    P2 --> UI
    P3 --> UI
    P4 --> UI
    P5 --> UI
    UI --> GW
    GW --> ID & FL & IN & AL & TK & PE & RS & RP
    ID -. "REST walidacja lotniska" .-> IN
    AL -. "REST walidacja" .-> FL & IN
    PE -. "REST walidacja" .-> TK & ID & IN
    TK -. "REST walidacja + FR-13" .-> FL & IN & PE
    RS -. "REST walidacja" .-> TK & IN
    FL & IN & AL & TK & PE & RS & ID -. "Zdarzenia audytowe (spool+retry)" .-> RP
    APP --> DC
    APP --> PY
    ID & FL & IN & AL & TK & PE & RS --> DB
    RP --> VL
    DC --> CI
```

## 2. Przejście od modułów architektonicznych do pakietów kodu

| Moduł z Raportu 1 | Pakiet w repozytorium | Główne pliki / klasy | Wzorzec / Rola |
| :--- | :--- | :--- | :--- |
| Wspólne mechanizmy przekrojowe | `shared/airportflow_common/` | `config.py` (`Settings`, `SCHEMA_MAP`), `database.py` (`BIGINT_PK`, `create_service_engine`), `security.py` (JWT/PBKDF2/RBAC), `conflicts.py` (`intervals_overlap`), `http_client.py` (`ResilientServiceClient`, `CircuitBreaker`), `logging_utils.py` (`JsonLogFormatter`, `mask_sensitive`), `audit_publisher.py` (`AuditPublisher` z retry i spool JSONL) | Shared Kernel (brak logiki domenowej, wyłącznie infrastruktura) |
| Web UI (Frontend) | `services/web-ui/app/` | `main.py`, `templates/index.html`, `static/css/app.css`, `static/js/api.js` (dynamiczny host API), `static/js/charts.js`, `static/js/app.js` | Single-Page Control Center komunikujący się wyłącznie przez API Gateway |
| API Gateway | `services/api-gateway/app/` | `main.py` (`ROUTE_MAP`, bounded `_rate_buckets`, CORS, `proxy_request`, `cluster_health`) | API Gateway + Rate Limiter + Circuit Breaker |
| M01. Identity & Access | `services/identity-service/app/` | `models.py` (`Role`, `Uzytkownik`), `schemas.py`, `seed.py`, `main.py` | Layered Service (`SCHEMA_IDENTITY`) |
| M02/M03. Flight Operations & Fleet | `services/flight-service/app/` | `models.py` (`LiniaLotnicza`, `Samolot`, `Lot`, `HistoriaZdarzenLotu`), `schemas.py`, `seed.py`, `main.py` | Event-history tracking per lot + REST endpoints (`SCHEMA_FLIGHT`) |
| M04. Airport Infrastructure | `services/infrastructure-service/app/` | `models.py` (`Lotnisko`, `PasStartowy`, `StanowiskoPostojowe`, `Bramka`), `schemas.py`, `seed.py`, `main.py` | Rejestr zasobów stałych lotniska (`SCHEMA_INFRA`) |
| M05. Allocation | `services/allocation-service/app/` | `models.py` (`PrzydzialInfrastruktury`), `clients.py`, `validator.py` (`validate_no_conflicts`, `validate_stand_icao_compatibility`), `main.py` | Cross-service REST validation + Conflict Validator (`SCHEMA_ALLOCATION`) |
| M06. Task Management | `services/task-service/app/` | `models.py` (`ZadanieOperacyjne` z `priorytet SMALLINT 1..4`), `schemas.py`, `seed.py`, `main.py` (`_get_worker_assigned_task_ids`) | Obsługa cyklu życia zadań i ścisła izolacja `FR-13` (`SCHEMA_TASK`) |
| M07. Personnel | `services/personnel-service/app/` | `models.py` (`Zmiana`, `PrzydzialZadanPersonel`), `schemas.py`, `seed.py`, `main.py` | Kontrola kolizji zmian + relacja N:M zadanie–pracownik (`SCHEMA_PERSONNEL`) |
| M08. Ground Resources | `services/resource-service/app/` | `models.py` (`ZasobNaziemny`, `RezerwacjaZasobu`), `validator.py` (`validate_reservation`), `main.py` | Walidacja dostępności, serwisu i konfliktów rezerwacji GSE (`SCHEMA_RESOURCE`) |
| M09. Reporting & Audit *(bez M15)* | `services/reporting-audit-service/app/` | `store.py` (`AuditLogStore` JSONL — brak `models.py`), `analytics.py` (`compute_airline_operations`), `seed.py`, `main.py` | Centralny Audit Sink JSONL + Dashboard Aggregator MVP |
| Schematy Oracle SQL i referencja | `db/oracle/`, `db/reference/`, `db/migrations/` | `01_create_schemas.sh`, `02_ddl_tables.sql`, `03_constraints_indexes.sql`, `04_seed_data.sql`, `erd_1to1_ansi_postgres.sql`, `001_initial_erd.sql` | Izolacja logiczna schematów `SCHEMA_*` (16 tabel SQL) |
| Automatyzacja i ops | `scripts/`, `.github/workflows/` | `backup_oracle.sh`, `restore_oracle.sh`, `backup_sqlite.py`, `migrate_schemas.py`, `collect_logs.py`, `ci.yml` | Backup/Restore, migracje, logi JSONL, pełny CI pipeline |

## 3. Realizacja wymagań niefunkcjonalnych i ograniczanie ryzyka w kodzie

| Wymaganie / Ryzyko | Miejsce realizacji w kodzie |
| :--- | :--- |
| **NFR-03** (odrzucanie żądań anonimowych) | `services/api-gateway/app/main.py` + `make_auth_dependency()` w każdym mikroserwisie |
| **NFR-04 / FR-13** (RBAC i izolacja pracownika) | `require_roles()` w `security.py` + `_get_worker_assigned_task_ids()` w `task-service` |
| **NFR-05** (bezpieczne hashowanie haseł) | `hash_password()` / `verify_password()` — PBKDF2-SHA256, 120 000 iteracji + losowa sól |
| **NFR-06 / FR-19** (kompletny audyt zmian) | `HistoriaZdarzenLotu` + `AuditPublisher.publish()` (retry + spool JSONL) -> `AuditLogStore` |
| **NFR-08** (integralność bazy) | Klucze obce wewnątrz schematów, `UNIQUE`, `CHECK` w `03_constraints_indexes.sql` + pełna referencja FK w `erd_1to1_ansi_postgres.sql` |
| **NFR-12 / R-12** (logowanie i maskowanie) | `JsonLogFormatter`, `mask_sensitive()`, `mask_email()`, agregator `scripts/collect_logs.py` |
| **NFR-15 / R-06** (trwałość i backup) | Wolumeny `oracle_data_vol` i `reporting_audit_vol`, bezpieczny `scripts/backup_oracle.sh` (`expdp` + zatrzymanie Oracle przed `tar`) i `scripts/restore_oracle.sh` |
| **NFR-16** (izolacja danych usług) | Dedykowany schemat Oracle `SCHEMA_*` lub plik SQLite per mikroserwis; komunikacja wyłącznie przez REST (`STRICT_CROSS_SERVICE_VALIDATION`) |
| **R-03** (konflikty przydziałów/rezerwacji) | `shared/airportflow_common/conflicts.py` + `validator.py` w `allocation-service` i `resource-service` |
| **R-07** (odporność na błędy sieci/kontraktów) | Pooled `httpx.AsyncClient` + `CircuitBreaker` + retry w `http_client.py` + testy kontraktowe OpenAPI |
| **R-09** (zużycie RAM/CPU kontenerów) | Lekki obraz bazowy `python:3.11-slim` + współdzielona instancja Oracle Free z 8 schematami |
