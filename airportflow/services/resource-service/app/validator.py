from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from airportflow_common.conflicts import find_first_overlap, validate_time_range

from .models import RezerwacjaZasobu, ZasobNaziemny


class ResourceConflictError(Exception):
    """Blad nakladajacej sie rezerwacji lub niedostepnosci zasobu naziemnego (FR-17, R-03)."""


def validate_reservation(
    db: Session,
    *,
    zasob: ZasobNaziemny,
    czas_od: datetime,
    czas_do: datetime,
    exclude_reservation_id: Optional[int] = None,
) -> None:
    if zasob.status in ("AWARIA", "SERWIS", "WYLACZONY"):
        raise ResourceConflictError(
            f"Zasob {zasob.typ_zasobu} ({zasob.nr_inwentarzowy}) nie jest dostepny — status: {zasob.status}."
        )

    validate_time_range(czas_od, czas_do, "Rezerwacja zasobu")

    existing = [
        (r.id_rezerwacji, r.czas_od, r.czas_do, f"Zadanie #{r.id_zadania}")
        for r in db.query(RezerwacjaZasobu)
        .filter(
            RezerwacjaZasobu.id_zasobu == zasob.id_zasobu,
            RezerwacjaZasobu.status.in_(["POTWIERDZONA", "OCZEKUJACA"]),
        )
        .all()
    ]
    conflict = find_first_overlap(czas_od, czas_do, existing, exclude_id=exclude_reservation_id)
    if conflict:
        c_id, c_s, c_e, c_label = conflict
        raise ResourceConflictError(
            f"Konflikt rezerwacji: zasob {zasob.nr_inwentarzowy} jest juz zarezerwowany "
            f"(rezerwacja #{c_id}, {c_label}) od {c_s.strftime('%Y-%m-%d %H:%M')} do {c_e.strftime('%Y-%m-%d %H:%M')}."
        )
