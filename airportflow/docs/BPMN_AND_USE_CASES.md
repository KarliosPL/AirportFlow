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

    subgraph AF["System AirportFlow"]
        UC1(("Logowanie i profil konta"))
        UC2(("Zarzadzanie kontami i rolami"))
        UC3(("Przeglad audytu i logow"))
        UC4(("Zarzadzanie lotami i statusami"))
        UC5(("Przydzial pasow, stanowisk i bramek"))
        UC6(("Tworzenie zadan operacyjnych"))
        UC7(("Grafiki zmian i przypisania N:M"))
        UC8(("Ewidencja i rezerwacja GSE"))
        UC9(("Aktualizacja wlasnych zadan"))
        UC10(("Dashboard KPI, aktywnosc linii, prognoza"))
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
    participant DB as AF_FLIGHT
    participant AU as reporting-audit-service

    Op->>UI: Wprowadza dane lotu / zmiane statusu
    UI->>GW: POST /api/v1/flights (Bearer JWT)
    GW->>GW: Walidacja JWT + Rate Limit
    GW->>FL: Forward żądania
    FL->>FL: Walidacja RBAC + czas przylotu > wylotu + pojemność samolotu
    FL->>DB: Zapis Lot + wpis Historia_Zdarzen_Lotu
    FL--)AU: Zdarzenie FlightCreated / FlightStatusChanged
    FL-->>GW: 201 Created / 200 OK
    GW-->>UI: Dane lotu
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
    G -- Nie --> H["Zwróć 409 Conflict + wpis audytowy"]
    G -- Tak --> I["ConflictValidator sprawdza nakładanie przedziałów"]
    I --> J{"Konflikt czasowy?"}
    J -- Tak --> H
    J -- Nie --> K["Zapisz przydział w AF_ALLOCATION"]
    K --> L["Publikuj AllocationCreated do audit-service"]
    L --> M([Koniec: 201 Created])
```

## 4. Proces 3: Utworzenie i realizacja zadania operacyjnego

```mermaid
sequenceDiagram
    actor Mgr as Kierownik
    actor Wrk as Pracownik
    participant TK as task-service
    participant PE as personnel-service
    participant AU as reporting-audit-service

    Mgr->>TK: POST /api/v1/tasks
    TK--)AU: TaskCreated
    Mgr->>PE: POST /api/v1/assignments (N:M)
    PE--)AU: TaskAssigned
    Wrk->>TK: POST /api/v1/tasks/{id}/status (W_TRAKCIE -> ZAKONCZONE)
    TK->>TK: Zapis rzeczywistych znaczników czasu
    TK--)AU: TaskStatusChanged
```

## 5. Proces 4: Rezerwacja zasobu naziemnego (GSE)

```mermaid
flowchart TD
    A([Start: Planista rezerwuje sprzęt GSE]) --> B["Sprawdź status sprzętu w AF_RESOURCE"]
    B --> C{"Status = AWARIA / SERWIS / WYLACZONY?"}
    C -- Tak --> D["Blokada 409 Conflict + alert w audycie"]
    C -- Nie --> E["ReservationConflictValidator sprawdza kolizję przedziałów"]
    E --> F{"Nakłada się z istniejącą rezerwacją?"}
    F -- Tak --> D
    F -- Nie --> G["Zapisz rezerwację POTWIERDZONA"]
    G --> H["Publikuj ResourceReserved do audit-service"]
    H --> I([Koniec: 201 Created])
```
