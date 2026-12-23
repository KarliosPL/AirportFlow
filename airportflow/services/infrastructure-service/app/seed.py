from __future__ import annotations

from sqlalchemy.orm import Session

from .models import Bramka, Lotnisko, PasStartowy, StanowiskoPostojowe


def seed_infrastructure(db: Session) -> None:
    if db.query(Lotnisko).count() == 0:
        airports = [
            Lotnisko(kod_iata="WAW", kod_icao="EPWA", nazwa="Lotnisko Chopina w Warszawie", miasto="Warszawa", kraj="Polska"),
            Lotnisko(kod_iata="KRK", kod_icao="EPKK", nazwa="Port Lotniczy Krakow-Balice", miasto="Krakow", kraj="Polska"),
            Lotnisko(kod_iata="GDN", kod_icao="EPGD", nazwa="Port Lotniczy Gdansk", miasto="Gdansk", kraj="Polska"),
            Lotnisko(kod_iata="FRA", kod_icao="EDDF", nazwa="Frankfurt Airport", miasto="Frankfurt", kraj="Niemcy", strefa_czasowa="Europe/Berlin"),
            Lotnisko(kod_iata="LHR", kod_icao="EGLL", nazwa="London Heathrow", miasto="Londyn", kraj="Wielka Brytania", strefa_czasowa="Europe/London"),
        ]
        db.add_all(airports)
        db.flush()

    waw = db.query(Lotnisko).filter(Lotnisko.kod_iata == "WAW").first()
    if waw is None:
        waw = db.query(Lotnisko).order_by(Lotnisko.id_lotniska.asc()).first()
    if waw is None:
        db.commit()
        return
    waw_id = waw.id_lotniska

    if db.query(PasStartowy).count() == 0:
        runways = [
            PasStartowy(id_lotniska=waw_id, oznaczenie="11/29", dlugosc_m=2800, status="AKTYWNY"),
            PasStartowy(id_lotniska=waw_id, oznaczenie="15/33", dlugosc_m=3690, status="AKTYWNY"),
        ]
        db.add_all(runways)
        db.flush()

    if db.query(StanowiskoPostojowe).count() == 0:
        stands = [
            StanowiskoPostojowe(id_lotniska=waw_id, numer_stanowiska="S1", max_kategoria_icao="E", czy_rekaw=True, status="WOLNE"),
            StanowiskoPostojowe(id_lotniska=waw_id, numer_stanowiska="S2", max_kategoria_icao="C", czy_rekaw=True, status="ZAJETE"),
            StanowiskoPostojowe(id_lotniska=waw_id, numer_stanowiska="S3", max_kategoria_icao="C", czy_rekaw=True, status="WOLNE"),
            StanowiskoPostojowe(id_lotniska=waw_id, numer_stanowiska="S4", max_kategoria_icao="E", czy_rekaw=True, status="WOLNE"),
            StanowiskoPostojowe(id_lotniska=waw_id, numer_stanowiska="S5", max_kategoria_icao="C", czy_rekaw=False, status="WOLNE"),
            StanowiskoPostojowe(id_lotniska=waw_id, numer_stanowiska="S6", max_kategoria_icao="D", czy_rekaw=False, status="KONSERWACJA"),
        ]
        db.add_all(stands)
        db.flush()

    if db.query(Bramka).count() == 0:
        stand_by_num = {
            s.numer_stanowiska: s.id_stanowiska
            for s in db.query(StanowiskoPostojowe).filter(StanowiskoPostojowe.id_lotniska == waw_id).all()
        }
        gates = [
            Bramka(id_lotniska=waw_id, id_stanowiska=stand_by_num.get("S1"), terminal="T1", numer_bramki="A1", status="AKTYWNA"),
            Bramka(id_lotniska=waw_id, id_stanowiska=stand_by_num.get("S2"), terminal="T1", numer_bramki="A2", status="BOARDING"),
            Bramka(id_lotniska=waw_id, id_stanowiska=stand_by_num.get("S3"), terminal="T1", numer_bramki="A3", status="AKTYWNA"),
            Bramka(id_lotniska=waw_id, id_stanowiska=stand_by_num.get("S4"), terminal="T1", numer_bramki="A4", status="AKTYWNA"),
            Bramka(id_lotniska=waw_id, id_stanowiska=None, terminal="T1", numer_bramki="B1", status="AKTYWNA"),
            Bramka(id_lotniska=waw_id, id_stanowiska=None, terminal="T1", numer_bramki="B2", status="KONSERWACJA"),
        ]
        db.add_all(gates)

    db.commit()
