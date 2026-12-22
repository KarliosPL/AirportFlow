from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from .models import RezerwacjaZasobu, ZasobNaziemny


def seed_resources(db: Session) -> None:
    if db.query(ZasobNaziemny).count() > 0:
        return
    today = date.today()
    resources = [
        ZasobNaziemny(id_lotniska=1, nazwa="Ciagnik Pushback Kalmar #1", typ="PUSHBACK", nr_inwentarzowy="GSE-PB-001", status="DOSTEPNY", data_przegladu=today + timedelta(days=90)),
        ZasobNaziemny(id_lotniska=1, nazwa="Cysterna paliwowa Jet A-1 #2", typ="CYSTERNA", nr_inwentarzowy="GSE-FU-002", status="DOSTEPNY", data_przegladu=today + timedelta(days=45)),
        ZasobNaziemny(id_lotniska=1, nazwa="Ladowarka bagazu BeltLoader #3", typ="BAGAZ", nr_inwentarzowy="GSE-BG-003", status="W_UZYCIU", data_przegladu=today + timedelta(days=60)),
        ZasobNaziemny(id_lotniska=1, nazwa="Schody pasazerskie Samobiezne #4", typ="SCHODY", nr_inwentarzowy="GSE-ST-004", status="DOSTEPNY", data_przegladu=today + timedelta(days=120)),
        ZasobNaziemny(id_lotniska=1, nazwa="Odladzarka De-Icing Truck #5", typ="ODLADZARKA", nr_inwentarzowy="GSE-DI-005", status="SERWIS", data_przegladu=today - timedelta(days=3), uwagi="Wymiana pompy roztworu glikolu"),
        ZasobNaziemny(id_lotniska=1, nazwa="Generator GPU 90kVA #6", typ="GPU", nr_inwentarzowy="GSE-GP-006", status="DOSTEPNY", data_przegladu=today + timedelta(days=150)),
    ]
    db.add_all(resources)
    db.flush()

    base = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    db.add_all(
        [
            RezerwacjaZasobu(id_zasobu=resources[2].id_zasobu, id_zadania=1, czas_od=base - timedelta(minutes=15), czas_do=base + timedelta(minutes=55), status="POTWIERDZONA", utworzyl_id=4),
            RezerwacjaZasobu(id_zasobu=resources[0].id_zasobu, id_zadania=2, czas_od=base + timedelta(minutes=45), czas_do=base + timedelta(hours=1, minutes=25), status="POTWIERDZONA", utworzyl_id=4),
            RezerwacjaZasobu(id_zasobu=resources[1].id_zasobu, id_zadania=3, czas_od=base + timedelta(minutes=55), czas_do=base + timedelta(hours=1, minutes=45), status="POTWIERDZONA", utworzyl_id=4),
        ]
    )
    db.commit()
