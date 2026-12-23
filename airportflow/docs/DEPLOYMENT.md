# Wdrożenie, CI/CD, Migracje, Backup i Rollback

## 1. Wdrożenie produkcyjne / demonstracyjne z Oracle Free 23c

```bash
cp .env.example .env
# Zalecana zmiana JWT_SECRET, INTERNAL_SERVICE_TOKEN oraz hasel Oracle w .env
docker compose up -d --build
docker compose ps
```

Inicjalizacja schematów Oracle `SCHEMA_*` (`db/oracle/01_create_schemas.sh`) korzysta z `ORACLE_APP_PASSWORD` ze zmiennych środowiskowych i tworzy 8 schematów (16 tabel SQL w 7 schematach domenowych oraz pusty `SCHEMA_REPORTING` — audyt działa na wolumenie `reporting_audit_vol` jako JSONL).

Weryfikacja zdrowia wszystkich usług:
```bash
curl http://localhost:8000/api/v1/health/cluster
```

## 2. Lekki wariant Docker Compose (SQLite-per-service)

```bash
docker compose -f docker-compose.sqlite.yml up -d --build
```

## 3. Migracje schematów i agregacja logów kontenerów

### Lekkie migracje SQL (bez dodatkowych tabel w bazie)
```bash
python scripts/migrate_schemas.py status
python scripts/migrate_schemas.py up
```
Skrypt śledzi zastosowane migracje (`db/migrations/<service>/001_initial_erd.sql`) w plikach stanu JSON per serwis, dzięki czemu w bazie pozostaje dokładnie 16 tabel ERD.

### Agregacja logów JSON z 11 kontenerów
```bash
python scripts/collect_logs.py --output ./logs/aggregated.jsonl
python scripts/collect_logs.py --service flight-service --level ERROR
```

## 4. Aktualizacja pojedynczego mikroserwisu i rollback wersji

Dzięki izolacji kontenerów aktualizacja np. `reporting-audit-service` nie przerywa obsługi lotów ani przydziałów:
```bash
# Aktualizacja jednego kontenera
docker compose up -d --build airportflow-reporting-audit-service

# Otagowanie poprzedniego obrazu przed wdrożeniem (rollback)
docker tag airportflow-airportflow-reporting-audit-service:latest airportflow-reporting-audit-service:prev
# W razie awarii przywrócenie poprzedniej wersji:
docker tag airportflow-reporting-audit-service:prev airportflow-airportflow-reporting-audit-service:latest
docker compose up -d --no-build airportflow-reporting-audit-service
```

## 5. Bezpieczna kopia zapasowa i odtworzenie bazy danych (NFR-15, R-06)

### Tryb Oracle Free 23c + wolumen audytowy JSONL
```bash
bash scripts/backup_oracle.sh ./backups
bash scripts/restore_oracle.sh ./backups/oracle_data_YYYYMMDD_HHMMSS.tar.gz ./backups/reporting_audit_YYYYMMDD_HHMMSS.tar.gz
```
Skrypt `backup_oracle.sh`:
1. Wykonuje logiczny eksport Data Pump (`expdp`) dla schematów `SCHEMA_IDENTITY,SCHEMA_FLIGHT,SCHEMA_INFRA,SCHEMA_ALLOCATION,SCHEMA_TASK,SCHEMA_PERSONNEL,SCHEMA_RESOURCE` i kopiuje plik `.dmp` oraz `.log` do katalogu backupów.
2. Zatrzymuje kontener `airportflow-oracle-db` **przed** spakowaniem wolumenu `airportflow_oracle_data_vol` za pomocą `tar` (gwarancja spójności plików bazy).
3. W mechanizmie `trap` gwarantuje ponowne uruchomienie `airportflow-oracle-db` nawet w przypadku błędu.
4. Archiwizuje również wolumen `airportflow_reporting_audit_vol` z dziennikiem audytowym JSONL.

### Tryb lokalny SQLite
```bash
python scripts/backup_sqlite.py
```

## 6. Integracja ciągła (GitHub Actions)

Plik [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) wykonuje automatycznie przy każdym `push` i `pull_request`:
1. Analizę statyczną kodu (`ruff check shared services tests scripts`).
2. Testy jednostkowe, kontraktowe OpenAPI oraz integracyjne z pomiarem pokrycia (`pytest --cov=shared --cov=services --cov-fail-under=60 -v`).
3. Walidację manifestów `docker-compose.yml` i `docker-compose.sqlite.yml`.
4. Budowanie **wszystkich 10 obrazów Docker** aplikacji (`web-ui`, `api-gateway`, `identity-service`, `flight-service`, `infrastructure-service`, `allocation-service`, `task-service`, `personnel-service`, `resource-service`, `reporting-audit-service`).
5. Test smoke uruchamiający `docker-compose.sqlite.yml` oraz weryfikujący `/api/v1/health/cluster` i logowanie.

## 7. Opcje komercyjnego modelu wdrożenia (Raport 1 sekcja 16.4)
- **On-premise**: Docker Compose / Kubernetes w serwerowni lotniska.
- **Infrastruktura dzierżawiona (Cloud IaaS / CaaS)**: AWS ECS / Azure Container Apps / GKE z zarządzaną bazą Oracle Autonomous / RDS.
- **SaaS multi-tenant**: wspólny klaster z izolacją logiczną/fizyczną per port lotniczy (`id_lotniska`).
