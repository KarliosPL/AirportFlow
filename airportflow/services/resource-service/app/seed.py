from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from .models import RezerwacjaZasobu, ZasobNaziemny


def seed_resources(db: Session) -> None:
    today = date.today()
    if db.query(ZasobNaziemny).count() == 0:
        resources = [
            ZasobNaziemny(id_lotniska=1, typ_zasobu="PUSHBACK", nr_inwentarzowy="GSE-PB-001", status="DOSTEPNY", ostatni_przeglad=today - timedelta(days=30)),
            ZasobNaziemny(id_lotniska=1, typ_zasobu="CYSTERNA", nr_inwentarzowy="GSE-FU-002", status="DOSTEPNY", ostatni_przeglad=today - timedelta(days=45)),
            ZasobNaziemny(id_lotniska=1, typ_zasobu="BAGAZ", nr_inwentarzowy="GSE-BG-003", status="W_UZYCIU", ostatni_przeglad=today - timedelta(days=20)),
            ZasobNaziemny(id_lotniska=1, typ_zasobu="SCHODY", nr_inwentarzowy="GSE-ST-004", status="DOSTEPNY", ostatni_przeglad=today - timedelta(days=15)),
            ZasobNaziemny(id_lotniska=1, typ_zasobu="ODLADZARKA", nr_inwentarzowy="GSE-DI-005", status="SERWIS", ostatni_przeglad=today - timedelta(days=90)),
            ZasobNaziemny(id_lotniska=1, typ_zasobu="GPU", nr_inwentarzowy="GSE-GP-006", status="DOSTEPNY", ostatni_przeglad=today - timedelta(days=10)),
        ]
        db.add_all(resources)
        db.commit()

    if db.query(RezerwacjaZasobu).count() == 0:
        by_inv = {r.nr_inwentarzowy: r.id_zasobu for r in db.query(ZasobNaziemny).all()}
        base = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
        reservations = []
        if "GSE-BG-003" in by_inv:
            reservations.append(
                RezerwacjaZasobu(id_zasobu=by_inv["GSE-BG-003"], id_zadania=1, czas_od=base - timedelta(minutes=15), czas_do=base + timedelta(minutes=55), status="POTWIERDZONA")
            )
        if "GSE-PB-001" in by_inv:
            reservations.append(
                RezerwacjaZasobu(id_zasobu=by_inv["GSE-PB-001"], id_zadania=2, czas_od=base + timedelta(minutes=45), czas_do=base + timedelta(hours=1, minutes=25), status="POTWIERDZONA")
            )
        if "GSE-FU-002" in by_inv:
            reservations.append(
                RezerwacjaZasobu(id_zasobu=by_inv["GSE-FU-002"], id_zadania=3, czas_od=base + timedelta(minutes=55), czas_do=base + timedelta(hours=1, minutes=45), status="POTWIERDZONA")
            )
        if reservations:
            db.add_all(reservations)
            db.commit()
