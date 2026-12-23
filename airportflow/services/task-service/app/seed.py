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
                id_lotu=1,
                id_lotniska=1,
                typ_zadania="OBSLUGA_BAGAZU",
                priorytet=3,
                planowany_start=base - timedelta(minutes=15),
                planowany_koniec=base + timedelta(minutes=55),
                rzeczywisty_start=base - timedelta(minutes=10),
                status="W_TRAKCIE",
            ),
            ZadanieOperacyjne(
                id_lotu=1,
                id_lotniska=1,
                typ_zadania="PUSHBACK",
                priorytet=3,
                planowany_start=base + timedelta(minutes=50),
                planowany_koniec=base + timedelta(hours=1, minutes=20),
                status="PRZYPISANE",
            ),
            ZadanieOperacyjne(
                id_lotu=2,
                id_lotniska=1,
                typ_zadania="TANKOWANIE",
                priorytet=2,
                planowany_start=base + timedelta(minutes=55),
                planowany_koniec=base + timedelta(hours=1, minutes=40),
                status="NOWE",
            ),
            ZadanieOperacyjne(
                id_lotu=4,
                id_lotniska=1,
                typ_zadania="SERWIS_TECH",
                priorytet=4,
                planowany_start=base + timedelta(hours=1),
                planowany_koniec=base + timedelta(hours=2, minutes=15),
                status="W_TRAKCIE",
            ),
            ZadanieOperacyjne(
                id_lotu=5,
                id_lotniska=1,
                typ_zadania="SPRZATANIE",
                priorytet=1,
                planowany_start=base - timedelta(minutes=10),
                planowany_koniec=base + timedelta(minutes=30),
                rzeczywisty_start=base - timedelta(minutes=10),
                rzeczywisty_koniec=base + timedelta(minutes=25),
                status="ZAKONCZONE",
            ),
            ZadanieOperacyjne(
                id_lotu=None,
                id_lotniska=1,
                typ_zadania="INSPEKCJA_INFRA",
                priorytet=3,
                planowany_start=base + timedelta(hours=3),
                planowany_koniec=base + timedelta(hours=3, minutes=30),
                status="NOWE",
            ),
        ]
    )
    db.commit()
