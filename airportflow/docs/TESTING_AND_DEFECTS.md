# Testowanie, rejestr błędów i poprawki kodu (Raport 2 — rozdziały 9, 10, 11 i 12)

## 1. Wyniki automatycznych testów (`pytest`)

Zestaw testów obejmuje **testy jednostkowe**, **kontraktowe OpenAPI** (wszystkie 9 usług Python backendowych) oraz **testy integracyjne end-to-end** (autoryzacja JWT, RBAC, historia lotu, detekcja konfliktów `409 Conflict`, maskowanie wrażliwych danych w audycie):

```text
platform win32 -- Python 3.9.13, pytest-8.3.4, pluggy-1.6.0
rootdir: airportflow
configfile: pyproject.toml
collected 29 items

tests/contract/test_openapi_contracts.py       9 PASSED
tests/integration/test_end_to_end_flows.py     5 PASSED
tests/unit/test_analytics.py                   2 PASSED
tests/unit/test_conflicts.py                   5 PASSED
tests/unit/test_logging_and_resilience.py      4 PASSED
tests/unit/test_security.py                    4 PASSED

============================= 29 passed in 3.39s ==============================
```

Zero błędów, zero ostrzeżeń (warnings).

## 2. Rejestr błędów z fazy testowania i edycje kodu (Rozdziały 9 i 10)

| ID | Moduł / Plik | Data | Opis problemu i kroki reprodukcji | Priorytet | Status | Naprawa (Rozdział 10) |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **BUG-01** | `pyproject.toml` | 2026-12-22 | Użycie sekcji `[pytest]` i wartości string zamiast tablicy `testpaths = ["tests"]` powodowało błąd parsera TOML przy starcie `pytest`. | Wysoki | Zweryfikowany | Zmiana sekcji na `[tool.pytest.ini_options]`, poprawa `testpaths = ["tests"]`, dodanie `asyncio_default_fixture_loop_scope = "function"`. |
| **BUG-02** | `services/api-gateway/app/main.py` | 2026-12-22 | Wildcard proxy `@app.api_route("/api/v1/{full_path:path}", ...)` generował duplikację `operation_id` w specyfikacji OpenAPI FastAPI (`UserWarning`). | Średni | Zweryfikowany | Dodano `include_in_schema=False` dla trasy proxy, pozostawiając publiczne endpointy diagnostyczne (`/health`, `/api/v1/health/cluster`) w czystym kontrakcie OpenAPI. |
| **BUG-03** | `tests/integration/test_end_to_end_flows.py` | 2026-12-22 | Kolizja aliasu pakietu `app` przy ładowaniu wielu mikroserwisów w jednym procesie `pytest` (`from app import validator` wskazywał na ostatnio załadowany serwis `reporting-audit-service`). | Średni | Zweryfikowany | Odwołanie do zaimportowanych już funkcji `mod.validate_no_conflicts`, `mod.validate_stand_icao_compatibility` i `mod.AllocationConflictError` bezpośrednio przez obiekt modułu `allocation-service`. |

## 3. Przykłady błędów z fazy wdrożenia i utrzymania oraz poprawki (Rozdziały 11 i 12)

| ID | Kontener / Obszar | Opis zjawiska wdrożeniowego | Wpływ na system | Status | Rozwiązanie / Edycja (Rozdział 12) |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **OPS-01** | Środowisko lokalne / CI bez Oracle | Obraz `gvenzl/oracle-free:23-slim` wymaga ~3 GB pobierania oraz dłuższego startu (`start_period: 60s`), co utrudnia szybkie uruchomienie demonstracyjne i testy w CI. | Długi czas startu środowiska testowego/deweloperskiego. | Zweryfikowany | Wprowadzono dwutrybowy `Settings.resolve_db_url()` (`DB_MODE=oracle|sqlite`), lekki manifest `docker-compose.sqlite.yml` oraz orkiestrator `run_local.py` przy pełnym zachowaniu izolacji bazy per mikroserwis (NFR-16). |
| **OPS-02** | `shared/airportflow_common/http_client.py` | W przypadku niedostępności pojedynczego kontenera (np. `flight-service`) synchroniczne żądania z `allocation-service` lub `api-gateway` mogłyby blokować wątki i powodować awarię kaskadową. | Pogorszenie czasu odpowiedzi całego klastra. | Zweryfikowany | Dodano konfigurację timeoutów (`HTTP_TIMEOUT_SECONDS`), mechanizm retry z backoffem oraz stanowy `CircuitBreaker` (`CLOSED` → `OPEN` → `HALF_OPEN`), monitorowany przez `/health` na API Gateway. |
| **OPS-03** | `shared/airportflow_common/logging_utils.py` & `reporting-audit-service` | W logach żądań i zdarzeniach audytowych mogłyby się pojawić jawne adresy e-mail, hasła lub nagłówki `Bearer <token>` (ryzyko **R-12**). | Ryzyko naruszenia prywatności i wycieku tokenów JWT w logach kontenerów. | Zweryfikowany | Wdrożono rekurencyjną funkcję `mask_sensitive()`, `mask_email()` oraz filtr `Bearer [REDACTED]` w formaterze `JsonLogFormatter` i przy zapisie do `Zdarzenia_Audytowe`. Pokryte testami `test_mask_*`. |

## 4. Pokrycie wymagań kluczowymi testami (Mapowanie FR / NFR / R)

| Wymaganie / Ryzyko | Pokrywający test automatyczny |
| :--- | :--- |
| **FR-01, NFR-03** (logowanie, odrzucanie anonimów `401`) | `test_identity_auth_and_rbac`, `test_flight_lifecycle_and_history` |
| **NFR-04** (RBAC po stronie mikroserwisów `403`) | `test_rbac_require_roles`, `test_identity_auth_and_rbac`, `test_flight_lifecycle_and_history`, `test_task_worker_status_update_and_audit_masking` |
| **NFR-05** (hashowanie haseł, podpis i ważność JWT) | `test_password_hash_is_salted_and_verifiable`, `test_jwt_roundtrip_and_signature_verification`, `test_jwt_expired_is_rejected` |
| **FR-05, FR-06, FR-19** (cykl życia lotu + historia) | `test_flight_lifecycle_and_history` |
| **FR-10, R-03** (konflikty przydziałów + kat. ICAO) | `test_allocation_conflict_validator_and_icao_check`, `test_conflicts.py` |
| **FR-13** (aktualizacja zadania przez pracownika + czas rzeczywisty) | `test_task_worker_status_update_and_audit_masking` |
| **FR-17, R-03** (konflikty rezerwacji GSE + blokada `SERWIS`) | `test_resource_reservation_conflict_detection` |
| **NFR-12, R-12** (maskowanie danych wrażliwych) | `test_mask_email`, `test_mask_bearer_token_in_text`, `test_mask_sensitive_nested_dict`, `test_task_worker_status_update_and_audit_masking` |
| **R-07** (kontrakty OpenAPI + Circuit Breaker) | `test_openapi_contracts.py` (9 usług), `test_circuit_breaker_transitions` |
| **Analityka wyróżniająca** (indeks linii, prognoza pasażerów) | `test_compute_airline_activity_ranking`, `test_forecast_passenger_traffic_windows` |
