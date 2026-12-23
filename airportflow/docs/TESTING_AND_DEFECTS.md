# Testowanie, rejestr błędów i poprawki kodu (Raport 2 — rozdziały 9, 10, 11 i 12)

## 1. Zakres testów automatycznych (`pytest` + `pytest-cov`)

Zestaw testów obejmuje **testy jednostkowe**, **kontraktowe OpenAPI** (wszystkie 9 usług Python backendowych) oraz **testy integracyjne end-to-end** (autoryzacja JWT, RBAC, ścisła izolacja `FR-13` pracownika `WORKER`, historia lotu, detekcja konfliktów `409 Conflict`, maskowanie wrażliwych danych w audycie JSONL `AuditLogStore`):

```bash
ruff check shared services tests scripts
pytest --cov=shared --cov=services --cov-fail-under=60 -v
```

Kluczowe grupy testów:
- `tests/contract/test_openapi_contracts.py` — kontrakty OpenAPI dla wszystkich 9 usług backendowych.
- `tests/integration/test_end_to_end_flows.py` — pełne scenariusze JWT, RBAC, `FR-13`, `FlightOut`, konflikty przydziałów i rezerwacji GSE, audyt JSONL.
- `tests/unit/test_analytics.py` — statystyki linii lotniczych `compute_airline_operations` (bez wyłączonej prognozy `M15`).
- `tests/unit/test_conflicts.py` — detekcja nakładania przedziałów czasowych i reguły ICAO.
- `tests/unit/test_logging_and_resilience.py` — maskowanie danych (`R-12`), `CircuitBreaker` i spool fallback.
- `tests/unit/test_security.py` — PBKDF2-SHA256, JWT HS256, wygasanie tokenów, `require_roles`.

## 2. Rejestr błędów z fazy testowania i edycje kodu (Rozdziały 9 i 10)

| ID | Moduł / Plik | Data | Opis problemu i kroki reprodukcji | Priorytet | Status | Naprawa (Rozdział 10) |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **BUG-01** | `pyproject.toml` | 2026-12-22 | Użycie sekcji `[pytest]` i wartości string zamiast tablicy `testpaths = ["tests"]` powodowało błąd parsera TOML przy starcie `pytest`. | Wysoki | Zweryfikowany | Zmiana sekcji na `[tool.pytest.ini_options]`, poprawa `testpaths = ["tests"]`, dodanie `asyncio_default_fixture_loop_scope = "function"`. |
| **BUG-02** | `services/api-gateway/app/main.py` | 2026-12-22 | Wildcard proxy `@app.api_route("/api/v1/{full_path:path}", ...)` generował duplikację `operation_id` w specyfikacji OpenAPI FastAPI (`UserWarning`). | Średni | Zweryfikowany | Dodano `include_in_schema=False` dla trasy proxy, pozostawiając publiczne endpointy diagnostyczne (`/health`, `/api/v1/health/cluster`) w czystym kontrakcie OpenAPI. |
| **BUG-03** | `tests/integration/test_end_to_end_flows.py` | 2026-12-22 | Kolizja aliasu pakietu `app` przy ładowaniu wielu mikroserwisów w jednym procesie `pytest`. | Średni | Zweryfikowany | Odwołanie do funkcji `validator.py` bezpośrednio przez obiekt załadowanego modułu `allocation-service`. |
| **BUG-04** | Modele ORM i DDL Oracle (`ORA-00942`) | 2026-12-22 | Mieszane wielkości liter w `__tablename__` oraz rozbieżności względem ERD (dodatkowe kolumny i tabela `Zdarzenia_Audytowe`). | Wysoki | Zweryfikowany | Ujednolicono nazwy tabel do `lowercase`, wdrożono ścisłe 16 tabel SQL (`SCHEMA_*`), `BIGINT_PK`, `SMALLINT` dla priorytetu `1..4` oraz przeniesiono audyt do JSONL (`AuditLogStore`). |
| **BUG-05** | `services/task-service/app/main.py` | 2026-12-22 | Brak ścisłej blokady dostępu pracownika (`WORKER`) do cudzych zadań w `FR-13`. | Wysoki | Zweryfikowany | Dodano `_get_worker_assigned_task_ids(user_id)` odpytujący `personnel-service` z `X-Internal-Token` (filtrowanie listy i `403 Forbidden` na pojedynczym zadaniu). |

## 3. Przykłady błędów z fazy wdrożenia i utrzymania oraz poprawki (Rozdziały 11 i 12)

