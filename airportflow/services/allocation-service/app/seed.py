from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import PrzydzialInfrastruktury


def seed_allocations(db: Session) -> None:
    if db.query(PrzydzialInfrastruktury).count() > 0:
        return
    base = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    db.add_all(
        [
            PrzydzialInfrastruktury(
                id_lotu=1, id_lotniska=1, typ_operacji="ODLOT",
                id_pasa=1, id_stanowiska=2, id_bramki=2,
                czas_od=base, czas_do=base + timedelta(hours=1, minutes=30),
                status="AKTYWNY", uwagi="Boarding LOT LO381", utworzyl_id=3,
            ),
            PrzydzialInfrastruktury(
                id_lotu=2, id_lotniska=1, typ_operacji="PRZYLOT",
                id_pasa=2, id_stanowiska=1, id_bramki=1,
                czas_od=base + timedelta(minutes=30), czas_do=base + timedelta(hours=2),
                status="AKTYWNY", uwagi="Przylot Lufthansa LH1348", utworzyl_id=3,
            ),
            PrzydzialInfrastruktury(
                id_lotu=3, id_lotniska=1, typ_operacji="ODLOT",
                id_pasa=1, id_stanowiska=3, id_bramki=3,
                czas_od=base + timedelta(hours=1, minutes=45), czas_do=base + timedelta(hours=3, minutes=15),
                status="PLANOWANY", uwagi="Odlot Ryanair FR2402", utworzyl_id=3,
            ),
            PrzydzialInfrastruktury(
                id_lotu=4, id_lotniska=1, typ_operacji="ODLOT",
                id_pasa=2, id_stanowiska=4, id_bramki=4,
                czas_od=base + timedelta(hours=2, minutes=30), czas_do=base + timedelta(hours=4),
                status="PLANOWANY", uwagi="Odlot Wizz Air W61305 (opozniony)", utworzyl_id=3,
            ),
        ]
    )
    db.commit()
