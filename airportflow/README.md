# AirportFlow — System Wspomagania Zarządzania Operacjami Lotniskowymi

Projekt realizowany w ramach przedmiotu **Inżynieria Programowania** (Zespół: **Michał Sierant, Karol Kusiak**).
Aplikacja implementuje kompletną architekturę mikroserwisową opisaną w **Raporcie 1** z **ścisłym odwzorowaniem 1:1 diagramu ERD (dokładnie 16 tabel SQL)** i stanowi pełną podstawę techniczną, kodową oraz dokumentacyjną do **Raportu etap 2 (rozdziały 1–14)**.

## Architektura i porty

System składa się z **10 niezależnych kontenerów aplikacji** oraz **bazy danych Oracle Free 23c** z izolacją logiczną schematów `SCHEMA_*` (zgodnie z Rysunkiem 1 Raportu 1) lub trybu lekkiego SQLite-per-service:

| Komponent | Kontener Docker | Port | Schemat DB | Odpowiedzialność |
| :--- | :--- | :---: | :--- | :--- |
| **Web UI** | `airportflow-web-ui` | `8080` | — | Responsywny panel operacyjny (HTML/CSS/JS + SVG charts) |
| **API Gateway** | `airportflow-api-gateway` | `8000` | — | Routing REST, JWT, Rate Limiting (bounded), Circuit Breaker, `/api/v1/health/cluster` |
| **Identity & Access** | `airportflow-identity-service` | `8001` | `SCHEMA_IDENTITY` | Logowanie, PBKDF2-SHA256, JWT HS256, RBAC, konta i role (`role`, `uzytkownicy`) |
| **Flight Operations** | `airportflow-flight-service` | `8002` | `SCHEMA_FLIGHT` | Linie lotnicze, samoloty, loty, historia zdarzeń lotu (4 tabele) |
| **Infrastructure** | `airportflow-infrastructure-service` | `8003` | `SCHEMA_INFRA` | Lotniska, pasy startowe, stanowiska postojowe, bramki (4 tabele) |
| **Allocation** | `airportflow-allocation-service` | `8004` | `SCHEMA_ALLOCATION` | Przydziały infrastruktury + wykrywanie konfliktów i kat. ICAO (`przydzialy_infrastruktury`) |
| **Task Management** | `airportflow-task-service` | `8005` | `SCHEMA_TASK` | Zadania operacyjne, priorytety `SMALLINT 1..4`, ścisła izolacja `FR-13` (`zadania_operacyjne`) |
| **Personnel** | `airportflow-personnel-service` | `8006` | `SCHEMA_PERSONNEL` | Zmiany robocze, przypisania N:M do zadań (`zmiany`, `przydzial_zadan_personel`) |
| **Ground Resources** | `airportflow-resource-service` | `8007` | `SCHEMA_RESOURCE` | Sprzęt naziemny GSE, rezerwacje z kontrolą konfliktów (`zasoby_naziemne`, `rezerwacje_zasobow`) |
| **Reporting & Audit** | `airportflow-reporting-audit-service` | `8008` | `SCHEMA_REPORTING` *(0 tabel SQL)* | Rejestr audytowy JSONL (`AuditLogStore` na `reporting_audit_vol`), Dashboard KPI MVP, statystyki linii, eksport CSV |
| **Oracle Database** | `airportflow-oracle-db` | `1521` | 8 schematów (16 tabel SQL) | Relacyjna baza danych Oracle Free 23c (`oracle_data_vol`) |

## Szybkie uruchomienie

### Wariant 1 — Docker Compose z Oracle Free 23c (architektura docelowa z Raportu 1)
```bash
cp .env.example .env
docker compose up --build
```

### Wariant 2 — Lekki Docker Compose (SQLite-per-service, bez pobierania obrazu Oracle)
```bash
docker compose -f docker-compose.sqlite.yml up --build
```

### Wariant 3 — Bez Dockera (lokalnie w Pythonie)
```bash
pip install -r requirements.txt
python run_local.py
```

