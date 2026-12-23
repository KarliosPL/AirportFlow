# Dokumentacja Użytkownika — AirportFlow v1.0 (Raport 2 — rozdział 14)

Instrukcja przeznaczona do szybkiego wdrożenia i codziennej obsługi systemu przez personel lotniska.

## 1. Logowanie i role

1. Otwórz panel w przeglądarce: `http://localhost:8080` (przy otwarciu z innego komputera w sieci lokalnej klient `api.js` automatycznie skieruje zapytania na `http://<hostname>:8000`).
2. Wpisz adres e-mail i hasło (w trybie demonstracyjnym możesz kliknąć jeden z przycisków szybkiego logowania pod formularzem).
3. Interfejs automatycznie dopasowuje dostępne moduły do roli użytkownika:
   - **ADMIN** — pełny dostęp, w tym zarządzanie kontami, rolami oraz pełnym audytem JSONL.
   - **MANAGER** — nadzór nad operacjami, dashboard KPI MVP, loty, infrastruktura (w tym dodawanie lotnisk), przydziały, zadania, personel, GSE, audyt.
   - **OPERATOR** — bieżące zarządzanie lotami, liniami/samolotami, statusami pasów/stanowisk/bramek oraz przydziałami infrastruktury.
   - **PLANNER** — planowanie zmian roboczych, przypisywanie pracowników do zadań, zarządzanie i rezerwacja sprzętu GSE.
   - **WORKER** — podgląd **wyłącznie własnych przypisanych zadań** (`FR-13`) i zmian oraz aktualizacja statusu wykonania zadań.
4. Kliknij **Profil** w lewym panelu, aby zmienić imię, nazwisko, stanowisko lub własne hasło.

## 2. Dashboard operacyjny (MVP)

- Kafelki KPI prezentują na żywo dane zagregowane ze wszystkich mikroserwisów: loty łącznie/aktywne/opóźnione, punktualność **OTP (%)**, zadania operacyjne, aktywne przydziały, dostępne pasy/bramki/stanowiska, zmiany aktywne, przypisania, dostępny sprzęt GSE, liczbę zdarzeń audytowych JSONL, ostrzeżenia/błędy oraz czas agregacji (ms).
- Wykresy prezentują rozkład **lotów według statusu** oraz **zadań według priorytetu** (`1=NISKI`, `2=SREDNI`, `3=WYSOKI`, `4=KRYTYCZNY`).
- Tabela **Statystyki linii lotniczych** porównuje przewoźników według liczby lotów, udziału procentowego, średniego opóźnienia i punktualności OTP.
- Sekcja **Status klastra mikroserwisów** pozwala natychmiast wykryć niedostępność dowolnego kontenera (`OK` / `OFF`).

## 3. Obsługa lotów, linii i floty (`FR-05..FR-07`)

1. Przejdź do zakładki **Loty i Flota**.
2. Wyszukiwarka filtruje listę po numerze lotu, linii lotniczej, trasie lub rejestracji samolotu.
3. Aby dodać lot, kliknij **+ Nowy lot**, wybierz linię, samolot, lotnisko wylotu i przylotu oraz planowane czasy. Kierunek operacji (`ODLOT`/`PRZYLOT`/`TRANZYT`) i opóźnienie są wyliczane automatycznie.
4. Kliknij **Edytuj**, aby poprawić dane lotu (`PATCH /api/v1/flights/{id}`), lub **Status**, aby zmienić status, podać rzeczywisty wylot/przylot, kod opóźnienia (`WX`, `TECH`, `ATC`) i powód. Zmiana trafia do **Historii zdarzeń lotu** (`czas_zdarzenia`, `stara_wartosc`, `nowa_wartosc`, `powod`).
5. W dolnych panelach możesz przeglądać i dodawać **Linie lotnicze** (`+ Nowa linia`) oraz **Samoloty** (`+ Nowy samolot`).
6. Kliknij **Eksport CSV**, aby pobrać zestawienie operacyjne lotów.

## 4. Infrastruktura lotniska (`FR-08`)

