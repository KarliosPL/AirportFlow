from __future__ import annotations

from sqlalchemy.orm import Session

from .models import Bramka, Lotnisko, PasStartowy, StanowiskoPostojowe


def seed_infrastructure(db: Session) -> None:
    if db.query(Lotnisko).count() > 0:
        return

    airports = [
        Lotnisko(kod_iata="WAW", kod_icao="EPWA", nazwa="Lotnisko Chopina w Warszawie", miasto="Warszawa", kraj="Polska"),
        Lotnisko(kod_iata="KRK", kod_icao="EPKK", nazwa="Port Lotniczy Krakow-Balice", miasto="Krakow", kraj="Polska"),
        Lotnisko(kod_iata="GDN", kod_icao="EPGD", nazwa="Port Lotniczy Gdansk", miasto="Gdansk", kraj="Polska"),
        Lotnisko(kod_iata="FRA", kod_icao="EDDF", nazwa="Frankfurt Airport", miasto="Frankfurt", kraj="Niemcy", strefa_czasowa="Europe/Berlin"),
        Lotnisko(kod_iata="LHR", kod_icao="EGLL", nazwa="London Heathrow", miasto="Londyn", kraj="Wielka Brytania", strefa_czasowa="Europe/London"),
    ]
    db.add_all(airports)
    db.flush()

    waw_id = airports[0].id_lotniska

    runways = [
        PasStartowy(id_lotniska=waw_id, oznaczenie="11/29", dlugosc_m=2800, szerokosc_m=50, status="AKTYWNY"),
        PasStartowy(id_lotniska=waw_id, oznaczenie="15/33", dlugosc_m=3690, szerokosc_m=60, status="AKTYWNY"),
    ]
    db.add_all(runways)

    stands = [
        StanowiskoPostojowe(id_lotniska=waw_id, numer="S1", max_kategoria_icao="E", czy_rekaw=True, status="WOLNE"),
        StanowiskoPostojowe(id_lotniska=waw_id, numer="S2", max_kategoria_icao="C", czy_rekaw=True, status="ZAJETE"),
        StanowiskoPostojowe(id_lotniska=waw_id, numer="S3", max_kategoria_icao="C", czy_rekaw=True, status="WOLNE"),
        StanowiskoPostojowe(id_lotniska=waw_id, numer="S4", max_kategoria_icao="E", czy_rekaw=True, status="WOLNE"),
        StanowiskoPostojowe(id_lotniska=waw_id, numer="S5", max_kategoria_icao="C", czy_rekaw=False, status="WOLNE"),
        StanowiskoPostojowe(id_lotniska=waw_id, numer="S6", max_kategoria_icao="D", czy_rekaw=False, status="KONSERWACJA"),
    ]
    db.add_all(stands)
    db.flush()

    gates = [
        Bramka(id_lotniska=waw_id, id_stanowiska=stands[0].id_stanowiska, terminal="T1", numer="A1", status="AKTYWNA"),
        Bramka(id_lotniska=waw_id, id_stanowiska=stands[1].id_stanowiska, terminal="T1", numer="A2", status="BOARDING"),
        Bramka(id_lotniska=waw_id, id_stanowiska=stands[2].id_stanowiska, terminal="T1", numer="A3", status="AKTYWNA"),
        Bramka(id_lotniska=waw_id, id_stanowiska=stands[3].id_stanowiska, terminal="T1", numer="A4", status="AKTYWNA"),
        Bramka(id_lotniska=waw_id, id_stanowiska=None, terminal="T1", numer="B1", status="AKTYWNA"),
        Bramka(id_lotniska=waw_id, id_stanowiska=None, terminal="T1", numer="B2", status="KONSERWACJA"),
    ]
    db.add_all(gates)
    db.commit()
