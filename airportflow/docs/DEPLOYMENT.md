# Wdrożenie, CI/CD, Backup i Rollback

## 1. Wdrożenie produkcyjne / demonstracyjne z Oracle Free 23c

```bash
cp .env.example .env
# Zalecana zmiana JWT_SECRET oraz hasel Oracle w .env
docker compose up -d --build
docker compose ps
```

Weryfikacja zdrowia wszystkich usług:
```bash
curl http://localhost:8000/api/v1/health/cluster
```

## 2. Lekki wariant Docker Compose (SQLite-per-service)

```bash
docker compose -f docker-compose.sqlite.yml up -d --build
```

## 3. Aktualizacja pojedynczego mikroserwisu i rollback wersji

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

## 4. Kopia zapasowa i odtworzenie bazy danych (NFR-15, R-06)

### Tryb Oracle Free 23c
```bash
bash scripts/backup_oracle.sh ./backups
bash scripts/restore_oracle.sh ./backups/oracle_data_YYYYMMDD_HHMMSS.tar.gz
```

### Tryb lokalny SQLite
```bash
python scripts/backup_sqlite.py
```

## 5. Integracja ciągła (GitHub Actions)

Plik [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) wykonuje automatycznie przy każdym `push` i `pull_request`:
1. Analizę statyczną kodu (`ruff check shared services tests`).
2. Testy jednostkowe, kontraktowe OpenAPI oraz integracyjne (`pytest -v`).
3. Walidację manifestów `docker-compose.yml` i `docker-compose.sqlite.yml`.
4. Budowanie obrazów Docker reprezentatywnych usług (`api-gateway`, `flight-service`, `web-ui`).

## 6. Opcje komercyjnego modelu wdrożenia (Raport 1 sekcja 16.4)
- **On-premise**: Docker Compose / Kubernetes w serwerowni lotniska.
- **Infrastruktura dzierżawiona (Cloud IaaS / CaaS)**: AWS ECS / Azure Container Apps / GKE z zarządzaną bazą Oracle Autonomous / RDS.
- **SaaS multi-tenant**: wspólny klaster z izolacją logiczną/fizyczną per port lotniczy (`id_lotniska`).