Po uruchomieniu:
- **Panel Web UI:** http://localhost:8080
- **API Gateway OpenAPI:** http://localhost:8000/docs
- **Status klastra:** http://localhost:8000/api/v1/health/cluster

## Konta demonstracyjne (dane syntetyczne — C-03)

| Rola | Email | Hasło |
| :--- | :--- | :--- |
| `ADMIN` | `admin@airportflow.pl` | `Admin123!` |
| `MANAGER` | `kierownik@airportflow.pl` | `Manager123!` |
| `OPERATOR` | `operator@airportflow.pl` | `Operator123!` |
| `PLANNER` | `planista@airportflow.pl` | `Planner123!` |
| `WORKER` | `pracownik@airportflow.pl` | `Worker123!` |

## Kluczowe cechy architektoniczne i operacyjne
1. **Ścisły model 1:1 ERD (16 tabel SQL)** — brak nadmiarowych tabel technicznych (brak tabeli SQL `Zdarzenia_Audytowe`). Referencyjny skrypt ANSI/PostgreSQL z pełnymi kluczami obcymi dostępny jest w [`db/reference/erd_1to1_ansi_postgres.sql`](db/reference/erd_1to1_ansi_postgres.sql).
2. **Dziennik audytowy JSONL (`AuditLogStore`)** — `reporting-audit-service` zapisuje zdarzenia audytowe do pliku JSONL na wolumenie `reporting_audit_vol` z automatycznym maskowaniem danych wrażliwych (`R-12`). `AuditPublisher` posiada retry oraz lokalny spool fallback (`audit_spool.jsonl`).
3. **Dashboard KPI MVP i statystyki linii lotniczych** — agregacja na żywo danych operacyjnych (loty, opóźnienia, punktualność OTP, zadania wg priorytetu `1..4`, dostępność pasów/stanowisk/bramek, zmiany, przypisania, GSE i zdarzenia audytowe). Prognoza napływu pasażerów (`M15`) została wyłączona z zakresu MVP.
4. **Automatyczna detekcja konfliktów (409 Conflict)** — walidacja kolizji czasowych dla pasów/stanowisk/bramek, zmian roboczych oraz sprzętu naziemnego GSE, uzupełniona o walidację kategorii ICAO i statusu konserwacji.
5. **Ścisła izolacja pracownika (`FR-13`)** — `task-service` weryfikuje przypisania użytkownika o roli `WORKER` w `personnel-service` (z nagłówkiem `X-Internal-Token`), blokując podgląd i modyfikację cudzych zadań (`403 Forbidden`).
6. **Migracje i agregacja logów** — lekkie narzędzia [`scripts/migrate_schemas.py`](scripts/migrate_schemas.py) (`status`/`up`) oraz [`scripts/collect_logs.py`](scripts/collect_logs.py) (agregacja JSON z 11 kontenerów do pliku JSONL).
7. **Odporna komunikacja między usługami** — współdzielony `httpx.AsyncClient`, `CircuitBreaker` (`CLOSED` → `OPEN` → `HALF_OPEN`), retry z exponential backoff, timeouty oraz flaga `STRICT_CROSS_SERVICE_VALIDATION`.

## Dokumentacja do Raportu etap 2

- [Mapowanie architektury do struktury projektu](docs/ARCHITECTURE_MAPPING.md)
- [Model danych i schemat Oracle SQL (16 tabel)](docs/DATABASE_SCHEMA.md)
- [Diagramy klas (ORM, Serwisy, ViewModele)](docs/CLASS_DIAGRAMS.md)
- [Procesy biznesowe (BPMN) i przypadki użycia](docs/BPMN_AND_USE_CASES.md)
- [Testowanie, rejestr błędów i poprawki](docs/TESTING_AND_DEFECTS.md)
- [Dokumentacja Użytkownika (Rozdział 14)](docs/USER_MANUAL.md)
- [Wdrożenie, CI/CD, Backup i Restore](docs/DEPLOYMENT.md)

## Uruchomienie testów i narzędzi jakości
```bash
ruff check shared services tests scripts
pytest --cov=shared --cov=services --cov-fail-under=60 -v
python scripts/migrate_schemas.py status
```
