from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import PrzydzialZadanPersonel, Zmiana


def seed_personnel(db: Session) -> None:
    changed = False
    base = datetime.utcnow().replace(hour=6, minute=0, second=0, microsecond=0)

    if db.query(Zmiana).count() == 0:
        db.add_all(
            [
                Zmiana(
                    id_lotniska=1,
                    id_uzytkownika=3,
                    czas_rozpoczecia=base,
                    czas_zakonczenia=base + timedelta(hours=8),
                    status="AKTYWNA",
                ),
                Zmiana(
                    id_lotniska=1,
                    id_uzytkownika=4,
                    czas_rozpoczecia=base,
                    czas_zakonczenia=base + timedelta(hours=8),
                    status="AKTYWNA",
                ),
                Zmiana(
                    id_lotniska=1,
                    id_uzytkownika=5,
                    czas_rozpoczecia=base,
                    czas_zakonczenia=base + timedelta(hours=12),
                    status="AKTYWNA",
                ),
                Zmiana(
                    id_lotniska=1,
                    id_uzytkownika=6,
                    czas_rozpoczecia=base + timedelta(hours=8),
                    czas_zakonczenia=base + timedelta(hours=16),
                    status="ZAPLANOWANA",
                ),
            ]
        )
        changed = True

    if db.query(PrzydzialZadanPersonel).count() == 0:
        db.add_all(
            [
                PrzydzialZadanPersonel(id_zadania=1, id_uzytkownika=5, rola_w_zadaniu="Koordynator bagazu"),
                PrzydzialZadanPersonel(id_zadania=2, id_uzytkownika=6, rola_w_zadaniu="Operator pushback"),
                PrzydzialZadanPersonel(id_zadania=4, id_uzytkownika=5, rola_w_zadaniu="Asystent techniczny"),
                PrzydzialZadanPersonel(id_zadania=5, id_uzytkownika=5, rola_w_zadaniu="Kontrola zakonczenia"),
            ]
        )
        changed = True

    if changed:
        db.commit()
