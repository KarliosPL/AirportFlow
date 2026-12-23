# Diagramy klas — modele danych, warstwa serwisowa i ViewModele (Raport 2 — rozdział 8)

## 1. Diagram klas warstwy danych (SQLAlchemy ORM — ścisłe 16 tabel ERD)

```mermaid
classDiagram
    class Role {
        +int id_roli
        +str nazwa_roli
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
        +str stanowisko
        +bool aktywny
    }
    Role "1" --> "*" Uzytkownik

    class Lotnisko {
        +int id_lotniska
        +str kod_iata
        +str kod_icao
        +str nazwa
        +str miasto
        +str kraj
        +str strefa_czasowa
        +str status
    }
    class PasStartowy {
        +int id_pasa
        +int id_lotniska
        +str oznaczenie
        +int dlugosc_m
        +str status
    }
    class StanowiskoPostojowe {
        +int id_stanowiska
        +int id_lotniska
        +str numer_stanowiska
        +str max_kategoria_icao
        +bool czy_rekaw
        +str status
    }
    class Bramka {
        +int id_bramki
        +int id_lotniska
        +int id_stanowiska
        +str terminal
        +str numer_bramki
        +str status
    }
    Lotnisko "1" --> "*" PasStartowy
    Lotnisko "1" --> "*" StanowiskoPostojowe
    Lotnisko "1" --> "*" Bramka
    StanowiskoPostojowe "0..1" --> "*" Bramka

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
        +str status
    }
    class Lot {
        +int id_lotu
        +str numer_lotu
        +int id_linii
        +int id_samolotu
        +int id_lotniska_wylotu
        +int id_lotniska_przylotu
        +datetime planowany_wylot
        +datetime rzeczywisty_wylot
        +datetime planowany_przylot
        +datetime rzeczywisty_przylot
        +str status
        +str kod_opoznienia
    }
    class HistoriaZdarzenLotu {
        +int id_zdarzenia
        +int id_lotu
        +int id_uzytkownika
        +str typ_zdarzenia
        +str stara_wartosc
        +str nowa_wartosc
        +str powod
        +datetime czas_zdarzenia
    }
    LiniaLotnicza "1" --> "*" Samolot
    LiniaLotnicza "1" --> "*" Lot
    Samolot "1" --> "*" Lot
    Lot "1" --> "*" HistoriaZdarzenLotu

    class PrzydzialInfrastruktury {
        +int id_przydzialu
        +int id_lotu
        +str typ_operacji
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
        +int id_lotniska
        +str typ_zadania
        +int priorytet
        +datetime planowany_start
        +datetime planowany_koniec
        +datetime rzeczywisty_start
        +datetime rzeczywisty_koniec
        +str status
    }
    class Zmiana {
        +int id_zmiany
        +int id_lotniska
        +int id_uzytkownika
        +datetime czas_rozpoczecia
        +datetime czas_zakonczenia
        +str status
    }
    class PrzydzialZadanPersonel {
        +int id_zadania
        +int id_uzytkownika
        +str rola_w_zadaniu
        +datetime czas_przydzialu
    }
    class ZasobNaziemny {
        +int id_zasobu
        +int id_lotniska
        +str typ_zasobu
        +str nr_inwentarzowy
        +str status
        +date ostatni_przeglad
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
        +int main_airport_id
        +str audit_log_path
        +bool strict_cross_service_validation
        +dict SCHEMA_MAP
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
        +aclose()
        +breaker_status() dict
    }
    class AuditPublisher {
        +publish(event_type, entity_type, entity_id, summary) bool
    }
    class AuditLogStore {
        +str log_path
        +append(event) dict
        +list_events(source_service, severity, event_type, limit) list
        +count() int
        +count_warnings_and_errors() int
    }
    ResilientServiceClient *-- CircuitBreaker
    AuditPublisher --> Settings
    AuditLogStore --> Settings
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
        +int id_roli
        +str nazwa_roli
        +int id_lotniska
        +str email
        +str imie
        +str nazwisko
        +str stanowisko
        +bool aktywny
    }
    class FlightOut {
        +int id_lotu
        +str numer_lotu
        +str kierunek_operacji
        +str linia_kod
        +str samolot_kategoria_icao
        +str status
        +str kod_opoznienia
        +int minuty_opoznienia
    }
    class TaskOut {
        +int id_zadania
        +int id_lotu
        +int id_lotniska
        +str typ_zadania
        +int priorytet
        +str priorytet_etykieta
        +str status
    }
    class DashboardSummary {
        +float czas_agregacji_ms
        +int loty_lacznie
        +int loty_aktywne
        +int loty_opoznione
        +float punktualnosc_otp_proc
        +dict zadania_wg_priorytetu
        +int pasy_aktywne
        +int zmiany_aktywne
        +int przypisania_lacznie
        +list statystyki_linii
        +dict uslugi_status
    }
    class AirlineStatsItem {
        +str linia_kod
        +str linia_nazwa
        +int liczba_lotow
        +float udzial_procent
        +float srednie_opoznienie_min
        +float punktualnosc_otp_proc
    }
    TokenResponse *-- UserOut
    DashboardSummary *-- AirlineStatsItem
```
