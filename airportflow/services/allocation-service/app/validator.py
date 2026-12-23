from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

from sqlalchemy.orm import Session

from airportflow_common.conflicts import find_first_overlap, validate_time_range

from .models import PrzydzialInfrastruktury

ICAO_ORDER = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6}


class AllocationConflictError(Exception):
    """Blad konfliktu czasowego lub niedostepnosci infrastruktury (FR-10, R-03)."""


def validate_no_conflicts(
    db: Session,
    *,
    czas_od: datetime,
    czas_do: datetime,
    id_pasa: Optional[int],
    id_stanowiska: Optional[int],
    id_bramki: Optional[int],
    exclude_allocation_id: Optional[int] = None,
) -> None:
    if not any([id_pasa, id_stanowiska, id_bramki]):
        raise ValueError("Nalezy wskazac co najmniej jeden zasob (pas, stanowisko lub bramke).")

    validate_time_range(czas_od, czas_do, "Przydzial infrastruktury")

    active_rows = (
        db.query(PrzydzialInfrastruktury)
        .filter(PrzydzialInfrastruktury.status.in_(["AKTYWNY", "PLANOWANY", "ZAPLANOWANY"]))
        .all()
    )

    checks = [
        ("id_pasa", id_pasa, "Pas startowy"),
        ("id_stanowiska", id_stanowiska, "Stanowisko postojowe"),
        ("id_bramki", id_bramki, "Bramka"),
    ]
    for attr_name, target_id, label in checks:
        if target_id is None:
            continue
        existing = [
            (row.id_przydzialu, row.czas_od, row.czas_do, f"Lot #{row.id_lotu}")
            for row in active_rows
            if getattr(row, attr_name) == target_id
        ]
        conflict = find_first_overlap(czas_od, czas_do, existing, exclude_id=exclude_allocation_id)
        if conflict:
            c_id, c_start, c_end, c_label = conflict
            raise AllocationConflictError(
                f"Konflikt czasowy: {label} ID={target_id} jest juz zajety przez przydzial "
                f"#{c_id} ({c_label}) w przedziale {c_start.strftime('%Y-%m-%d %H:%M')} - {c_end.strftime('%Y-%m-%d %H:%M')}."
            )


def validate_stand_icao_compatibility(flight: Dict, stand: Dict) -> None:
    ac_cat = str(flight.get("samolot_kategoria_icao", "C")).strip().upper()
    st_cat = str(stand.get("max_kategoria_icao", "F")).strip().upper()
    if ICAO_ORDER.get(ac_cat, 3) > ICAO_ORDER.get(st_cat, 6):
        raise AllocationConflictError(
            f"Niekompatybilna kategoria ICAO: samolot wymaga kategorii {ac_cat}, "
            f"a stanowisko {stand.get('numer_stanowiska')} obsluguje maksymalnie {st_cat}."
        )
