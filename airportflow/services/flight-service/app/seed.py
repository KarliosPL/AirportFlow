from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import HistoriaZdarzenLotu, LiniaLotnicza, Lot, Samolot


def seed_flights(db: Session) -> None:
    if db.query(LiniaLotnicza).count() == 0:
        airlines = [
            LiniaLotnicza(kod_iata="LO", nazwa="PLL LOT", kraj="Polska"),
            LiniaLotnicza(kod_iata="LH", nazwa="Lufthansa", kraj="Niemcy"),
            LiniaLotnicza(kod_iata="FR", nazwa="Ryanair", kraj="Irlandia"),
            LiniaLotnicza(kod_iata="W6", nazwa="Wizz Air", kraj="Wegry"),
            LiniaLotnicza(kod_iata="BA", nazwa="British Airways", kraj="Wielka Brytania"),
        ]
        db.add_all(airlines)
        db.flush()

    al = {a.kod_iata: a.id_linii for a in db.query(LiniaLotnicza).all()}

    if db.query(Samolot).count() == 0 and {"LO", "LH", "FR", "W6", "BA"}.issubset(al.keys()):
        aircraft = [
            Samolot(id_linii=al["LO"], nr_rejestracyjny="SP-LWA", model="Boeing 737-800", kategoria_icao="C", liczba_miejsc=186),
            Samolot(id_linii=al["LO"], nr_rejestracyjny="SP-LSA", model="Boeing 787-9", kategoria_icao="E", liczba_miejsc=294),
            Samolot(id_linii=al["LO"], nr_rejestracyjny="SP-LDF", model="Embraer 175", kategoria_icao="C", liczba_miejsc=82),
            Samolot(id_linii=al["LH"], nr_rejestracyjny="D-AINA", model="Airbus A320neo", kategoria_icao="C", liczba_miejsc=180),
            Samolot(id_linii=al["FR"], nr_rejestracyjny="EI-EKA", model="Boeing 737-800", kategoria_icao="C", liczba_miejsc=189),
            Samolot(id_linii=al["W6"], nr_rejestracyjny="HA-LZA", model="Airbus A321neo", kategoria_icao="C", liczba_miejsc=239),
            Samolot(id_linii=al["BA"], nr_rejestracyjny="G-EUUX", model="Airbus A320", kategoria_icao="C", liczba_miejsc=168),
        ]
        db.add_all(aircraft)
        db.flush()

    ac = {a.nr_rejestracyjny: a.id_samolotu for a in db.query(Samolot).all()}
    base = datetime.utcnow().replace(minute=0, second=0, microsecond=0)

    if db.query(Lot).count() == 0 and ac:
        flights = [
            Lot(
                numer_lotu="LO381", id_linii=al["LO"], id_samolotu=ac["SP-LWA"],
                id_lotniska_wylotu=1, id_lotniska_przylotu=4,
                planowany_wylot=base + timedelta(hours=1), planowany_przylot=base + timedelta(hours=3),
                status="BOARDING",
            ),
            Lot(
                numer_lotu="LH1348", id_linii=al["LH"], id_samolotu=ac["D-AINA"],
                id_lotniska_wylotu=4, id_lotniska_przylotu=1,
                planowany_wylot=base - timedelta(hours=1),
                rzeczywisty_wylot=base - timedelta(minutes=48),
                planowany_przylot=base + timedelta(minutes=50),
                status="W_LOCIE", kod_opoznienia="WX",
            ),
            Lot(
                numer_lotu="FR2402", id_linii=al["FR"], id_samolotu=ac["EI-EKA"],
                id_lotniska_wylotu=1, id_lotniska_przylotu=5,
                planowany_wylot=base + timedelta(hours=2), planowany_przylot=base + timedelta(hours=4, minutes=40),
                status="ODPRAWA",
            ),
            Lot(
                numer_lotu="W61305", id_linii=al["W6"], id_samolotu=ac["HA-LZA"],
                id_lotniska_wylotu=1, id_lotniska_przylotu=3,
                planowany_wylot=base + timedelta(hours=3),
                rzeczywisty_wylot=base + timedelta(hours=3, minutes=35),
                planowany_przylot=base + timedelta(hours=4),
                status="OPOZNIONY", kod_opoznienia="TECH",
            ),
            Lot(
                numer_lotu="BA846", id_linii=al["BA"], id_samolotu=ac["G-EUUX"],
                id_lotniska_wylotu=5, id_lotniska_przylotu=1,
                planowany_wylot=base - timedelta(hours=3),
                rzeczywisty_wylot=base - timedelta(hours=3),
                planowany_przylot=base - timedelta(minutes=20),
                rzeczywisty_przylot=base - timedelta(minutes=15),
                status="WYLADOWAL",
            ),
            Lot(
                numer_lotu="LO3911", id_linii=al["LO"], id_samolotu=ac["SP-LDF"],
                id_lotniska_wylotu=1, id_lotniska_przylotu=2,
                planowany_wylot=base + timedelta(hours=4), planowany_przylot=base + timedelta(hours=5),
                status="ZAPLANOWANY",
            ),
            Lot(
                numer_lotu="LO3", id_linii=al["LO"], id_samolotu=ac["SP-LSA"],
                id_lotniska_wylotu=1, id_lotniska_przylotu=5,
                planowany_wylot=base + timedelta(hours=5), planowany_przylot=base + timedelta(hours=7, minutes=45),
                status="ZAPLANOWANY",
            ),
            Lot(
                numer_lotu="LH1350", id_linii=al["LH"], id_samolotu=ac["D-AINA"],
                id_lotniska_wylotu=4, id_lotniska_przylotu=1,
                planowany_wylot=base - timedelta(hours=5),
                rzeczywisty_wylot=base - timedelta(hours=5),
                planowany_przylot=base - timedelta(hours=3),
                rzeczywisty_przylot=base - timedelta(hours=3),
                status="ZAKONCZONY",
            ),
            Lot(
                numer_lotu="W61310", id_linii=al["W6"], id_samolotu=ac["HA-LZA"],
                id_lotniska_wylotu=3, id_lotniska_przylotu=1,
                planowany_wylot=base + timedelta(hours=6), planowany_przylot=base + timedelta(hours=7),
                status="ZAPLANOWANY",
            ),
            Lot(
                numer_lotu="FR2408", id_linii=al["FR"], id_samolotu=ac["EI-EKA"],
                id_lotniska_wylotu=2, id_lotniska_przylotu=1,
                planowany_wylot=base + timedelta(hours=2, minutes=30),
                rzeczywisty_wylot=base + timedelta(hours=2, minutes=48),
                planowany_przylot=base + timedelta(hours=3, minutes=25),
                status="ZAPLANOWANY", kod_opoznienia="ATC",
            ),
        ]
        db.add_all(flights)
        db.flush()

    if db.query(HistoriaZdarzenLotu).count() == 0:
        for f in db.query(Lot).all():
            db.add(
                HistoriaZdarzenLotu(
                    id_lotu=f.id_lotu,
                    id_uzytkownika=3,
                    typ_zdarzenia="UTWORZENIE_LOTU",
                    stara_wartosc=None,
                    nowa_wartosc=f.status,
                    powod="Import harmonogramu demonstracyjnego",
                    czas_zdarzenia=datetime.utcnow(),
                )
            )
    db.commit()