- Zakładka **Infrastruktura** prezentuje tabele: **Lotniska**, **Pasy startowe** (oznaczenie, długość), **Stanowiska postojowe** (`numer_stanowiska`, max kat. ICAO, rękaw) oraz **Bramki** (`terminal`, `numer_bramki`).
- Role `ADMIN` i `MANAGER` mogą dodawać nowe lotniska (**+ Nowe lotnisko**).
- Role `ADMIN`, `MANAGER` i `OPERATOR` mogą zmieniać status pasów, stanowisk i bramek przyciskiem **Status**.

## 5. Przydziały infrastruktury (`FR-09, FR-10`)

1. Przejdź do zakładki **Przydziały (konflikty)**.
2. Wybierz lot, typ operacji, pas startowy, stanowisko (`numer_stanowiska`) i/lub bramkę (`numer_bramki`) oraz okno czasowe `Od–Do`.
3. System waliduje istnienie lotu, status aktywności zasobów, zgodność kategorii ICAO oraz brak kolizji czasowych (`409 Conflict`).
4. Istniejący przydział można zmodyfikować, zakończyć lub anulować przyciskiem **Edytuj / Status**.

## 6. Zadania operacyjne i praca pracownika (`FR-11, FR-13, FR-14`)

- Role `ADMIN`, `MANAGER`, `PLANNER`, `OPERATOR` mogą tworzyć zadania (typ zadania, priorytet `1..4`, lotnisko, opcjonalnie lot, planowany start/koniec) oraz edytować je przyciskiem **Edytuj**.
- Pracownik (`WORKER`) widzi wyłącznie zadania przypisane do swojego konta (`FR-13`) i aktualizuje je przyciskami **Start** (`W_TRAKCIE`) / **Zakończ** (`ZAKONCZONE`).

## 7. Personel i zmiany (`FR-12`)

- Przegląd zmian roboczych (`czas_rozpoczecia` → `czas_zakonczenia`) oraz przypisań N:M do zadań.
- Role `ADMIN`, `MANAGER`, `PLANNER` mogą dodawać zmiany (**+ Nowa zmiana**), przypisywać pracowników (**+ Przypisz pracownika do zadania**) oraz usuwać przypisania przyciskiem **Usuń**.

## 8. Zasoby naziemne GSE i rezerwacje (`FR-15..FR-17`)

- Przegląd floty sprzętu (`nr_inwentarzowy`, `typ_zasobu`, `ostatni_przeglad`, `status`) oraz rezerwacji.
- Role `ADMIN`, `MANAGER`, `PLANNER` mogą dodawać nowy sprzęt (**+ Nowy zasób GSE**), zmieniać jego status i datę przeglądu (**Zmień status**) oraz tworzyć rezerwacje z kontrolą kolizji `409 Conflict`.

## 9. Audyt, logi i administracja (`FR-02, FR-03, FR-19, FR-21`)

- **Audyt i logi** (`ADMIN`, `MANAGER`): filtruj zdarzenia z dziennika JSONL po `source_service`, `severity` (`INFO`/`WARNING`/`ERROR`) oraz opcjonalnie dołącz **Historię zdarzeń lotu** (`include_flight_history`). Dane wrażliwe są automatycznie maskowane (`R-12`).
- **Konta i role** (`ADMIN`): zarządzanie kontami (**+ Nowe konto**, **Edytuj / Rola**, **Aktywuj / Dezaktywuj**) oraz podgląd macierzy ról RBAC (`nazwa_roli`).

## 10. Rozwiązywanie problemów

| Objaw | Przyczyna | Rozwiązanie |
| :--- | :--- | :--- |
| `401 Sesja wygasla` | Wygasł token JWT | Zaloguj się ponownie |
| `403 Brak uprawnien` | Rola konta nie pozwala na akcję lub cudze zadanie (`FR-13`) | Skontaktuj się z administratorem lub użyj właściwej roli |
| `409 Konflikt czasowy` | Nakładanie przedziału czasu lub zasób w serwisie | Zmień okno czasowe lub wybierz wolny zasób |
| `502 / 503 Usluga niedostepna` | Kontener mikroserwisu nie działa / otwarty Circuit Breaker | Sprawdź `/api/v1/health/cluster` oraz `python scripts/collect_logs.py` |
