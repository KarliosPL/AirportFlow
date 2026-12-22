# Dokumentacja Użytkownika — AirportFlow v1.0 (Raport 2 — rozdział 14)

Instrukcja przeznaczona do szybkiego wdrożenia i codziennej obsługi systemu przez personel lotniska.

## 1. Logowanie i role

1. Otwórz panel w przeglądarce: `http://localhost:8080`.
2. Wpisz adres e-mail i hasło (w trybie demonstracyjnym możesz kliknąć jeden z przycisków szybkiego logowania pod formularzem).
3. Interfejs automatycznie dopasowuje dostępne moduły do roli użytkownika:
   - **ADMIN** — pełny dostęp, w tym zarządzanie kontami, rolami oraz pełnym audytem.
   - **MANAGER** — nadzór nad operacjami, dashboard KPI, loty, przydziały, zadania, personel, GSE, audyt.
   - **OPERATOR** — bieżące zarządzanie lotami, statusami, historią oraz przydziałami infrastruktury.
   - **PLANNER** — planowanie zmian roboczych, przypisywanie pracowników do zadań, zarządzanie i rezerwacja sprzętu GSE.
   - **WORKER** — podgląd przypisanych zadań i zmian oraz aktualizacja statusu wykonania zadań.
4. Kliknij **Profil** w lewym panelu, aby zmienić dane kontaktowe lub własne hasło.

## 2. Dashboard operacyjny i analityka

- Kafelki KPI prezentują na żywo dane zagregowane ze wszystkich mikroserwisów (nie są to dane statyczne!): liczbę lotów, wskaźnik punktualności **OTP (%)**, liczbę zadań, wolne bramki i stanowiska, dostępny sprzęt GSE oraz czas agregacji zapytań (ms).
- Sekcja **Współczynniki aktywności linii lotniczych** porównuje przewoźników według liczby operacji, udziału pasażerów i średniego opóźnienia.
- Sekcja **Planowanie zasobów na podstawie prognozy** wskazuje szacowany napływ pasażerów w oknach godzinowych oraz rekomendowaną liczbę bramek i pracowników.
- Sekcja **Status klastra mikroserwisów** pozwala natychmiast wykryć niedostępność dowolnego kontenera (`OK` / `OFF`).

## 3. Obsługa lotów i floty

1. Przejdź do zakładki **Loty i Flota**.
2. Użyj pola wyszukiwania, aby filtrować po numerze lotu, linii lotniczej lub rejestracji samolotu.
3. Aby dodać lot, kliknij **+ Nowy lot**, wybierz linię, samolot, typ operacji (`ODLOT`/`PRZYLOT`) i czasy (system automatycznie sprawdzi poprawność przedziału czasu i pojemność samolotu).
4. Aby zmienić status lotu, kliknij **Status**, wprowadź opóźnienie (min), opcjonalny kod IATA (np. `WX`, `TECH`, `ATC`) i powód. Zmiana natychmiast zapisuje się w **Historii zdarzeń lotu** oraz w centralnym audycie.
5. Kliknij **Eksport CSV**, aby pobrać zestawienie lotów do arkusza kalkulacyjnego.

## 4. Przydziały infrastruktury (wykrywanie konfliktów)

1. Przejdź do zakładki **Przydziały (konflikty)**.
2. Wybierz lot, typ operacji, pas startowy, stanowisko postojowe i/lub bramkę oraz okno czasowe `Od–Do`.
3. System automatycznie zweryfikuje:
   - czy lot istnieje w `flight-service`,
   - czy wskazane zasoby są aktywne (nie w trybie `KONSERWACJA`),
   - czy kategoria ICAO samolotu mieści się w limicie stanowiska (np. Boeing 787 kat. `E` nie może trafić na stanowisko kat. `C`),
   - czy nowy przydział nie nakłada się czasowo z innym przydziałem.
4. W razie kolizji wyświetlone zostanie ostrzeżenie `409 Conflict` z numerem kolidującego przydziału i zdarzenie trafi do audytu.

## 5. Zadania operacyjne i praca pracownika (WORKER)

- Kierownik/Planista/Operator tworzy zadanie w zakładce **Zadania operacyjne** (opcjonalnie wiążąc je z konkretnym ID lotu).
- Pracownik loguje się na swoje konto i klika **Start** (`W_TRAKCIE`) lub **Zakończ** (`ZAKONCZONE`). System automatycznie rejestruje rzeczywisty czas rozpoczęcia i zakończenia zadania.

## 6. Zasoby naziemne (GSE) i rezerwacje

1. W zakładce **Zasoby naziemne (GSE)** sprawdzisz stan floty oraz daty przeglądów technicznych.
2. Aby zarezerwować sprzęt, wskaż zasób, ID zadania i przedział czasu. Rezerwacja sprzętu w stanie `SERWIS` / `AWARIA` lub w zajętym oknie zostanie zablokowana komunikatem `409 Conflict`.

## 7. Audyt, logi i administracja

- **Audyt i logi** (role `ADMIN`, `MANAGER`): chronologiczny dziennik zdarzeń ze wszystkich mikroserwisów. Adresy e-mail, hasła i tokeny są automatycznie maskowane (ochrona danych wrażliwych — R-12).
- **Konta i role** (rola `ADMIN`): podgląd wszystkich kont oraz macierzy ról RBAC. Tworzenie i modyfikacja kont odbywa się również przez REST API (`POST /api/v1/users`, `PATCH /api/v1/users/{id}`).

## 8. Rozwiązywanie problemów

| Objawa | Przyczyna | Rozwiązanie |
| :--- | :--- | :--- |
| `401 Sesja wygasla` | Wygasł token JWT | Zaloguj się ponownie |
| `403 Brak uprawnien` | Rola konta nie pozwala na akcję | Skontaktuj się z administratorem lub użyj właściwej roli |
| `409 Konflikt czasowy` | Nakładanie przedziału czasu lub zasób w serwisie | Zmień okno czasowe lub wybierz wolny zasób |
| `502 / 503 Usluga niedostepna` | Kontener mikroserwisu nie działa / otwarty Circuit Breaker | Sprawdź `/api/v1/health/cluster` oraz logi kontenera (`docker compose logs <serwis>`) |
