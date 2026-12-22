from __future__ import annotations

import json
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .models import ZdarzenieAudytowe


def seed_audit(db: Session) -> None:
    if db.query(ZdarzenieAudytowe).count() > 0:
        return
    base = datetime.utcnow()
    db.add_all(
        [
            ZdarzenieAudytowe(
                typ_zdarzenia="SystemBootstrapped",
                zrodlo_serwisu="reporting-audit-service",
                typ_encji="System",
                id_encji="cluster",
                poziom="INFO",
                podsumowanie="Uruchomiono klaster mikroserwisow AirportFlow w trybie demonstracyjnym.",
                szczegoly_json=json.dumps({"wersja": "1.0.0"}),
                utworzono_at=base - timedelta(minutes=30),
            ),
            ZdarzenieAudytowe(
                typ_zdarzenia="FlightStatusChanged",
                zrodlo_serwisu="flight-service",
                typ_encji="Lot",
                id_encji="4",
                id_aktora=3,
                email_aktora="o***@airportflow.pl",
                rola_aktora="OPERATOR",
                poziom="WARNING",
                podsumowanie="Lot W61305 oznaczony jako OPOZNIONY (+35 min, kod TECH).",
                szczegoly_json=json.dumps({"numer_lotu": "W61305", "kod_opoznienia": "TECH"}),
                utworzono_at=base - timedelta(minutes=18),
            ),
            ZdarzenieAudytowe(
                typ_zdarzenia="AllocationCreated",
                zrodlo_serwisu="allocation-service",
                typ_encji="PrzydzialInfrastruktury",
                id_encji="1",
                id_aktora=3,
                email_aktora="o***@airportflow.pl",
                rola_aktora="OPERATOR",
                poziom="INFO",
                podsumowanie="Przydzielono pas 11/29, stanowisko S2 i bramke A2 do lotu LO381.",
                szczegoly_json=json.dumps({"id_lotu": 1}),
                utworzono_at=base - timedelta(minutes=12),
            ),
            ZdarzenieAudytowe(
                typ_zdarzenia="ResourceStatusChanged",
                zrodlo_serwisu="resource-service",
                typ_encji="ZasobNaziemny",
                id_encji="5",
                id_aktora=4,
                email_aktora="p***@airportflow.pl",
                rola_aktora="PLANNER",
                poziom="WARNING",
                podsumowanie="Odladzarka GSE-DI-005 skierowana na SERWIS (wymiana pompy glikolu).",
                szczegoly_json=json.dumps({"nr_inwentarzowy": "GSE-DI-005"}),
                utworzono_at=base - timedelta(minutes=7),
            ),
        ]
    )
    db.commit()
