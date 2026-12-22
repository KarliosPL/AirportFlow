from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import PrzydzialZadanPersonel, Zmiana


def seed_personnel(db: Session) -> None:
    if db.query(Zmiana).count() > 0:
        return
    base = datetime.utcnow().replace(hour=6, minute=0, second=0, microsecond=0)
    db.add_all(
        [
            Zmiana(id_lotniska=1, id_uzytkownika=3, nazwa_zmiany="Zmiana dzienna A", rozpoczecie=base, zakonczenie=base + timedelta(hours=8), status="AKTYWNA"),
            Zmiana(id_lotniska=1, id_uzytkownika=4, nazwa_zmiany="Zmiana dzienna A", rozpoczecie=base, zakonczenie=base + timedelta(hours=8), status="AKTYWNA"),
            Zmiana(id_lotniska=1, id_uzytkownika=5, nazwa_zmiany="Zmiana plytowa B", rozpoczecie=base, zakonczenie=base + timedelta(hours=12), status="AKTYWNA"),
            Zmiana(id_lotniska=1, id_uzytkownika=6, nazwa_zmiany="Zmiana plytowa B", rozpoczecie=base + timedelta(hours=8), zakonczenie=base + timedelta(hours=16), status="ZAPLANOWANA"),
        ]
    )
    db.add_all(
        [
            PrzydzialZadanPersonel(id_zadania=1, id_uzytkownika=5, rola_w_zadaniu="Koordynator bagazu", przypisal_id=2),
            PrzydzialZadanPersonel(id_zadania=2, id_uzytkownika=6, rola_w_zadaniu="Operator pushback", przypisal_id=2),
            PrzydzialZadanPersonel(id_zadania=4, id_uzytkownika=5, rola_w_zadaniu="Asystent techniczny", przypisal_id=2),
            PrzydzialZadanPersonel(id_zadania=5, id_uzytkownika=5, rola_w_zadaniu="Kontrola zakonczenia", przypisal_id=2),
        ]
    )
    db.commit()
