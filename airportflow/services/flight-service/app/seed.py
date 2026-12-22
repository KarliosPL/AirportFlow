from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import HistoriaZdarzenLotu, LiniaLotnicza, Lot, Samolot


def seed_flights(db: Session) -> None:
    if db.query(LiniaLotnicza).count() > 0:
        return

    airlines = [
        LiniaLotnicza(kod_iata="LO", nazwa="PLL LOT", kraj="Polska"),
        LiniaLotnicza(kod_iata="LH", nazwa="Lufthansa", kraj="Niemcy"),
        LiniaLotnicza(kod_iata="FR", nazwa="Ryanair", kraj="Irlandia"),
        LiniaLotnicza(kod_iata="W6", nazwa="Wizz Air", kraj="Wegry"),
        LiniaLotnicza(kod_iata="BA", nazwa="British Airways", kraj="Wielka Brytania"),
    ]
    db.add_all(airlines)
    db.flush()

    al = {a.kod_iata: a.id_linii for a in airlines}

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

    ac = {a.nr_rejestracyjny: a.id_samolotu for a in aircraft}
    base = datetime.utcnow().replace(minute=0, second=0, microsecond=0)

    flights = [
        Lot(
            numer_lotu="LO381", id_linii=al["LO"], id_samolotu=ac["SP-LWA"],
            id_lotniska_wylotu=1, id_lotniska_przylotu=4, typ_operacji="ODLOT",
            planowany_wylot=base + timedelta(hours=1), planowany_przylot=base + timedelta(hours=3),
            status="BOARDING", minuty_opoznienia=0, liczba_pasazerow=168,
        ),
        Lot(
            numer_lotu="LH1348", id_linii=al["LH"], id_samolotu=ac["D-AINA"],
            id_lotniska_wylotu=4, id_lotniska_przylotu=1, typ_operacji="PRZYLOT",
            planowany_wylot=base - timedelta(hours=1), planowany_przylot=base + timedelta(minutes=50),
            status="W_LOCIE", minuty_opoznienia=12, kod_opoznienia="WX", liczba_pasazerow=156,
        ),
        Lot(
            numer_lotu="FR2402", id_linii=al["FR"], id_samolotu=ac["EI-EKA"],
            id_lotniska_wylotu=1, id_lotniska_przylotu=5, typ_operacji="ODLOT",
            planowany_wylot=base + timedelta(hours=2), planowany_przylot=base + timedelta(hours=4, minutes=40),
            status="ODPRAWA", minuty_opoznienia=0, liczba_pasazerow=174,
        ),
        Lot(
            numer_lotu="W61305", id_linii=al["W6"], id_samolotu=ac["HA-LZA"],
            id_lotniska_wylotu=1, id_lotniska_przylotu=3, typ_operacji="ODLOT",
            planowany_wylot=base + timedelta(hours=3), planowany_przylot=base + timedelta(hours=4),
            status="OPOZNIONY", minuty_opoznienia=35, kod_opoznienia="TECH", liczba_pasazerow=212,
        ),
        Lot(
            numer_lotu="BA846", id_linii=al["BA"], id_samolotu=ac["G-EUUX"],
            id_lotniska_wylotu=5, id_lotniska_przylotu=1, typ_operacji="PRZYLOT",
            planowany_wylot=base - timedelta(hours=3), planowany_przylot=base - timedelta(minutes=20),
            rzeczywisty_wylot=base - timedelta(hours=3), rzeczywisty_przylot=base - timedelta(minutes=15),
            status="WYLADOWAL", minuty_opoznienia=5, liczba_pasazerow=149,
        ),
        Lot(
            numer_lotu="LO3911", id_linii=al["LO"], id_samolotu=ac["SP-LDF"],
            id_lotniska_wylotu=1, id_lotniska_przylotu=2, typ_operacji="ODLOT",
            planowany_wylot=base + timedelta(hours=4), planowany_przylot=base + timedelta(hours=5),
            status="ZAPLANOWANY", minuty_opoznienia=0, liczba_pasazerow=74,
        ),
        Lot(
            numer_lotu="LO3", id_linii=al["LO"], id_samolotu=ac["SP-LSA"],
            id_lotniska_wylotu=1, id_lotniska_przylotu=5, typ_operacji="ODLOT",
            planowany_wylot=base + timedelta(hours=5), planowany_przylot=base + timedelta(hours=7, minutes=45),
            status="ZAPLANOWANY", minuty_opoznienia=0, liczba_pasazerow=268,
        ),
        Lot(
            numer_lotu="LH1350", id_linii=al["LH"], id_samolotu=ac["D-AINA"],
            id_lotniska_wylotu=4, id_lotniska_przylotu=1, typ_operacji="PRZYLOT",
            planowany_wylot=base - timedelta(hours=5), planowany_przylot=base - timedelta(hours=3),
            rzeczywisty_wylot=base - timedelta(hours=5), rzeczywisty_przylot=base - timedelta(hours=3),
            status="ZAKONCZONY", minuty_opoznienia=0, liczba_pasazerow=162,
        ),
        Lot(
            numer_lotu="W61310", id_linii=al["W6"], id_samolotu=ac["HA-LZA"],
            id_lotniska_wylotu=3, id_lotniska_przylotu=1, typ_operacji="PRZYLOT",
            planowany_wylot=base + timedelta(hours=6), planowany_przylot=base + timedelta(hours=7),
            status="ZAPLANOWANY", minuty_opoznienia=0, liczba_pasazerow=198,
        ),
        Lot(
            numer_lotu="FR2408", id_linii=al["FR"], id_samolotu=ac["EI-EKA"],
            id_lotniska_wylotu=2, id_lotniska_przylotu=1, typ_operacji="PRZYLOT",
            planowany_wylot=base + timedelta(hours=2, minutes=30), planowany_przylot=base + timedelta(hours=3, minutes=25),
            status="ZAPLANOWANY", minuty_opoznienia=18, kod_opoznienia="ATC", liczba_pasazerow=170,
        ),
    ]
    db.add_all(flights)
    db.flush()

    for f in flights:
        db.add(
            HistoriaZdarzenLotu(
                id_lotu=f.id_lotu,
                id_uzytkownika=3,
                typ_zdarzenia="UTWORZENIE_LOTU",
                wartosc_stara=None,
                wartosc_nowa=f.status,
                powod="Import harmonogramu demonstracyjnego",
            )
        )
    db.commit()
