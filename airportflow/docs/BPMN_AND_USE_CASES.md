# Procesy biznesowe (BPMN) i diagram przypadków użycia

Dokument realizuje wymóg graficznego opisu procesów biznesowych (Raport 1 rozdział 8 oraz polecenie prowadzącego).

## 1. Diagram przypadków użycia (Use Cases według ról RBAC)

```mermaid
flowchart LR
    Admin["Administrator"]
    Manager["Kierownik operacyjny"]
    Operator["Operator / Dyspozytor"]
    Planner["Planista zasobow"]
    Worker["Pracownik naziemny"]

    subgraph AF["System AirportFlow (MVP — 16 tabel SQL + audyt JSONL)"]
        UC1(("Logowanie i profil konta"))
        UC2(("Zarzadzanie kontami i rolami"))
        UC3(("Przeglad audytu JSONL i historii lotow"))
        UC4(("Zarzadzanie lotami, liniami i samolotami"))
        UC5(("Przydzial pasow, stanowisk i bramek"))
        UC6(("Tworzenie i edycja zadan (priorytet 1..4)"))
        UC7(("Grafiki zmian i przypisania N:M"))
        UC8(("Ewidencja i rezerwacja GSE"))
        UC9(("Aktualizacja wlasnych zadan (FR-13)"))
        UC10(("Dashboard KPI MVP i statystyki linii"))
    end

    Admin --> UC1 & UC2 & UC3 & UC10
    Manager --> UC1 & UC3 & UC4 & UC5 & UC6 & UC7 & UC8 & UC10
    Operator --> UC1 & UC4 & UC5 & UC6 & UC10
    Planner --> UC1 & UC6 & UC7 & UC8 & UC10
    Worker --> UC1 & UC9
```

## 2. Proces 1: Rejestracja i aktualizacja lotu

```mermaid
sequenceDiagram
    actor Op as Operator
    participant UI as Web UI
    participant GW as API Gateway
    participant FL as flight-service
    participant IN as infrastructure-service
    participant DB as SCHEMA_FLIGHT
    participant AU as reporting-audit-service (JSONL)

    Op->>UI: Wprowadza dane lotu / edycje / zmiane statusu
    UI->>GW: POST/PATCH /api/v1/flights (Bearer JWT)
    GW->>GW: Walidacja JWT + Rate Limit
    GW->>FL: Forward żądania
    FL->>IN: Walidacja lotnisk wylotu/przylotu (STRICT_CROSS_SERVICE_VALIDATION)
    FL->>FL: Walidacja RBAC + planowany_przylot > planowany_wylot
    FL->>DB: Zapis loty + wpis historia_zdarzen_lotu
    FL--)AU: Zdarzenie FlightCreated / FlightUpdated / FlightStatusChanged (spool+retry)
    FL-->>GW: 201 Created / 200 OK
    GW-->>UI: FlightOut (kierunek_operacji, minuty_opoznienia)
```

## 3. Proces 2: Przydział infrastruktury do lotu (z kontrolą konfliktów i ICAO)

```mermaid
flowchart TD
    A([Start: Operator wybiera lot i zasoby]) --> B["API Gateway weryfikuje JWT"]
    B --> C["Allocation Service pobiera lot z flight-service"]
    C --> D{"Lot istnieje?"}
    D -- Nie --> E["Zwróć 404 Not Found"]
    D -- Tak --> F["Pobierz status pasa/stanowiska/bramki z infrastructure-service"]
    F --> G{"Zasób aktywny i zgodny z kat. ICAO?"}
    G -- Nie --> H["Zwróć 409 Conflict + wpis audytowy JSONL"]
    G -- Tak --> I["ConflictValidator sprawdza nakładanie przedziałów"]
    I --> J{"Konflikt czasowy?"}
    J -- Tak --> H
    J -- Nie --> K["Zapisz przydział w SCHEMA_ALLOCATION"]
    K --> L["Publikuj AllocationCreated do AuditLogStore"]
    L --> M([Koniec: 201 Created])
```

## 4. Proces 3: Utworzenie i realizacja zadania operacyjnego (ścisła izolacja FR-13)

```mermaid
sequenceDiagram
    actor Mgr as Kierownik / Planista
    actor Wrk as Pracownik (WORKER)
    participant TK as task-service
    participant PE as personnel-service
    participant AU as reporting-audit-service (JSONL)

    Mgr->>TK: POST /api/v1/tasks (typ_zadania, priorytet 1..4)
    TK--)AU: TaskCreated
    Mgr->>PE: POST /api/v1/assignments (N:M)
    PE--)AU: TaskAssigned
    Wrk->>TK: GET /api/v1/tasks lub POST /api/v1/tasks/{id}/status
    TK->>PE: GET /api/v1/assignments?id_uzytkownika={uid} (X-Internal-Token)
    alt Zadanie przypisane do pracownika
        PE-->>TK: Lista id_zadania
        TK->>TK: Zapis rzeczywisty_start / rzeczywisty_koniec
        TK--)AU: TaskStatusChanged
        TK-->>Wrk: 200 OK
    else Cudze zadanie
        PE-->>TK: Brak dopasowania
        TK-->>Wrk: 403 Forbidden
    end
```

## 5. Proces 4: Rezerwacja zasobu naziemnego (GSE)

```mermaid
flowchart TD
    A([Start: Planista rezerwuje sprzęt GSE]) --> B["Walidacja id_zadania w task-service"]
    B --> C["Sprawdź status sprzętu w SCHEMA_RESOURCE"]
    C --> D{"Status = AWARIA / SERWIS / WYLACZONY?"}
    D -- Tak --> E["Blokada 409 Conflict + alert w audycie JSONL"]
    D -- Nie --> F["ReservationConflictValidator sprawdza kolizję przedziałów"]
    F --> G{"Nakłada się z istniejącą rezerwacją?"}
    G -- Tak --> E
    G -- Nie --> H["Zapisz rezerwację POTWIERDZONA"]
    H --> I["Publikuj ResourceReserved do AuditLogStore"]
    I --> J([Koniec: 201 Created])
```
