# AirportFlow — System Wspomagania Zarządzania Operacjami Lotniskowymi

Projekt realizowany w ramach przedmiotu **Inżynieria Programowania** (Zespół: **Michał Sierant, Karol Kusiak**).
Aplikacja implementuje kompletną architekturę mikroserwisową opisaną w **Raporcie 1** i stanowi pełną podstawę techniczną, kodową oraz dokumentacyjną do **Raportu etap 2 (rozdziały 1–14)**.

## Architektura i porty

System składa się z **10 niezależnych kontenerów aplikacji** oraz **bazy danych Oracle Free 23c** z izolacją logiczną schematów (lub trybu lekkiego SQLite-per-service):

| Komponent | Kontener Docker | Port | Schemat DB | Odpowiedzialność |
| :--- | :--- | :---: | :--- | :--- |
| **Web UI** | `airportflow-web-ui` | `8080` | — | Responsywny panel operacyjny (HTML/CSS/JS + SVG charts) |
| **API Gateway** | `airportflow-api-gateway` | `8000` | — | Routing REST, JWT, Rate Limiting, Circuit Breaker, `/api/v1/health/cluster` |
| **Identity & Access** | `airportflow-identity-service` | `8001` | `AF_IDENTITY` | Logowanie, PBKDF2-SHA256, JWT HS256, RBAC, konta i role (M01) |
| **Flight Operations** | `airportflow-flight-service` | `8002` | `AF_FLIGHT` | Linie lotnicze, samoloty, loty, historia zdarzeń lotu (M02/M03) |
| **Infrastructure** | `airportflow-infrastructure-service` | `8003` | `AF_INFRASTRUCTURE` | Lotniska, pasy startowe, stanowiska postojowe, bramki (M04) |
| **Allocation** | `airportflow-allocation-service` | `8004` | `AF_ALLOCATION` | Przydziały infrastruktury + wykrywanie konfliktów i kat. ICAO (M05) |
| **Task Management** | `airportflow-task-service` | `8005` | `AF_TASK` | Zadania operacyjne, priorytety, statusy, czasy rzeczywiste (M06) |
| **Personnel** | `airportflow-personnel-service` | `8006` | `AF_PERSONNEL` | Zmiany robocze (kontrola kolizji), przypisania N:M do zadań (M07) |
| **Ground Resources** | `airportflow-resource-service` | `8007` | `AF_RESOURCE` | Sprzęt naziemny GSE, rezerwacje z kontrolą konfliktów (M08) |
| **Reporting & Audit** | `airportflow-reporting-audit-service` | `8008` | `AF_REPORTING` | Audyt, maskowanie danych, Dashboard KPI, analityka linii, prognoza pasażerów (M09/M15) |
| **Oracle Database** | `airportflow-oracle-db` | `1521` | 8 schematów | Relacyjna baza danych Oracle Free 23c (`oracle_data_vol`) |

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

## Funkcje wyróżniające („ciekawostki”)
1. **Współczynniki aktywności linii lotniczych** — złożony indeks (`0–100`) uwzględniający udział operacji (45%), przewożonych pasażerów (35%) i punktualność OTP (20%).
2. **Prognoza napływu pasażerów i planowanie zasobów** — agregacja godzinowa estymująca obciążenie terminala oraz rekomendowaną liczbę bramek i personelu naziemnego.
3. **Automatyczna detekcja konfliktów (409 Conflict)** — wspólny algorytm wykrywania kolizji czasowych dla pasów/stanowisk/bramek, zmian roboczych oraz sprzętu naziemnego GSE, uzupełniony o walidację kategorii ICAO i statusu konserwacji.
4. **Odporna komunikacja między usługami** — `CircuitBreaker` (`CLOSED` → `OPEN` → `HALF_OPEN`), retry z exponential backoff oraz timeouty w kliencie HTTP.
5. **Maskowanie danych wrażliwych (R-12)** — automatyczna anonimizacja haseł, tokenów Bearer i adresów e-mail w logach JSON oraz rejestrze audytowym.

## Dokumentacja do Raportu etap 2

- [Mapowanie architektury do struktury projektu](docs/ARCHITECTURE_MAPPING.md)
- [Model danych i schemat Oracle SQL](docs/DATABASE_SCHEMA.md)
- [Diagramy klas (ORM, Serwisy, ViewModele)](docs/CLASS_DIAGRAMS.md)
- [Procesy biznesowe (BPMN) i przypadki użycia](docs/BPMN_AND_USE_CASES.md)
- [Testowanie, rejestr błędów i poprawki](docs/TESTING_AND_DEFECTS.md)
- [Dokumentacja Użytkownika (Rozdział 14)](docs/USER_MANUAL.md)
- [Wdrożenie, CI/CD, Backup i Restore](docs/DEPLOYMENT.md)

## Uruchomienie testów
```bash
pytest -v
ruff check shared services tests
```
