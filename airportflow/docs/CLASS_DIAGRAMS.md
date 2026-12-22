# Diagramy klas — modele danych, warstwa serwisowa i ViewModele (Raport 2 — rozdział 8)

## 1. Diagram klas warstwy danych (SQLAlchemy ORM)

```mermaid
classDiagram
    class Role {
        +int id_roli
        +str nazwa
        +int poziom_uprawnien
        +str opis
    }
    class Uzytkownik {
        +int id_uzytkownika
        +int id_roli
        +int id_lotniska
        +str email
        +str haslo_hash
        +str imie
        +str nazwisko
        +bool aktywny
    }
    Role "1" --> "*" Uzytkownik

    class LiniaLotnicza {
        +int id_linii
        +str kod_iata
        +str nazwa
        +str kraj
    }
    class Samolot {
        +int id_samolotu
        +int id_linii
        +str nr_rejestracyjny
        +str model
        +str kategoria_icao
        +int liczba_miejsc
    }
    class Lot {
        +int id_lotu
        +str numer_lotu
        +datetime planowany_wylot
        +datetime planowany_przylot
        +str status
        +int minuty_opoznienia
        +int liczba_pasazerow
    }
    class HistoriaZdarzenLotu {
        +int id_zdarzenia
        +int id_lotu
        +str typ_zdarzenia
        +str wartosc_stara
        +str wartosc_nowa
        +str powod
    }
    LiniaLotnicza "1" --> "*" Samolot
    LiniaLotnicza "1" --> "*" Lot
    Samolot "1" --> "*" Lot
    Lot "1" --> "*" HistoriaZdarzenLotu

    class PrzydzialInfrastruktury {
        +int id_przydzialu
        +int id_lotu
        +int id_pasa
        +int id_stanowiska
        +int id_bramki
        +datetime czas_od
        +datetime czas_do
        +str status
    }
    class ZadanieOperacyjne {
        +int id_zadania
        +int id_lotu
        +str tytul
        +str typ
        +str priorytet
        +str status
    }
    class ZasobNaziemny {
        +int id_zasobu
        +str nazwa
        +str typ
        +str nr_inwentarzowy
        +str status
        +date data_przegladu
    }
    class RezerwacjaZasobu {
        +int id_rezerwacji
        +int id_zasobu
        +int id_zadania
        +datetime czas_od
        +datetime czas_do
        +str status
    }
    ZasobNaziemny "1" --> "*" RezerwacjaZasobu
```

## 2. Diagram klas warstwy logiki i komunikacji między serwisami

```mermaid
classDiagram
    class Settings {
        +str service_name
        +str db_mode
        +str jwt_secret
        +dict service_urls
        +resolve_db_url(service_key) str
    }
    class CircuitBreaker {
        +int failure_threshold
        +float recovery_timeout
        +str state
        +allow_request() bool
        +record_success()
        +record_failure()
    }
    class ResilientServiceClient {
        +float timeout
        +int retries
        +request(method, base_url, path) Response
        +breaker_status() dict
    }
    class AuditPublisher {
        +publish(event_type, entity_type, entity_id, summary) bool
    }
    class FlightClient {
        +get_flight(flight_id) dict
    }
    class InfraClient {
        +list_resource(kind) list
    }
    ResilientServiceClient *-- CircuitBreaker
    FlightClient --> ResilientServiceClient
    InfraClient --> ResilientServiceClient
    AuditPublisher --> Settings
```

## 3. Diagram klas ViewModeli / DTO (Pydantic v2 — kontrakty API)

```mermaid
classDiagram
    class TokenResponse {
        +str access_token
        +str token_type
        +int expires_in_minutes
        +UserOut user
        +list permissions
    }
    class UserOut {
        +int id_uzytkownika
        +str nazwa_roli
        +str email
        +str imie
        +str nazwisko
        +bool aktywny
    }
    class FlightOut {
        +int id_lotu
        +str numer_lotu
        +str linia_kod
        +str samolot_kategoria_icao
        +str status
        +int minuty_opoznienia
    }
    class DashboardSummary {
        +float czas_agregacji_ms
        +int loty_lacznie
        +float punktualnosc_otp_proc
        +list aktywnosc_linii
        +list prognoza_pasazerow
        +dict uslugi_status
    }
    class AirlineActivityItem {
        +str linia_kod
        +int liczba_lotow
        +float udzial_procent
        +float punktualnosc_otp_proc
        +float wspolczynnik_aktywnosci
    }
    class PassengerForecastSlot {
        +str godzina
        +int liczba_operacji
        +int prognozowani_pasazerowie
        +int rekomendowane_bramki
        +int rekomendowany_personel
        +str poziom_obciazenia
    }
    TokenResponse *-- UserOut
    DashboardSummary *-- AirlineActivityItem
    DashboardSummary *-- PassengerForecastSlot
```
