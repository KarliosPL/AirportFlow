from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import ZadanieOperacyjne


def seed_tasks(db: Session) -> None:
    if db.query(ZadanieOperacyjne).count() > 0:
        return
    base = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    db.add_all(
        [
            ZadanieOperacyjne(
                id_lotu=1, id_lotniska=1, tytul="Obsluga bagazu i boarding LO381",
                opis="Zaladunek bagazu rejestrowanego i weryfikacja bramki A2",
                typ="OBSLUGA_BAGAZU", priorytet="WYSOKI",
                planowane_rozpoczecie=base - timedelta(minutes=15),
                planowane_zakonczenie=base + timedelta(minutes=55),
                rzeczywiste_rozpoczecie=base - timedelta(minutes=10),
                status="W_TRAKCIE", utworzyl_id=2,
            ),
            ZadanieOperacyjne(
                id_lotu=1, id_lotniska=1, tytul="Wypychanie pushback LO381",
                opis="Holowanie ze stanowiska S2 na droge kolowania",
                typ="PUSHBACK", priorytet="WYSOKI",
                planowane_rozpoczecie=base + timedelta(minutes=50),
                planowane_zakonczenie=base + timedelta(hours=1, minutes=20),
                status="PRZYPISANE", utworzyl_id=2,
            ),
            ZadanieOperacyjne(
                id_lotu=2, id_lotniska=1, tytul="Tankowanie LH1348 po przylocie",
                opis="Cysterna Jet A-1 na stanowisku S1",
                typ="TANKOWANIE", priorytet="SREDNI",
                planowane_rozpoczecie=base + timedelta(minutes=55),
                planowane_zakonczenie=base + timedelta(hours=1, minutes=40),
                status="NOWE", utworzyl_id=2,
            ),
            ZadanieOperacyjne(
                id_lotu=4, id_lotniska=1, tytul="Inspekcja techniczna W61305",
                opis="Kontrola ukladu hydraulicznego przed odlotem",
                typ="SERWIS_TECH", priorytet="KRYTYCZNY",
                planowane_rozpoczecie=base + timedelta(hours=1),
                planowane_zakonczenie=base + timedelta(hours=2, minutes=15),
                status="W_TRAKCIE", utworzyl_id=2,
            ),
            ZadanieOperacyjne(
                id_lotu=5, id_lotniska=1, tytul="Sprzatanie kabiny BA846",
                opis="Standardowy turnaround po przylocie z LHR",
                typ="SPRZATANIE", priorytet="NISKI",
                planowane_rozpoczecie=base - timedelta(minutes=10),
                planowane_zakonczenie=base + timedelta(minutes=30),
                rzeczywiste_rozpoczecie=base - timedelta(minutes=10),
                rzeczywiste_zakonczenie=base + timedelta(minutes=25),
                status="ZAKONCZONE", utworzyl_id=2,
            ),
            ZadanieOperacyjne(
                id_lotu=None, id_lotniska=1, tytul="Kontrola FOD pasa startowego 15/33",
                opis="Rutynowy objazd i inspekcja nawierzchni pasa",
                typ="INSPEKCJA_INFRA", priorytet="WYSOKI",
                planowane_rozpoczecie=base + timedelta(hours=3),
                planowane_zakonczenie=base + timedelta(hours=3, minutes=30),
                status="NOWE", utworzyl_id=2,
            ),
        ]
    )
    db.commit()