| ID | Kontener / Obszar | Opis zjawiska wdrożeniowego | Wpływ na system | Status | Rozwiązanie / Edycja (Rozdział 12) |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **OPS-01** | Środowisko lokalne / CI bez Oracle | Obraz `gvenzl/oracle-free:23-slim` wymaga ~3 GB pobierania oraz dłuższego startu (`start_period: 60s`). | Długi czas startu środowiska testowego/deweloperskiego. | Zweryfikowany | Dwutrybowy `Settings.resolve_db_url()` (`DB_MODE=oracle|sqlite`), lekki manifest `docker-compose.sqlite.yml` oraz orkiestrator `run_local.py` przy pełnym zachowaniu izolacji (NFR-16). |
| **OPS-02** | `shared/airportflow_common/http_client.py` | Niedostępność pojedynczego kontenera mogła blokować żądania i tworzyć nowe połączenia TCP przy każdej próbie. | Pogorszenie czasu odpowiedzi całego klastra. | Zweryfikowany | Współdzielony (pooled) `httpx.AsyncClient`, timeouty (`HTTP_TIMEOUT_SECONDS`), retry z backoffem oraz stanowy `CircuitBreaker` (`CLOSED` → `OPEN` → `HALF_OPEN`). |
| **OPS-03** | `shared/airportflow_common/logging_utils.py` & `audit_publisher.py` | Ryzyko wycieku danych wrażliwych (`R-12`) lub utraty zdarzeń audytowych przy chwilowej niedostępności `reporting-audit-service`. | Ryzyko naruszenia prywatności lub luk w audycie. | Zweryfikowany | Rekurencyjne maskowanie (`mask_sensitive`, `mask_email`, `Bearer [REDACTED]`), retry + lokalny spool fallback (`audit_spool.jsonl`) i centralny `AuditLogStore` (JSONL). |
| **OPS-04** | `scripts/backup_oracle.sh` | Archiwizacja wolumenu Oracle podczas pracy bazy groziła niespójnością backupu. | Ryzyko uszkodzonego odtworzenia (R-06). | Zweryfikowany | Eksport `expdp` + zatrzymanie `airportflow-oracle-db` przed `tar` + automatyczny restart w `trap` + archiwizacja `reporting_audit_vol`. |
| **OPS-05** | `services/web-ui/app/static/js/api.js` | Domyślne `http://localhost:8000` uniemożliwiało dostęp z innego hosta w sieci lokalnej. | Błędy CORS/połączenia w UI przy dostępie zdalnym. | Zweryfikowany | Dynamiczne wyznaczanie `http://<window.location.hostname>:8000` dla domyślnej konfiguracji lokalnej. |

## 4. Pokrycie wymagań kluczowymi testami (Mapowanie FR / NFR / R)

| Wymaganie / Ryzyko | Pokrywający mechanizm / test |
| :--- | :--- |
| **FR-01, NFR-03** (logowanie, odrzucanie anonimów `401`) | `test_identity_auth_and_rbac`, `test_flight_lifecycle_and_history` |
| **NFR-04, FR-13** (RBAC i ścisła izolacja pracownika `403`) | `test_rbac_require_roles`, `_get_worker_assigned_task_ids`, `test_task_worker_status_update_and_audit_masking` |
| **NFR-05** (hashowanie haseł, podpis i ważność JWT) | `test_password_hash_is_salted_and_verifiable`, `test_jwt_roundtrip_and_signature_verification`, `test_jwt_expired_is_rejected` |
| **FR-05, FR-06, FR-19** (cykl życia lotu + historia) | `test_flight_lifecycle_and_history` |
| **FR-10, R-03** (konflikty przydziałów + kat. ICAO) | `test_allocation_conflict_validator_and_icao_check`, `test_conflicts.py` |
| **FR-17, R-03** (konflikty rezerwacji GSE + blokada `SERWIS`) | `test_resource_reservation_conflict_detection` |
| **NFR-12, R-12** (maskowanie danych wrażliwych + audyt JSONL) | `test_mask_email`, `test_mask_bearer_token_in_text`, `test_mask_sensitive_nested_dict`, `AuditLogStore` |
| **R-07** (kontrakty OpenAPI + Circuit Breaker) | `test_openapi_contracts.py` (9 usług), `test_circuit_breaker_transitions` |
| **KPI MVP** (statystyki linii lotniczych) | `compute_airline_operations` w `test_analytics.py` |
