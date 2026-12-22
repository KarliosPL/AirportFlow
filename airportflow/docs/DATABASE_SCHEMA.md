# Model danych i schemat bazy danych (Raport 2 — rozdział 8)

Schemat w 100% odwzorowuje diagram ERD z **Raportu 1 (rozdział 17)**. Każdy mikroserwis zarządza wyłącznie własnym schematem w Oracle Free 23c (lub własnym plikiem `.db` w trybie SQLite) — żaden serwis nie wykonuje zapytań `JOIN` do tabel innego serwisu (zasada **Database per Service**, NFR-16).

## 1. Diagram ERD (logiczny obraz całego systemu)

```mermaid
erDiagram
    Role ||--o{ Uzytkownicy : "przypisuje"
    Lotniska ||--o{ Pasy_Startowe : "posiada"
    Lotniska ||--o{ Stanowiska_Postojowe : "posiada"
    Lotniska ||--o{ Bramki : "posiada"
    Stanowiska_Postojowe ||--o{ Bramki : "obsluguje (NULL)"
    Linie_Lotnicze ||--o{ Samoloty : "posiada"
    Linie_Lotnicze ||--o{ Loty : "realizuje"
    Samoloty ||--o{ Loty : "wykonuje"
    Loty ||--o{ Historia_Zdarzen_Lotu : "loguje"
    Loty ||--o{ Przydzialy_Infrastruktury : "ma przydzial"
    Loty ||--o{ Zadania_Operacyjne : "generuje (NULL)"
    Zadania_Operacyjne ||--o{ Przydzial_Zadan_Personel : "N:M"
    Uzytkownicy ||--o{ Przydzial_Zadan_Personel : "N:M"
    Uzytkownicy ||--o{ Zmiany : "pracuje"
    Zasoby_Naziemne ||--o{ Rezerwacje_Zasobow : "jest rezerwowany"
    Zadania_Operacyjne ||--o{ Rezerwacje_Zasobow : "wymaga"
```

## 2. Izolacja schematów w Oracle Free 23c

| Schemat Oracle | Właściciel (Mikroserwis) | Tabele |
| :--- | :--- | :--- |
| `AF_IDENTITY` | `identity-service` | `Role`, `Uzytkownicy` |
| `AF_FLIGHT` | `flight-service` | `Linie_Lotnicze`, `Samoloty`, `Loty`, `Historia_Zdarzen_Lotu` |
| `AF_INFRASTRUCTURE` | `infrastructure-service` | `Lotniska`, `Pasy_Startowe`, `Stanowiska_Postojowe`, `Bramki` |
| `AF_ALLOCATION` | `allocation-service` | `Przydzialy_Infrastruktury` |
| `AF_TASK` | `task-service` | `Zadania_Operacyjne` |
| `AF_PERSONNEL` | `personnel-service` | `Zmiany`, `Przydzial_Zadan_Personel` |
| `AF_RESOURCE` | `resource-service` | `Zasoby_Naziemne`, `Rezerwacje_Zasobow` |
| `AF_REPORTING` | `reporting-audit-service` | `Zdarzenia_Audytowe` |

## 3. Doprecyzowania względem Raportu 1 (sekcja 17.3)
- Dodano jawne ograniczenia `CHECK`: `czas_do > czas_od`, `planowany_przylot > planowany_wylot`, `planowane_zakonczenie > planowane_rozpoczecie`, dozwolone wartości statusów/priorytetów, oraz wymóg wskazania co najmniej jednego zasobu w `Przydzialy_Infrastruktury`.
- Utworzono indeksy wydajnościowe (`idx_loty_status_czas`, `idx_alloc_czas`, `idx_rez_zasob_czas`, `idx_audit_czas_serwis` itp.) wspierające NFR-01 i NFR-02.
- Walidacja istnienia obcych identyfikatorów między schematami odbywa się **poprzez kontrakty REST** (`FlightClient`, `InfraClient`, `TaskClient`, `IdentityClient`).
- Pełne skrypty DDL znajdują się w katalogu [`db/oracle/`](../db/oracle/).
